"""
Request validators for the contract analysis API.

Provides validation functions for file uploads, export requests,
and other API inputs to ensure data integrity and security.
"""

import os
import mimetypes
from typing import Dict, Any, List
from werkzeug.datastructures import FileStorage

from ..config import config

def validate_file_upload(file: FileStorage) -> Dict[str, Any]:
    """
    Validate an uploaded file for contract processing.
    
    Args:
        file: Uploaded file object
        
    Returns:
        Dictionary with validation result and error message if invalid
    """
    try:
        # Check if file exists
        if not file:
            return {"is_valid": False, "error": "No file provided"}
        
        # Check filename
        if not file.filename or file.filename.strip() == "":
            return {"is_valid": False, "error": "Invalid filename"}
        
        # Check file extension
        allowed_extensions = {'.pdf'}
        file_ext = os.path.splitext(file.filename.lower())[1]
        
        if file_ext not in allowed_extensions:
            return {
                "is_valid": False, 
                "error": f"Unsupported file type. Only PDF files are allowed. Got: {file_ext}"
            }
        
        # Check MIME type
        file.stream.seek(0)  # Reset stream position
        file_content = file.stream.read(1024)  # Read first 1KB for MIME detection
        file.stream.seek(0)  # Reset stream position
        
        # Check PDF magic number
        if not file_content.startswith(b'%PDF'):
            return {
                "is_valid": False,
                "error": "File does not appear to be a valid PDF"
            }
        
        # Check file size
        file.stream.seek(0, os.SEEK_END)
        file_size = file.stream.tell()
        file.stream.seek(0)  # Reset stream position
        
        max_size = config.file_processing.max_file_size_mb * 1024 * 1024  # Convert MB to bytes
        
        if file_size > max_size:
            return {
                "is_valid": False,
                "error": f"File too large. Maximum size: {config.file_processing.max_file_size_mb}MB, "
                        f"got: {file_size / 1024 / 1024:.1f}MB"
            }
        
        if file_size == 0:
            return {"is_valid": False, "error": "File is empty"}
        
        # Check filename for security issues
        if _has_suspicious_filename(file.filename):
            return {"is_valid": False, "error": "Filename contains suspicious characters"}
        
        return {"is_valid": True}
        
    except Exception as e:
        return {"is_valid": False, "error": f"File validation failed: {str(e)}"}

