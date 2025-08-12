"""
API routes for the contract analysis system.

Provides REST endpoints for document upload, processing status,
results retrieval, and export functionality.
"""

import os
import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any
from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
import pandas as pd

from ..models.contract_data import (
    ProcessingStatus, UploadResponse, ExportRequest, SearchQuery
)
from ..services.document_processor import DocumentProcessor
from ..services.chunking_service import ChunkingService
from ..services.azure_search import AzureSearchService
from ..services.extractor import ContractExtractor
from ..services.batch_processor import BatchProcessor
from ..utils.helpers import generate_document_id, create_csv_export, format_date
from ..config import config
from .validators import validate_file_upload, validate_export_request

logger = logging.getLogger(__name__)

# Create blueprint
bp = Blueprint('contracts', __name__, url_prefix='/api')

# Global service instances (will be initialized in app.py)
document_processor = None
chunking_service = None
search_service = None
extractor = None
batch_processor = None

def init_services(doc_proc, chunk_svc, search_svc, extract_svc, batch_proc):
    """Initialize service instances."""
    global document_processor, chunking_service, search_service, extractor, batch_processor
    document_processor = doc_proc
    chunking_service = chunk_svc
    search_service = search_svc
    extractor = extract_svc
    batch_processor = batch_proc

@bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "document_processor": document_processor is not None,
            "search_service": search_service is not None,
            "extractor": extractor is not None
        }
    })

@bp.route('/upload', methods=['POST'])
def upload_document():
    """
    Upload a single contract document for processing.
    
    Returns:
        JSON response with document ID and status
    """
    try:
        # Validate request
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Validate file
        validation_result = validate_file_upload(file)
        if not validation_result["is_valid"]:
            return jsonify({"error": validation_result["error"]}), 400
        
        # Generate document ID and save file
        document_id = generate_document_id()
        filename = secure_filename(file.filename)
        file_path = os.path.join(config.file_processing.uploads_dir, f"{document_id}_{filename}")
        file.save(file_path)
        
        # Create processing status
        status = ProcessingStatus(
            document_id=document_id,
            filename=filename,
            status="pending",
            progress=0,
            created_at=datetime.utcnow().isoformat()
        )
        
        # Start processing
        batch_processor.start_document_processing(document_id, file_path, filename)
        
        logger.info(f"Document uploaded: {document_id} - {filename}")
        
        return jsonify(UploadResponse(
            document_id=document_id,
            filename=filename,
            status="pending",
            message="Document uploaded successfully and processing started"
        ).dict())
        
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        return jsonify({"error": "Upload failed"}), 500

@bp.route('/batch-upload', methods=['POST'])
def batch_upload_documents():
    """
    Upload multiple contract documents for batch processing.
    
    Returns:
        JSON response with batch ID and individual document statuses
    """
    try:
        # Check for files
        if 'files' not in request.files:
            return jsonify({"error": "No files provided"}), 400
        
        files = request.files.getlist('files')
        if not files or len(files) == 0:
            return jsonify({"error": "No files selected"}), 400
        
        # Validate each file
        document_info = []
        for file in files:
            if file.filename == '':
                continue
                
            validation_result = validate_file_upload(file)
            if not validation_result["is_valid"]:
                document_info.append({
                    "filename": file.filename,
                    "status": "failed",
                    "error": validation_result["error"]
                })
                continue
            
            # Generate document ID and save file
            document_id = generate_document_id()
            filename = secure_filename(file.filename)
            file_path = os.path.join(config.file_processing.uploads_dir, f"{document_id}_{filename}")
            file.save(file_path)
            
            document_info.append({
                "document_id": document_id,
                "filename": filename,
                "file_path": file_path,
                "status": "pending"
            })
        
        if not document_info:
            return jsonify({"error": "No valid files to process"}), 400
        
        # Start batch processing
        batch_id = batch_processor.start_batch_processing(document_info)
        
        logger.info(f"Batch upload started: {batch_id} with {len(document_info)} documents")
        
        return jsonify({
            "batch_id": batch_id,
            "total_documents": len(document_info),
            "documents": document_info,
            "message": "Batch processing started"
        })
        
    except Exception as e:
        logger.error(f"Batch upload failed: {str(e)}")
        return jsonify({"error": "Batch upload failed"}), 500

@bp.route('/status/<document_id>', methods=['GET'])
def get_processing_status(document_id: str):
    """
    Get processing status for a specific document.
    
    Args:
        document_id: Document identifier
        
    Returns:
        JSON response with processing status
    """
    try:
        status = batch_processor.get_document_status(document_id)
        if not status:
            return jsonify({"error": "Document not found"}), 404
        
        return jsonify(status.dict())
        
    except Exception as e:
        logger.error(f"Status check failed for {document_id}: {str(e)}")
        return jsonify({"error": "Status check failed"}), 500

@bp.route('/batch-status/<batch_id>', methods=['GET'])
def get_batch_status(batch_id: str):
    """
    Get processing status for a batch of documents.
    
    Args:
        batch_id: Batch identifier
        
    Returns:
        JSON response with batch processing status
    """
    try:
        status = batch_processor.get_batch_status(batch_id)
        if not status:
            return jsonify({"error": "Batch not found"}), 404
        
        return jsonify(status.dict())
        
    except Exception as e:
        logger.error(f"Batch status check failed for {batch_id}: {str(e)}")
        return jsonify({"error": "Batch status check failed"}), 500

