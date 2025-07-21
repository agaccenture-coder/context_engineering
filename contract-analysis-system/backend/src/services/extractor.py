"""
Data extraction service for contract analysis.

This service implements semantic search-based extraction of contract fields
with confidence scoring using Azure Search and LLM integration.
"""

import logging
import json
import time
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import re
import openai
from ..config import config
from ..models.contract_data import (
    ContractMetadata, 
    ContractDates, 
    COLAClause, 
    ContractAnalysisResult
)
from .azure_search import AzureSearchManager

logger = logging.getLogger(__name__)


class ContractExtractor:
    """
    Contract data extraction service using RAG-powered semantic search.
    
    Uses Azure Search for context retrieval and OpenAI for structured extraction
    with confidence scoring based on retrieval relevance.
    """
    
    def __init__(self, search_manager: AzureSearchManager):
        self.search_manager = search_manager
        self.logger = logging.getLogger(__name__)
        
        # Initialize extraction prompts
        self.extraction_prompts = self._initialize_extraction_prompts()
        
        # Initialize OpenAI client
        self._initialize_openai()
    
    def _initialize_openai(self):
        """Initialize OpenAI client for LLM extraction."""
        openai.api_type = "azure"
        openai.api_base = config.AZURE_OPENAI_ENDPOINT
        openai.api_version = config.AZURE_OPENAI_API_VERSION
        openai.api_key = config.AZURE_OPENAI_KEY
    
    def _initialize_extraction_prompts(self) -> Dict[str, str]:
        """Initialize prompts for different extraction tasks."""
        return {
            'metadata': """
You are a legal contract analysis expert. Extract the following metadata from the provided contract sections:

1. Client name or organization
2. Contract ID or number
3. Contract title/name
4. Contract owner or responsible party

Return the information in JSON format:
{
    "client_name": "string or null",
    "contract_id": "string or null", 
    "contract_name": "string or null",
    "contract_owner": "string or null",
    "confidence_explanation": "explanation of confidence level"
}

If information is not found, return null for that field. Provide a confidence explanation.

Contract sections:
""",
            'dates': """
You are a legal contract analysis expert. Extract the following date information from the provided contract sections:

1. Contract start date
2. Contract end date
3. First COLA adjustment date (if mentioned)

Return the information in JSON format:
{
    "start_date": "YYYY-MM-DD or null",
    "end_date": "YYYY-MM-DD or null",
    "first_cola_date": "YYYY-MM-DD or null",
    "confidence_explanation": "explanation of confidence level"
}

If dates are not found, return null for that field. Provide a confidence explanation.

Contract sections:
""",
            'cola': """
You are a legal contract analysis expert. Extract COLA (Cost of Living Adjustment) clauses from the provided contract sections.

For each COLA clause found, extract:
1. Full clause text
2. Adjustment percentage (if specified)
3. Adjustment frequency (e.g., annual, quarterly)
4. First adjustment date (if specified)

Return the information in JSON format:
{
    "cola_clauses": [
        {
            "clause_text": "full text of the clause",
            "adjustment_percentage": number or null,
            "adjustment_frequency": "string or null",
            "first_adjustment_date": "YYYY-MM-DD or null"
        }
    ],
    "confidence_explanation": "explanation of confidence level"
}

If no COLA clauses are found, return an empty array. Provide a confidence explanation.

Contract sections:
"""
        }
    
    async def extract_contract_data(self, document_id: str) -> ContractAnalysisResult:
        """
        Extract comprehensive contract data using RAG-powered analysis.
        
        Args:
            document_id: Unique document identifier
            
        Returns:
            ContractAnalysisResult with extracted data and confidence scores
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"Starting contract data extraction for document: {document_id}")
            
            # Get document statistics
            doc_stats = await self.search_manager.get_document_statistics(document_id)
            
            if 'error' in doc_stats:
                raise ValueError(f"Document not found: {document_id}")
            
            # Extract metadata
            metadata = await self._extract_metadata(document_id)
            
            # Extract dates
            dates = await self._extract_dates(document_id)
            
            # Extract COLA clauses
            cola_clauses = await self._extract_cola_clauses(document_id)
            
            # Calculate overall confidence
            overall_confidence = self._calculate_overall_confidence(metadata, dates, cola_clauses)
            
            # Create result
            result = ContractAnalysisResult(
                document_id=document_id,
                metadata=metadata,
                dates=dates,
                cola_clauses=cola_clauses,
                processing_time=time.time() - start_time,
                total_pages=doc_stats.get('page_count', 0),
                chunks_processed=doc_stats.get('total_chunks', 0),
                overall_confidence=overall_confidence
            )
            
            self.logger.info(f"Successfully extracted contract data for {document_id}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error extracting contract data for {document_id}: {str(e)}")
            raise
    
    async def _extract_metadata(self, document_id: str) -> ContractMetadata:
        """
        Extract contract metadata using semantic search.
        
        Args:
            document_id: Document identifier
            
        Returns:
            ContractMetadata object with extracted information
        """
        try:
            # Search for metadata in relevant sections
            search_queries = [
                "client name party contracting organization",
                "contract agreement title name",
                "owner responsible party manager",
                "contract number ID identifier"
            ]
            
            # Filter for relevant sections
            filter_expr = f"document_id eq '{document_id}' and (section eq 'parties' or section eq 'header' or section eq 'recitals')"
            
            # Collect search results
            all_results = []
            for query in search_queries:
                results = await self.search_manager.hybrid_search(
                    query=query,
                    filter_expr=filter_expr,
                    top=3
                )
                all_results.extend(results)
            
            # Remove duplicates and sort by relevance
            unique_results = {r['id']: r for r in all_results}.values()
            sorted_results = sorted(unique_results, key=lambda x: x['search_score'], reverse=True)
            
            # Extract metadata using LLM
            extracted_data = await self._llm_extract_metadata(sorted_results[:5])
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(sorted_results, extracted_data)
            
            # Get source section
            source_section = sorted_results[0]['section'] if sorted_results else None
            
            return ContractMetadata(
                client_name=extracted_data.get('client_name'),
                contract_id=extracted_data.get('contract_id'),
                contract_name=extracted_data.get('contract_name'),
                contract_owner=extracted_data.get('contract_owner'),
                confidence_score=confidence_score,
                source_section=source_section
            )
            
        except Exception as e:
            self.logger.error(f"Error extracting metadata: {str(e)}")
            return ContractMetadata(confidence_score=0.0)
    
    async def _extract_dates(self, document_id: str) -> ContractDates:
        """
        Extract contract dates using semantic search.
        
        Args:
            document_id: Document identifier
            
        Returns:
            ContractDates object with extracted information
        """
        try:
            # Search for date-related content
            search_queries = [
                "start date effective date commencement",
                "end date expiration termination",
                "COLA adjustment date first increase",
                "contract term duration period"
            ]
            
            # Filter for relevant sections
            filter_expr = f"document_id eq '{document_id}'"
            
            # Collect search results
            all_results = []
            for query in search_queries:
                results = await self.search_manager.hybrid_search(
                    query=query,
                    filter_expr=filter_expr,
                    top=3
                )
                all_results.extend(results)
            
            # Remove duplicates and sort by relevance
            unique_results = {r['id']: r for r in all_results}.values()
            sorted_results = sorted(unique_results, key=lambda x: x['search_score'], reverse=True)
            
            # Extract dates using LLM
            extracted_data = await self._llm_extract_dates(sorted_results[:5])
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(sorted_results, extracted_data)
            
            # Get source section
            source_section = sorted_results[0]['section'] if sorted_results else None
            
            # Parse dates
            start_date = self._parse_date(extracted_data.get('start_date'))
            end_date = self._parse_date(extracted_data.get('end_date'))
            first_cola_date = self._parse_date(extracted_data.get('first_cola_date'))
            
            return ContractDates(
                start_date=start_date,
                end_date=end_date,
                first_cola_date=first_cola_date,
                confidence_score=confidence_score,
                source_section=source_section
            )
            
        except Exception as e:
            self.logger.error(f"Error extracting dates: {str(e)}")
            return ContractDates(confidence_score=0.0)
    
    async def _extract_cola_clauses(self, document_id: str) -> List[COLAClause]:
        """
        Extract COLA clauses using semantic search.
        
        Args:
            document_id: Document identifier
            
        Returns:
            List of COLAClause objects
        """
        try:
            # Search for COLA-related content
            cola_results = await self.search_manager.search_cola_clauses(document_id)
            
            if not cola_results:
                # Fallback search
                cola_results = await self.search_manager.hybrid_search(
                    query="COLA cost of living adjustment salary increase wage",
                    filter_expr=f"document_id eq '{document_id}'",
                    top=10
                )
            
            if not cola_results:
                return []
            
            # Extract COLA clauses using LLM
            extracted_data = await self._llm_extract_cola_clauses(cola_results)
            
            # Create COLAClause objects
            cola_clauses = []
            for clause_data in extracted_data.get('cola_clauses', []):
                # Calculate confidence score for this clause
                confidence_score = self._calculate_confidence_score(cola_results, clause_data)
                
                # Get source section
                source_section = cola_results[0]['section'] if cola_results else 'unknown'
                
                # Parse first adjustment date
                first_adjustment_date = self._parse_date(clause_data.get('first_adjustment_date'))
                
                cola_clause = COLAClause(
                    clause_text=clause_data.get('clause_text', ''),
                    adjustment_percentage=clause_data.get('adjustment_percentage'),
                    adjustment_frequency=clause_data.get('adjustment_frequency'),
                    first_adjustment_date=first_adjustment_date,
                    confidence_score=confidence_score,
                    source_section=source_section
                )
                
                cola_clauses.append(cola_clause)
            
            return cola_clauses
            
        except Exception as e:
            self.logger.error(f"Error extracting COLA clauses: {str(e)}")
            return []
    
    async def _llm_extract_metadata(self, search_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Use LLM to extract metadata from search results.
        
        Args:
            search_results: List of search results
            
        Returns:
            Dictionary with extracted metadata
        """
        try:
            # Prepare context from search results
            context = "\n\n".join([
                f"Section: {result['section']}\nContent: {result['content']}"
                for result in search_results
            ])
            
            # Create prompt
            prompt = self.extraction_prompts['metadata'] + context
            
            # Call LLM
            response = openai.ChatCompletion.create(
                deployment_id=config.AZURE_OPENAI_DEPLOYMENT,
                messages=[
                    {"role": "system", "content": "You are a legal contract analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            # Parse response
            response_text = response['choices'][0]['message']['content']
            extracted_data = json.loads(response_text)
            
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"Error in LLM metadata extraction: {str(e)}")
            return {}
    
    async def _llm_extract_dates(self, search_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Use LLM to extract dates from search results.
        
        Args:
            search_results: List of search results
            
        Returns:
            Dictionary with extracted dates
        """
        try:
            # Prepare context from search results
            context = "\n\n".join([
                f"Section: {result['section']}\nContent: {result['content']}"
                for result in search_results
            ])
            
            # Create prompt
            prompt = self.extraction_prompts['dates'] + context
            
            # Call LLM
            response = openai.ChatCompletion.create(
                deployment_id=config.AZURE_OPENAI_DEPLOYMENT,
                messages=[
                    {"role": "system", "content": "You are a legal contract analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            # Parse response
            response_text = response['choices'][0]['message']['content']
            extracted_data = json.loads(response_text)
            
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"Error in LLM date extraction: {str(e)}")
            return {}
    
    async def _llm_extract_cola_clauses(self, search_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Use LLM to extract COLA clauses from search results.
        
        Args:
            search_results: List of search results
            
        Returns:
            Dictionary with extracted COLA clauses
        """
        try:
            # Prepare context from search results
            context = "\n\n".join([
                f"Section: {result['section']}\nContent: {result['content']}"
                for result in search_results
            ])
            
            # Create prompt
            prompt = self.extraction_prompts['cola'] + context
            
            # Call LLM
            response = openai.ChatCompletion.create(
                deployment_id=config.AZURE_OPENAI_DEPLOYMENT,
                messages=[
                    {"role": "system", "content": "You are a legal contract analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            # Parse response
            response_text = response['choices'][0]['message']['content']
            extracted_data = json.loads(response_text)
            
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"Error in LLM COLA extraction: {str(e)}")
            return {'cola_clauses': []}
    
    def _calculate_confidence_score(self, search_results: List[Dict[str, Any]], 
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
        base_confidence = sum(search_scores) / len(search_scores) if search_scores else 0
        
        # Normalize search score (assuming max is around 10)
        normalized_search_confidence = min(base_confidence / 10, 1.0)
        
        # Confidence boost for extracted data quality
        data_quality_boost = 0.0
        
        # Check if we extracted meaningful data
        extracted_fields = [v for v in extracted_data.values() if v is not None and v != '']
        if extracted_fields:
            data_quality_boost = 0.2
        
        # Confidence boost for multiple supporting results
        if len(search_results) > 1:
            data_quality_boost += 0.1
        
        # Confidence boost for high-confidence sections
        high_confidence_sections = ['parties', 'definitions', 'terms', 'cola']
        if any(result.get('section') in high_confidence_sections for result in search_results):
            data_quality_boost += 0.1
        
        # Calculate final confidence
        final_confidence = normalized_search_confidence + data_quality_boost
        
        return min(final_confidence, 1.0)
    
    def _calculate_overall_confidence(self, metadata: ContractMetadata, 
                                    dates: ContractDates, 
                                    cola_clauses: List[COLAClause]) -> float:
        """
        Calculate overall confidence score for the analysis.
        
        Args:
            metadata: Extracted metadata
            dates: Extracted dates
            cola_clauses: Extracted COLA clauses
            
        Returns:
            Overall confidence score
        """
        scores = [
            metadata.confidence_score,
            dates.confidence_score,
        ]
        
        # Add COLA clause confidence scores
        if cola_clauses:
            cola_scores = [clause.confidence_score for clause in cola_clauses]
            scores.extend(cola_scores)
        
        # Calculate weighted average
        if scores:
            return sum(scores) / len(scores)
        
        return 0.0
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """
        Parse date string to datetime object.
        
        Args:
            date_str: Date string in various formats
            
        Returns:
            Parsed datetime object or None
        """
        if not date_str:
            return None
        
        # Common date formats
        date_formats = [
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%m-%d-%Y",
            "%d/%m/%Y",
            "%d-%m-%Y",
            "%B %d, %Y",
            "%b %d, %Y",
            "%d %B %Y",
            "%d %b %Y",
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        # Try to extract date using regex
        date_patterns = [
            r'(\d{4})-(\d{2})-(\d{2})',
            r'(\d{2})/(\d{2})/(\d{4})',
            r'(\d{2})-(\d{2})-(\d{4})',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, date_str)
            if match:
                try:
                    if pattern == r'(\d{4})-(\d{2})-(\d{2})':
                        return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
                    else:
                        return datetime(int(match.group(3)), int(match.group(1)), int(match.group(2)))
                except ValueError:
                    continue
        
        self.logger.warning(f"Could not parse date: {date_str}")
        return None
    
    async def validate_extraction(self, result: ContractAnalysisResult) -> Dict[str, Any]:
        """
        Validate extraction results and provide quality metrics.
        
        Args:
            result: Contract analysis result to validate
            
        Returns:
            Dictionary with validation results
        """
        validation_results = {
            'overall_score': result.overall_confidence,
            'metadata_quality': self._validate_metadata_quality(result.metadata),
            'dates_quality': self._validate_dates_quality(result.dates),
            'cola_quality': self._validate_cola_quality(result.cola_clauses),
            'warnings': [],
            'recommendations': []
        }
        
        # Add warnings for low confidence
        if result.overall_confidence < config.CONFIDENCE_THRESHOLD:
            validation_results['warnings'].append(
                f"Overall confidence ({result.overall_confidence:.2f}) is below threshold ({config.CONFIDENCE_THRESHOLD})"
            )
        
        # Add recommendations
        if result.metadata.confidence_score < 0.5:
            validation_results['recommendations'].append(
                "Consider manual review of contract metadata extraction"
            )
        
        if not result.cola_clauses:
            validation_results['recommendations'].append(
                "No COLA clauses found - manual review recommended if COLA terms are expected"
            )
        
        return validation_results
    
    def _validate_metadata_quality(self, metadata: ContractMetadata) -> Dict[str, Any]:
        """Validate metadata extraction quality."""
        quality_metrics = {
            'completeness': 0,
            'confidence': metadata.confidence_score,
            'fields_extracted': 0,
            'total_fields': 4
        }
        
        if metadata.client_name:
            quality_metrics['fields_extracted'] += 1
        if metadata.contract_id:
            quality_metrics['fields_extracted'] += 1
        if metadata.contract_name:
            quality_metrics['fields_extracted'] += 1
        if metadata.contract_owner:
            quality_metrics['fields_extracted'] += 1
        
        quality_metrics['completeness'] = quality_metrics['fields_extracted'] / quality_metrics['total_fields']
        
        return quality_metrics
    
    def _validate_dates_quality(self, dates: ContractDates) -> Dict[str, Any]:
        """Validate dates extraction quality."""
        quality_metrics = {
            'completeness': 0,
            'confidence': dates.confidence_score,
            'fields_extracted': 0,
            'total_fields': 3,
            'date_consistency': True
        }
        
        if dates.start_date:
            quality_metrics['fields_extracted'] += 1
        if dates.end_date:
            quality_metrics['fields_extracted'] += 1
        if dates.first_cola_date:
            quality_metrics['fields_extracted'] += 1
        
        quality_metrics['completeness'] = quality_metrics['fields_extracted'] / quality_metrics['total_fields']
        
        # Check date consistency
        if dates.start_date and dates.end_date and dates.start_date >= dates.end_date:
            quality_metrics['date_consistency'] = False
        
        return quality_metrics
    
    def _validate_cola_quality(self, cola_clauses: List[COLAClause]) -> Dict[str, Any]:
        """Validate COLA clauses extraction quality."""
        quality_metrics = {
            'clauses_found': len(cola_clauses),
            'average_confidence': 0,
            'complete_clauses': 0
        }
        
        if cola_clauses:
            confidence_scores = [clause.confidence_score for clause in cola_clauses]
            quality_metrics['average_confidence'] = sum(confidence_scores) / len(confidence_scores)
            
            # Count complete clauses (have adjustment info)
            complete_clauses = [
                clause for clause in cola_clauses 
                if clause.adjustment_percentage is not None or clause.adjustment_frequency is not None
            ]
            quality_metrics['complete_clauses'] = len(complete_clauses)
        
        return quality_metrics