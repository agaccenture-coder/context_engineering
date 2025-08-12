"""
Utility helper functions for the contract analysis system.

Provides common functionality for document ID generation, CSV export,
date formatting, and other utility operations.
"""

import os
import uuid
import logging
import tempfile
from datetime import datetime, date
from typing import List, Dict, Any, Optional
import pandas as pd
import json

logger = logging.getLogger(__name__)

def generate_document_id() -> str:
    """
    Generate a unique document identifier.
    
    Returns:
        Unique document ID string
    """
    return str(uuid.uuid4())

def generate_batch_id() -> str:
    """
    Generate a unique batch identifier.
    
    Returns:
        Unique batch ID string
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"batch_{timestamp}_{str(uuid.uuid4())[:8]}"

def format_date(date_obj: Optional[date]) -> Optional[str]:
    """
    Format a date object to ISO string.
    
    Args:
        date_obj: Date object to format
        
    Returns:
        ISO formatted date string or None
    """
    if date_obj is None:
        return None
    
    try:
        if isinstance(date_obj, str):
            return date_obj
        return date_obj.isoformat()
    except Exception as e:
        logger.warning(f"Error formatting date {date_obj}: {str(e)}")
        return None

def parse_date(date_str: Optional[str]) -> Optional[date]:
    """
    Parse date string to date object.
    
    Args:
        date_str: Date string to parse
        
    Returns:
        Date object or None if parsing fails
    """
    if not date_str:
        return None
    
    try:
        # Try ISO format first
        return datetime.fromisoformat(date_str.replace('Z', '+00:00')).date()
    except ValueError:
        try:
            # Try other common formats
            for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y"]:
                return datetime.strptime(date_str, fmt).date()
        except ValueError:
            logger.warning(f"Could not parse date: {date_str}")
            return None

def create_csv_export(results: List[Dict[str, Any]], 
                     selected_fields: Optional[List[str]] = None,
                     include_confidence: bool = True,
                     include_sources: bool = True) -> str:
    """
    Create a CSV export file from contract analysis results.
    
    Args:
        results: List of contract analysis results
        selected_fields: Optional list of specific fields to include
        include_confidence: Whether to include confidence scores
        include_sources: Whether to include source citations
        
    Returns:
        Path to the created CSV file
    """
    try:
        if not results:
            raise ValueError("No results to export")
        
        # Flatten the results for CSV format
        flattened_results = []
        
        for result in results:
            flat_result = {
                "document_id": result.get("document_id", ""),
                "filename": result.get("filename", ""),
                "client_name": result.get("client_name", ""),
                "contract_name": result.get("contract_name", ""),
                "contract_id": result.get("contract_id", ""),
                "contract_owner": result.get("contract_owner", ""),
                "contract_value": result.get("contract_value"),
            }
            
            # Add date fields
            dates = result.get("dates", {})
            if dates:
                flat_result["start_date"] = format_date(dates.get("start_date"))
                flat_result["end_date"] = format_date(dates.get("end_date"))
                flat_result["first_cola_date"] = format_date(dates.get("first_cola_date"))
                
                # Handle subsequent COLA dates
                subsequent_dates = dates.get("subsequent_cola_dates", [])
                if subsequent_dates:
                    flat_result["subsequent_cola_dates"] = "; ".join([
                        format_date(d) for d in subsequent_dates if d
                    ])
                else:
                    flat_result["subsequent_cola_dates"] = ""
            
            # Add COLA details
            cola_details = result.get("cola_details", {})
            if cola_details:
                flat_result["has_cola"] = cola_details.get("has_cola", False)
                flat_result["cola_index"] = cola_details.get("cola_index", "")
                flat_result["full_cola_text"] = cola_details.get("full_text", "")
                
                # Handle COLA percentages
                cola_percentages = cola_details.get("cola_percentages")
                if cola_percentages:
                    flat_result["cola_percentages"] = json.dumps(cola_percentages)
                else:
                    flat_result["cola_percentages"] = ""
            
            # Add yearly values
            yearly_values = result.get("yearly_values")
            if yearly_values:
                flat_result["yearly_values"] = json.dumps(yearly_values)
            else:
                flat_result["yearly_values"] = ""
            
            # Add confidence scores
            if include_confidence:
                confidence_scores = result.get("confidence_scores", {})
                for field, score in confidence_scores.items():
                    flat_result[f"{field}_confidence"] = score
            
            # Add source citations
            if include_sources:
                source_citations = result.get("source_citations", {})
                for field, source in source_citations.items():
                    flat_result[f"{field}_source"] = source
            
            flattened_results.append(flat_result)
        
        # Create DataFrame
        df = pd.DataFrame(flattened_results)
        
        # Filter to selected fields if specified
        if selected_fields:
            available_fields = [field for field in selected_fields if field in df.columns]
            df = df[available_fields]
        
        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        df.to_csv(temp_file.name, index=False)
        temp_file.close()
        
        logger.info(f"Created CSV export with {len(flattened_results)} rows: {temp_file.name}")
        return temp_file.name
        
    except Exception as e:
        logger.error(f"CSV export creation failed: {str(e)}")
        raise

def create_json_export(results: List[Dict[str, Any]], 
                      selected_fields: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Create a JSON export from contract analysis results.
    
    Args:
        results: List of contract analysis results
        selected_fields: Optional list of specific fields to include
        
    Returns:
        Dictionary suitable for JSON serialization
    """
    try:
        export_data = {
            "export_metadata": {
                "created_at": datetime.utcnow().isoformat(),
                "total_documents": len(results),
                "export_fields": selected_fields or "all"
            },
            "results": []
        }
        
        for result in results:
            # Filter fields if specified
            if selected_fields:
                filtered_result = {}
                for field in selected_fields:
                    if field in result:
                        filtered_result[field] = result[field]
                export_data["results"].append(filtered_result)
            else:
                export_data["results"].append(result)
        
        return export_data
        
    except Exception as e:
        logger.error(f"JSON export creation failed: {str(e)}")
        raise

