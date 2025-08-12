"""
Main Flask application for the contract analysis system.

Initializes all services, sets up routes, configures CORS,
and manages the application lifecycle.
"""

import os
import sys
import logging
import asyncio
from flask import Flask, jsonify
from flask_cors import CORS

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.config import config
from src.services.document_processor import DocumentProcessor
from src.services.chunking_service import ChunkingService
from src.services.azure_search import AzureSearchService
from src.services.extractor import ContractExtractor
from src.services.batch_processor import BatchProcessor
from src.api.routes import bp as api_bp, init_services
from src.utils.helpers import setup_logging

# Set up logging
setup_logging(config.flask.log_level, config.flask.log_file)
logger = logging.getLogger(__name__)

def create_app():
    """
    Create and configure the Flask application.
    
    Returns:
        Configured Flask app instance
    """
    app = Flask(__name__)
    
    # Configure CORS
    CORS(app, origins=config.flask.cors_origins, supports_credentials=True)
    
    # Basic Flask configuration
    app.config['MAX_CONTENT_LENGTH'] = config.file_processing.max_file_size_mb * 1024 * 1024
    app.config['UPLOAD_FOLDER'] = config.file_processing.uploads_dir
    
    return app

def initialize_services():
    """
    Initialize all application services.
    
    Returns:
        Tuple of initialized service instances
    """
    try:
        logger.info("Initializing application services...")
        
        # Initialize Document Processor
        logger.info("Initializing Document Intelligence service...")
        document_processor = DocumentProcessor(config.document_intelligence)
        
        # Initialize Chunking Service
        logger.info("Initializing chunking service...")
        chunking_service = ChunkingService(
            chunk_size=config.file_processing.chunk_size,
            chunk_overlap=config.file_processing.chunk_overlap
        )
        
        # Initialize Azure Search Service
        logger.info("Initializing Azure Search service...")
        search_service = AzureSearchService(config.search, config.openai)
        
        # Create search index if it doesn't exist (or recreate if dimensions are wrong)
        logger.info("Ensuring search index exists with correct dimensions...")
        asyncio.run(search_service.create_index_if_not_exists())
        
        # Initialize Contract Extractor
        logger.info("Initializing contract extractor...")
        extractor = ContractExtractor(search_service, config.openai)
        
        # Initialize Batch Processor
        logger.info("Initializing batch processor...")
        batch_processor = BatchProcessor(
            document_processor, chunking_service, search_service, extractor
        )
        
        logger.info("All services initialized successfully")
        
        return document_processor, chunking_service, search_service, extractor, batch_processor
        
    except Exception as e:
        logger.error(f"Service initialization failed: {str(e)}")
        raise

def setup_error_handlers(app):
    """
    Set up global error handlers.
    
    Args:
        app: Flask application instance
    """
    @app.errorhandler(413)
    def file_too_large(error):
        return jsonify({
            "error": "File too large",
            "max_size_mb": config.file_processing.max_file_size_mb
        }), 413
    
    @app.errorhandler(500)
    def internal_server_error(error):
        logger.error(f"Internal server error: {str(error)}")
        return jsonify({"error": "Internal server error"}), 500
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Endpoint not found"}), 404

def setup_routes(app):
    """
    Set up application routes.
    
    Args:
        app: Flask application instance
    """
    # Register API blueprint
    app.register_blueprint(api_bp)
    
    # Root endpoint
    @app.route('/')
    def root():
        return jsonify({
            "name": "Contract Analysis System",
            "version": "1.0.0",
            "status": "running",
            "endpoints": {
                "health": "/api/health",
                "upload": "/api/upload",
                "batch_upload": "/api/batch-upload",
                "status": "/api/status/<document_id>",
                "results": "/api/results/<document_id>",
                "documents": "/api/documents",
                "search": "/api/search",
                "export": "/api/export"
            }
        })
    
    # API documentation endpoint
    @app.route('/api')
    def api_docs():
        return jsonify({
            "Contract Analysis API": "v1.0.0",
            "endpoints": [
                {
                    "path": "/api/health",
                    "method": "GET",
                    "description": "Health check endpoint"
                },
                {
                    "path": "/api/upload",
                    "method": "POST",
                    "description": "Upload a single contract document",
                    "parameters": "file (multipart/form-data)"
                },
                {
                    "path": "/api/batch-upload",
                    "method": "POST", 
                    "description": "Upload multiple contract documents",
                    "parameters": "files (multipart/form-data)"
                },
                {
                    "path": "/api/status/<document_id>",
                    "method": "GET",
                    "description": "Get processing status for a document"
                },
                {
                    "path": "/api/results/<document_id>",
                    "method": "GET",
                    "description": "Get analysis results for a completed document"
                },
                {
                    "path": "/api/documents",
                    "method": "GET",
                    "description": "List processed documents",
                    "parameters": "status, limit, offset (query params)"
                },
                {
                    "path": "/api/search",
                    "method": "POST",
                    "description": "Search through processed documents",
                    "parameters": "query, document_id, top_k (JSON body)"
                },
                {
                    "path": "/api/export",
                    "method": "POST",
                    "description": "Export contract analysis results",
                    "parameters": "document_ids, format, fields (JSON body)"
                }
            ]
        })

def main():
    """
    Main application entry point.
    """
    try:
        logger.info("Starting Contract Analysis System...")
        
        # Create Flask app
        app = create_app()
        
        # Initialize services
        services = initialize_services()
        document_processor, chunking_service, search_service, extractor, batch_processor = services
        
        # Initialize API routes with services
        init_services(*services)
        
        # Set up routes and error handlers
        setup_routes(app)
        setup_error_handlers(app)
        
        # Start batch processor
        batch_processor.start()
        
        # Register shutdown handler
        import atexit
        def shutdown_handler():
            logger.info("Shutting down services...")
            try:
                batch_processor.shutdown()
                logger.info("Services shut down successfully")
            except Exception as e:
                logger.error(f"Error during shutdown: {str(e)}")
        
        atexit.register(shutdown_handler)
        
        logger.info("Contract Analysis System started successfully")
        
        # Run the application
        if config.flask.env == "development":
            app.run(
                host='0.0.0.0',
                port=5000,
                debug=config.flask.debug,
                threaded=True
            )
        else:
            # Production configuration (use with gunicorn or similar)
            return app
            
    except Exception as e:
        logger.error(f"Application startup failed: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()