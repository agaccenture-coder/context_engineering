"""
Batch processing service for contract analysis.

Handles asynchronous processing of multiple documents using APScheduler,
manages job queues, tracks progress, and handles failures gracefully.
"""

import os
import logging
import uuid
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from concurrent.futures import ThreadPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor as APSThreadPoolExecutor

from ..models.contract_data import ProcessingStatus, BatchProcessingResult, ContractAnalysisResult
from ..config import config
from .document_processor import DocumentProcessor
from .chunking_service import ChunkingService
from .azure_search import AzureSearchService
from .extractor import ContractExtractor

logger = logging.getLogger(__name__)

class BatchProcessor:
    """
    Batch processing service for contract analysis.
    
    Manages asynchronous document processing with progress tracking,
    error handling, and status reporting.
    """
    
    def __init__(self, document_processor: DocumentProcessor, 
                 chunking_service: ChunkingService,
                 search_service: AzureSearchService,
                 extractor: ContractExtractor):
        """
        Initialize the batch processor.
        
        Args:
            document_processor: Document processing service
            chunking_service: Contract chunking service
            search_service: Azure Search service
            extractor: Contract extraction service
        """
        self.document_processor = document_processor
        self.chunking_service = chunking_service
        self.search_service = search_service
        self.extractor = extractor
        
        # Storage for processing status
        self.document_statuses: Dict[str, ProcessingStatus] = {}
        self.batch_statuses: Dict[str, BatchProcessingResult] = {}
        
        # Initialize scheduler
        executors = {
            'default': APSThreadPoolExecutor(20),
            'threadpool': APSThreadPoolExecutor(20)
        }
        
        job_defaults = {
            'coalesce': False,
            'max_instances': 3
        }
        
        self.scheduler = BackgroundScheduler(
            executors=executors,
            job_defaults=job_defaults
        )
        
        logger.info("Batch processor initialized")
    
    def start(self):
        """Start the background scheduler."""
        try:
            if not self.scheduler.running:
                self.scheduler.start()
                logger.info("Batch processor scheduler started")
        except Exception as e:
            logger.error(f"Failed to start scheduler: {str(e)}")
            raise
    
    def shutdown(self):
        """Shutdown the background scheduler."""
        try:
            if self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                logger.info("Batch processor scheduler stopped")
        except Exception as e:
            logger.error(f"Error shutting down scheduler: {str(e)}")
    
    def start_document_processing(self, document_id: str, file_path: str, filename: str) -> bool:
        """
        Start processing a single document.
        
        Args:
            document_id: Unique document identifier
            file_path: Path to the uploaded file
            filename: Original filename
            
        Returns:
            True if processing job was scheduled successfully
        """
        try:
            # Create initial status
            status = ProcessingStatus(
                document_id=document_id,
                filename=filename,
                status="pending",
                progress=0,
                created_at=datetime.utcnow().isoformat()
            )
            
            self.document_statuses[document_id] = status
            
            # Schedule processing job
            self.scheduler.add_job(
                func=self._process_single_document,
                args=[document_id, file_path, filename],
                id=f"process_{document_id}",
                name=f"Process document {filename}",
                replace_existing=True
            )
            
            logger.info(f"Scheduled processing for document {document_id}: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to schedule document processing {document_id}: {str(e)}")
            if document_id in self.document_statuses:
                self.document_statuses[document_id].status = "failed"
                self.document_statuses[document_id].error = str(e)
            return False
    
    def start_batch_processing(self, document_info: List[Dict[str, Any]]) -> str:
        """
        Start processing a batch of documents.
        
        Args:
            document_info: List of document information dictionaries
            
        Returns:
            Batch ID for tracking
        """
        try:
            batch_id = str(uuid.uuid4())
            
            # Create batch status
            batch_status = BatchProcessingResult(
                batch_id=batch_id,
                total_documents=len(document_info),
                completed_documents=0,
                failed_documents=0,
                progress=0,
                started_at=datetime.utcnow().isoformat()
            )
            
            # Initialize individual document statuses
            for doc_info in document_info:
                if doc_info.get("status") == "pending":
                    document_id = doc_info["document_id"]
                    status = ProcessingStatus(
                        document_id=document_id,
                        filename=doc_info["filename"],
                        status="pending",
                        progress=0,
                        created_at=datetime.utcnow().isoformat()
                    )
                    
                    self.document_statuses[document_id] = status
                    batch_status.document_statuses.append(status)
            
            self.batch_statuses[batch_id] = batch_status
            
            # Schedule batch processing job
            self.scheduler.add_job(
                func=self._process_batch,
                args=[batch_id, document_info],
                id=f"batch_{batch_id}",
                name=f"Process batch {batch_id}",
                replace_existing=True
            )
            
            logger.info(f"Scheduled batch processing {batch_id} with {len(document_info)} documents")
            return batch_id
            
        except Exception as e:
            logger.error(f"Failed to schedule batch processing: {str(e)}")
            raise
    
    def get_document_status(self, document_id: str) -> Optional[ProcessingStatus]:
        """
        Get processing status for a document.
        
        Args:
            document_id: Document identifier
            
        Returns:
            ProcessingStatus object or None if not found
        """
        return self.document_statuses.get(document_id)
    
    def get_batch_status(self, batch_id: str) -> Optional[BatchProcessingResult]:
        """
        Get processing status for a batch.
        
        Args:
            batch_id: Batch identifier
            
        Returns:
            BatchProcessingResult object or None if not found
        """
        batch_status = self.batch_statuses.get(batch_id)
        if batch_status:
            # Update with current document statuses
            completed = sum(1 for status in batch_status.document_statuses if status.status == "completed")
            failed = sum(1 for status in batch_status.document_statuses if status.status == "failed")
            
            batch_status.completed_documents = completed
            batch_status.failed_documents = failed
            batch_status.progress = int((completed + failed) / batch_status.total_documents * 100)
            
            if completed + failed == batch_status.total_documents:
                batch_status.completed_at = datetime.utcnow().isoformat()
        
        return batch_status
    
    def list_documents(self, status_filter: Optional[str] = None, 
                      limit: int = 50, offset: int = 0) -> List[ProcessingStatus]:
        """
        List processed documents with optional filtering.
        
        Args:
            status_filter: Optional status to filter by
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of ProcessingStatus objects
        """
        documents = list(self.document_statuses.values())
        
        # Apply status filter
        if status_filter:
            documents = [doc for doc in documents if doc.status == status_filter]
        
        # Sort by creation time (newest first)
        documents.sort(key=lambda x: x.created_at or "", reverse=True)
        
        # Apply pagination
        return documents[offset:offset + limit]
    
    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document and its processing status.
        
        Args:
            document_id: Document identifier
            
        Returns:
            True if deletion was successful
        """
        try:
            # Remove from status tracking
            if document_id in self.document_statuses:
                del self.document_statuses[document_id]
            
            # Cancel any pending jobs
            try:
                self.scheduler.remove_job(f"process_{document_id}")
            except Exception:
                pass  # Job might not exist or already completed
            
            # Remove uploaded file
            for file in os.listdir(config.file_processing.uploads_dir):
                if file.startswith(f"{document_id}_"):
                    file_path = os.path.join(config.file_processing.uploads_dir, file)
                    try:
                        os.remove(file_path)
                        logger.info(f"Deleted file: {file_path}")
                    except Exception as e:
                        logger.warning(f"Could not delete file {file_path}: {str(e)}")
            
            # Remove processed file
            for file in os.listdir(config.file_processing.processed_dir):
                if file.startswith(f"{document_id}_"):
                    file_path = os.path.join(config.file_processing.processed_dir, file)
                    try:
                        os.remove(file_path)
                        logger.info(f"Deleted processed file: {file_path}")
                    except Exception as e:
                        logger.warning(f"Could not delete processed file {file_path}: {str(e)}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {str(e)}")
            return False
    
    def _process_single_document(self, document_id: str, file_path: str, filename: str):
        """
        Process a single document (runs in background thread).
        
        Args:
            document_id: Document identifier
            file_path: Path to the file
            filename: Original filename
        """
        try:
            logger.info(f"Starting processing for document {document_id}: {filename}")
            
            # Update status
            self._update_document_status(document_id, "processing", 10)
            
            # Step 1: Document Intelligence analysis
            logger.info(f"Running Document Intelligence analysis for {document_id}")
            document_data = asyncio.run(self.document_processor.analyze_contract(file_path))
            
            # Debug: Log what we got from document processor
            logger.info(f"Document processor returned type: {type(document_data)}")
            if isinstance(document_data, dict):
                logger.info(f"Document data keys: {list(document_data.keys())}")
                if 'raw_text' in document_data:
                    logger.info(f"raw_text present, length: {len(document_data['raw_text'])}")
            else:
                logger.error(f"Document processor returned unexpected type: {type(document_data)}")
            
            self._update_document_status(document_id, "processing", 30)
            
            # Step 2: Intelligent chunking
            logger.info(f"Chunking document {document_id}")
            chunks = self.chunking_service.chunk_contract(document_data, document_id)
            self._update_document_status(document_id, "processing", 50)
            
            # Step 3: Index in Azure Search
            logger.info(f"Indexing {len(chunks)} chunks for document {document_id}")
            asyncio.run(self.search_service.index_chunks(chunks))
            self._update_document_status(document_id, "processing", 70)
            
            # Step 4: Extract contract data using RAG
            logger.info(f"Extracting contract data for {document_id}")
            analysis_result = asyncio.run(self.extractor.extract_contract_data(document_id))
            self._update_document_status(document_id, "processing", 90)
            
            # Step 5: Complete processing
            self._update_document_status(document_id, "completed", 100, analysis_result)
            
            # Move file to processed directory
            processed_path = os.path.join(
                config.file_processing.processed_dir,
                f"{document_id}_{filename}"
            )
            
            try:
                if os.path.exists(file_path):
                    os.rename(file_path, processed_path)
                    logger.info(f"Moved processed file to: {processed_path}")
            except Exception as e:
                logger.warning(f"Could not move processed file: {str(e)}")
            
            logger.info(f"Successfully completed processing for document {document_id}")
            
        except Exception as e:
            logger.error(f"Processing failed for document {document_id}: {str(e)}")
            self._update_document_status(document_id, "failed", error=str(e))
            
            # Clean up on failure
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception:
                pass
    
    def _process_batch(self, batch_id: str, document_info: List[Dict[str, Any]]):
        """
        Process a batch of documents (runs in background thread).
        
        Args:
            batch_id: Batch identifier
            document_info: List of document information
        """
        try:
            logger.info(f"Starting batch processing {batch_id}")
            
            # Process documents with limited concurrency
            max_concurrent = min(5, len(document_info))  # Limit concurrent processing
            
            with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
                futures = []
                
                for doc_info in document_info:
                    if doc_info.get("status") == "pending":
                        future = executor.submit(
                            self._process_single_document,
                            doc_info["document_id"],
                            doc_info["file_path"],
                            doc_info["filename"]
                        )
                        futures.append(future)
                
                # Wait for all to complete
                for future in futures:
                    try:
                        future.result()  # This will raise any exceptions
                    except Exception as e:
                        logger.error(f"Batch processing error: {str(e)}")
            
            logger.info(f"Batch processing completed for {batch_id}")
            
        except Exception as e:
            logger.error(f"Batch processing failed for {batch_id}: {str(e)}")
    
    def _update_document_status(self, document_id: str, status: str, progress: int = None,
                              result: ContractAnalysisResult = None, error: str = None):
        """
        Update document processing status.
        
        Args:
            document_id: Document identifier
            status: New status
            progress: Progress percentage
            result: Analysis result if completed
            error: Error message if failed
        """
        try:
            if document_id in self.document_statuses:
                doc_status = self.document_statuses[document_id]
                doc_status.status = status
                doc_status.updated_at = datetime.utcnow().isoformat()
                
                if progress is not None:
                    doc_status.progress = progress
                
                if result is not None:
                    doc_status.result = result
                
                if error is not None:
                    doc_status.error = error
                
                logger.debug(f"Updated status for {document_id}: {status} ({progress}%)")
            
        except Exception as e:
            logger.error(f"Failed to update status for {document_id}: {str(e)}")