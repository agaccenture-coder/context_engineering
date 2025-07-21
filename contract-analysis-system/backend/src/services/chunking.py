"""
Semantic chunking service for contract documents.

This service implements contract-specific chunking logic that preserves legal 
document structure, section boundaries, and cross-references as specified in the PRP.
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from ..config import config

logger = logging.getLogger(__name__)


@dataclass
class ChunkMetadata:
    """Metadata for a document chunk."""
    chunk_id: str
    document_id: str
    section_type: str
    section_title: Optional[str]
    page_numbers: List[int]
    cross_references: List[str]
    confidence_score: float
    start_position: int
    end_position: int


@dataclass
class DocumentChunk:
    """Represents a semantically meaningful chunk of a contract document."""
    content: str
    metadata: ChunkMetadata
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary for indexing."""
        return {
            'id': self.metadata.chunk_id,
            'content': self.content,
            'document_id': self.metadata.document_id,
            'section': self.metadata.section_type,
            'section_title': self.metadata.section_title,
            'pages': self.metadata.page_numbers,
            'cross_references': self.metadata.cross_references,
            'confidence': self.metadata.confidence_score,
            'start_pos': self.metadata.start_position,
            'end_pos': self.metadata.end_position,
        }


class ContractChunker:
    """
    Semantic chunking service for legal contracts.
    
    Implements contract-specific chunking logic that preserves legal document
    structure and maintains cross-references between sections.
    """
    
    def __init__(self, chunk_size: int = None, overlap: int = None):
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.overlap = overlap or config.CHUNK_OVERLAP
        self.logger = logging.getLogger(__name__)
        
        # Contract section patterns
        self.section_patterns = self._initialize_section_patterns()
        
        # Cross-reference patterns
        self.cross_ref_patterns = self._initialize_cross_ref_patterns()
    
    def chunk_by_sections(self, document: Dict[str, Any]) -> List[DocumentChunk]:
        """
        Chunk document by semantic sections while preserving legal structure.
        
        Args:
            document: Document structure from PDF processor
            
        Returns:
            List of DocumentChunk objects
        """
        try:
            self.logger.info(f"Starting semantic chunking for document")
            
            # Identify contract sections
            sections = self._identify_contract_sections(document)
            
            # Process each section
            chunks = []
            for section in sections:
                section_chunks = self._chunk_section(section, document)
                chunks.extend(section_chunks)
            
            # Add cross-reference context
            chunks = self._enrich_with_cross_references(chunks, document)
            
            # Validate chunk sizes and split if necessary
            chunks = self._validate_and_split_chunks(chunks)
            
            self.logger.info(f"Created {len(chunks)} semantic chunks")
            return chunks
            
        except Exception as e:
            self.logger.error(f"Error in semantic chunking: {str(e)}")
            raise
    
    def _initialize_section_patterns(self) -> List[Dict[str, Any]]:
        """Initialize patterns for identifying contract sections."""
        return [
            {
                'name': 'definitions',
                'pattern': r'(?:DEFINITIONS|DEFINED TERMS|INTERPRETATION)(?:\s*\n|\s*$)',
                'priority': 1,
                'type': 'definitions'
            },
            {
                'name': 'parties',
                'pattern': r'(?:PARTIES|CONTRACTING PARTIES|BETWEEN|WHEREAS)(?:\s*\n|\s*$)',
                'priority': 2,
                'type': 'parties'
            },
            {
                'name': 'recitals',
                'pattern': r'(?:RECITALS|WHEREAS|BACKGROUND)(?:\s*\n|\s*$)',
                'priority': 3,
                'type': 'recitals'
            },
            {
                'name': 'terms',
                'pattern': r'(?:TERMS|AGREEMENT|COVENANTS|OBLIGATIONS)(?:\s*\n|\s*$)',
                'priority': 4,
                'type': 'terms'
            },
            {
                'name': 'cola',
                'pattern': r'(?:COLA|COST OF LIVING|ADJUSTMENT|SALARY INCREASE)(?:\s*\n|\s*$)',
                'priority': 5,
                'type': 'cola'
            },
            {
                'name': 'termination',
                'pattern': r'(?:TERMINATION|EXPIRATION|END|CONCLUSION)(?:\s*\n|\s*$)',
                'priority': 6,
                'type': 'termination'
            },
            {
                'name': 'exhibits',
                'pattern': r'(?:EXHIBIT|SCHEDULE|APPENDIX|ATTACHMENT)(?:\s*\n|\s*$)',
                'priority': 7,
                'type': 'exhibits'
            },
            {
                'name': 'article',
                'pattern': r'(?:ARTICLE|SECTION|PART)\s+([IVX\d]+)(?:\s*[-–—]\s*)?(.+?)(?:\n|$)',
                'priority': 8,
                'type': 'article'
            },
            {
                'name': 'subsection',
                'pattern': r'(\d+(?:\.\d+)*)\s+(.+?)(?:\n|$)',
                'priority': 9,
                'type': 'subsection'
            },
        ]
    
    def _initialize_cross_ref_patterns(self) -> List[Dict[str, str]]:
        """Initialize patterns for detecting cross-references."""
        return [
            {
                'name': 'section_reference',
                'pattern': r'(?:Section|Article|Part|Clause|Paragraph)\s+(\d+(?:\.\d+)*)',
            },
            {
                'name': 'exhibit_reference',
                'pattern': r'(?:Exhibit|Schedule|Appendix)\s+([A-Z])',
            },
            {
                'name': 'definition_reference',
                'pattern': r'(?:defined|definition)\s+(?:in|under)\s+(.+?)(?:\.|,|\n)',
            },
            {
                'name': 'cross_reference',
                'pattern': r'(?:as\s+)?(?:set\s+forth|provided|described)\s+in\s+(.+?)(?:\.|,|\n)',
            },
            {
                'name': 'date_reference',
                'pattern': r'(?:effective|commencement|start|beginning)\s+date',
            },
            {
                'name': 'party_reference',
                'pattern': r'(?:Company|Client|Contractor|Party|Parties)',
            },
        ]
    
    def _identify_contract_sections(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Identify semantic sections in the contract document.
        
        Args:
            document: Processed document structure
            
        Returns:
            List of identified sections with metadata
        """
        sections = []
        
        # Get all pages content
        all_content = ""
        page_map = {}
        
        for page in document.get('content', []):
            page_start = len(all_content)
            page_content = page.text
            all_content += page_content + "\n"
            page_end = len(all_content)
            
            page_map[page.page_num] = {
                'start': page_start,
                'end': page_end,
                'content': page_content
            }
        
        # Apply section patterns
        for pattern_info in self.section_patterns:
            matches = re.finditer(
                pattern_info['pattern'], 
                all_content, 
                re.MULTILINE | re.IGNORECASE
            )
            
            for match in matches:
                # Find which page this section starts on
                start_pos = match.start()
                page_num = self._find_page_for_position(start_pos, page_map)
                
                # Extract section title
                section_title = None
                if len(match.groups()) > 1:
                    section_title = match.group(2).strip()
                elif len(match.groups()) > 0:
                    section_title = match.group(1).strip()
                else:
                    section_title = match.group(0).strip()
                
                section_info = {
                    'type': pattern_info['type'],
                    'name': pattern_info['name'],
                    'title': section_title,
                    'start_pos': start_pos,
                    'end_pos': match.end(),
                    'page_num': page_num,
                    'priority': pattern_info['priority'],
                    'full_match': match.group(0)
                }
                
                sections.append(section_info)
        
        # Sort sections by position and priority
        sections.sort(key=lambda x: (x['start_pos'], x['priority']))
        
        # Extend sections to include content until next section
        for i, section in enumerate(sections):
            if i < len(sections) - 1:
                section['end_pos'] = sections[i + 1]['start_pos']
            else:
                section['end_pos'] = len(all_content)
        
        return sections
    
    def _find_page_for_position(self, position: int, page_map: Dict[int, Dict[str, Any]]) -> int:
        """Find which page a text position belongs to."""
        for page_num, page_info in page_map.items():
            if page_info['start'] <= position < page_info['end']:
                return page_num
        return 1  # Default to first page
    
    def _chunk_section(self, section: Dict[str, Any], document: Dict[str, Any]) -> List[DocumentChunk]:
        """
        Chunk a single section while preserving semantic boundaries.
        
        Args:
            section: Section information
            document: Full document structure
            
        Returns:
            List of DocumentChunk objects for the section
        """
        section_chunks = []
        
        # Get section content
        all_content = self._get_full_content(document)
        section_content = all_content[section['start_pos']:section['end_pos']].strip()
        
        if not section_content:
            return section_chunks
        
        # For small sections, create single chunk
        if len(section_content) <= self.chunk_size:
            chunk = self._create_chunk(
                content=section_content,
                section=section,
                document=document,
                chunk_index=0
            )
            section_chunks.append(chunk)
            return section_chunks
        
        # For large sections, split intelligently
        if section['type'] == 'definitions':
            # Split definitions by individual terms
            section_chunks = self._chunk_definitions_section(section_content, section, document)
        elif section['type'] == 'cola':
            # Keep COLA sections together as much as possible
            section_chunks = self._chunk_cola_section(section_content, section, document)
        else:
            # Default semantic chunking
            section_chunks = self._chunk_by_sentences(section_content, section, document)
        
        return section_chunks
    
    def _get_full_content(self, document: Dict[str, Any]) -> str:
        """Get full document content as single string."""
        all_content = ""
        
        for page in document.get('content', []):
            all_content += page.text + "\n"
        
        return all_content
    
    def _chunk_definitions_section(self, content: str, section: Dict[str, Any], document: Dict[str, Any]) -> List[DocumentChunk]:
        """Chunk definitions section by individual terms."""
        chunks = []
        
        # Pattern for definition entries
        definition_pattern = r'(?:^|\n)([A-Z][A-Za-z\s]+?)(?:\s*[–-]\s*|\s*means?\s*|\s*shall\s*mean\s*|\s*is\s*|\s*are\s*)(.+?)(?=\n[A-Z][A-Za-z\s]+?(?:\s*[–-]\s*|\s*means?\s*|\s*shall\s*mean\s*|\s*is\s*|\s*are\s*)|$)'
        
        matches = list(re.finditer(definition_pattern, content, re.MULTILINE | re.IGNORECASE))
        
        if not matches:
            # Fallback to sentence-based chunking
            return self._chunk_by_sentences(content, section, document)
        
        for i, match in enumerate(matches):
            term = match.group(1).strip()
            definition = match.group(2).strip()
            
            chunk_content = f"{term} - {definition}"
            
            chunk = self._create_chunk(
                content=chunk_content,
                section=section,
                document=document,
                chunk_index=i,
                metadata_override={'definition_term': term}
            )
            chunks.append(chunk)
        
        return chunks
    
    def _chunk_cola_section(self, content: str, section: Dict[str, Any], document: Dict[str, Any]) -> List[DocumentChunk]:
        """Chunk COLA section preserving clause integrity."""
        chunks = []
        
        # Try to identify individual COLA clauses
        cola_patterns = [
            r'(?:COLA|cost of living adjustment|salary increase|wage adjustment)(?:.+?)(?=\n\n|\n[A-Z]|$)',
            r'(?:adjustment|increase|modification)(?:.+?)(?=\n\n|\n[A-Z]|$)',
        ]
        
        clause_matches = []
        for pattern in cola_patterns:
            matches = re.finditer(pattern, content, re.MULTILINE | re.IGNORECASE | re.DOTALL)
            clause_matches.extend(matches)
        
        if clause_matches:
            # Sort by position
            clause_matches.sort(key=lambda x: x.start())
            
            for i, match in enumerate(clause_matches):
                chunk_content = match.group(0).strip()
                
                chunk = self._create_chunk(
                    content=chunk_content,
                    section=section,
                    document=document,
                    chunk_index=i,
                    metadata_override={'cola_clause': True}
                )
                chunks.append(chunk)
        else:
            # Fallback to sentence-based chunking
            chunks = self._chunk_by_sentences(content, section, document)
        
        return chunks
    
    def _chunk_by_sentences(self, content: str, section: Dict[str, Any], document: Dict[str, Any]) -> List[DocumentChunk]:
        """Chunk content by sentences while respecting size limits."""
        chunks = []
        
        # Split by sentences (basic approach)
        sentences = re.split(r'(?<=[.!?])\s+', content)
        
        current_chunk = ""
        chunk_index = 0
        
        for sentence in sentences:
            # Check if adding this sentence would exceed chunk size
            if len(current_chunk) + len(sentence) + 1 > self.chunk_size and current_chunk:
                # Create chunk with current content
                chunk = self._create_chunk(
                    content=current_chunk.strip(),
                    section=section,
                    document=document,
                    chunk_index=chunk_index
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                overlap_content = self._get_overlap_content(current_chunk, self.overlap)
                current_chunk = overlap_content + " " + sentence
                chunk_index += 1
            else:
                # Add sentence to current chunk
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
        
        # Add final chunk if there's content
        if current_chunk.strip():
            chunk = self._create_chunk(
                content=current_chunk.strip(),
                section=section,
                document=document,
                chunk_index=chunk_index
            )
            chunks.append(chunk)
        
        return chunks
    
    def _get_overlap_content(self, content: str, overlap_size: int) -> str:
        """Get overlap content from end of current chunk."""
        if len(content) <= overlap_size:
            return content
        
        # Try to find a good break point (sentence boundary)
        overlap_text = content[-overlap_size:]
        
        # Find the last sentence boundary in overlap
        sentence_end = -1
        for i, char in enumerate(overlap_text):
            if char in '.!?':
                sentence_end = i
        
        if sentence_end > 0:
            return overlap_text[sentence_end + 1:].strip()
        
        return overlap_text
    
    def _create_chunk(self, content: str, section: Dict[str, Any], document: Dict[str, Any], 
                     chunk_index: int, metadata_override: Dict[str, Any] = None) -> DocumentChunk:
        """Create a DocumentChunk with proper metadata."""
        
        # Generate chunk ID
        chunk_id = f"{document.get('structure', {}).get('metadata', {}).get('title', 'doc')}_{section['type']}_{chunk_index}"
        
        # Get page numbers for this chunk
        page_numbers = [section['page_num']]  # Simplified - could be more precise
        
        # Extract cross-references
        cross_references = self._extract_cross_references(content)
        
        # Calculate confidence score
        confidence_score = self._calculate_chunk_confidence(content, section)
        
        # Create metadata
        metadata = ChunkMetadata(
            chunk_id=chunk_id,
            document_id=document.get('structure', {}).get('metadata', {}).get('title', 'unknown'),
            section_type=section['type'],
            section_title=section.get('title'),
            page_numbers=page_numbers,
            cross_references=cross_references,
            confidence_score=confidence_score,
            start_position=section['start_pos'],
            end_position=section['end_pos']
        )
        
        # Apply metadata overrides
        if metadata_override:
            for key, value in metadata_override.items():
                setattr(metadata, key, value)
        
        return DocumentChunk(content=content, metadata=metadata)
    
    def _extract_cross_references(self, content: str) -> List[str]:
        """Extract cross-references from chunk content."""
        cross_refs = []
        
        for pattern_info in self.cross_ref_patterns:
            matches = re.finditer(pattern_info['pattern'], content, re.IGNORECASE)
            
            for match in matches:
                ref_text = match.group(0).strip()
                cross_refs.append(ref_text)
        
        return list(set(cross_refs))  # Remove duplicates
    
    def _calculate_chunk_confidence(self, content: str, section: Dict[str, Any]) -> float:
        """Calculate confidence score for a chunk."""
        confidence = 0.5  # Base confidence
        
        # Higher confidence for well-structured sections
        if section['type'] in ['definitions', 'cola', 'parties']:
            confidence += 0.2
        
        # Higher confidence for longer content
        if len(content) > 100:
            confidence += 0.1
        
        # Higher confidence if contains expected keywords
        keywords = ['contract', 'agreement', 'party', 'shall', 'will', 'may']
        keyword_count = sum(1 for keyword in keywords if keyword.lower() in content.lower())
        confidence += min(keyword_count * 0.05, 0.2)
        
        return min(confidence, 1.0)
    
    def _enrich_with_cross_references(self, chunks: List[DocumentChunk], document: Dict[str, Any]) -> List[DocumentChunk]:
        """Enrich chunks with cross-reference context."""
        # Build cross-reference map
        cross_ref_map = document.get('cross_references', {})
        
        for chunk in chunks:
            # Add cross-reference context to chunk metadata
            chunk_refs = chunk.metadata.cross_references
            
            enhanced_refs = []
            for ref in chunk_refs:
                if ref in cross_ref_map:
                    enhanced_refs.extend(cross_ref_map[ref])
                else:
                    enhanced_refs.append(ref)
            
            chunk.metadata.cross_references = enhanced_refs
        
        return chunks
    
    def _validate_and_split_chunks(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """Validate chunk sizes and split if necessary."""
        validated_chunks = []
        
        for chunk in chunks:
            if len(chunk.content) <= self.chunk_size:
                validated_chunks.append(chunk)
            else:
                # Split oversized chunk
                split_chunks = self._split_large_chunk(chunk)
                validated_chunks.extend(split_chunks)
        
        return validated_chunks
    
    def _split_large_chunk(self, chunk: DocumentChunk) -> List[DocumentChunk]:
        """Split a chunk that's too large."""
        split_chunks = []
        content = chunk.content
        
        # Split by sentences
        sentences = re.split(r'(?<=[.!?])\s+', content)
        
        current_content = ""
        split_index = 0
        
        for sentence in sentences:
            if len(current_content) + len(sentence) + 1 > self.chunk_size and current_content:
                # Create split chunk
                split_chunk = DocumentChunk(
                    content=current_content.strip(),
                    metadata=ChunkMetadata(
                        chunk_id=f"{chunk.metadata.chunk_id}_split_{split_index}",
                        document_id=chunk.metadata.document_id,
                        section_type=chunk.metadata.section_type,
                        section_title=chunk.metadata.section_title,
                        page_numbers=chunk.metadata.page_numbers,
                        cross_references=chunk.metadata.cross_references,
                        confidence_score=chunk.metadata.confidence_score * 0.9,  # Slightly lower confidence for splits
                        start_position=chunk.metadata.start_position,
                        end_position=chunk.metadata.end_position
                    )
                )
                split_chunks.append(split_chunk)
                
                # Start new chunk with overlap
                overlap_content = self._get_overlap_content(current_content, self.overlap)
                current_content = overlap_content + " " + sentence
                split_index += 1
            else:
                if current_content:
                    current_content += " " + sentence
                else:
                    current_content = sentence
        
        # Add final split chunk
        if current_content.strip():
            split_chunk = DocumentChunk(
                content=current_content.strip(),
                metadata=ChunkMetadata(
                    chunk_id=f"{chunk.metadata.chunk_id}_split_{split_index}",
                    document_id=chunk.metadata.document_id,
                    section_type=chunk.metadata.section_type,
                    section_title=chunk.metadata.section_title,
                    page_numbers=chunk.metadata.page_numbers,
                    cross_references=chunk.metadata.cross_references,
                    confidence_score=chunk.metadata.confidence_score * 0.9,
                    start_position=chunk.metadata.start_position,
                    end_position=chunk.metadata.end_position
                )
            )
            split_chunks.append(split_chunk)
        
        return split_chunks