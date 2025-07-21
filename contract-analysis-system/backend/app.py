"""
Main Flask application for contract analysis system.

This module initializes the Flask application, configures CORS, sets up logging,
and registers blueprints for the contract analysis API.
"""

import os
import logging
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
import asyncio
from pathlib import Path

# Import configurations and services
from src.config import config
from src.api.routes import api_blueprint, initialize_services
from src.services.azure_search import AzureSearchManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('contract_analysis.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def create_app():
    """
    Create and configure the Flask application.
    
    Returns:
        Flask application instance
    """
    app = Flask(__name__)
    
    # Load configuration
    app.config['SECRET_KEY'] = config.SECRET_KEY
    app.config['MAX_CONTENT_LENGTH'] = config.MAX_FILE_SIZE
    
    # Configure CORS for React frontend
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # Create necessary directories
    setup_directories()
    
    # Register blueprints
    app.register_blueprint(api_blueprint)
    
    # Initialize services
    initialize_services()
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register startup tasks
    register_startup_tasks(app)
    
    return app


def setup_directories():
    """Create necessary directories for file storage."""
    directories = [
        config.UPLOAD_FOLDER,
        config.PROCESSED_FOLDER,
        'logs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        logger.info(f"Created directory: {directory}")


def register_error_handlers(app):
    """Register global error handlers."""
    
    @app.errorhandler(400)
    def bad_request(error):
        logger.warning(f"Bad request: {request.url}")
        return jsonify({
            'error': 'Bad request',
            'message': 'The request could not be understood by the server due to malformed syntax.'
        }), 400
    
    @app.errorhandler(404)
    def not_found(error):
        logger.warning(f"Not found: {request.url}")
        return jsonify({
            'error': 'Not found',
            'message': 'The requested resource was not found on this server.'
        }), 404
    
    @app.errorhandler(413)
    def file_too_large(error):
        logger.warning(f"File too large: {request.url}")
        return jsonify({
            'error': 'File too large',
            'message': f'Maximum file size is {config.MAX_FILE_SIZE} bytes.'
        }), 413
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {str(error)}")
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred. Please try again later.'
        }), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        logger.error(f"Unhandled exception: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred. Please try again later.'
        }), 500


def register_startup_tasks(app):
    """Register tasks to run on application startup."""
    
    @app.before_first_request
    def initialize_search_index():
        """Initialize Azure Search index on first request."""
        try:
            logger.info("Initializing Azure Search index...")
            search_manager = AzureSearchManager()
            
            # Create index if it doesn't exist
            success = asyncio.run(search_manager.create_index_if_not_exists())
            
            if success:
                logger.info("Azure Search index initialized successfully")
            else:
                logger.error("Failed to initialize Azure Search index")
                
        except Exception as e:
            logger.error(f"Error initializing search index: {str(e)}")
    
    @app.before_request
    def log_request_info():
        """Log request information for debugging."""
        logger.debug(f"Request: {request.method} {request.url}")
        if request.is_json:
            logger.debug(f"Request JSON: {request.get_json()}")
    
    @app.after_request
    def log_response_info(response):
        """Log response information for debugging."""
        logger.debug(f"Response: {response.status_code}")
        return response


# Additional route for root endpoint
@app.route('/')
def index():
    """Root endpoint with API information."""
    return jsonify({
        'message': 'Contract Analysis System API',
        'version': '1.0.0',
        'status': 'running',
        'timestamp': datetime.utcnow().isoformat(),
        'endpoints': {
            'health': '/api/health',
            'upload': '/api/upload',
            'batch': '/api/batch',
            'status': '/api/status/<document_id>',
            'results': '/api/results/<document_id>',
            'search': '/api/search',
            'documents': '/api/documents',
            'export': '/api/export/<document_id>'
        },
        'documentation': {
            'swagger': '/api/docs',  # Future enhancement
            'postman': '/api/postman'  # Future enhancement
        }
    })


