"""
RAG-powered contract data extraction service.

Uses Azure OpenAI with structured outputs to extract contract information
from relevant sections retrieved through semantic search.
"""

import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from openai import AzureOpenAI
from pydantic import BaseModel, Field

from ..config import AzureOpenAIConfig
from ..models.contract_data import ContractAnalysisResult, ContractDates, COLAClause
from .azure_search import AzureSearchService

logger = logging.getLogger(__name__)

# Structured output schemas for GPT-4o
class ClientExtractionSchema(BaseModel):
    """Schema for client information extraction."""
    client_name: str = Field(description="Primary client or customer name")
    contract_owner: Optional[str] = Field(description="Contract owner or manager")
    confidence: float = Field(ge=0, le=1, description="Confidence score for extraction")
    source_text: str = Field(description="Text snippet that supports this extraction")

class ContractMetadataSchema(BaseModel):
    """Schema for contract metadata extraction."""
    contract_name: str = Field(description="Contract title or name")
    contract_id: Optional[str] = Field(description="Contract ID or reference number")
    contract_value: Optional[float] = Field(description="Total contract value in dollars")
    confidence: float = Field(ge=0, le=1, description="Confidence score for extraction")
    source_text: str = Field(description="Text snippet that supports this extraction")

class DatesExtractionSchema(BaseModel):
    """Schema for contract dates extraction."""
    start_date: Optional[str] = Field(description="Contract start date in YYYY-MM-DD format")
    end_date: Optional[str] = Field(description="Contract end date in YYYY-MM-DD format")
    first_cola_date: Optional[str] = Field(description="First COLA adjustment date in YYYY-MM-DD format")
    subsequent_cola_dates: List[str] = Field(default_factory=list, description="Additional COLA dates")
    confidence: float = Field(ge=0, le=1, description="Confidence score for extraction")
    source_text: str = Field(description="Text snippet that supports this extraction")

class COLAExtractionSchema(BaseModel):
    """Schema for COLA clause extraction."""
    has_cola: bool = Field(description="Whether contract contains COLA clause")
    full_text: Optional[str] = Field(description="Complete COLA clause text")
    cola_index: Optional[str] = Field(description="COLA index reference (e.g., CPI, inflation rate)")
    cola_percentages: Optional[Dict[str, float]] = Field(description="COLA percentages by year")
    confidence: float = Field(ge=0, le=1, description="Confidence score for extraction")
    source_text: str = Field(description="Text snippet that supports this extraction")

class YearlyValuesSchema(BaseModel):
    """Schema for yearly contract values extraction."""
    yearly_values: Dict[str, float] = Field(description="Contract values by year")
    confidence: float = Field(ge=0, le=1, description="Confidence score for extraction")
    source_text: str = Field(description="Text snippet that supports this extraction")

