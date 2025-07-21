"""
Input validation functions for API endpoints.
"""

import os
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from flask import request
from werkzeug.datastructures import FileStorage
from ..config import config
from ..utils.helpers import validate_file_extension, format_file_size
import logging

logger = logging.getLogger(__name__)


def validate_file_upload(file: FileStorage) -> Tuple[bool, str]:
    """
    Validate uploaded file for contract processing.
    
    Args:
        file: Uploaded file object
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        # Check if file is provided
        if not file:
            return False, "No file provided"
        
        # Check if file has a filename
        if not file.filename:
            return False, "No filename provided"
        
        # Check file extension
        allowed_extensions = config.get_allowed_extensions()
        if not validate_file_extension(file.filename, allowed_extensions):
            return False, f"Invalid file type. Allowed types: {', '.join(allowed_extensions)}"
        
        # Check file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)  # Reset file pointer
        
        if file_size > config.MAX_FILE_SIZE:
            readable_size = format_file_size(file_size)
            max_size = format_file_size(config.MAX_FILE_SIZE)
            return False, f"File too large ({readable_size}). Maximum size: {max_size}"
        
        # Check if file is empty
        if file_size == 0:
            return False, "File is empty"
        
        return True, ""
        
    except Exception as e:
        logger.error(f"Error validating file upload: {str(e)}")
        return False, f"Validation error: {str(e)}"


def validate_batch_request(files: List[FileStorage]) -> Tuple[bool, str, List[str]]:
    """
    Validate batch processing request.
    
    Args:
        files: List of uploaded files
        
    Returns:
        Tuple of (is_valid, error_message, valid_files)
    """
    try:
        if not files:
            return False, "No files provided", []
        
        # Check maximum batch size
        max_batch_size = 10  # Reasonable limit for batch processing
        if len(files) > max_batch_size:
            return False, f"Too many files. Maximum batch size: {max_batch_size}", []
        
        valid_files = []
        invalid_files = []
        
        for file in files:
            is_valid, error_msg = validate_file_upload(file)
            if is_valid:
                valid_files.append(file.filename)
            else:
                invalid_files.append(f"{file.filename}: {error_msg}")
        
        if not valid_files:
            return False, f"No valid files found. Errors: {'; '.join(invalid_files)}", []
        
        if invalid_files:
            # Allow partial success but warn about invalid files
            warning_msg = f"Some files are invalid and will be skipped: {'; '.join(invalid_files)}"
            logger.warning(warning_msg)
        
        return True, "", valid_files
        
    except Exception as e:
        logger.error(f"Error validating batch request: {str(e)}")
        return False, f"Validation error: {str(e)}", []


def validate_document_id(document_id: str) -> Tuple[bool, str]:
    """
    Validate document ID format.
    
    Args:
        document_id: Document identifier
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not document_id:
        return False, "Document ID is required"
    
    if len(document_id) < 3:
        return False, "Document ID too short"
    
    if len(document_id) > 255:
        return False, "Document ID too long"
    
    # Check for invalid characters
    invalid_chars = '<>:"/\\|?*'
    if any(char in document_id for char in invalid_chars):
        return False, f"Document ID contains invalid characters: {invalid_chars}"
    
    return True, ""


def validate_search_query(query: str) -> Tuple[bool, str]:
    """
    Validate search query parameters.
    
    Args:
        query: Search query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not query:
        return False, "Search query is required"
    
    if len(query.strip()) < 2:
        return False, "Search query too short (minimum 2 characters)"
    
    if len(query) > 1000:
        return False, "Search query too long (maximum 1000 characters)"
    
    return True, ""


def validate_export_format(format_type: str) -> Tuple[bool, str]:
    """
    Validate export format type.
    
    Args:
        format_type: Export format (csv, json, etc.)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    allowed_formats = ['csv', 'json']
    
    if not format_type:
        return False, "Export format is required"
    
    if format_type.lower() not in allowed_formats:
        return False, f"Invalid export format. Allowed: {', '.join(allowed_formats)}"
    
    return True, ""


def validate_pagination_params(page: int = None, page_size: int = None) -> Tuple[bool, str, Dict[str, int]]:
    """
    Validate pagination parameters.
    
    Args:
        page: Page number (1-based)
        page_size: Number of items per page
        
    Returns:
        Tuple of (is_valid, error_message, validated_params)
    """
    # Default values
    default_page = 1
    default_page_size = 10
    max_page_size = 100
    
    try:
        # Validate page number
        if page is not None:
            if page < 1:
                return False, "Page number must be >= 1", {}
            if page > 10000:  # Reasonable upper limit
                return False, "Page number too large", {}
        else:
            page = default_page
        
        # Validate page size
        if page_size is not None:
            if page_size < 1:
                return False, "Page size must be >= 1", {}
            if page_size > max_page_size:
                return False, f"Page size too large (maximum {max_page_size})", {}
        else:
            page_size = default_page_size
        
        return True, "", {"page": page, "page_size": page_size}
        
    except (TypeError, ValueError) as e:
        return False, f"Invalid pagination parameters: {str(e)}", {}


