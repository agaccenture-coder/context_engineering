"""
Test suite for contract data extractor.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
from src.services.extractor import ContractExtractor
from src.services.azure_search import AzureSearchManager
from src.models.contract_data import ContractMetadata, ContractDates, COLAClause, ContractAnalysisResult


class TestContractExtractor:
    """Test cases for contract data extractor."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.mock_search_manager = Mock(spec=AzureSearchManager)
        
        with patch('src.services.extractor.openai'):
            self.extractor = ContractExtractor(self.mock_search_manager)
    
    def test_init(self):
        """Test ContractExtractor initialization."""
        assert self.extractor.search_manager == self.mock_search_manager
        assert hasattr(self.extractor, 'extraction_prompts')
    
    def test_initialize_extraction_prompts(self):
        """Test extraction prompts initialization."""
        prompts = self.extractor._initialize_extraction_prompts()
        
        assert 'metadata' in prompts
        assert 'dates' in prompts
        assert 'cola' in prompts
        
        # Check that prompts contain expected keywords
        assert 'client_name' in prompts['metadata']
        assert 'start_date' in prompts['dates']
        assert 'COLA' in prompts['cola']
    
    @pytest.mark.asyncio
    async def test_extract_contract_data(self):
        """Test complete contract data extraction."""
        document_id = "test-doc-1"
        
        # Mock document statistics
        mock_stats = {
            'document_id': document_id,
            'total_chunks': 10,
            'page_count': 5
        }
        
        self.mock_search_manager.get_document_statistics = AsyncMock(return_value=mock_stats)
        
        # Mock individual extraction methods
        with patch.object(self.extractor, '_extract_metadata') as mock_meta:
            with patch.object(self.extractor, '_extract_dates') as mock_dates:
                with patch.object(self.extractor, '_extract_cola_clauses') as mock_cola:
                    
                    # Setup mock returns
                    mock_meta.return_value = ContractMetadata(
                        client_name="Test Client",
                        confidence_score=0.9
                    )
                    
                    mock_dates.return_value = ContractDates(
                        start_date=datetime(2023, 1, 1),
                        confidence_score=0.85
                    )
                    
                    mock_cola.return_value = [
                        COLAClause(
                            clause_text="COLA adjustment clause",
                            adjustment_percentage=3.0,
                            confidence_score=0.8,
                            source_section="terms"
                        )
                    ]
                    
                    # Extract contract data
                    result = await self.extractor.extract_contract_data(document_id)
                    
                    # Verify result structure
                    assert isinstance(result, ContractAnalysisResult)
                    assert result.document_id == document_id
                    assert result.metadata.client_name == "Test Client"
                    assert result.dates.start_date == datetime(2023, 1, 1)
                    assert len(result.cola_clauses) == 1
                    assert result.total_pages == 5
                    assert result.chunks_processed == 10
    
    @pytest.mark.asyncio
    async def test_extract_contract_data_document_not_found(self):
        """Test extraction with non-existent document."""
        document_id = "non-existent"
        
        self.mock_search_manager.get_document_statistics = AsyncMock(
            return_value={'error': 'Document not found'}
        )
        
        with pytest.raises(ValueError, match="Document not found"):
            await self.extractor.extract_contract_data(document_id)
    
    @pytest.mark.asyncio
    async def test_extract_metadata(self):
        """Test metadata extraction."""
        document_id = "test-doc-1"
        
        # Mock search results
        mock_results = [
            {
                'id': 'chunk-1',
                'content': 'This agreement is between ACME Corp and Test Client.',
                'section': 'parties',
                'search_score': 9.5
            }
        ]
        
        self.mock_search_manager.hybrid_search = AsyncMock(return_value=mock_results)
        
        # Mock LLM extraction
        with patch.object(self.extractor, '_llm_extract_metadata') as mock_llm:
            mock_llm.return_value = {
                'client_name': 'Test Client',
                'contract_id': 'CONTRACT-123',
                'contract_name': 'Service Agreement',
                'contract_owner': 'ACME Corp'
            }
            
            metadata = await self.extractor._extract_metadata(document_id)
            
            assert isinstance(metadata, ContractMetadata)
            assert metadata.client_name == 'Test Client'
            assert metadata.contract_id == 'CONTRACT-123'
            assert metadata.contract_name == 'Service Agreement'
            assert metadata.contract_owner == 'ACME Corp'
            assert metadata.confidence_score > 0
    
    @pytest.mark.asyncio
    async def test_extract_dates(self):
        """Test date extraction."""
        document_id = "test-doc-1"
        
        # Mock search results
        mock_results = [
            {
                'id': 'chunk-2',
                'content': 'Contract effective January 1, 2023 and expires December 31, 2025.',
                'section': 'terms',
                'search_score': 8.7
            }
        ]
        
        self.mock_search_manager.hybrid_search = AsyncMock(return_value=mock_results)
        
        # Mock LLM extraction
        with patch.object(self.extractor, '_llm_extract_dates') as mock_llm:
            mock_llm.return_value = {
                'start_date': '2023-01-01',
                'end_date': '2025-12-31',
                'first_cola_date': '2024-01-01'
            }
            
            dates = await self.extractor._extract_dates(document_id)
            
            assert isinstance(dates, ContractDates)
            assert dates.start_date == datetime(2023, 1, 1)
            assert dates.end_date == datetime(2025, 12, 31)
            assert dates.first_cola_date == datetime(2024, 1, 1)
            assert dates.confidence_score > 0
    
    @pytest.mark.asyncio
    async def test_extract_cola_clauses(self):
        """Test COLA clause extraction."""
        document_id = "test-doc-1"
        
        # Mock search results
        mock_results = [
            {
                'id': 'chunk-3',
                'content': 'Annual COLA adjustment of 3% effective January 1st.',
                'section': 'cola',
                'search_score': 9.2
            }
        ]
        
        self.mock_search_manager.search_cola_clauses = AsyncMock(return_value=mock_results)
        
        # Mock LLM extraction
        with patch.object(self.extractor, '_llm_extract_cola_clauses') as mock_llm:
            mock_llm.return_value = {
                'cola_clauses': [
                    {
                        'clause_text': 'Annual COLA adjustment of 3% effective January 1st.',
                        'adjustment_percentage': 3.0,
                        'adjustment_frequency': 'annually',
                        'first_adjustment_date': '2024-01-01'
                    }
                ]
            }
            
            cola_clauses = await self.extractor._extract_cola_clauses(document_id)
            
            assert len(cola_clauses) == 1
            assert isinstance(cola_clauses[0], COLAClause)
            assert cola_clauses[0].adjustment_percentage == 3.0
            assert cola_clauses[0].adjustment_frequency == 'annually'
            assert cola_clauses[0].first_adjustment_date == datetime(2024, 1, 1)
    
    @pytest.mark.asyncio
    async def test_extract_cola_clauses_empty(self):
        """Test COLA clause extraction with no results."""
        document_id = "test-doc-1"
        
        # Mock empty search results
        self.mock_search_manager.search_cola_clauses = AsyncMock(return_value=[])
        self.mock_search_manager.hybrid_search = AsyncMock(return_value=[])
        
        cola_clauses = await self.extractor._extract_cola_clauses(document_id)
        
        assert len(cola_clauses) == 0
    
    @pytest.mark.asyncio
    async def test_llm_extract_metadata(self):
        """Test LLM metadata extraction."""
        mock_results = [
            {
                'section': 'parties',
                'content': 'Agreement between ACME Corp and Test Client'
            }
        ]
        
        # Mock OpenAI response
        mock_response = {
            'choices': [{
                'message': {
                    'content': '{"client_name": "Test Client", "contract_id": "CONTRACT-123", "contract_name": "Service Agreement", "contract_owner": "ACME Corp"}'
                }
            }]
        }
        
        with patch('src.services.extractor.openai.ChatCompletion.create', return_value=mock_response):
            result = await self.extractor._llm_extract_metadata(mock_results)
            
            assert result['client_name'] == 'Test Client'
            assert result['contract_id'] == 'CONTRACT-123'
            assert result['contract_name'] == 'Service Agreement'
            assert result['contract_owner'] == 'ACME Corp'
    
    @pytest.mark.asyncio
    async def test_llm_extract_dates(self):
        """Test LLM date extraction."""
        mock_results = [
            {
                'section': 'terms',
                'content': 'Contract effective January 1, 2023 and expires December 31, 2025'
            }
        ]
        
        # Mock OpenAI response
        mock_response = {
            'choices': [{
                'message': {
                    'content': '{"start_date": "2023-01-01", "end_date": "2025-12-31", "first_cola_date": null}'
                }
            }]
        }
        
        with patch('src.services.extractor.openai.ChatCompletion.create', return_value=mock_response):
            result = await self.extractor._llm_extract_dates(mock_results)
            
            assert result['start_date'] == '2023-01-01'
            assert result['end_date'] == '2025-12-31'
            assert result['first_cola_date'] is None
    
    @pytest.mark.asyncio
    async def test_llm_extract_cola_clauses(self):
        """Test LLM COLA clause extraction."""
        mock_results = [
            {
                'section': 'cola',
                'content': 'Annual COLA adjustment of 3% effective January 1st'
            }
        ]
        
        # Mock OpenAI response
        mock_response = {
            'choices': [{
                'message': {
                    'content': '{"cola_clauses": [{"clause_text": "Annual COLA adjustment of 3% effective January 1st", "adjustment_percentage": 3.0, "adjustment_frequency": "annually", "first_adjustment_date": "2024-01-01"}]}'
                }
            }]
        }
        
        with patch('src.services.extractor.openai.ChatCompletion.create', return_value=mock_response):
            result = await self.extractor._llm_extract_cola_clauses(mock_results)
            
            assert len(result['cola_clauses']) == 1
            assert result['cola_clauses'][0]['adjustment_percentage'] == 3.0
            assert result['cola_clauses'][0]['adjustment_frequency'] == 'annually'
    
    @pytest.mark.asyncio
    async def test_llm_extraction_error(self):
        """Test LLM extraction error handling."""
        mock_results = [{'content': 'test content'}]
        
        with patch('src.services.extractor.openai.ChatCompletion.create', side_effect=Exception("API Error")):
            result = await self.extractor._llm_extract_metadata(mock_results)
            
            assert result == {}
    
    def test_calculate_confidence_score(self):
        """Test confidence score calculation."""
        search_results = [
            {'search_score': 9.5, 'section': 'parties'},
            {'search_score': 8.0, 'section': 'terms'}
        ]
        
        extracted_data = {
            'client_name': 'Test Client',
            'contract_id': 'CONTRACT-123'
        }
        
        confidence = self.extractor._calculate_confidence_score(search_results, extracted_data)
        
        assert 0 <= confidence <= 1
        assert confidence > 0.5  # Should be reasonably confident
    
    def test_calculate_confidence_score_empty_results(self):
        """Test confidence score with empty results."""
        confidence = self.extractor._calculate_confidence_score([], {})
        assert confidence == 0.0
    
    def test_calculate_overall_confidence(self):
        """Test overall confidence calculation."""
        metadata = ContractMetadata(confidence_score=0.9)
        dates = ContractDates(confidence_score=0.8)
        cola_clauses = [
            COLAClause(clause_text="test", confidence_score=0.85, source_section="test")
        ]
        
        overall_confidence = self.extractor._calculate_overall_confidence(metadata, dates, cola_clauses)
        
        assert 0 <= overall_confidence <= 1
        expected = (0.9 + 0.8 + 0.85) / 3
        assert abs(overall_confidence - expected) < 0.01
    
    def test_parse_date_valid_formats(self):
        """Test date parsing with valid formats."""
        test_cases = [
            ("2023-01-01", datetime(2023, 1, 1)),
            ("01/01/2023", datetime(2023, 1, 1)),
            ("January 1, 2023", datetime(2023, 1, 1)),
            ("Jan 1, 2023", datetime(2023, 1, 1)),
        ]
        
        for date_str, expected in test_cases:
            result = self.extractor._parse_date(date_str)
            assert result == expected
    
    def test_parse_date_invalid_formats(self):
        """Test date parsing with invalid formats."""
        invalid_dates = [
            "invalid date",
            "2023-13-01",  # Invalid month
            "2023-01-32",  # Invalid day
            "",
            None
        ]
        
        for date_str in invalid_dates:
            result = self.extractor._parse_date(date_str)
            assert result is None
    
    @pytest.mark.asyncio
    async def test_validate_extraction(self):
        """Test extraction validation."""
        # Create test result
        result = ContractAnalysisResult(
            document_id="test-doc",
            metadata=ContractMetadata(
                client_name="Test Client",
                contract_id="CONTRACT-123",
                confidence_score=0.9
            ),
            dates=ContractDates(
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2025, 12, 31),
                confidence_score=0.85
            ),
            cola_clauses=[
                COLAClause(
                    clause_text="Test COLA clause",
                    adjustment_percentage=3.0,
                    confidence_score=0.8,
                    source_section="terms"
                )
            ],
            processing_time=10.5,
            total_pages=5,
            chunks_processed=20,
            overall_confidence=0.85
        )
        
        validation = await self.extractor.validate_extraction(result)
        
        assert 'overall_score' in validation
        assert 'metadata_quality' in validation
        assert 'dates_quality' in validation
        assert 'cola_quality' in validation
        assert 'warnings' in validation
        assert 'recommendations' in validation
    
    def test_validate_metadata_quality(self):
        """Test metadata quality validation."""
        metadata = ContractMetadata(
            client_name="Test Client",
            contract_id="CONTRACT-123",
            confidence_score=0.9
        )
        
        quality = self.extractor._validate_metadata_quality(metadata)
        
        assert quality['completeness'] == 0.5  # 2 out of 4 fields
        assert quality['confidence'] == 0.9
        assert quality['fields_extracted'] == 2
        assert quality['total_fields'] == 4
    
    def test_validate_dates_quality(self):
        """Test dates quality validation."""
        dates = ContractDates(
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2025, 12, 31),
            confidence_score=0.85
        )
        
        quality = self.extractor._validate_dates_quality(dates)
        
        assert quality['completeness'] == 2/3  # 2 out of 3 fields
        assert quality['confidence'] == 0.85
        assert quality['fields_extracted'] == 2
        assert quality['date_consistency'] is True
    
    def test_validate_dates_quality_inconsistent(self):
        """Test dates quality with inconsistent dates."""
        dates = ContractDates(
            start_date=datetime(2025, 1, 1),
            end_date=datetime(2023, 12, 31),  # End before start
            confidence_score=0.85
        )
        
        quality = self.extractor._validate_dates_quality(dates)
        
        assert quality['date_consistency'] is False
    
    def test_validate_cola_quality(self):
        """Test COLA quality validation."""
        cola_clauses = [
            COLAClause(
                clause_text="Test COLA clause",
                adjustment_percentage=3.0,
                confidence_score=0.8,
                source_section="terms"
            ),
            COLAClause(
                clause_text="Another COLA clause",
                adjustment_frequency="annually",
                confidence_score=0.9,
                source_section="terms"
            )
        ]
        
        quality = self.extractor._validate_cola_quality(cola_clauses)
        
        assert quality['clauses_found'] == 2
        assert quality['average_confidence'] == 0.85
        assert quality['complete_clauses'] == 2  # Both have adjustment info