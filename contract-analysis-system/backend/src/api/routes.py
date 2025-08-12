"""
API routes for contract analysis system.

This module provides REST API endpoints for file upload, document processing,
batch operations, and results retrieval.
"""

import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
import asyncio
from pathlib import Path
import json

from ..config import config
from ..services.pdf_processor import PDFProcessor
from ..services.chunking import ContractChunker
from ..services.azure_search import AzureSearchManager
from ..services.extractor import ContractExtractor
from ..models.contract_data import ContractAnalysisResult, ProcessingStatus, BatchProcessingResult
from ..utils.helpers import generate_document_id, create_csv_export, create_progress_tracker, update_progress
from .validators import (
    validate_file_upload, 
    validate_batch_request, 
    validate_document_id, 
    validate_search_query,
    validate_export_format,
    validate_pagination_params,
    validate_filter_params,
    validate_processing_mode,
    validate_request_json,
    sanitize_filename
)

logger = logging.getLogger(__name__)

# Create Blueprint
api_blueprint = Blueprint('api', __name__, url_prefix='/api')

# Global services (will be initialized in main app)
pdf_processor = None
chunker = None
search_manager = None
extractor = None

# In-memory storage for processing status (in production, use Redis or database)
processing_status = {}
batch_results = {}


def initialize_services():
    """Initialize all services."""
    global pdf_processor, chunker, search_manager, extractor
    
    pdf_processor = PDFProcessor()
    chunker = ContractChunker()
    search_manager = AzureSearchManager()
    extractor = ContractExtractor(search_manager)


@api_blueprint.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    })


@api_blueprint.route('/upload', methods=['POST'])
def upload_document():
    """
    Upload a single document for processing.
    
    Returns:
        JSON response with document_id and processing status
    """
    try:
        # Validate request
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        # Validate file
        is_valid, error_msg = validate_file_upload(file)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Get processing mode
        mode = request.form.get('mode', 'single')
        is_valid, error_msg = validate_processing_mode(mode)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        filename = sanitize_filename(filename)
        
        # Create upload directory if it doesn't exist
        upload_dir = Path(config.UPLOAD_FOLDER)
        upload_dir.mkdir(exist_ok=True)
        
        file_path = upload_dir / filename
        file.save(str(file_path))
        
        # Generate document ID
        document_id = generate_document_id(str(file_path))
        
        # Create processing status
        status = ProcessingStatus(
            document_id=document_id,
            status='queued',
            progress=0.0,
            message='Document uploaded, queued for processing'
        )
        
        processing_status[document_id] = status
        
        # Start processing asynchronously
        asyncio.create_task(process_document_async(document_id, str(file_path)))
        
        return jsonify({
            'status': 'success',
            'document_id': document_id,
            'processing_started': True,
            'message': 'Document uploaded and processing started'
        })
        
    except Exception as e:
        logger.error(f"Error in upload_document: {str(e)}")
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@api_blueprint.route('/batch', methods=['POST'])
def batch_upload():
    """
    Upload multiple documents for batch processing.
    
    Returns:
        JSON response with batch_id and processing status
    """
    try:
        # Validate request
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        
        # Validate files
        is_valid, error_msg, valid_files = validate_batch_request(files)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Generate batch ID
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Save files and create document IDs
        upload_dir = Path(config.UPLOAD_FOLDER)
        upload_dir.mkdir(exist_ok=True)
        
        document_ids = []
        saved_files = []
        
        for file in files:
            if file.filename in valid_files:
                filename = secure_filename(file.filename)
                filename = sanitize_filename(filename)
                
                file_path = upload_dir / filename
                file.save(str(file_path))
                
                document_id = generate_document_id(str(file_path))
                document_ids.append(document_id)
                saved_files.append(str(file_path))
                
                # Create processing status for each document
                status = ProcessingStatus(
                    document_id=document_id,
                    status='queued',
                    progress=0.0,
                    message='Document queued for batch processing'
                )
                processing_status[document_id] = status
        
        # Create batch result
        batch_result = BatchProcessingResult(
            batch_id=batch_id,
            total_documents=len(document_ids),
            processed_documents=0,
            failed_documents=0,
            results=[]
        )
        
        batch_results[batch_id] = batch_result
        
        # Start batch processing asynchronously
        asyncio.create_task(process_batch_async(batch_id, document_ids, saved_files))
        
        return jsonify({
            'status': 'success',
            'batch_id': batch_id,
            'documents_queued': len(document_ids),
            'document_ids': document_ids,
            'message': 'Batch processing started'
        })
        
    except Exception as e:
        logger.error(f"Error in batch_upload: {str(e)}")
        return jsonify({'error': f'Batch upload failed: {str(e)}'}), 500