def calculate_processing_progress(current_step: int, total_steps: int = 5) -> int:
    """
    Calculate processing progress percentage.
    
    Args:
        current_step: Current processing step (0-based)
        total_steps: Total number of processing steps
        
    Returns:
        Progress percentage (0-100)
    """
    if total_steps <= 0:
        return 100
    
    return min(int((current_step / total_steps) * 100), 100)

def safe_get_nested_value(data: Dict[str, Any], path: str, default: Any = None) -> Any:
    """
    Safely get a nested value from a dictionary using dot notation.
    
    Args:
        data: Dictionary to search
        path: Dot-separated path (e.g., "dates.start_date")
        default: Default value if path not found
        
    Returns:
        Value at the path or default
    """
    try:
        keys = path.split('.')
        value = data
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
        
    except Exception:
        return default

def validate_document_fields(result: Dict[str, Any]) -> Dict[str, bool]:
    """
    Validate that required document fields are present and valid.
    
    Args:
        result: Contract analysis result
        
    Returns:
        Dictionary mapping field names to validation status
    """
    validations = {}
    
    # Required string fields
    required_fields = ["client_name", "contract_name"]
    for field in required_fields:
        value = result.get(field, "")
        validations[field] = bool(value and value.strip())
    
    # Optional fields with type validation
    contract_value = result.get("contract_value")
    validations["contract_value"] = contract_value is None or isinstance(contract_value, (int, float))
    
    # Date validations
    dates = result.get("dates", {})
    if dates:
        start_date = dates.get("start_date")
        end_date = dates.get("end_date")
        
        validations["start_date"] = start_date is None or isinstance(start_date, (str, date))
        validations["end_date"] = end_date is None or isinstance(end_date, (str, date))
        
        # End date should be after start date if both exist
        if start_date and end_date:
            try:
                start_parsed = parse_date(str(start_date))
                end_parsed = parse_date(str(end_date))
                if start_parsed and end_parsed:
                    validations["date_order"] = end_parsed >= start_parsed
                else:
                    validations["date_order"] = True  # Can't validate if parsing fails
            except Exception:
                validations["date_order"] = True
    
    return validations

def cleanup_temp_files(file_paths: List[str]):
    """
    Clean up temporary files.
    
    Args:
        file_paths: List of file paths to clean up
    """
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up temp file: {file_path}")
        except Exception as e:
            logger.warning(f"Could not clean up temp file {file_path}: {str(e)}")

def get_file_size_mb(file_path: str) -> float:
    """
    Get file size in megabytes.
    
    Args:
        file_path: Path to the file
        
    Returns:
        File size in MB
    """
    try:
        if os.path.exists(file_path):
            size_bytes = os.path.getsize(file_path)
            return round(size_bytes / (1024 * 1024), 2)
        return 0.0
    except Exception as e:
        logger.warning(f"Could not get file size for {file_path}: {str(e)}")
        return 0.0

def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """
    Set up logging configuration.
    
    Args:
        log_level: Logging level
        log_file: Optional log file path
    """
    try:
        level = getattr(logging, log_level.upper(), logging.INFO)
        
        # Configure root logger
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(log_file) if log_file else logging.NullHandler()
            ]
        )
        
        # Reduce noise from external libraries
        logging.getLogger('azure').setLevel(logging.WARNING)
        logging.getLogger('openai').setLevel(logging.WARNING)
        logging.getLogger('urllib3').setLevel(logging.WARNING)
        
        logger.info(f"Logging configured: level={log_level}, file={log_file}")
        
    except Exception as e:
        print(f"Failed to configure logging: {str(e)}")