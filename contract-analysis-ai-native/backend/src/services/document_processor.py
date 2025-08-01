"""
Document processor service using Azure Document Intelligence.

Handles PDF contract processing and initial text extraction using
Azure Document Intelligence prebuilt contract model.
"""

import os
import logging
from typing import Dict, List, Optional, Any
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest

from ..config import AzureDocumentIntelligenceConfig

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """
    Processes PDF contracts using Azure Document Intelligence.
    
    Validates files, extracts text and structure, and provides
    initial contract field identification.
    """
    
    def __init__(self, config: AzureDocumentIntelligenceConfig):
        """
        Initialize the document processor.
        
        Args:
            config: Configuration for Azure Document Intelligence
        """
        self.config = config
        self.client = DocumentIntelligenceClient(
            endpoint=config.endpoint,
            credential=AzureKeyCredential(config.api_key),
            # api_version=config.api_version
        )
        logger.info("Document processor initialized")
    
    def validate_pdf(self, file_path: str) -> bool:
        """
        Validate a PDF file for processing.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            True if valid, raises ValueError if invalid
            
        Raises:
            ValueError: If file is invalid for processing
        """
        if not os.path.exists(file_path):
            raise ValueError(f"File does not exist: {file_path}")
        
        if not file_path.lower().endswith('.pdf'):
            raise ValueError("Only PDF files are supported")
        
        # Check file size (convert MB to bytes)
        max_size_bytes = 500 * 1024 * 1024  # 500MB for S0 tier
        file_size = os.path.getsize(file_path)
        
        if file_size > max_size_bytes:
            raise ValueError(f"File too large: {file_size / 1024 / 1024:.1f}MB (max: 500MB)")
        
        if file_size == 0:
            raise ValueError("File is empty")
        
        logger.info(f"File validated: {file_path} ({file_size / 1024 / 1024:.1f}MB)")
        return True
    
    async def analyze_contract(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze a contract PDF using Document Intelligence.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Dictionary containing extracted contract data
            
        Raises:
            Exception: If analysis fails
        """
        try:
            # Validate file first
            self.validate_pdf(file_path)
            
            logger.info(f"Starting Document Intelligence analysis: {file_path}")
            
            # Read file and start analysis
            with open(file_path, "rb") as file:
                poller = self.client.begin_analyze_document(
                    "prebuilt-contract",
                    AnalyzeDocumentRequest(bytes_source=file.read()),
                    # features=["OCR_HIGH_RESOLUTION"]  # Better for scanned documents
                )
            
            # Get results with timeout handling
            result = poller.result()
            
            if not result.documents:
                raise ValueError("No contract data extracted from document")
            
            # Structure the results
            structured_result = self._structure_results(result)
            
            logger.info(f"Document analysis completed: {file_path}")
            return structured_result
            
        except Exception as e:
            logger.error(f"Document analysis failed for {file_path}: {str(e)}")
            raise
    
    def _structure_results(self, result: Any) -> Dict[str, Any]:
        """
        Structure the raw Document Intelligence results.
        
        Args:
            result: Raw result from Document Intelligence
            
        Returns:
            Structured dictionary with extracted fields
        """
        structured = {
            "raw_text": "",
            "sections": [],
            "initial_fields": {},
            "confidence_scores": {}
        }
        
        try:
            # Extract the first document (contract analysis typically returns one)
            if result.documents:
                contract = result.documents[0]
                
                # Extract basic fields from prebuilt contract model
                if hasattr(contract, 'fields') and contract.fields:
                    structured["initial_fields"] = self._extract_prebuilt_fields(contract.fields)
                
            # Extract raw text from pages
            if hasattr(result, 'pages') and result.pages:
                page_texts = []
                for page in result.pages:
                    if hasattr(page, 'lines'):
                        page_text = " ".join([line.content for line in page.lines])
                        page_texts.append(page_text)
                
                structured["raw_text"] = " ".join(page_texts)
            
            # Extract sections/paragraphs for better chunking
            if hasattr(result, 'paragraphs') and result.paragraphs:
                sections = []
                for paragraph in result.paragraphs:
                    if hasattr(paragraph, 'content') and paragraph.content:
                        sections.append({
                            "content": paragraph.content,
                            "role": getattr(paragraph, 'role', 'paragraph'),
                            "bounding_regions": getattr(paragraph, 'bounding_regions', [])
                        })
                structured["sections"] = sections
            
            logger.info(f"Structured {len(structured['sections'])} sections from document")
            
        except Exception as e:
            logger.warning(f"Error structuring results: {str(e)}")
            # Return minimal structure if processing fails
            structured["raw_text"] = str(result) if result else ""
        
        return structured
    
    def _extract_prebuilt_fields(self, fields: Dict) -> Dict[str, Any]:
        """
        Extract fields from the prebuilt contract model.
        
        Args:
            fields: Fields dictionary from Document Intelligence
            
        Returns:
            Dictionary of extracted field values
        """
        extracted = {}
        
        # Common prebuilt contract fields
        field_mappings = {
            "ContractId": "contract_id",
            "Title": "contract_name", 
            "Parties": "parties",
            "ContractDate": "contract_date",
            "Jurisdictions": "jurisdictions"
        }
        
        for doc_field, our_field in field_mappings.items():
            if doc_field in fields:
                field_obj = fields[doc_field]
                if hasattr(field_obj, 'value') and field_obj.value:
                    extracted[our_field] = field_obj.value
                    
                    # Extract confidence if available
                    if hasattr(field_obj, 'confidence'):
                        if "confidence_scores" not in extracted:
                            extracted["confidence_scores"] = {}
                        extracted["confidence_scores"][our_field] = field_obj.confidence
        
        # Handle parties specially (list of objects)
        if "Parties" in fields and fields["Parties"].value:
            parties = []
            for party in fields["Parties"].value:
                if hasattr(party, 'value') and party.value:
                    party_data = {}
                    if "Name" in party.value:
                        party_data["name"] = party.value["Name"].value
                    if "Role" in party.value:
                        party_data["role"] = party.value["Role"].value
                    if "Address" in party.value:
                        party_data["address"] = party.value["Address"].value
                    
                    if party_data:
                        parties.append(party_data)
            
            if parties:
                extracted["parties"] = parties
        
        logger.info(f"Extracted {len(extracted)} fields from prebuilt model")
        return extracted
    
    def get_document_info(self, file_path: str) -> Dict[str, Any]:
        """
        Get basic information about a document without full analysis.
        
        Args:
            file_path: Path to the document
            
        Returns:
            Dictionary with basic document information
        """
        try:
            self.validate_pdf(file_path)
            
            return {
                "filename": os.path.basename(file_path),
                "size_mb": round(os.path.getsize(file_path) / 1024 / 1024, 2),
                "is_valid": True,
                "supported_type": "PDF"
            }
        
        except Exception as e:
            return {
                "filename": os.path.basename(file_path) if os.path.exists(file_path) else "unknown",
                "size_mb": 0,
                "is_valid": False,
                "error": str(e)
            }