@app.route('/api/docs')
def api_docs():
    """API documentation endpoint."""
    return jsonify({
        'title': 'Contract Analysis System API',
        'version': '1.0.0',
        'description': 'RAG-powered contract analysis system with Azure Search integration',
        'endpoints': [
            {
                'path': '/api/health',
                'method': 'GET',
                'description': 'Health check endpoint',
                'response': 'JSON with system status'
            },
            {
                'path': '/api/upload',
                'method': 'POST',
                'description': 'Upload single document for processing',
                'parameters': {
                    'file': 'PDF file (required)',
                    'mode': 'Processing mode (single/batch)'
                },
                'response': 'JSON with document_id and processing status'
            },
            {
                'path': '/api/batch',
                'method': 'POST',
                'description': 'Upload multiple documents for batch processing',
                'parameters': {
                    'files': 'List of PDF files (required)'
                },
                'response': 'JSON with batch_id and processing status'
            },
            {
                'path': '/api/status/<document_id>',
                'method': 'GET',
                'description': 'Get processing status for a document',
                'parameters': {
                    'document_id': 'Document identifier (required)'
                },
                'response': 'JSON with processing status and progress'
            },
            {
                'path': '/api/results/<document_id>',
                'method': 'GET',
                'description': 'Get analysis results for a document',
                'parameters': {
                    'document_id': 'Document identifier (required)'
                },
                'response': 'JSON with contract analysis results'
            },
            {
                'path': '/api/search',
                'method': 'GET',
                'description': 'Search across indexed documents',
                'parameters': {
                    'q': 'Search query (required)',
                    'page': 'Page number (optional)',
                    'page_size': 'Results per page (optional)',
                    'document_id': 'Filter by document (optional)',
                    'section': 'Filter by section (optional)',
                    'confidence_threshold': 'Minimum confidence (optional)'
                },
                'response': 'JSON with search results and pagination'
            },
            {
                'path': '/api/documents',
                'method': 'GET',
                'description': 'List all processed documents',
                'parameters': {
                    'page': 'Page number (optional)',
                    'page_size': 'Results per page (optional)'
                },
                'response': 'JSON with document list and pagination'
            },
            {
                'path': '/api/documents/<document_id>',
                'method': 'DELETE',
                'description': 'Delete a document and its results',
                'parameters': {
                    'document_id': 'Document identifier (required)'
                },
                'response': 'JSON with deletion status'
            },
            {
                'path': '/api/export/<document_id>',
                'method': 'GET',
                'description': 'Export analysis results',
                'parameters': {
                    'document_id': 'Document identifier (required)',
                    'format': 'Export format (csv/json)'
                },
                'response': 'File download or JSON data'
            }
        ]
    })


# Configuration validation
def validate_configuration():
    """Validate application configuration."""
    try:
        if not config.validate_config():
            logger.error("Configuration validation failed")
            return False
        
        logger.info("Configuration validation passed")
        return True
        
    except Exception as e:
        logger.error(f"Configuration validation error: {str(e)}")
        return False


# Create the Flask app instance
app = create_app()


if __name__ == '__main__':
    # Validate configuration before starting
    if not validate_configuration():
        logger.error("Cannot start application due to configuration errors")
        exit(1)
    
    # Log startup information
    logger.info("="*50)
    logger.info("Contract Analysis System Starting")
    logger.info("="*50)
    logger.info(f"Configuration loaded: {config.__class__.__name__}")
    logger.info(f"Upload folder: {config.UPLOAD_FOLDER}")
    logger.info(f"Processed folder: {config.PROCESSED_FOLDER}")
    logger.info(f"Max file size: {config.MAX_FILE_SIZE} bytes")
    logger.info(f"Azure Search endpoint: {config.AZURE_SEARCH_ENDPOINT}")
    logger.info(f"Azure Search index: {config.AZURE_SEARCH_INDEX}")
    logger.info("="*50)
    
    # Start the application
    try:
        app.run(
            debug=True,
            host='0.0.0.0',
            port=5000,
            threaded=True
        )
    except Exception as e:
        logger.error(f"Failed to start application: {str(e)}")
        exit(1)