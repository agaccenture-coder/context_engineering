"""
Pydantic models for contract data structures.

Defines the data models used throughout the contract analysis system
for type safety and validation.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from datetime import date
import re

class ContractParty(BaseModel):
    """Represents a party in a contract."""
    name: str
    role: str
    address: Optional[str] = None
    
    @validator('name')
    def name_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Party name cannot be empty')
        return v.strip()

class ContractDates(BaseModel):
    """Represents important dates in the contract."""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    first_cola_date: Optional[date] = None
    subsequent_cola_dates: List[date] = Field(default_factory=list)
    
    @validator('end_date')
    def validate_end_date(cls, v, values):
        if v and values.get('start_date') and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v

class COLAClause(BaseModel):
    """Represents a Cost of Living Adjustment clause."""
    has_cola: bool = False
    full_text: Optional[str] = None
    cola_index: Optional[str] = None
    cola_percentages: Optional[Dict[str, float]] = None  # year: percentage
    confidence: float = Field(ge=0, le=1, default=0.0)
    
    @validator('confidence')
    def validate_confidence(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Confidence must be between 0 and 1')
        return v

class ContractAnalysisResult(BaseModel):
    """Complete analysis result for a contract."""
    client_name: str
    contract_name: str
    contract_id: Optional[str] = None
    contract_owner: Optional[str] = None
    contract_value: Optional[float] = None
    yearly_values: Optional[Dict[str, float]] = None
    dates: ContractDates
    cola_details: COLAClause
    source_citations: Dict[str, str] = Field(default_factory=dict)  # field: source_section
    confidence_scores: Dict[str, float] = Field(default_factory=dict)  # field: confidence
    
    @validator('client_name')
    def client_name_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Client name cannot be empty')
        return v.strip()
    
    @validator('contract_name') 
    def contract_name_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Contract name cannot be empty')
        return v.strip()
    
    @validator('contract_value')
    def validate_contract_value(cls, v):
        if v is not None and v < 0:
            raise ValueError('Contract value cannot be negative')
        return v

class ProcessingStatus(BaseModel):
    """Represents the processing status of a document."""
    document_id: str
    filename: str
    status: str  # pending, processing, completed, failed
    progress: int = Field(ge=0, le=100, default=0)
    result: Optional[ContractAnalysisResult] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    @validator('status')
    def validate_status(cls, v):
        valid_statuses = {'pending', 'processing', 'completed', 'failed'}
        if v not in valid_statuses:
            raise ValueError(f'Status must be one of: {valid_statuses}')
        return v
    
    @validator('document_id')
    def document_id_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Document ID cannot be empty')
        return v.strip()
    
    @validator('filename')
    def filename_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Filename cannot be empty')
        return v.strip()

class BatchProcessingResult(BaseModel):
    """Represents the result of batch processing."""
    batch_id: str
    total_documents: int
    completed_documents: int
    failed_documents: int
    progress: int = Field(ge=0, le=100)
    document_statuses: List[ProcessingStatus] = Field(default_factory=list)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    @validator('batch_id')
    def batch_id_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Batch ID cannot be empty')
        return v.strip()

class UploadResponse(BaseModel):
    """Response model for file upload."""
    document_id: str
    filename: str
    status: str
    message: str

class ExportRequest(BaseModel):
    """Request model for data export."""
    document_ids: List[str]
    format: str  # csv, json
    fields: Optional[List[str]] = None
    include_confidence: bool = True
    include_sources: bool = True
    
    @validator('format')
    def validate_format(cls, v):
        if v not in ['csv', 'json']:
            raise ValueError('Format must be csv or json')
        return v

class SearchQuery(BaseModel):
    """Model for search queries."""
    query: str
    document_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)
    
    @validator('query')
    def query_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Query cannot be empty')
        return v.strip()