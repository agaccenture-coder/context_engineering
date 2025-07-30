"""
Unit tests for document processor service.
"""

import pytest
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock

from src.services.document_processor import DocumentProcessor
from src.config import AzureDocumentIntelligenceConfig


@pytest.fixture
def mock_config():
    """Mock configuration for testing."""
    return AzureDocumentIntelligenceConfig(
        endpoint="https://test.cognitiveservices.azure.com/",
        api_key="test-api-key"
    )


@pytest.fixture
def document_processor(mock_config):
    """Document processor instance for testing."""
    with patch('src.services.document_processor.DocumentIntelligenceClient'):
        return DocumentProcessor(mock_config)


@pytest.fixture
def sample_pdf_file():
    """Create a temporary PDF file for testing."""
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        # Write PDF magic number
        f.write(b'%PDF-1.4\n')
        f.write(b'Sample PDF content for testing')
        f.flush()
        yield f.name
    
    # Clean up
    if os.path.exists(f.name):
        os.unlink(f.name)


class TestDocumentProcessor:
    """Test cases for DocumentProcessor."""
    
    def test_initialization(self, mock_config):
        """Test processor initialization."""
        with patch('src.services.document_processor.DocumentIntelligenceClient') as mock_client:
            processor = DocumentProcessor(mock_config)
            
            assert processor.config == mock_config
            mock_client.assert_called_once()
    
    def test_validate_pdf_success(self, document_processor, sample_pdf_file):
        """Test successful PDF validation."""
        result = document_processor.validate_pdf(sample_pdf_file)
        assert result is True
    
    def test_validate_pdf_file_not_exists(self, document_processor):
        """Test PDF validation with non-existent file."""
        with pytest.raises(ValueError, match="File does not exist"):
            document_processor.validate_pdf("nonexistent.pdf")
    
    def test_validate_pdf_wrong_extension(self, document_processor):
        """Test PDF validation with wrong file extension."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            f.write(b'Some text content')
            f.flush()
            
            try:
                with pytest.raises(ValueError, match="Only PDF files are supported"):
                    document_processor.validate_pdf(f.name)
            finally:
                os.unlink(f.name)
    
    def test_validate_pdf_empty_file(self, document_processor):
        """Test PDF validation with empty file."""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            f.flush()  # Empty file
            
            try:
                with pytest.raises(ValueError, match="File is empty"):
                    document_processor.validate_pdf(f.name)
            finally:
                os.unlink(f.name)
    
    def test_validate_pdf_too_large(self, document_processor):
        """Test PDF validation with file too large."""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            # Write a large file (simulate > 500MB)
            f.write(b'%PDF-1.4\n')
            f.flush()
            
            # Mock os.path.getsize to return large size
            with patch('os.path.getsize', return_value=600 * 1024 * 1024):
                try:
                    with pytest.raises(ValueError, match="File too large"):
                        document_processor.validate_pdf(f.name)
                finally:
                    os.unlink(f.name)
    
    @pytest.mark.asyncio
    async def test_analyze_contract_success(self, document_processor, sample_pdf_file):
        """Test successful contract analysis."""
        # Mock the Document Intelligence client
        mock_result = Mock()
        mock_result.documents = [Mock()]
        mock_result.pages = [Mock()]
        mock_result.pages[0].lines = [Mock(content="Sample contract text")]
        mock_result.paragraphs = [Mock(content="Contract paragraph", role="paragraph")]
        
        mock_poller = Mock()
        mock_poller.result.return_value = mock_result
        
        document_processor.client.begin_analyze_document.return_value = mock_poller
        
        result = await document_processor.analyze_contract(sample_pdf_file)
        
        assert "raw_text" in result
        assert "sections" in result
        assert "initial_fields" in result
        assert len(result["sections"]) > 0
    
    @pytest.mark.asyncio
    async def test_analyze_contract_no_documents(self, document_processor, sample_pdf_file):
        """Test contract analysis with no documents returned."""
        mock_result = Mock()
        mock_result.documents = []
        
        mock_poller = Mock()
        mock_poller.result.return_value = mock_result
        
        document_processor.client.begin_analyze_document.return_value = mock_poller
        
        with pytest.raises(ValueError, match="No contract data extracted"):
            await document_processor.analyze_contract(sample_pdf_file)
    
    def test_get_document_info_success(self, document_processor, sample_pdf_file):
        """Test getting document info successfully."""
        info = document_processor.get_document_info(sample_pdf_file)
        
        assert info["is_valid"] is True
        assert info["supported_type"] == "PDF"
        assert "filename" in info
        assert "size_mb" in info
    
    def test_get_document_info_invalid_file(self, document_processor):
        """Test getting document info for invalid file."""
        info = document_processor.get_document_info("nonexistent.pdf")
        
        assert info["is_valid"] is False
        assert "error" in info
    
    def test_structure_results_with_fields(self, document_processor):
        """Test structuring results with contract fields."""
        # Mock result with contract fields
        mock_contract = Mock()
        mock_contract.fields = {
            "ContractId": Mock(value="CONTRACT-123", confidence=0.95),
            "Title": Mock(value="Service Agreement", confidence=0.90),
        }
        
        mock_result = Mock()
        mock_result.documents = [mock_contract]
        mock_result.pages = [Mock()]
        mock_result.pages[0].lines = [Mock(content="Contract text")]
        mock_result.paragraphs = []
        
        structured = document_processor._structure_results(mock_result)
        
        assert "initial_fields" in structured
        assert "contract_id" in structured["initial_fields"]
        assert "contract_name" in structured["initial_fields"]
        assert structured["initial_fields"]["contract_id"] == "CONTRACT-123"
    
    def test_extract_prebuilt_fields(self, document_processor):
        """Test extracting fields from prebuilt model."""
        fields = {
            "ContractId": Mock(value="TEST-001", confidence=0.9),
            "Title": Mock(value="Test Contract", confidence=0.85),
            "Parties": Mock(value=[
                Mock(value={
                    "Name": Mock(value="Test Company"),
                    "Role": Mock(value="Client")
                })
            ])
        }
        
        extracted = document_processor._extract_prebuilt_fields(fields)
        
        assert extracted["contract_id"] == "TEST-001"
        assert extracted["contract_name"] == "Test Contract"
        assert "parties" in extracted
        assert len(extracted["parties"]) == 1
        assert extracted["parties"][0]["name"] == "Test Company"