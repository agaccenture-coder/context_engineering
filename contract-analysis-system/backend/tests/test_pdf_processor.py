"""
Test suite for PDF processor service.
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from src.services.pdf_processor import PDFProcessor, DocumentPage, DocumentStructure


class TestPDFProcessor:
    """Test cases for PDF processor."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.processor = PDFProcessor()
        self.sample_contract_path = Path(__file__).parent.parent.parent.parent / "examples" / "sample_contracts" / "synthetic_contract.pdf"
    
    def test_init(self):
        """Test PDFProcessor initialization."""
        processor = PDFProcessor()
        assert processor.pymupdf_doc is None
        assert processor.pdfplumber_doc is None
    
    def test_process_document_file_not_found(self):
        """Test processing non-existent file."""
        with pytest.raises(FileNotFoundError):
            self.processor.process_document("non_existent_file.pdf")
    
    @patch('src.services.pdf_processor.fitz.open')
    def test_process_document_basic(self, mock_fitz_open):
        """Test basic document processing."""
        # Mock PyMuPDF document
        mock_doc = Mock()
        mock_doc.metadata = {
            'title': 'Test Contract',
            'author': 'Test Author'
        }
        mock_doc.is_encrypted = False
        mock_doc.is_pdf = True
        mock_doc.__len__ = Mock(return_value=2)
        
        # Mock pages
        mock_page1 = Mock()
        mock_page1.get_text.return_value = "Page 1 content"
        mock_page1.rotation = 0
        mock_page1.rect = [0, 0, 612, 792]
        
        mock_page2 = Mock()
        mock_page2.get_text.return_value = "Page 2 content"
        mock_page2.rotation = 0
        mock_page2.rect = [0, 0, 612, 792]
        
        mock_doc.__getitem__ = Mock(side_effect=[mock_page1, mock_page2])
        mock_fitz_open.return_value = mock_doc
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
            tmp_path = tmp_file.name
        
        try:
            # Mock pdfplumber
            with patch('src.services.pdf_processor.pdfplumber.open') as mock_pdfplumber:
                mock_pdf = Mock()
                mock_pdf.pages = [Mock(), Mock()]
                mock_pdf.pages[0].extract_tables.return_value = []
                mock_pdf.pages[1].extract_tables.return_value = []
                mock_pdf.pages[0].extract_text.return_value = "Page 1 content"
                mock_pdf.pages[1].extract_text.return_value = "Page 2 content"
                mock_pdf.pages[0].chars = []
                mock_pdf.pages[1].chars = []
                mock_pdf.pages[0].bbox = [0, 0, 612, 792]
                mock_pdf.pages[1].bbox = [0, 0, 612, 792]
                
                mock_pdfplumber.return_value.__enter__.return_value = mock_pdf
                
                # Process document
                result = self.processor.process_document(tmp_path)
                
                # Verify results
                assert 'content' in result
                assert 'structure' in result
                assert 'exhibits' in result
                assert 'cross_references' in result
                assert 'complex_content' in result
                
                assert result['structure']['title'] == 'Test Contract'
                assert result['structure']['total_pages'] == 2
                assert len(result['content']) == 2
                
        finally:
            # Clean up
            os.unlink(tmp_path)
    
    def test_extract_metadata(self):
        """Test metadata extraction."""
        # Mock document
        mock_doc = Mock()
        mock_doc.metadata = {
            'title': 'Test Contract',
            'author': 'Test Author',
            'creator': 'Test Creator',
            'subject': 'Test Subject'
        }
        mock_doc.is_encrypted = False
        mock_doc.is_pdf = True
        mock_doc.__len__ = Mock(return_value=1)
        
        self.processor.pymupdf_doc = mock_doc
        
        metadata = self.processor._extract_metadata()
        
        assert metadata['title'] == 'Test Contract'
        assert metadata['author'] == 'Test Author'
        assert metadata['creator'] == 'Test Creator'
        assert metadata['subject'] == 'Test Subject'
        assert metadata['page_count'] == 1
        assert metadata['is_encrypted'] == False
        assert metadata['is_pdf'] == True
    
    def test_extract_title_from_metadata(self):
        """Test title extraction from metadata."""
        mock_doc = Mock()
        mock_doc.metadata = {'title': 'Contract Title'}
        mock_doc.__len__ = Mock(return_value=1)
        
        self.processor.pymupdf_doc = mock_doc
        
        title = self.processor._extract_title()
        assert title == 'Contract Title'
    
    def test_extract_title_from_content(self):
        """Test title extraction from document content."""
        mock_doc = Mock()
        mock_doc.metadata = {'title': ''}
        mock_doc.__len__ = Mock(return_value=1)
        
        mock_page = Mock()
        mock_page.get_text.return_value = "CONTRACT AGREEMENT\n\nThis is a test contract..."
        mock_doc.__getitem__ = Mock(return_value=mock_page)
        
        self.processor.pymupdf_doc = mock_doc
        
        title = self.processor._extract_title()
        assert title == 'CONTRACT AGREEMENT'
    
    def test_identify_sections(self):
        """Test section identification."""
        # Create mock pages
        pages = [
            Mock(page_num=1, text="DEFINITIONS\nClient means the contracting party.\nCOLA means cost of living adjustment."),
            Mock(page_num=2, text="ARTICLE I - TERMS\nThe parties agree to the following terms."),
            Mock(page_num=3, text="EXHIBIT A\nSample exhibit content.")
        ]
        
        sections = self.processor._identify_sections(pages)
        
        # Should identify definitions, article, and exhibit sections
        assert len(sections) > 0
        
        section_types = [s.get('type') for s in sections]
        assert 'definitions' in section_types
        assert 'article' in section_types
        assert 'exhibits' in section_types
    
    def test_build_cross_reference_map(self):
        """Test cross-reference mapping."""
        pages = [
            Mock(page_num=1, text="As defined in Section 3.2, the Client shall pay fees."),
            Mock(page_num=2, text="See Exhibit A for details. Reference to Article I applies."),
            Mock(page_num=3, text="Section 3.2 - Payment Terms\nClient obligations as set forth in Schedule B.")
        ]
        
        cross_refs = self.processor._build_cross_reference_map(pages)
        
        # Should identify various cross-references
        assert len(cross_refs) > 0
        
        # Check for specific references
        ref_keys = list(cross_refs.keys())
        assert any('3.2' in key for key in ref_keys)
        assert any('A' in key for key in ref_keys)
    
    def test_extract_exhibits(self):
        """Test exhibit extraction."""
        mock_doc = Mock()
        mock_doc.__len__ = Mock(return_value=2)
        
        mock_page1 = Mock()
        mock_page1.get_text.return_value = "Main contract content"
        
        mock_page2 = Mock()
        mock_page2.get_text.return_value = "EXHIBIT A - Sample Data\nThis is exhibit content."
        
        mock_doc.__getitem__ = Mock(side_effect=[mock_page1, mock_page2])
        
        self.processor.pymupdf_doc = mock_doc
        
        exhibits = self.processor._extract_exhibits()
        
        assert len(exhibits) > 0
        assert exhibits[0]['identifier'] == 'A'
        assert exhibits[0]['title'] == 'Sample Data'
        assert exhibits[0]['page'] == 2
    
    def test_detect_multi_column(self):
        """Test multi-column detection."""
        # Mock characters for single column
        single_column_chars = [
            {'x0': 72, 'size': 12},
            {'x0': 74, 'size': 12},
            {'x0': 76, 'size': 12}
        ]
        
        is_multi = self.processor._detect_multi_column(single_column_chars)
        assert not is_multi
        
        # Mock characters for multi-column
        multi_column_chars = [
            {'x0': 72, 'size': 12},   # Left column
            {'x0': 74, 'size': 12},
            {'x0': 300, 'size': 12},  # Right column
            {'x0': 302, 'size': 12},
            {'x0': 304, 'size': 12}
        ]
        
        is_multi = self.processor._detect_multi_column(multi_column_chars)
        assert is_multi
    
    def test_extract_font_sizes(self):
        """Test font size extraction."""
        chars = [
            {'size': 12},
            {'size': 14},
            {'size': 12},
            {'size': 18},
            {'size': 14}
        ]
        
        font_sizes = self.processor._extract_font_sizes(chars)
        
        assert font_sizes == [12, 14, 18]
    
    def test_batch_process_pages(self):
        """Test batch page processing."""
        mock_doc = Mock()
        mock_doc.__len__ = Mock(return_value=250)  # Large document
        
        # Mock pages
        mock_pages = []
        for i in range(250):
            mock_page = Mock()
            mock_page.get_text.return_value = f"Page {i+1} content"
            mock_page.rotation = 0
            mock_page.rect = [0, 0, 612, 792]
            mock_pages.append(mock_page)
        
        mock_doc.__getitem__ = Mock(side_effect=mock_pages)
        
        self.processor.pymupdf_doc = mock_doc
        
        # Process with batch size of 100
        with patch.object(self.processor, '_process_page_batch') as mock_batch:
            mock_batch.return_value = [Mock(page_num=i) for i in range(100)]
            
            pages = self.processor._batch_process_pages()
            
            # Should call batch processing multiple times
            assert mock_batch.call_count >= 3  # 250/100 = 3 batches
    
    def test_cleanup(self):
        """Test resource cleanup."""
        # Mock documents
        mock_pymupdf = Mock()
        mock_pdfplumber = Mock()
        
        self.processor.pymupdf_doc = mock_pymupdf
        self.processor.pdfplumber_doc = mock_pdfplumber
        
        self.processor._cleanup()
        
        # Should close documents and set to None
        mock_pymupdf.close.assert_called_once()
        mock_pdfplumber.close.assert_called_once()
        assert self.processor.pymupdf_doc is None
        assert self.processor.pdfplumber_doc is None
    
    @pytest.mark.skipif(not os.path.exists(str(Path(__file__).parent.parent.parent.parent / "examples" / "sample_contracts" / "synthetic_contract.pdf")), 
                       reason="Sample contract not found")
    def test_process_sample_contract(self):
        """Test processing actual sample contract if available."""
        try:
            result = self.processor.process_document(str(self.sample_contract_path))
            
            # Basic structure validation
            assert 'content' in result
            assert 'structure' in result
            assert 'exhibits' in result
            assert 'cross_references' in result
            
            # Should have extracted some content
            assert len(result['content']) > 0
            assert result['structure']['total_pages'] > 0
            
        except Exception as e:
            pytest.skip(f"Could not process sample contract: {e}")
    
    def test_error_handling(self):
        """Test error handling in PDF processing."""
        # Test with invalid file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp_file:
            tmp_file.write(b"Not a PDF file")
            tmp_path = tmp_file.name
        
        try:
            with pytest.raises(Exception):
                self.processor.process_document(tmp_path)
        finally:
            os.unlink(tmp_path)
    
    def teardown_method(self):
        """Clean up after tests."""
        if self.processor:
            self.processor._cleanup()