@bp.route('/results/<document_id>', methods=['GET'])
def get_results(document_id: str):
    """
    Get analysis results for a specific document.
    
    Args:
        document_id: Document identifier
        
    Returns:
        JSON response with analysis results
    """
    try:
        status = batch_processor.get_document_status(document_id)
        if not status:
            return jsonify({"error": "Document not found"}), 404
        
        if status.status != "completed":
            return jsonify({
                "error": "Document processing not completed",
                "status": status.status,
                "progress": status.progress
            }), 400
        
        if not status.result:
            return jsonify({"error": "No results available"}), 404
        
        return jsonify(status.result.dict())
        
    except Exception as e:
        logger.error(f"Results retrieval failed for {document_id}: {str(e)}")
        return jsonify({"error": "Results retrieval failed"}), 500

@bp.route('/documents', methods=['GET'])
def list_documents():
    """
    List all processed documents with optional filtering.
    
    Query parameters:
        - status: Filter by processing status
        - limit: Maximum number of results (default: 50)
        - offset: Number of results to skip (default: 0)
        
    Returns:
        JSON response with list of documents
    """
    try:
        status_filter = request.args.get('status')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        documents = batch_processor.list_documents(
            status_filter=status_filter,
            limit=limit,
            offset=offset
        )
        
        return jsonify({
            "documents": [doc.dict() for doc in documents],
            "total": len(documents),
            "limit": limit,
            "offset": offset
        })
        
    except Exception as e:
        logger.error(f"Document listing failed: {str(e)}")
        return jsonify({"error": "Document listing failed"}), 500

@bp.route('/search', methods=['POST'])
async def search_documents():
    """
    Search through processed documents.
    
    Request body:
        - query: Search query string
        - document_id: Optional document ID to search within
        - top_k: Number of results to return
        
    Returns:
        JSON response with search results
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No search query provided"}), 400
        
        # Validate search query
        try:
            search_query = SearchQuery(**data)
        except Exception as e:
            return jsonify({"error": f"Invalid search query: {str(e)}"}), 400
        
        # Perform search
        results = await search_service.search_relevant_sections(
            query=search_query.query,
            document_id=search_query.document_id,
            k=search_query.top_k
        )
        
        return jsonify({
            "query": search_query.query,
            "results": results,
            "total_found": len(results)
        })
        
    except Exception as e:
        logger.error(f"Search failed: {str(e)}")
        return jsonify({"error": "Search failed"}), 500

@bp.route('/export', methods=['POST'])
def export_data():
    """
    Export contract analysis results to CSV or JSON.
    
    Request body:
        - document_ids: List of document IDs to export
        - format: Export format (csv or json)
        - fields: Optional list of specific fields to include
        - include_confidence: Whether to include confidence scores
        - include_sources: Whether to include source citations
        
    Returns:
        File download or JSON response
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No export request provided"}), 400
        
        # Validate export request
        validation_result = validate_export_request(data)
        if not validation_result["is_valid"]:
            return jsonify({"error": validation_result["error"]}), 400
        
        export_request = ExportRequest(**data)
        
        # Gather results for specified documents
        results = []
        for doc_id in export_request.document_ids:
            status = batch_processor.get_document_status(doc_id)
            if status and status.status == "completed" and status.result:
                results.append({
                    "document_id": doc_id,
                    "filename": status.filename,
                    **status.result.dict()
                })
        
        if not results:
            return jsonify({"error": "No completed results found for specified documents"}), 404
        
        # Create export file
        if export_request.format == "csv":
            export_file = create_csv_export(
                results, 
                export_request.fields,
                export_request.include_confidence,
                export_request.include_sources
            )
            return send_file(
                export_file,
                as_attachment=True,
                download_name=f"contract_analysis_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mimetype='text/csv'
            )
        else:  # JSON format
            return jsonify({
                "export_format": "json",
                "exported_documents": len(results),
                "results": results
            })
        
    except Exception as e:
        logger.error(f"Export failed: {str(e)}")
        return jsonify({"error": "Export failed"}), 500

@bp.route('/documents/<document_id>', methods=['DELETE'])
async def delete_document(document_id: str):
    """
    Delete a document and its analysis results.
    
    Args:
        document_id: Document identifier
        
    Returns:
        JSON response confirming deletion
    """
    try:
        success = batch_processor.delete_document(document_id)
        if not success:
            return jsonify({"error": "Document not found or deletion failed"}), 404
        
        # Also delete from search index
        await search_service.delete_document_chunks(document_id)
        
        logger.info(f"Document deleted: {document_id}")
        return jsonify({"message": "Document deleted successfully"})
        
    except Exception as e:
        logger.error(f"Document deletion failed for {document_id}: {str(e)}")
        return jsonify({"error": "Document deletion failed"}), 500

@bp.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"error": "Endpoint not found"}), 404

@bp.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors."""
    return jsonify({"error": "Method not allowed"}), 405

@bp.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({"error": "Internal server error"}), 500