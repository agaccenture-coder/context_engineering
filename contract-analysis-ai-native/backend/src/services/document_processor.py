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
            
            # Debug: Check what type result is
            logger.info(f"Document Intelligence result type: {type(result)}")
            logger.info(f"Result has 'documents' attr: {hasattr(result, 'documents')}")
            logger.info(f"Result has 'pages' attr: {hasattr(result, 'pages')}")
            
            # If result is a string (somehow), we have a problem
            if isinstance(result, str):
                logger.error(f"ERROR: Result is a string, not an object! First 200 chars: {result[:200]}")
                raise ValueError("Document Intelligence returned a string instead of an object")
            
            if not result.documents:
                raise ValueError("No contract data extracted from document")
            
            # Structure the results
            structured_result = self._structure_results(result)
            
            # Debug: Log what we're returning
            if 'raw_text' in structured_result:
                logger.info(f"Structured result has raw_text with length: {len(structured_result['raw_text'])}")
                # Check if raw_text looks like stringified JSON
                if structured_result['raw_text'].strip().startswith('{'):
                    logger.warning(f"WARNING: raw_text appears to be JSON/dict string: {structured_result['raw_text'][:100]}")
            
            # Save raw and structured results for debugging
            self._save_debug_results(file_path, result, structured_result)
            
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
                        # Debug first line
                        if page.lines and len(page.lines) > 0:
                            first_line = page.lines[0]
                            logger.debug(f"First line type: {type(first_line)}, has content: {hasattr(first_line, 'content')}")
                            if hasattr(first_line, 'content'):
                                logger.debug(f"First line content type: {type(first_line.content)}, value: {str(first_line.content)[:100]}")
                        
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
            # DO NOT stringify the entire result object!
            # Try to at least get the content from the result
            try:
                if hasattr(result, 'content') and result.content:
                    structured["raw_text"] = result.content
                else:
                    # As last resort, return empty text rather than stringified object
                    structured["raw_text"] = ""
                    logger.error("Could not extract text content from Document Intelligence result")
            except:
                structured["raw_text"] = ""
                logger.error("Failed to extract any text from result")
        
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
                # Handle both old (.value) and new (.value_) attribute names
                value = None
                if hasattr(field_obj, 'value_'):
                    value = field_obj.value_
                elif hasattr(field_obj, 'value'):
                    value = field_obj.value
                elif hasattr(field_obj, 'content'):
                    value = field_obj.content
                    
                if value is not None:
                    extracted[our_field] = value
                    
                    # Extract confidence if available
                    confidence = None
                    if hasattr(field_obj, 'confidence'):
                        confidence = field_obj.confidence
                    elif hasattr(field_obj, 'confidence_'):
                        confidence = field_obj.confidence_
                        
                    if confidence is not None:
                        if "confidence_scores" not in extracted:
                            extracted["confidence_scores"] = {}
                        extracted["confidence_scores"][our_field] = confidence
        
        # Handle parties specially (list of objects)
        if "Parties" in fields:
            parties_field = fields["Parties"]
            # Try different attribute names
            parties_value = None
            if hasattr(parties_field, 'value_'):
                parties_value = parties_field.value_
            elif hasattr(parties_field, 'value'):
                parties_value = parties_field.value
                
            if parties_value:
                parties = []
                for party in parties_value:
                    party_val = None
                    if hasattr(party, 'value_'):
                        party_val = party.value_
                    elif hasattr(party, 'value'):
                        party_val = party.value
                        
                    if party_val:
                        party_data = {}
                        for field_name in ["Name", "Role", "Address"]:
                            if field_name in party_val:
                                field = party_val[field_name]
                                if hasattr(field, 'value_'):
                                    party_data[field_name.lower()] = field.value_
                                elif hasattr(field, 'value'):
                                    party_data[field_name.lower()] = field.value
                        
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
    
    def _save_debug_results(self, file_path: str, raw_result: Any, structured_result: Dict[str, Any]):
        """
        Save Document Intelligence results for debugging.
        
        Args:
            file_path: Original file path
            raw_result: Raw result from Document Intelligence
            structured_result: Structured result dictionary
        """
        try:
            # Create debug directory if it doesn't exist
            debug_dir = os.path.join(os.path.dirname(file_path), "..", "debug_results")
            os.makedirs(debug_dir, exist_ok=True)
            
            # Get base filename without extension
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            
            # Save structured result as JSON
            structured_file = os.path.join(debug_dir, f"{base_name}_structured.json")
            with open(structured_file, 'w', encoding='utf-8') as f:
                import json
                json.dump(structured_result, f, indent=2, ensure_ascii=False, default=str)
            
            # Save raw text content as markdown
            markdown_file = os.path.join(debug_dir, f"{base_name}_content.md")
            with open(markdown_file, 'w', encoding='utf-8') as f:
                f.write(f"# Document Intelligence Results\n\n")
                f.write(f"**File:** {os.path.basename(file_path)}\n")
                f.write(f"**Analysis Date:** {os.path.basename(file_path)}\n\n")
                
                # Write extracted text
                if structured_result.get("raw_text"):
                    f.write("## Raw Text Content\n\n")
                    f.write(structured_result["raw_text"])
                    f.write("\n\n")
                
                # Write sections
                if structured_result.get("sections"):
                    f.write("## Document Sections\n\n")
                    for i, section in enumerate(structured_result["sections"]):
                        f.write(f"### Section {i+1}\n")
                        f.write(f"**Role:** {section.get('role', 'N/A')}\n\n")
                        f.write(f"{section.get('content', 'No content')}\n\n")
                        f.write("---\n\n")
                
                # Write initial fields
                if structured_result.get("initial_fields"):
                    f.write("## Extracted Fields\n\n")
                    for field, value in structured_result["initial_fields"].items():
                        f.write(f"**{field}:** {value}\n\n")
                
                # Write confidence scores
                if structured_result.get("confidence_scores"):
                    f.write("## Confidence Scores\n\n")
                    for field, score in structured_result["confidence_scores"].items():
                        f.write(f"**{field}:** {score:.2f}\n\n")
            
            # Save raw result summary as text
            raw_file = os.path.join(debug_dir, f"{base_name}_raw_summary.txt")
            with open(raw_file, 'w', encoding='utf-8') as f:
                f.write("=== RAW DOCUMENT INTELLIGENCE RESULT SUMMARY ===\n\n")
                
                # Document level info
                if hasattr(raw_result, 'documents') and raw_result.documents:
                    f.write(f"Documents found: {len(raw_result.documents)}\n")
                    for i, doc in enumerate(raw_result.documents):
                        f.write(f"\nDocument {i+1}:\n")
                        f.write(f"  - Document type: {getattr(doc, 'doc_type', 'N/A')}\n")
                        if hasattr(doc, 'fields') and doc.fields:
                            f.write(f"  - Fields found: {len(doc.fields)}\n")
                            for field_name, field_obj in doc.fields.items():
                                f.write(f"    * {field_name}: {type(field_obj).__name__}\n")
                                # Try to get value safely
                                try:
                                    if hasattr(field_obj, 'value'):
                                        f.write(f"      Value: {field_obj.value}\n")
                                    if hasattr(field_obj, 'confidence'):
                                        f.write(f"      Confidence: {field_obj.confidence}\n")
                                except Exception as e:
                                    f.write(f"      Error accessing field: {e}\n")
                
                # Page level info
                if hasattr(raw_result, 'pages') and raw_result.pages:
                    f.write(f"\nPages found: {len(raw_result.pages)}\n")
                    for i, page in enumerate(raw_result.pages):
                        f.write(f"  Page {i+1}:\n")
                        if hasattr(page, 'lines'):
                            f.write(f"    - Lines: {len(page.lines)}\n")
                        if hasattr(page, 'words'):
                            f.write(f"    - Words: {len(page.words)}\n")
                
                # Paragraph level info
                if hasattr(raw_result, 'paragraphs') and raw_result.paragraphs:
                    f.write(f"\nParagraphs found: {len(raw_result.paragraphs)}\n")
                    for i, para in enumerate(raw_result.paragraphs[:5]):  # First 5 paragraphs
                        f.write(f"  Paragraph {i+1}:\n")
                        f.write(f"    - Role: {getattr(para, 'role', 'N/A')}\n")
                        if hasattr(para, 'content'):
                            content_preview = para.content[:100] + "..." if len(para.content) > 100 else para.content
                            f.write(f"    - Content preview: {content_preview}\n")
            
            logger.info(f"Debug results saved to {debug_dir}:")
            logger.info(f"  - Structured JSON: {structured_file}")
            logger.info(f"  - Content Markdown: {markdown_file}")
            logger.info(f"  - Raw Summary: {raw_file}")
            
        except Exception as e:
            logger.warning(f"Failed to save debug results: {str(e)}")
            # Don't let debug saving fail the main process