@api_blueprint.route('/status/<document_id>', methods=['GET'])
def get_processing_status(document_id: str):
    """
    Get processing status for a document.
    
    Args:
        document_id: Document identifier
        
    Returns:
        JSON response with processing status
    """
    try:
        # Validate document ID
        is_valid, error_msg = validate_document_id(document_id)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Get status
        if document_id not in processing_status:
            return jsonify({'error': 'Document not found'}), 404
        
        status = processing_status[document_id]
        
        return jsonify({
            'document_id': status.document_id,
            'status': status.status,
            'progress': status.progress,
            'message': status.message,
            'started_at': status.started_at.isoformat(),
            'completed_at': status.completed_at.isoformat() if status.completed_at else None,
            'error': status.error
        })
        
    except Exception as e:
        logger.error(f"Error getting processing status: {str(e)}")
        return jsonify({'error': f'Status check failed: {str(e)}'}), 500


@api_blueprint.route('/results/<document_id>', methods=['GET'])
def get_analysis_results(document_id: str):
    """
    Get analysis results for a document.
    
    Args:
        document_id: Document identifier
        
    Returns:
        JSON response with analysis results
    """
    try:
        # Validate document ID
        is_valid, error_msg = validate_document_id(document_id)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Check if processing is complete
        if document_id not in processing_status:
            return jsonify({'error': 'Document not found'}), 404
        
        status = processing_status[document_id]
        
        if status.status != 'completed':
            return jsonify({
                'error': 'Processing not complete',
                'status': status.status,
                'progress': status.progress
            }), 202  # Accepted but not ready
        
        # Get results from search manager
        doc_stats = asyncio.run(search_manager.get_document_statistics(document_id))
        
        if 'error' in doc_stats:
            return jsonify({'error': 'Results not found'}), 404
        
        # Get analysis results (this would be stored in a database in production)
        # For now, we'll return the document statistics
        return jsonify({
            'document_id': document_id,
            'status': 'completed',
            'statistics': doc_stats,
            'processing_time': (status.completed_at - status.started_at).total_seconds() if status.completed_at else 0
        })
        
    except Exception as e:
        logger.error(f"Error getting analysis results: {str(e)}")
        return jsonify({'error': f'Results retrieval failed: {str(e)}'}), 500


@api_blueprint.route('/batch/status/<batch_id>', methods=['GET'])
def get_batch_status(batch_id: str):
    """
    Get batch processing status.
    
    Args:
        batch_id: Batch identifier
        
    Returns:
        JSON response with batch status
    """
    try:
        if batch_id not in batch_results:
            return jsonify({'error': 'Batch not found'}), 404
        
        batch_result = batch_results[batch_id]
        
        return jsonify({
            'batch_id': batch_result.batch_id,
            'total_documents': batch_result.total_documents,
            'processed_documents': batch_result.processed_documents,
            'failed_documents': batch_result.failed_documents,
            'is_complete': batch_result.is_complete(),
            'success_rate': batch_result.success_rate(),
            'started_at': batch_result.started_at.isoformat(),
            'completed_at': batch_result.completed_at.isoformat() if batch_result.completed_at else None
        })
        
    except Exception as e:
        logger.error(f"Error getting batch status: {str(e)}")
        return jsonify({'error': f'Batch status check failed: {str(e)}'}), 500


@api_blueprint.route('/batch/results/<batch_id>', methods=['GET'])
def get_batch_results(batch_id: str):
    """
    Get batch processing results.
    
    Args:
        batch_id: Batch identifier
        
    Returns:
        JSON response with batch results
    """
    try:
        if batch_id not in batch_results:
            return jsonify({'error': 'Batch not found'}), 404
        
        batch_result = batch_results[batch_id]
        
        if not batch_result.is_complete():
            return jsonify({
                'error': 'Batch processing not complete',
                'processed': batch_result.processed_documents,
                'total': batch_result.total_documents
            }), 202
        
        return jsonify({
            'batch_id': batch_result.batch_id,
            'total_documents': batch_result.total_documents,
            'processed_documents': batch_result.processed_documents,
            'failed_documents': batch_result.failed_documents,
            'success_rate': batch_result.success_rate(),
            'results': [result.dict() for result in batch_result.results],
            'csv_export_path': batch_result.csv_export_path
        })
        
    except Exception as e:
        logger.error(f"Error getting batch results: {str(e)}")
        return jsonify({'error': f'Batch results retrieval failed: {str(e)}'}), 500