class ContractExtractor:
    """
    RAG-powered contract data extractor.
    
    Uses semantic search to find relevant sections, then applies
    structured LLM extraction to get contract information.
    """
    
    def __init__(self, search_service: AzureSearchService, openai_config: AzureOpenAIConfig):
        """
        Initialize the contract extractor.
        
        Args:
            search_service: Azure Search service for RAG retrieval
            openai_config: Azure OpenAI configuration
        """
        self.search_service = search_service
        self.openai_config = openai_config
        
        self.openai_client = AzureOpenAI(
            azure_endpoint=openai_config.endpoint,
            api_key=openai_config.api_key,
            api_version=openai_config.api_version
        )
        
        # Extraction prompts for different field types
        self.extraction_prompts = {
            "client": "Find the primary client, customer, or contracting party name. Look for 'Client:', 'Customer:', party names, or company names that are receiving services.",
            "metadata": "Extract the contract name/title, contract ID/reference number, and total contract value. Look for headings, reference numbers, and monetary amounts.",
            "dates": "Find all important dates including contract start date, end date, and any COLA adjustment dates. Look for effective dates, expiration dates, and adjustment schedule dates.",
            "cola": "Find any Cost of Living Adjustment (COLA) clauses, price escalation clauses, or inflation adjustment provisions. Include the full text and any referenced indices like CPI.",
            "yearly_values": "Extract contract values broken down by year, annual amounts, or payment schedules. Look for yearly payment amounts, annual values, or multi-year breakdowns."
        }
        
        logger.info("Contract extractor initialized")
    
    async def extract_contract_data(self, document_id: str) -> ContractAnalysisResult:
        """
        Extract complete contract data using RAG approach.
        
        Args:
            document_id: Document identifier
            
        Returns:
            Complete contract analysis result
        """
        try:
            logger.info(f"Starting contract extraction for document {document_id}")
            
            # Extract each field type
            client_data = await self._extract_client_info(document_id)
            metadata_data = await self._extract_contract_metadata(document_id)
            dates_data = await self._extract_dates(document_id)
            cola_data = await self._extract_cola_clause(document_id)
            yearly_data = await self._extract_yearly_values(document_id)
            
            # Build the complete result
            result = ContractAnalysisResult(
                client_name=client_data.get("client_name", "Unknown"),
                contract_name=metadata_data.get("contract_name", "Unknown Contract"),
                contract_id=metadata_data.get("contract_id"),
                contract_owner=client_data.get("contract_owner"),
                contract_value=metadata_data.get("contract_value"),
                yearly_values=yearly_data.get("yearly_values"),
                dates=self._build_contract_dates(dates_data),
                cola_details=self._build_cola_clause(cola_data),
                source_citations=self._build_source_citations(
                    client_data, metadata_data, dates_data, cola_data, yearly_data
                ),
                confidence_scores=self._build_confidence_scores(
                    client_data, metadata_data, dates_data, cola_data, yearly_data
                )
            )
            
            logger.info(f"Contract extraction completed for document {document_id}")
            return result
            
        except Exception as e:
            logger.error(f"Contract extraction failed for document {document_id}: {str(e)}")
            raise
    
    async def _extract_client_info(self, document_id: str) -> Dict[str, Any]:
        """Extract client information."""
        return await self._extract_with_schema(
            document_id=document_id,
            field_type="client",
            schema_class=ClientExtractionSchema,
            section_types=["general", "terms", "parties"]
        )
    
    async def _extract_contract_metadata(self, document_id: str) -> Dict[str, Any]:
        """Extract contract metadata."""
        return await self._extract_with_schema(
            document_id=document_id,
            field_type="metadata",
            schema_class=ContractMetadataSchema,
            section_types=["general", "terms"]
        )
    
    async def _extract_dates(self, document_id: str) -> Dict[str, Any]:
        """Extract contract dates."""
        return await self._extract_with_schema(
            document_id=document_id,
            field_type="dates",
            schema_class=DatesExtractionSchema,
            section_types=["terms", "general", "definitions"]
        )
    
    async def _extract_cola_clause(self, document_id: str) -> Dict[str, Any]:
        """Extract COLA clause information."""
        return await self._extract_with_schema(
            document_id=document_id,
            field_type="cola",
            schema_class=COLAExtractionSchema,
            section_types=["cola", "payment", "terms", "general"]
        )
    
    async def _extract_yearly_values(self, document_id: str) -> Dict[str, Any]:
        """Extract yearly contract values."""
        return await self._extract_with_schema(
            document_id=document_id,
            field_type="yearly_values",
            schema_class=YearlyValuesSchema,
            section_types=["payment", "schedule", "terms"]
        )
    
    async def _extract_with_schema(self, document_id: str, field_type: str, 
                                 schema_class: BaseModel, section_types: List[str] = None) -> Dict[str, Any]:
        """
        Generic extraction method using structured outputs.
        
        Args:
            document_id: Document identifier
            field_type: Type of field to extract
            schema_class: Pydantic schema class for structured output
            section_types: Preferred section types to search
            
        Returns:
            Extracted data dictionary
        """
        try:
            # Get relevant context through RAG
            prompt = self.extraction_prompts[field_type]
            context_sections = await self.search_service.search_relevant_sections(
                query=prompt,
                document_id=document_id,
                k=5,
                section_types=section_types
            )
            
            if not context_sections:
                logger.warning(f"No relevant context found for {field_type} extraction")
                return {"confidence": 0.0}
            
            # Build context from top sections
            context_text = "\n\n".join([
                f"Section: {section['section_title']}\n{section['content']}"
                for section in context_sections[:3]
            ])
            
            # Create extraction prompt
            system_prompt = f"""You are a contract analysis expert. Extract {field_type} information from the provided contract sections.
            
Follow these guidelines:
- Only extract information that is explicitly stated in the text
- Set confidence based on how clearly the information is stated
- If information is not found, indicate so clearly
- Include the source text that supports your extraction"""
            
            user_prompt = f"""Extract {field_type} information from these contract sections:

{context_text}

Instructions: {prompt}"""
            
            # Call GPT-4o with structured output
            response = self.openai_client.chat.completions.create(
                model=self.openai_config.deployment_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": f"{field_type}_extraction",
                        "schema": schema_class.model_json_schema()
                    }
                },
                temperature=0.1  # Low temperature for consistency
            )
            
            # Parse structured response
            result_json = response.choices[0].message.content
            result_data = json.loads(result_json)
            
            # Calculate final confidence based on retrieval scores
            retrieval_confidence = sum([s.get("score", 0) for s in context_sections[:3]]) / 3
            extraction_confidence = result_data.get("confidence", 0)
            final_confidence = (retrieval_confidence * 0.3 + extraction_confidence * 0.7)
            result_data["final_confidence"] = min(final_confidence, 1.0)
            
            logger.info(f"Extracted {field_type} with confidence {final_confidence:.2f}")
            return result_data
            
        except Exception as e:
            logger.error(f"Failed to extract {field_type}: {str(e)}")
            return {"confidence": 0.0, "error": str(e)}
    
    def _build_contract_dates(self, dates_data: Dict[str, Any]) -> ContractDates:
        """Build ContractDates object from extraction data."""
        try:
            return ContractDates(
                start_date=self._parse_date(dates_data.get("start_date")),
                end_date=self._parse_date(dates_data.get("end_date")),
                first_cola_date=self._parse_date(dates_data.get("first_cola_date")),
                subsequent_cola_dates=[
                    self._parse_date(date_str) for date_str in dates_data.get("subsequent_cola_dates", [])
                    if self._parse_date(date_str) is not None
                ]
            )
        except Exception as e:
            logger.warning(f"Error building contract dates: {str(e)}")
            return ContractDates()
    
    def _build_cola_clause(self, cola_data: Dict[str, Any]) -> COLAClause:
        """Build COLAClause object from extraction data."""
        try:
            return COLAClause(
                has_cola=cola_data.get("has_cola", False),
                full_text=cola_data.get("full_text"),
                cola_index=cola_data.get("cola_index"),
                cola_percentages=cola_data.get("cola_percentages"),
                confidence=cola_data.get("final_confidence", 0.0)
            )
        except Exception as e:
            logger.warning(f"Error building COLA clause: {str(e)}")
            return COLAClause(confidence=0.0)
    
    def _build_source_citations(self, *extraction_results) -> Dict[str, str]:
        """Build source citations from extraction results."""
        citations = {}
        
        field_names = ["client_name", "contract_metadata", "dates", "cola_clause", "yearly_values"]
        for i, result in enumerate(extraction_results):
            if result and result.get("source_text"):
                citations[field_names[i]] = result["source_text"][:200] + "..."
        
        return citations
    
    def _build_confidence_scores(self, *extraction_results) -> Dict[str, float]:
        """Build confidence scores from extraction results."""
        scores = {}
        
        field_names = ["client_name", "contract_metadata", "dates", "cola_clause", "yearly_values"]
        for i, result in enumerate(extraction_results):
            if result:
                scores[field_names[i]] = result.get("final_confidence", 0.0)
        
        return scores
    
    def _parse_date(self, date_str: Optional[str]):
        """Parse date string to date object."""
        if not date_str:
            return None
        
        try:
            # Try standard ISO format first
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            try:
                # Try other common formats
                for fmt in ["%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%d %B %Y"]:
                    return datetime.strptime(date_str, fmt).date()
            except ValueError:
                logger.warning(f"Could not parse date: {date_str}")
                return None