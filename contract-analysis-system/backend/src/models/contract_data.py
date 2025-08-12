"""
Pydantic models for contract data structures.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator, ConfigDict
import csv
import io
from pathlib import Path


class ContractMetadata(BaseModel):
    """Contract identification and metadata."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    client_name: Optional[str] = Field(None, description="Name of the client/organization")
    contract_id: Optional[str] = Field(None, description="Unique contract identifier")
    contract_name: Optional[str] = Field(None, description="Name or title of the contract")
    contract_owner: Optional[str] = Field(None, description="Person or entity responsible for the contract")
    confidence_score: float = Field(ge=0, le=1, description="Confidence score for metadata extraction")
    source_section: Optional[str] = Field(None, description="Document section where metadata was found")
    
    @validator('confidence_score')
    def validate_confidence_score(cls, v):
        """Ensure confidence score is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError('Confidence score must be between 0 and 1')
        return v


class ContractDates(BaseModel):
    """Contract timeline information."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    start_date: Optional[datetime] = Field(None, description="Contract start date")
    end_date: Optional[datetime] = Field(None, description="Contract end date")
    first_cola_date: Optional[datetime] = Field(None, description="First COLA adjustment date")
    confidence_score: float = Field(ge=0, le=1, description="Confidence score for date extraction")
    source_section: Optional[str] = Field(None, description="Document section where dates were found")
    
    @validator('confidence_score')
    def validate_confidence_score(cls, v):
        """Ensure confidence score is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError('Confidence score must be between 0 and 1')
        return v
    
    @validator('end_date')
    def validate_end_date(cls, v, values):
        """Ensure end date is after start date if both are provided."""
        if v and values.get('start_date') and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v


class COLAClause(BaseModel):
    """COLA (Cost of Living Adjustment) clause information."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    clause_text: str = Field(..., description="Full text of the COLA clause")
    adjustment_percentage: Optional[float] = Field(None, ge=0, le=100, description="COLA adjustment percentage")
    adjustment_frequency: Optional[str] = Field(None, description="Frequency of COLA adjustments (e.g., annually, bi-annually)")
    first_adjustment_date: Optional[datetime] = Field(None, description="Date of first COLA adjustment")
    confidence_score: float = Field(ge=0, le=1, description="Confidence score for COLA clause extraction")
    source_section: str = Field(..., description="Document section where COLA clause was found")
    
    @validator('confidence_score')
    def validate_confidence_score(cls, v):
        """Ensure confidence score is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError('Confidence score must be between 0 and 1')
        return v
    
    @validator('adjustment_percentage')
    def validate_adjustment_percentage(cls, v):
        """Ensure adjustment percentage is reasonable."""
        if v is not None and (v < 0 or v > 100):
            raise ValueError('Adjustment percentage must be between 0 and 100')
        return v


class ContractAnalysisResult(BaseModel):
    """Complete contract analysis result."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    document_id: str = Field(..., description="Unique document identifier")
    metadata: ContractMetadata = Field(..., description="Contract metadata")
    dates: ContractDates = Field(..., description="Contract timeline information")
    cola_clauses: List[COLAClause] = Field(default_factory=list, description="List of COLA clauses found")
    processing_time: float = Field(ge=0, description="Time taken to process the document (seconds)")
    total_pages: int = Field(ge=0, description="Total number of pages in the document")
    chunks_processed: int = Field(ge=0, description="Number of document chunks processed")
    overall_confidence: float = Field(ge=0, le=1, description="Overall confidence score for the analysis")
    
    @validator('overall_confidence')
    def validate_overall_confidence(cls, v):
        """Ensure overall confidence score is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError('Overall confidence score must be between 0 and 1')
        return v
    
    @validator('processing_time')
    def validate_processing_time(cls, v):
        """Ensure processing time is non-negative."""
        if v < 0:
            raise ValueError('Processing time must be non-negative')
        return v
    
    def calculate_overall_confidence(self) -> float:
        """Calculate overall confidence score based on individual components."""
        scores = [
            self.metadata.confidence_score,
            self.dates.confidence_score,
        ]
        
        # Add COLA clause confidence scores
        if self.cola_clauses:
            scores.extend([clause.confidence_score for clause in self.cola_clauses])
        
        # Calculate weighted average
        if scores:
            return sum(scores) / len(scores)
        return 0.0
    
    def to_csv_row(self) -> Dict[str, Any]:
        """Convert the analysis result to a CSV row format."""
        # Format dates for CSV
        start_date_str = self.dates.start_date.strftime("%Y-%m-%d") if self.dates.start_date else ""
        end_date_str = self.dates.end_date.strftime("%Y-%m-%d") if self.dates.end_date else ""
        first_cola_date_str = self.dates.first_cola_date.strftime("%Y-%m-%d") if self.dates.first_cola_date else ""
        
        # Aggregate COLA information
        cola_count = len(self.cola_clauses)
        cola_text = " | ".join([clause.clause_text for clause in self.cola_clauses])
        cola_percentages = [clause.adjustment_percentage for clause in self.cola_clauses if clause.adjustment_percentage]
        avg_cola_percentage = sum(cola_percentages) / len(cola_percentages) if cola_percentages else None
        
        return {
            "document_id": self.document_id,
            "client_name": self.metadata.client_name or "",
            "contract_id": self.metadata.contract_id or "",
            "contract_name": self.metadata.contract_name or "",
            "contract_owner": self.metadata.contract_owner or "",
            "start_date": start_date_str,
            "end_date": end_date_str,
            "first_cola_date": first_cola_date_str,
            "cola_count": cola_count,
            "cola_clauses": cola_text,
            "avg_cola_percentage": avg_cola_percentage,
            "metadata_confidence": self.metadata.confidence_score,
            "dates_confidence": self.dates.confidence_score,
            "overall_confidence": self.overall_confidence,
            "processing_time": self.processing_time,
            "total_pages": self.total_pages,
            "chunks_processed": self.chunks_processed,
            "metadata_source": self.metadata.source_section or "",
            "dates_source": self.dates.source_section or "",
        }
    
    @classmethod
    def create_csv_header(cls) -> List[str]:
        """Create CSV header row for contract analysis results."""
        return [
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
    
    @classmethod
    def export_to_csv(cls, results: List['ContractAnalysisResult'], output_path: str) -> None:
        """Export a list of contract analysis results to CSV."""
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=cls.create_csv_header())
            writer.writeheader()
            
            for result in results:
                writer.writerow(result.to_csv_row())
    
    @classmethod
    def export_to_csv_string(cls, results: List['ContractAnalysisResult']) -> str:
        """Export contract analysis results to CSV string."""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=cls.create_csv_header())
        writer.writeheader()
        
        for result in results:
            writer.writerow(result.to_csv_row())
        
        return output.getvalue()


class ProcessingStatus(BaseModel):
    """Status information for document processing."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    document_id: str = Field(..., description="Unique document identifier")
    status: str = Field(..., description="Current processing status")
    progress: float = Field(ge=0, le=1, description="Processing progress (0-1)")
    message: Optional[str] = Field(None, description="Status message")
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Processing start time")
    completed_at: Optional[datetime] = Field(None, description="Processing completion time")
    error: Optional[str] = Field(None, description="Error message if processing failed")
    
    @validator('progress')
    def validate_progress(cls, v):
        """Ensure progress is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError('Progress must be between 0 and 1')
        return v
    
    @validator('status')
    def validate_status(cls, v):
        """Ensure status is one of the allowed values."""
        allowed_statuses = ['queued', 'processing', 'completed', 'failed']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {", ".join(allowed_statuses)}')
        return v


class BatchProcessingResult(BaseModel):
    """Result of batch processing operation."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    batch_id: str = Field(..., description="Unique batch identifier")
    total_documents: int = Field(ge=0, description="Total number of documents in batch")
    processed_documents: int = Field(ge=0, description="Number of documents processed")
    failed_documents: int = Field(ge=0, description="Number of documents that failed processing")
    results: List[ContractAnalysisResult] = Field(default_factory=list, description="List of analysis results")
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Batch processing start time")
    completed_at: Optional[datetime] = Field(None, description="Batch processing completion time")
    csv_export_path: Optional[str] = Field(None, description="Path to CSV export file")
    
    @validator('processed_documents', 'failed_documents')
    def validate_document_counts(cls, v, values):
        """Ensure document counts are consistent."""
        if v < 0:
            raise ValueError('Document counts must be non-negative')
        return v
    
    def is_complete(self) -> bool:
        """Check if batch processing is complete."""
        return self.processed_documents + self.failed_documents == self.total_documents
    
    def success_rate(self) -> float:
        """Calculate success rate for batch processing."""
        if self.total_documents == 0:
            return 0.0
        return self.processed_documents / self.total_documents