@api_blueprint.route('/export/<document_id>', methods=['GET'])
def export_results(document_id: str):
    """
    Export analysis results in specified format.
    
    Args:
        document_id: Document identifier
        
    Returns:
        File download or JSON response
    """
    try:
        # Validate document ID
        is_valid, error_msg = validate_document_id(document_id)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Get export format
        export_format = request.args.get('format', 'csv')
        is_valid, error_msg = validate_export_format(export_format)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Check if document exists and is processed
        if document_id not in processing_status:
            return jsonify({'error': 'Document not found'}), 404
        
        status = processing_status[document_id]
        if status.status != 'completed':
            return jsonify({'error': 'Processing not complete'}), 202
        
        # Get document statistics (in production, get full results)
        doc_stats = asyncio.run(search_manager.get_document_statistics(document_id))
        
        if export_format.lower() == 'csv':
            # Create CSV export
            csv_content = create_csv_export([doc_stats])
            
            # Create temporary file
            temp_file = Path(config.PROCESSED_FOLDER) / f"{document_id}_results.csv"
            temp_file.parent.mkdir(exist_ok=True)
            
            with open(temp_file, 'w', newline='', encoding='utf-8') as f:
                f.write(csv_content)
            
            return send_file(str(temp_file), as_attachment=True, download_name=f"{document_id}_results.csv")
        
        elif export_format.lower() == 'json':
            return jsonify(doc_stats)
        
    except Exception as e:
        logger.error(f"Error exporting results: {str(e)}")
        return jsonify({'error': f'Export failed: {str(e)}'}), 500


@api_blueprint.route('/search', methods=['GET'])
def search_documents():
    """
    Search across indexed documents.
    
    Returns:
        JSON response with search results
    """
    try:
        # Get search parameters
        query = request.args.get('q', '')
        is_valid, error_msg = validate_search_query(query)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Validate pagination
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        is_valid, error_msg, pagination = validate_pagination_params(page, page_size)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Validate filters
        filters = {}
        if request.args.get('document_id'):
            filters['document_id'] = request.args.get('document_id')
        if request.args.get('section'):
            filters['section'] = request.args.get('section')
        if request.args.get('confidence_threshold'):
            filters['confidence_threshold'] = request.args.get('confidence_threshold')
        
        is_valid, error_msg, validated_filters = validate_filter_params(filters)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Build filter expression
        filter_expr = None
        if validated_filters:
            filter_parts = []
            if 'document_id' in validated_filters:
                filter_parts.append(f"document_id eq '{validated_filters['document_id']}'")
            if 'section' in validated_filters:
                filter_parts.append(f"section eq '{validated_filters['section']}'")
            if 'confidence_threshold' in validated_filters:
                filter_parts.append(f"confidence ge {validated_filters['confidence_threshold']}")
            
            if filter_parts:
                filter_expr = ' and '.join(filter_parts)
        
        # Perform search
        search_results = asyncio.run(search_manager.hybrid_search(
            query=query,
            filter_expr=filter_expr,
            top=page_size
        ))
        
        # Calculate pagination
        total_results = len(search_results)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_results = search_results[start_idx:end_idx]
        
        return jsonify({
            'query': query,
            'results': paginated_results,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_results': total_results,
                'total_pages': (total_results + page_size - 1) // page_size
            },
            'filters': validated_filters
        })
        
    except Exception as e:
        logger.error(f"Error in search: {str(e)}")
        return jsonify({'error': f'Search failed: {str(e)}'}), 500


@api_blueprint.route('/documents', methods=['GET'])
def list_documents():
    """
    List all processed documents.
    
    Returns:
        JSON response with document list
    """
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        is_valid, error_msg, pagination = validate_pagination_params(page, page_size)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Get index statistics
        index_stats = search_manager.get_index_statistics()
        
        # Get all processing status
        all_status = []
        for doc_id, status in processing_status.items():
            all_status.append({
                'document_id': doc_id,
                'status': status.status,
                'progress': status.progress,
                'started_at': status.started_at.isoformat(),
                'completed_at': status.completed_at.isoformat() if status.completed_at else None
            })
        
        # Apply pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_status = all_status[start_idx:end_idx]
        
        return jsonify({
            'documents': paginated_status,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_documents': len(all_status),
                'total_pages': (len(all_status) + page_size - 1) // page_size
            },
            'index_statistics': index_stats
        })
        
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        return jsonify({'error': f'Document listing failed: {str(e)}'}), 500


