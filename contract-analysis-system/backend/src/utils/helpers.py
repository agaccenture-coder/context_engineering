"""
Utility functions and helpers for contract analysis system.
"""

import hashlib
import uuid
from typing import List, Dict, Any, Optional
import csv
import io
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def generate_document_id(file_path: str, content_hash: str = None) -> str:
    """
    Generate a unique document ID based on file path and content.
    
    Args:
        file_path: Path to the document file
        content_hash: Optional content hash for uniqueness
        
    Returns:
        Unique document identifier
    """
    # Use file name as base
    file_name = Path(file_path).stem
    
    # Add timestamp for uniqueness
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Add content hash if provided
    if content_hash:
        short_hash = content_hash[:8]
        return f"{file_name}_{timestamp}_{short_hash}"
    
    # Use UUID for uniqueness
    unique_id = str(uuid.uuid4())[:8]
    return f"{file_name}_{timestamp}_{unique_id}"


def calculate_confidence_score(search_results: List[Dict[str, Any]], 
                              extracted_data: Dict[str, Any]) -> float:
    """
    Calculate confidence score based on search results and extracted data.
    
    Args:
        search_results: List of search results used for extraction
        extracted_data: Data extracted from the results
        
    Returns:
        Confidence score between 0 and 1
    """
    if not search_results:
        return 0.0
    
    # Base confidence from search scores
    search_scores = [result.get('search_score', 0) for result in search_results]
    avg_search_score = sum(search_scores) / len(search_scores) if search_scores else 0
    
    # Normalize search score (assuming max is around 10)
    normalized_confidence = min(avg_search_score / 10, 1.0)
    
    # Boost for data quality
    data_quality_boost = 0.0
    
    # Check if we extracted meaningful data
    meaningful_fields = [v for v in extracted_data.values() 
                        if v is not None and str(v).strip() != '']
    if meaningful_fields:
        data_quality_boost += 0.2
    
    # Boost for multiple supporting results
    if len(search_results) > 1:
        data_quality_boost += 0.1
    
    # Boost for high-confidence sections
    high_confidence_sections = ['parties', 'definitions', 'terms', 'cola']
    if any(result.get('section') in high_confidence_sections for result in search_results):
        data_quality_boost += 0.1
    
    return min(normalized_confidence + data_quality_boost, 1.0)


def create_csv_export(results: List[Dict[str, Any]], output_path: str = None) -> str:
    """
    Create CSV export from contract analysis results.
    
    Args:
        results: List of analysis results
        output_path: Optional output file path
        
    Returns:
        CSV content as string
    """
    if not results:
        return ""
    
    # Define CSV headers
    headers = [
        "document_id",
        "client_name",
        "contract_id",
        "contract_name", 
        "contract_owner",
        "start_date",
        "end_date",
        "first_cola_date",
        "cola_count",
        "cola_clauses",
        "avg_cola_percentage",
        "metadata_confidence",
        "dates_confidence",
        "overall_confidence",
        "processing_time",
        "total_pages",
        "chunks_processed",
        "metadata_source",
        "dates_source",
    ]
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()
    
    for result in results:
        writer.writerow(result)
    
    csv_content = output.getvalue()
    
    # Write to file if path provided
    if output_path:
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            f.write(csv_content)
    
    return csv_content


def batch_process_pages(total_pages: int, batch_size: int = 100) -> List[tuple]:
    """
    Generate page batches for processing large documents.
    
    Args:
        total_pages: Total number of pages
        batch_size: Size of each batch
        
    Returns:
        List of (start_page, end_page) tuples
    """
    batches = []
    
    for start in range(0, total_pages, batch_size):
        end = min(start + batch_size, total_pages)
        batches.append((start, end))
    
    return batches


def hash_file_content(file_path: str) -> str:
    """
    Generate MD5 hash of file content.
    
    Args:
        file_path: Path to the file
        
    Returns:
        MD5 hash string
    """
    hash_md5 = hashlib.md5()
    
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        logger.error(f"Error hashing file {file_path}: {str(e)}")
        return ""