def validate_filter_params(filters: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validate filter parameters for search endpoints.
    
    Args:
        filters: Dictionary of filter parameters
        
    Returns:
        Tuple of (is_valid, error_message, validated_filters)
    """
    if not filters:
        return True, "", {}
    
    validated_filters = {}
    
    # Validate document_id filter
    if 'document_id' in filters:
        is_valid, error_msg = validate_document_id(filters['document_id'])
        if not is_valid:
            return False, f"Invalid document_id filter: {error_msg}", {}
        validated_filters['document_id'] = filters['document_id']
    
    # Validate section filter
    if 'section' in filters:
        allowed_sections = [
            'definitions', 'parties', 'recitals', 'terms', 'cola', 
            'termination', 'exhibits', 'article', 'subsection'
        ]
        section = filters['section']
        if section not in allowed_sections:
            return False, f"Invalid section filter. Allowed: {', '.join(allowed_sections)}", {}
        validated_filters['section'] = section
    
    # Validate confidence_threshold filter
    if 'confidence_threshold' in filters:
        try:
            threshold = float(filters['confidence_threshold'])
            if not 0 <= threshold <= 1:
                return False, "Confidence threshold must be between 0 and 1", {}
            validated_filters['confidence_threshold'] = threshold
        except (TypeError, ValueError):
            return False, "Invalid confidence threshold (must be a number)", {}
    
    # Validate page_range filter
    if 'page_range' in filters:
        try:
            page_range = filters['page_range']
            if isinstance(page_range, str):
                # Parse range like "1-10" or "5,7,9"
                if '-' in page_range:
                    start, end = page_range.split('-')
                    start, end = int(start), int(end)
                    if start > end or start < 1:
                        return False, "Invalid page range", {}
                    validated_filters['page_range'] = list(range(start, end + 1))
                else:
                    pages = [int(p.strip()) for p in page_range.split(',')]
                    if any(p < 1 for p in pages):
                        return False, "Page numbers must be >= 1", {}
                    validated_filters['page_range'] = pages
            elif isinstance(page_range, list):
                pages = [int(p) for p in page_range]
                if any(p < 1 for p in pages):
                    return False, "Page numbers must be >= 1", {}
                validated_filters['page_range'] = pages
        except (TypeError, ValueError):
            return False, "Invalid page range format", {}
    
    return True, "", validated_filters


def validate_processing_mode(mode: str) -> Tuple[bool, str]:
    """
    Validate processing mode parameter.
    
    Args:
        mode: Processing mode (single, batch)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    allowed_modes = ['single', 'batch']
    
    if not mode:
        return False, "Processing mode is required"
    
    if mode.lower() not in allowed_modes:
        return False, f"Invalid processing mode. Allowed: {', '.join(allowed_modes)}"
    
    return True, ""


def validate_request_json(required_fields: List[str] = None) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validate JSON request body.
    
    Args:
        required_fields: List of required field names
        
    Returns:
        Tuple of (is_valid, error_message, json_data)
    """
    try:
        if not request.is_json:
            return False, "Request must be JSON", {}
        
        json_data = request.get_json()
        
        if not json_data:
            return False, "Empty JSON body", {}
        
        # Check required fields
        if required_fields:
            missing_fields = [field for field in required_fields if field not in json_data]
            if missing_fields:
                return False, f"Missing required fields: {', '.join(missing_fields)}", {}
        
        return True, "", json_data
        
    except Exception as e:
        logger.error(f"Error validating JSON request: {str(e)}")
        return False, f"Invalid JSON: {str(e)}", {}


def validate_content_type(allowed_types: List[str]) -> Tuple[bool, str]:
    """
    Validate request content type.
    
    Args:
        allowed_types: List of allowed content types
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    content_type = request.content_type
    
    if not content_type:
        return False, "Content-Type header is required"
    
    # Check if content type matches any allowed type
    for allowed_type in allowed_types:
        if content_type.startswith(allowed_type):
            return True, ""
    
    return False, f"Invalid content type. Allowed: {', '.join(allowed_types)}"


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove path components
    filename = os.path.basename(filename)
    
    # Replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Remove leading/trailing whitespace and dots
    filename = filename.strip(' .')
    
    # Ensure reasonable length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        max_name_length = 255 - len(ext)
        filename = name[:max_name_length] + ext
    
    return filename


def validate_analysis_request(request_data: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validate contract analysis request parameters.
    
    Args:
        request_data: Request data dictionary
        
    Returns:
        Tuple of (is_valid, error_message, validated_data)
    """
    validated_data = {}
    
    # Validate document_id
    if 'document_id' in request_data:
        is_valid, error_msg = validate_document_id(request_data['document_id'])
        if not is_valid:
            return False, error_msg, {}
        validated_data['document_id'] = request_data['document_id']
    
    # Validate extraction_options
    if 'extraction_options' in request_data:
        options = request_data['extraction_options']
        
        # Validate confidence_threshold
        if 'confidence_threshold' in options:
            try:
                threshold = float(options['confidence_threshold'])
                if not 0 <= threshold <= 1:
                    return False, "Confidence threshold must be between 0 and 1", {}
                validated_data['confidence_threshold'] = threshold
            except (TypeError, ValueError):
                return False, "Invalid confidence threshold", {}
        
        # Validate extraction_fields
        if 'extraction_fields' in options:
            allowed_fields = ['metadata', 'dates', 'cola', 'all']
            fields = options['extraction_fields']
            
            if isinstance(fields, str):
                fields = [fields]
            
            if not all(field in allowed_fields for field in fields):
                return False, f"Invalid extraction fields. Allowed: {', '.join(allowed_fields)}", {}
            
            validated_data['extraction_fields'] = fields
    
    return True, "", validated_data