def validate_export_request(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate an export request.
    
    Args:
        data: Export request data
        
    Returns:
        Dictionary with validation result and error message if invalid
    """
    try:
        # Check required fields
        if not data:
            return {"is_valid": False, "error": "No export data provided"}
        
        # Validate document IDs
        document_ids = data.get("document_ids")
        if not document_ids:
            return {"is_valid": False, "error": "No document IDs provided"}
        
        if not isinstance(document_ids, list):
            return {"is_valid": False, "error": "document_ids must be a list"}
        
        if len(document_ids) == 0:
            return {"is_valid": False, "error": "document_ids cannot be empty"}
        
        if len(document_ids) > 100:  # Reasonable limit
            return {"is_valid": False, "error": "Too many documents requested (max: 100)"}
        
        # Validate each document ID
        for doc_id in document_ids:
            if not isinstance(doc_id, str) or not doc_id.strip():
                return {"is_valid": False, "error": "Invalid document ID format"}
        
        # Validate format
        export_format = data.get("format", "csv").lower()
        if export_format not in ["csv", "json"]:
            return {"is_valid": False, "error": "Format must be 'csv' or 'json'"}
        
        # Validate fields list if provided
        fields = data.get("fields")
        if fields is not None:
            if not isinstance(fields, list):
                return {"is_valid": False, "error": "fields must be a list"}
            
            valid_fields = {
                "client_name", "contract_name", "contract_id", "contract_owner",
                "contract_value", "yearly_values", "start_date", "end_date",
                "first_cola_date", "subsequent_cola_dates", "has_cola",
                "full_cola_text", "cola_index", "cola_percentages"
            }
            
            invalid_fields = [f for f in fields if f not in valid_fields]
            if invalid_fields:
                return {
                    "is_valid": False,
                    "error": f"Invalid fields: {invalid_fields}. Valid fields: {list(valid_fields)}"
                }
        
        # Validate boolean flags
        for flag in ["include_confidence", "include_sources"]:
            if flag in data and not isinstance(data[flag], bool):
                return {"is_valid": False, "error": f"{flag} must be a boolean"}
        
        return {"is_valid": True}
        
    except Exception as e:
        return {"is_valid": False, "error": f"Export validation failed: {str(e)}"}

def validate_search_query(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate a search query request.
    
    Args:
        data: Search query data
        
    Returns:
        Dictionary with validation result and error message if invalid
    """
    try:
        if not data:
            return {"is_valid": False, "error": "No search data provided"}
        
        # Validate query string
        query = data.get("query")
        if not query:
            return {"is_valid": False, "error": "No search query provided"}
        
        if not isinstance(query, str):
            return {"is_valid": False, "error": "Query must be a string"}
        
        query = query.strip()
        if len(query) == 0:
            return {"is_valid": False, "error": "Query cannot be empty"}
        
        if len(query) > 500:  # Reasonable limit
            return {"is_valid": False, "error": "Query too long (max: 500 characters)"}
        
        # Validate optional document ID
        document_id = data.get("document_id")
        if document_id is not None:
            if not isinstance(document_id, str) or not document_id.strip():
                return {"is_valid": False, "error": "Invalid document_id format"}
        
        # Validate top_k
        top_k = data.get("top_k", 5)
        if not isinstance(top_k, int):
            return {"is_valid": False, "error": "top_k must be an integer"}
        
        if top_k < 1 or top_k > 20:
            return {"is_valid": False, "error": "top_k must be between 1 and 20"}
        
        return {"is_valid": True}
        
    except Exception as e:
        return {"is_valid": False, "error": f"Search validation failed: {str(e)}"}

def validate_document_id(document_id: str) -> Dict[str, Any]:
    """
    Validate a document ID format.
    
    Args:
        document_id: Document identifier
        
    Returns:
        Dictionary with validation result and error message if invalid
    """
    try:
        if not document_id:
            return {"is_valid": False, "error": "No document ID provided"}
        
        if not isinstance(document_id, str):
            return {"is_valid": False, "error": "Document ID must be a string"}
        
        document_id = document_id.strip()
        if len(document_id) == 0:
            return {"is_valid": False, "error": "Document ID cannot be empty"}
        
        # Check format (assuming UUID-like format)
        if len(document_id) < 10 or len(document_id) > 100:
            return {"is_valid": False, "error": "Invalid document ID format"}
        
        # Check for suspicious characters
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
        if not all(c in allowed_chars for c in document_id):
            return {"is_valid": False, "error": "Document ID contains invalid characters"}
        
        return {"is_valid": True}
        
    except Exception as e:
        return {"is_valid": False, "error": f"Document ID validation failed: {str(e)}"}

def validate_batch_upload(files: List[FileStorage]) -> Dict[str, Any]:
    """
    Validate a batch upload request.
    
    Args:
        files: List of uploaded files
        
    Returns:
        Dictionary with validation result and details
    """
    try:
        if not files:
            return {"is_valid": False, "error": "No files provided"}
        
        if len(files) == 0:
            return {"is_valid": False, "error": "File list is empty"}
        
        if len(files) > 50:  # Reasonable batch limit
            return {"is_valid": False, "error": "Too many files in batch (max: 50)"}
        
        # Validate each file
        validation_results = []
        valid_files = 0
        
        for i, file in enumerate(files):
            result = validate_file_upload(file)
            validation_results.append({
                "index": i,
                "filename": getattr(file, 'filename', f'file_{i}'),
                "is_valid": result["is_valid"],
                "error": result.get("error")
            })
            
            if result["is_valid"]:
                valid_files += 1
        
        if valid_files == 0:
            return {
                "is_valid": False,
                "error": "No valid files in batch",
                "file_results": validation_results
            }
        
        return {
            "is_valid": True,
            "valid_files": valid_files,
            "total_files": len(files),
            "file_results": validation_results
        }
        
    except Exception as e:
        return {"is_valid": False, "error": f"Batch validation failed: {str(e)}"}

def _has_suspicious_filename(filename: str) -> bool:
    """
    Check if filename contains suspicious characters or patterns.
    
    Args:
        filename: Filename to check
        
    Returns:
        True if filename is suspicious
    """
    if not filename:
        return True
    
    # Check for path traversal attempts
    suspicious_patterns = [
        "..", "/", "\\", ":", "*", "?", "\"", "<", ">", "|",
        "\x00", "\x01", "\x02", "\x03", "\x04", "\x05"
    ]
    
    for pattern in suspicious_patterns:
        if pattern in filename:
            return True
    
    # Check for reserved Windows filenames
    reserved_names = {
        "CON", "PRN", "AUX", "NUL",
        "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
        "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
    }
    
    base_name = os.path.splitext(filename)[0].upper()
    if base_name in reserved_names:
        return True
    
    return False