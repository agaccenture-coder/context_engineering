"""
Unit tests for contract extractor service.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from datetime import date

from src.services.extractor import ContractExtractor
from src.models.contract_data import ContractAnalysisResult


@pytest.fixture
def mock_search_service():
    """Mock search service for testing."""
    mock_service = Mock()
    mock_service.search_relevant_sections = AsyncMock()
    return mock_service


@pytest.fixture
def mock_openai_config():
    """Mock OpenAI configuration."""
    return Mock(
        endpoint="https://test.openai.azure.com",
        api_key="test-key",
        deployment_name="gpt-4o",
        api_version="2024-10-21"
    )


@pytest.fixture
def extractor(mock_search_service, mock_openai_config):
    """Contract extractor instance for testing."""
    with patch('src.services.extractor.AzureOpenAI'):
        return ContractExtractor(mock_search_service, mock_openai_config)


class TestContractExtractor:
    """Test cases for ContractExtractor."""
    
    def test_initialization(self, mock_search_service, mock_openai_config):
        """Test extractor initialization."""
        with patch('src.services.extractor.AzureOpenAI') as mock_openai:
            extractor = ContractExtractor(mock_search_service, mock_openai_config)
            
            assert extractor.search_service == mock_search_service
            assert extractor.openai_config == mock_openai_config
            mock_openai.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_extract_contract_data_success(self, extractor, mock_search_service):
        """Test successful contract data extraction."""
        document_id = "test-doc-123"
        
        # Mock search results
        mock_search_service.search_relevant_sections.return_value = [
            {
                "content": "This agreement is between ABC Corp (Client) and XYZ Services.",
                "section_type": "general",
                "score": 0.9
            }
        ]
        
        # Mock OpenAI responses
        mock_responses = {
            "client": {
                "client_name": "ABC Corp",
                "contract_owner": "John Smith",
                "confidence": 0.9,
                "source_text": "This agreement is between ABC Corp"
            },
            "metadata": {
                "contract_name": "Service Agreement",
                "contract_id": "SA-2024-001",
                "contract_value": 100000.0,
                "confidence": 0.85,
                "source_text": "Service Agreement SA-2024-001"
            },
            "dates": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "confidence": 0.8,
                "source_text": "Term: January 1, 2024 to December 31, 2024"
            },
            "cola": {
                "has_cola": True,
                "full_text": "Annual adjustment based on CPI",
                "cola_index": "CPI",
                "confidence": 0.75,
                "source_text": "Cost of living adjustment clause"
            },
            "yearly_values": {
                "yearly_values": {"2024": 100000.0},
                "confidence": 0.7,
                "source_text": "Annual value: $100,000"
            }
        }
        
        # Mock OpenAI client responses
        def mock_chat_response(messages, **kwargs):
            # Determine which extraction this is based on the prompt
            prompt = messages[1]["content"].lower()
            
            if "client" in prompt:
                response_data = mock_responses["client"]
            elif "metadata" in prompt or "contract name" in prompt:
                response_data = mock_responses["metadata"]
            elif "dates" in prompt:
                response_data = mock_responses["dates"]
            elif "cola" in prompt:
                response_data = mock_responses["cola"]
            elif "yearly" in prompt:
                response_data = mock_responses["yearly_values"]
            else:
                response_data = {"confidence": 0.0}
            
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = json.dumps(response_data)
            return mock_response
        
        extractor.openai_client.chat.completions.create = Mock(side_effect=mock_chat_response)
        
        # Execute extraction
        result = await extractor.extract_contract_data(document_id)
        
        # Verify results
        assert isinstance(result, ContractAnalysisResult)
        assert result.client_name == "ABC Corp"
        assert result.contract_name == "Service Agreement"
        assert result.contract_id == "SA-2024-001"
        assert result.contract_value == 100000.0
        assert result.dates.start_date == date(2024, 1, 1)
        assert result.dates.end_date == date(2024, 12, 31)
        assert result.cola_details.has_cola is True
        assert result.cola_details.cola_index == "CPI"
    
    @pytest.mark.asyncio
    async def test_extract_with_schema_success(self, extractor, mock_search_service):
        """Test schema-based extraction."""
        from src.services.extractor import ClientExtractionSchema
        
        document_id = "test-doc"
        
        # Mock search results
        mock_search_service.search_relevant_sections.return_value = [
            {"content": "Client: ABC Corporation", "score": 0.9}
        ]
        
        # Mock OpenAI response
        mock_response_data = {
            "client_name": "ABC Corporation",
            "confidence": 0.9,
            "source_text": "Client: ABC Corporation"
        }
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps(mock_response_data)
        
        extractor.openai_client.chat.completions.create.return_value = mock_response
        
        # Execute extraction
        result = await extractor._extract_with_schema(
            document_id, "client", ClientExtractionSchema, ["general"]
        )
        
        # Verify results
        assert result["client_name"] == "ABC Corporation"
        assert result["confidence"] == 0.9
        assert "final_confidence" in result
    
    @pytest.mark.asyncio
    async def test_extract_with_no_context(self, extractor, mock_search_service):
        """Test extraction when no relevant context is found."""
        document_id = "test-doc"
        
        # Mock empty search results
        mock_search_service.search_relevant_sections.return_value = []
        
        from src.services.extractor import ClientExtractionSchema
        
        result = await extractor._extract_with_schema(
            document_id, "client", ClientExtractionSchema
        )
        
        assert result["confidence"] == 0.0
    
    def test_build_contract_dates(self, extractor):
        """Test building ContractDates from extraction data."""
        dates_data = {
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
            "first_cola_date": "2024-06-01",
            "subsequent_cola_dates": ["2024-12-01"]
        }
        
        contract_dates = extractor._build_contract_dates(dates_data)
        
        assert contract_dates.start_date == date(2024, 1, 1)
        assert contract_dates.end_date == date(2024, 12, 31)
        assert contract_dates.first_cola_date == date(2024, 6, 1)
        assert len(contract_dates.subsequent_cola_dates) == 1
    
    def test_build_cola_clause(self, extractor):
        """Test building COLAClause from extraction data."""
        cola_data = {
            "has_cola": True,
            "full_text": "Annual COLA adjustment based on CPI",
            "cola_index": "CPI",
            "cola_percentages": {"2024": 3.2, "2025": 2.8},
            "final_confidence": 0.85
        }
        
        cola_clause = extractor._build_cola_clause(cola_data)
        
        assert cola_clause.has_cola is True
        assert cola_clause.full_text == "Annual COLA adjustment based on CPI"
        assert cola_clause.cola_index == "CPI"
        assert cola_clause.cola_percentages["2024"] == 3.2
        assert cola_clause.confidence == 0.85
    
    def test_parse_date_iso_format(self, extractor):
        """Test parsing ISO date format."""
        date_obj = extractor._parse_date("2024-01-15")
        assert date_obj == date(2024, 1, 15)
    
    def test_parse_date_us_format(self, extractor):
        """Test parsing US date format."""
        date_obj = extractor._parse_date("01/15/2024")
        assert date_obj == date(2024, 1, 15)
    
    def test_parse_date_invalid(self, extractor):
        """Test parsing invalid date."""
        date_obj = extractor._parse_date("invalid-date")
        assert date_obj is None
    
    def test_parse_date_none(self, extractor):
        """Test parsing None date."""
        date_obj = extractor._parse_date(None)
        assert date_obj is None
    
    def test_build_source_citations(self, extractor):
        """Test building source citations."""
        extraction_results = [
            {"source_text": "Client information from section 1"},
            {"source_text": "Contract metadata from header"},
            {"source_text": "Date information from section 3"},
            {"source_text": "COLA clause from section 5"},
            {"source_text": "Yearly values from schedule A"}
        ]
        
        citations = extractor._build_source_citations(*extraction_results)
        
        assert len(citations) == 5
        assert "client_name" in citations
        assert "contract_metadata" in citations
        assert citations["client_name"].startswith("Client information")
    
    def test_build_confidence_scores(self, extractor):
        """Test building confidence scores."""
        extraction_results = [
            {"final_confidence": 0.9},
            {"final_confidence": 0.8},
            {"final_confidence": 0.7},
            {"final_confidence": 0.6},
            {"final_confidence": 0.5}
        ]
        
        scores = extractor._build_confidence_scores(*extraction_results)
        
        assert len(scores) == 5
        assert scores["client_name"] == 0.9
        assert scores["contract_metadata"] == 0.8
        assert scores["dates"] == 0.7
        assert scores["cola_clause"] == 0.6
        assert scores["yearly_values"] == 0.5