def validate_file_extension(file_path: str, allowed_extensions: List[str]) -> bool:
    """
    Validate file extension against allowed list.
    
    Args:
        file_path: Path to the file
        allowed_extensions: List of allowed extensions (with dots)
        
    Returns:
        True if extension is allowed, False otherwise
    """
    file_extension = Path(file_path).suffix.lower()
    return file_extension in [ext.lower() for ext in allowed_extensions]


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def extract_text_preview(text: str, max_length: int = 200) -> str:
    """
    Extract a preview of text content.
    
    Args:
        text: Full text content
        max_length: Maximum length of preview
        
    Returns:
        Text preview with ellipsis if truncated
    """
    if not text:
        return ""
    
    # Clean up text
    cleaned_text = " ".join(text.split())
    
    if len(cleaned_text) <= max_length:
        return cleaned_text
    
    # Find a good break point
    preview = cleaned_text[:max_length]
    last_space = preview.rfind(' ')
    
    if last_space > max_length * 0.8:  # If space is reasonably close to end
        preview = preview[:last_space]
    
    return preview + "..."


def create_progress_tracker(total_items: int) -> Dict[str, Any]:
    """
    Create a progress tracker for batch operations.
    
    Args:
        total_items: Total number of items to process
        
    Returns:
        Progress tracker dictionary
    """
    return {
        'total_items': total_items,
        'processed_items': 0,
        'failed_items': 0,
        'start_time': datetime.now(),
        'estimated_completion': None,
        'current_item': None,
        'status': 'initializing'
    }


def update_progress(tracker: Dict[str, Any], processed: int = 1, 
                   failed: int = 0, current_item: str = None) -> Dict[str, Any]:
    """
    Update progress tracker.
    
    Args:
        tracker: Progress tracker dictionary
        processed: Number of items processed in this update
        failed: Number of items failed in this update
        current_item: Current item being processed
        
    Returns:
        Updated progress tracker
    """
    tracker['processed_items'] += processed
    tracker['failed_items'] += failed
    
    if current_item:
        tracker['current_item'] = current_item
    
    # Calculate progress percentage
    total_completed = tracker['processed_items'] + tracker['failed_items']
    progress_percentage = total_completed / tracker['total_items'] if tracker['total_items'] > 0 else 0
    
    # Estimate completion time
    if total_completed > 0:
        elapsed_time = datetime.now() - tracker['start_time']
        estimated_total_time = elapsed_time / progress_percentage
        tracker['estimated_completion'] = tracker['start_time'] + estimated_total_time
    
    # Update status
    if total_completed == tracker['total_items']:
        tracker['status'] = 'completed'
    elif tracker['failed_items'] > 0:
        tracker['status'] = 'processing_with_errors'
    else:
        tracker['status'] = 'processing'
    
    return tracker


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing or replacing invalid characters.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    
    sanitized = filename
    for char in invalid_chars:
        sanitized = sanitized.replace(char, '_')
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip(' .')
    
    # Ensure it's not too long
    if len(sanitized) > 255:
        name, ext = Path(sanitized).stem, Path(sanitized).suffix
        max_name_length = 255 - len(ext)
        sanitized = name[:max_name_length] + ext
    
    return sanitized


def validate_json_structure(data: Dict[str, Any], required_fields: List[str]) -> tuple:
    """
    Validate JSON structure has required fields.
    
    Args:
        data: JSON data to validate
        required_fields: List of required field names
        
    Returns:
        Tuple of (is_valid, missing_fields)
    """
    missing_fields = []
    
    for field in required_fields:
        if field not in data:
            missing_fields.append(field)
    
    return len(missing_fields) == 0, missing_fields


def merge_confidence_scores(scores: List[float], weights: List[float] = None) -> float:
    """
    Merge multiple confidence scores into a single score.
    
    Args:
        scores: List of confidence scores
        weights: Optional weights for each score
        
    Returns:
        Merged confidence score
    """
    if not scores:
        return 0.0
    
    if weights is None:
        weights = [1.0] * len(scores)
    
    if len(scores) != len(weights):
        raise ValueError("Scores and weights must have same length")
    
    weighted_sum = sum(score * weight for score, weight in zip(scores, weights))
    total_weight = sum(weights)
    
    return weighted_sum / total_weight if total_weight > 0 else 0.0