@api_blueprint.route('/documents/<document_id>', methods=['DELETE'])
def delete_document(document_id: str):
    """
    Delete a document and its analysis results.
    
    Args:
        document_id: Document identifier
        
    Returns:
        JSON response with deletion status
    """
    try:
        # Validate document ID
        is_valid, error_msg = validate_document_id(document_id)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        # Check if document exists
        if document_id not in processing_status:
            return jsonify({'error': 'Document not found'}), 404
        
        # Delete from search index
        success = asyncio.run(search_manager.delete_document(document_id))
        
        if not success:
            return jsonify({'error': 'Failed to delete from search index'}), 500
        
        # Remove from processing status
        del processing_status[document_id]
        
        # Delete physical file if it exists
        try:
            # This would need to be implemented based on how files are stored
            pass
        except Exception as e:
            logger.warning(f"Could not delete physical file for {document_id}: {str(e)}")
        
        return jsonify({
            'message': 'Document deleted successfully',
            'document_id': document_id
        })
        
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        return jsonify({'error': f'Document deletion failed: {str(e)}'}), 500


# Async processing functions

async def process_document_async(document_id: str, file_path: str):
    """
    Process a single document asynchronously.
    
    Args:
        document_id: Document identifier
        file_path: Path to the uploaded file
    """
    try:
        # Update status
        processing_status[document_id].status = 'processing'
        processing_status[document_id].progress = 0.1
        processing_status[document_id].message = 'Processing PDF...'
        
        # Process PDF
        document_data = pdf_processor.process_document(file_path)
        
        # Update status
        processing_status[document_id].progress = 0.3
        processing_status[document_id].message = 'Chunking document...'
        
        # Chunk document
        chunks = chunker.chunk_by_sections(document_data)
        
        # Update status
        processing_status[document_id].progress = 0.5
        processing_status[document_id].message = 'Indexing in search...'
        
        # Index in search
        await search_manager.index_documents(chunks)
        
        # Update status
        processing_status[document_id].progress = 0.7
        processing_status[document_id].message = 'Extracting contract data...'
        
        # Extract contract data
        analysis_result = await extractor.extract_contract_data(document_id)
        
        # Update status
        processing_status[document_id].progress = 1.0
        processing_status[document_id].status = 'completed'
        processing_status[document_id].message = 'Processing complete'
        processing_status[document_id].completed_at = datetime.utcnow()
        
        logger.info(f"Successfully processed document {document_id}")
        
    except Exception as e:
        logger.error(f"Error processing document {document_id}: {str(e)}")
        processing_status[document_id].status = 'failed'
        processing_status[document_id].error = str(e)
        processing_status[document_id].completed_at = datetime.utcnow()


async def process_batch_async(batch_id: str, document_ids: List[str], file_paths: List[str]):
    """
    Process a batch of documents asynchronously.
    
    Args:
        batch_id: Batch identifier
        document_ids: List of document identifiers
        file_paths: List of file paths
    """
    try:
        batch_result = batch_results[batch_id]
        
        for i, (document_id, file_path) in enumerate(zip(document_ids, file_paths)):
            try:
                await process_document_async(document_id, file_path)
                batch_result.processed_documents += 1
                
                # Add to batch results if processing succeeded
                if processing_status[document_id].status == 'completed':
                    # In production, store the actual analysis result
                    pass
                
            except Exception as e:
                logger.error(f"Error processing document {document_id} in batch {batch_id}: {str(e)}")
                batch_result.failed_documents += 1
                processing_status[document_id].status = 'failed'
                processing_status[document_id].error = str(e)
        
        # Mark batch as complete
        batch_result.completed_at = datetime.utcnow()
        
        # Create CSV export if there are results
        if batch_result.results:
            csv_path = Path(config.PROCESSED_FOLDER) / f"{batch_id}_results.csv"
            csv_path.parent.mkdir(exist_ok=True)
            
            ContractAnalysisResult.export_to_csv(batch_result.results, str(csv_path))
            batch_result.csv_export_path = str(csv_path)
        
        logger.info(f"Completed batch processing {batch_id}")
        
    except Exception as e:
        logger.error(f"Error in batch processing {batch_id}: {str(e)}")
        batch_result.completed_at = datetime.utcnow()


# Error handlers

@api_blueprint.errorhandler(400)
def bad_request(error):
    """Handle bad request errors."""
    return jsonify({'error': 'Bad request'}), 400


@api_blueprint.errorhandler(404)
def not_found(error):
    """Handle not found errors."""
    return jsonify({'error': 'Resource not found'}), 404


@api_blueprint.errorhandler(500)
def internal_error(error):
    """Handle internal server errors."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500