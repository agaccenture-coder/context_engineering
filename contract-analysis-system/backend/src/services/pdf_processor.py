"""
PDF processing service for contract analysis.

This service handles document structure extraction using PyMuPDF for fast processing
and pdfplumber for complex table/form extraction, as recommended in the PRP.
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import fitz  # PyMuPDF
import pdfplumber
from dataclasses import dataclass
from ..config import config

logger = logging.getLogger(__name__)


@dataclass
class DocumentPage:
    """Represents a single page in a document."""
    page_num: int
    text: str
    tables: List[Dict[str, Any]]
    images: List[Dict[str, Any]]
    forms: List[Dict[str, Any]]
    metadata: Dict[str, Any]


@dataclass
class DocumentStructure:
    """Represents the overall structure of a document."""
    title: Optional[str]
    pages: List[DocumentPage]
    sections: List[Dict[str, Any]]
    cross_references: Dict[str, List[str]]
    exhibits: List[Dict[str, Any]]
    metadata: Dict[str, Any]


class PDFProcessor:
    """
    PDF processing service that combines PyMuPDF and pdfplumber for optimal results.
    
    Uses PyMuPDF for fast document structure analysis and pdfplumber for complex
    table/form extraction as recommended in the PRP.
    """
    
    def __init__(self):
        self.pymupdf_doc = None
        self.pdfplumber_doc = None
        self.logger = logging.getLogger(__name__)
    
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process a PDF document and extract structured content.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Dictionary containing extracted content and structure
        """
        try:
            self.logger.info(f"Starting PDF processing for: {file_path}")
            
            # Validate file exists
            if not Path(file_path).exists():
                raise FileNotFoundError(f"PDF file not found: {file_path}")
            
            # Extract basic document structure using PyMuPDF
            doc_structure = self._extract_document_structure(file_path)
            
            # Extract complex content using pdfplumber
            complex_content = self._extract_complex_content(file_path)
            
            # Merge results
            result = {
                'content': doc_structure.pages,
                'structure': {
                    'title': doc_structure.title,
                    'total_pages': len(doc_structure.pages),
                    'sections': doc_structure.sections,
                    'metadata': doc_structure.metadata
                },
                'exhibits': doc_structure.exhibits,
                'cross_references': doc_structure.cross_references,
                'complex_content': complex_content
            }
            
            self.logger.info(f"Successfully processed PDF: {len(doc_structure.pages)} pages")
            return result
            
        except Exception as e:
            self.logger.error(f"Error processing PDF {file_path}: {str(e)}")
            raise
        finally:
            self._cleanup()
    
    def _extract_document_structure(self, file_path: str) -> DocumentStructure:
        """
        Extract document structure using PyMuPDF.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            DocumentStructure object with extracted content
        """
        try:
            # Open document with PyMuPDF
            self.pymupdf_doc = fitz.open(file_path)
            
            # Extract metadata
            metadata = self._extract_metadata()
            
            # Extract title
            title = self._extract_title()
            
            # Process pages in batches
            pages = self._batch_process_pages()
            
            # Identify sections
            sections = self._identify_sections(pages)
            
            # Extract cross-references
            cross_references = self._build_cross_reference_map(pages)
            
            # Extract exhibits
            exhibits = self._extract_exhibits()
            
            return DocumentStructure(
                title=title,
                pages=pages,
                sections=sections,
                cross_references=cross_references,
                exhibits=exhibits,
                metadata=metadata
            )
            
        except Exception as e:
            self.logger.error(f"Error extracting document structure: {str(e)}")
            raise
    
    def _extract_complex_content(self, file_path: str) -> Dict[str, Any]:
        """
        Extract complex content (tables, forms) using pdfplumber.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Dictionary with complex content extraction results
        """
        try:
            complex_content = {
                'tables': [],
                'forms': [],
                'complex_layouts': []
            }
            
            with pdfplumber.open(file_path) as pdf:
                self.pdfplumber_doc = pdf
                
                # Process each page for complex content
                for page_num, page in enumerate(pdf.pages):
                    # Extract tables
                    tables = self._extract_tables_from_page(page, page_num)
                    if tables:
                        complex_content['tables'].extend(tables)
                    
                    # Extract forms
                    forms = self._extract_forms_from_page(page, page_num)
                    if forms:
                        complex_content['forms'].extend(forms)
                    
                    # Identify complex layouts
                    layout_info = self._analyze_page_layout(page, page_num)
                    if layout_info:
                        complex_content['complex_layouts'].append(layout_info)
            
            return complex_content
            
        except Exception as e:
            self.logger.error(f"Error extracting complex content: {str(e)}")
            return {'tables': [], 'forms': [], 'complex_layouts': []}
    
    def _batch_process_pages(self) -> List[DocumentPage]:
        """
        Process document pages in batches to handle large documents efficiently.
        
        Returns:
            List of DocumentPage objects
        """
        pages = []
        total_pages = len(self.pymupdf_doc)
        batch_size = config.MAX_BATCH_SIZE
        
        for batch_start in range(0, total_pages, batch_size):
            batch_end = min(batch_start + batch_size, total_pages)
            batch_pages = self._process_page_batch(batch_start, batch_end)
            pages.extend(batch_pages)
            
            self.logger.info(f"Processed pages {batch_start + 1}-{batch_end} of {total_pages}")
        
        return pages
    
    def _process_page_batch(self, start_page: int, end_page: int) -> List[DocumentPage]:
        """
        Process a batch of pages.
        
        Args:
            start_page: Starting page number (0-indexed)
            end_page: Ending page number (exclusive)
            
        Returns:
            List of DocumentPage objects for the batch
        """
        batch_pages = []
        
        for page_num in range(start_page, end_page):
            page = self.pymupdf_doc[page_num]
            
            # Extract text
            text = page.get_text()
            
            # Extract basic metadata
            page_metadata = {
                'page_num': page_num + 1,
                'rotation': page.rotation,
                'mediabox': page.rect,
                'char_count': len(text),
                'word_count': len(text.split())
            }
            
            # Create DocumentPage object
            doc_page = DocumentPage(
                page_num=page_num + 1,
                text=text,
                tables=[],  # Will be populated by pdfplumber
                images=[],  # Will be populated later if needed
                forms=[],   # Will be populated by pdfplumber
                metadata=page_metadata
            )
            
            batch_pages.append(doc_page)
        
        return batch_pages
    
    def _extract_metadata(self) -> Dict[str, Any]:
        """Extract document metadata."""
        metadata = {}
        
        if self.pymupdf_doc:
            # Get PDF metadata
            pdf_metadata = self.pymupdf_doc.metadata
            
            metadata.update({
                'author': pdf_metadata.get('author', ''),
                'creator': pdf_metadata.get('creator', ''),
                'producer': pdf_metadata.get('producer', ''),
                'subject': pdf_metadata.get('subject', ''),
                'title': pdf_metadata.get('title', ''),
                'creation_date': pdf_metadata.get('creationDate', ''),
                'modification_date': pdf_metadata.get('modDate', ''),
                'page_count': len(self.pymupdf_doc),
                'is_encrypted': self.pymupdf_doc.is_encrypted,
                'is_pdf': self.pymupdf_doc.is_pdf
            })
        
        return metadata
    
    def _extract_title(self) -> Optional[str]:
        """Extract document title from metadata or first page."""
        # Try metadata first
        if self.pymupdf_doc and self.pymupdf_doc.metadata.get('title'):
            return self.pymupdf_doc.metadata['title']
        
        # Try to extract from first page
        if self.pymupdf_doc and len(self.pymupdf_doc) > 0:
            first_page_text = self.pymupdf_doc[0].get_text()
            
            # Look for title patterns in first 500 characters
            title_text = first_page_text[:500]
            
            # Common title patterns
            title_patterns = [
                r'^([A-Z][A-Z\s]+)\n',  # All caps title
                r'^(.+?)\n\n',          # First line before double newline
                r'CONTRACT\s+(.+?)\n',  # Contract followed by title
                r'AGREEMENT\s+(.+?)\n', # Agreement followed by title
            ]
            
            for pattern in title_patterns:
                match = re.search(pattern, title_text, re.MULTILINE)
                if match:
                    title = match.group(1).strip()
                    if len(title) > 5 and len(title) < 200:  # Reasonable title length
                        return title
        
        return None
    
    def _identify_sections(self, pages: List[DocumentPage]) -> List[Dict[str, Any]]:
        """
        Identify document sections based on content patterns.
        
        Args:
            pages: List of DocumentPage objects
            
        Returns:
            List of section dictionaries
        """
        sections = []
        
        # Common contract section patterns
        section_patterns = [
            r'^\s*(?:ARTICLE|SECTION|PART)\s+([IVX\d]+)[\.\s:]?\s*(.+?)(?:\n|$)',
            r'^\s*(\d+(?:\.\d+)*)\s+(.+?)(?:\n|$)',
            r'^\s*([A-Z][A-Z\s]{10,})\s*(?:\n|$)',  # All caps section headers
            r'^\s*(DEFINITIONS|TERMS|PARTIES|RECITALS|WHEREAS|EXHIBITS|SCHEDULES|APPENDICES)\s*(?:\n|$)',
        ]
        
        for page in pages:
            page_text = page.text
            
            for pattern in section_patterns:
                matches = re.finditer(pattern, page_text, re.MULTILINE | re.IGNORECASE)
                
                for match in matches:
                    section_info = {
                        'title': match.group(0).strip(),
                        'page': page.page_num,
                        'type': 'section',
                        'content_start': match.start(),
                        'content_end': match.end()
                    }
                    
                    # Try to extract section number and title
                    if len(match.groups()) >= 2:
                        section_info['number'] = match.group(1).strip()
                        section_info['title'] = match.group(2).strip()
                    
                    sections.append(section_info)
        
        return sections
    
    def _build_cross_reference_map(self, pages: List[DocumentPage]) -> Dict[str, List[str]]:
        """
        Build cross-reference map for document sections.
        
        Args:
            pages: List of DocumentPage objects
            
        Returns:
            Dictionary mapping terms to their references
        """
        cross_references = {}
        
        # Patterns for cross-references
        reference_patterns = [
            r'(?:Section|Article|Part|Clause|Paragraph)\s+(\d+(?:\.\d+)*)',
            r'(?:Exhibit|Schedule|Appendix)\s+([A-Z])',
            r'(?:defined|definition)\s+(?:in|under)\s+(.+?)(?:\.|,|\n)',
            r'(?:as\s+)?(?:set\s+forth|provided|described)\s+in\s+(.+?)(?:\.|,|\n)',
        ]
        
        for page in pages:
            page_text = page.text
            
            for pattern in reference_patterns:
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                
                for match in matches:
                    reference = match.group(1).strip()
                    
                    if reference not in cross_references:
                        cross_references[reference] = []
                    
                    cross_references[reference].append(f"Page {page.page_num}")
        
        return cross_references
    
    def _extract_exhibits(self) -> List[Dict[str, Any]]:
        """Extract exhibit information from the document."""
        exhibits = []
        
        if not self.pymupdf_doc:
            return exhibits
        
        # Look for exhibit patterns
        exhibit_patterns = [
            r'EXHIBIT\s+([A-Z])\s*[-–—]\s*(.+?)(?:\n|$)',
            r'SCHEDULE\s+([A-Z\d]+)\s*[-–—]\s*(.+?)(?:\n|$)',
            r'APPENDIX\s+([A-Z\d]+)\s*[-–—]\s*(.+?)(?:\n|$)',
        ]
        
        for page_num, page in enumerate(self.pymupdf_doc):
            page_text = page.get_text()
            
            for pattern in exhibit_patterns:
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                
                for match in matches:
                    exhibit_info = {
                        'identifier': match.group(1).strip(),
                        'title': match.group(2).strip() if len(match.groups()) > 1 else '',
                        'page': page_num + 1,
                        'type': 'exhibit',
                        'full_text': match.group(0).strip()
                    }
                    
                    exhibits.append(exhibit_info)
        
        return exhibits
    
    def _extract_tables_from_page(self, page, page_num: int) -> List[Dict[str, Any]]:
        """Extract tables from a page using pdfplumber."""
        tables = []
        
        try:
            # Extract tables from the page
            page_tables = page.extract_tables()
            
            for table_idx, table in enumerate(page_tables):
                if table and len(table) > 0:
                    table_info = {
                        'page': page_num + 1,
                        'table_index': table_idx,
                        'rows': len(table),
                        'columns': len(table[0]) if table[0] else 0,
                        'data': table,
                        'bbox': None  # Could extract bounding box if needed
                    }
                    
                    tables.append(table_info)
        
        except Exception as e:
            self.logger.warning(f"Error extracting tables from page {page_num + 1}: {str(e)}")
        
        return tables
    
    def _extract_forms_from_page(self, page, page_num: int) -> List[Dict[str, Any]]:
        """Extract form fields from a page using pdfplumber."""
        forms = []
        
        try:
            # Look for form-like patterns
            # This is a simplified implementation - could be enhanced
            text = page.extract_text()
            
            # Pattern for form fields (e.g., "Name: _____", "Date: _____")
            form_patterns = [
                r'([A-Za-z\s]+):\s*_+',
                r'([A-Za-z\s]+):\s*\[\s*\]',
                r'([A-Za-z\s]+):\s*\(\s*\)',
            ]
            
            for pattern in form_patterns:
                matches = re.finditer(pattern, text)
                
                for match in matches:
                    form_info = {
                        'page': page_num + 1,
                        'field_name': match.group(1).strip(),
                        'field_type': 'text',  # Could be enhanced to detect type
                        'pattern': match.group(0)
                    }
                    
                    forms.append(form_info)
        
        except Exception as e:
            self.logger.warning(f"Error extracting forms from page {page_num + 1}: {str(e)}")
        
        return forms
    
    def _analyze_page_layout(self, page, page_num: int) -> Optional[Dict[str, Any]]:
        """Analyze page layout for complex structures."""
        try:
            # Get page dimensions
            bbox = page.bbox
            
            # Analyze text layout
            chars = page.chars
            
            # Simple layout analysis
            layout_info = {
                'page': page_num + 1,
                'bbox': bbox,
                'char_count': len(chars),
                'is_multi_column': self._detect_multi_column(chars),
                'has_tables': len(page.extract_tables()) > 0,
                'font_sizes': self._extract_font_sizes(chars)
            }
            
            return layout_info
        
        except Exception as e:
            self.logger.warning(f"Error analyzing layout for page {page_num + 1}: {str(e)}")
            return None
    
    def _detect_multi_column(self, chars: List[Dict[str, Any]]) -> bool:
        """Detect if page has multi-column layout."""
        if not chars:
            return False
        
        # Simple heuristic: check if text is distributed across different x-coordinates
        x_positions = [char['x0'] for char in chars]
        
        if len(set(x_positions)) > 10:  # Arbitrary threshold
            # Check for gaps that might indicate columns
            sorted_x = sorted(set(x_positions))
            gaps = [sorted_x[i+1] - sorted_x[i] for i in range(len(sorted_x)-1)]
            
            # If there are significant gaps, likely multi-column
            avg_gap = sum(gaps) / len(gaps) if gaps else 0
            large_gaps = [gap for gap in gaps if gap > avg_gap * 3]
            
            return len(large_gaps) > 0
        
        return False
    
    def _extract_font_sizes(self, chars: List[Dict[str, Any]]) -> List[float]:
        """Extract unique font sizes from page characters."""
        if not chars:
            return []
        
        font_sizes = list(set(char.get('size', 0) for char in chars))
        return sorted([fs for fs in font_sizes if fs > 0])
    
    def _cleanup(self):
        """Clean up resources."""
        if self.pymupdf_doc:
            self.pymupdf_doc.close()
            self.pymupdf_doc = None
        
        if self.pdfplumber_doc:
            self.pdfplumber_doc.close()
            self.pdfplumber_doc = None