"""
Intelligent chunking service for contract documents.

Segments contracts by semantic sections rather than arbitrary text blocks,
maintaining context and cross-references for better RAG retrieval.
"""

import logging
import re
from typing import List, Dict, Any, Tuple, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

class ContractChunk:
    """Represents a chunk of contract text with metadata."""
    
    def __init__(self, content: str, section_type: str, section_title: str, 
                 document_id: str, chunk_id: str, page_refs: List[int] = None):
        self.content = content
        self.section_type = section_type
        self.section_title = section_title
        self.document_id = document_id
        self.chunk_id = chunk_id
        self.page_refs = page_refs or []
        self.cross_references = []
        self.definitions = {}

class ChunkingService:
    """
    Intelligent contract chunking service.
    
    Segments contracts by contractual sections (definitions, terms, schedules, etc.)
    and maintains cross-reference mappings for better semantic search.
    """
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the chunking service.
        
        Args:
            chunk_size: Maximum size of each chunk
            chunk_overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        # Contract section patterns
        self.section_patterns = {
            "definitions": [
                r"(?i)\b(definitions?|defined terms?)\b",
                r"(?i)section\s+\d+\.\s*definitions?",
                r"(?i)article\s+\d+\.\s*definitions?"
            ],
            "terms": [
                r"(?i)\b(terms and conditions?|general terms?)\b",
                r"(?i)section\s+\d+\.\s*terms",
                r"(?i)article\s+\d+\.\s*terms"
            ],
            "payment": [
                r"(?i)\b(payment|compensation|fees?|remuneration)\b",
                r"(?i)section\s+\d+\.\s*(payment|compensation)",
                r"(?i)article\s+\d+\.\s*(payment|compensation)"
            ],
            "cola": [
                r"(?i)\b(cola|cost.of.living|adjustment|escalation)\b",
                r"(?i)cost\s+of\s+living\s+adjustment",
                r"(?i)price\s+escalation"
            ],
            "schedule": [
                r"(?i)\b(schedule|exhibit|appendix|attachment)\s+[a-z0-9]",
                r"(?i)schedule\s+\d+",
                r"(?i)exhibit\s+[a-z]"
            ],
            "termination": [
                r"(?i)\b(termination|expir|end of|conclusion)\b",
                r"(?i)section\s+\d+\.\s*termination",
                r"(?i)article\s+\d+\.\s*termination"
            ],
            "liability": [
                r"(?i)\b(liability|indemnif|damages?|losses?)\b",
                r"(?i)section\s+\d+\.\s*liability",
                r"(?i)limitation\s+of\s+liability"
            ]
        }
        
        logger.info("Chunking service initialized")
    
    def chunk_contract(self, document_data: Dict[str, Any], document_id: str) -> List[ContractChunk]:
        """
        Chunk a contract document intelligently by sections.
        
        Args:
            document_data: Structured document data from DocumentProcessor
            document_id: Unique document identifier
            
        Returns:
            List of ContractChunk objects
        """
        if not document_id or document_id.strip() == "":
            raise ValueError(f"Invalid document_id: {document_id}")
        try:
            # Debug: Log what we received
            logger.info(f"Chunking service received document_data keys: {list(document_data.keys()) if isinstance(document_data, dict) else type(document_data)}")
            if isinstance(document_data, dict):
                if 'raw_text' in document_data:
                    logger.info(f"raw_text length: {len(document_data['raw_text'])}")
                if 'sections' in document_data:
                    logger.info(f"sections count: {len(document_data['sections'])}")
            
            chunks = []
            
            # First, try to chunk by identified sections
            if document_data.get("sections"):
                chunks.extend(self._chunk_by_sections(document_data["sections"], document_id))
            
            # If no sections or few chunks, fall back to text-based chunking
            if len(chunks) < 3 and document_data.get("raw_text"):
                text_chunks = self._chunk_by_text(document_data["raw_text"], document_id)
                chunks.extend(text_chunks)
            
            # Extract definitions and cross-references
            self._extract_cross_references(chunks)
            
            logger.info(f"Created {len(chunks)} chunks for document {document_id}")
            
            # Debug logging for chunk IDs
            if chunks:
                logger.info(f"Sample chunk IDs: {[c.chunk_id for c in chunks[:3]]}")
                empty_ids = [i for i, c in enumerate(chunks) if not c.chunk_id or c.chunk_id.strip() == ""]
                if empty_ids:
                    logger.error(f"Found {len(empty_ids)} chunks with empty IDs at positions: {empty_ids[:5]}")
            
            return chunks
            
        except Exception as e:
            logger.error(f"Chunking failed for document {document_id}: {str(e)}")
            # Fallback to simple text chunking
            fallback_text = document_data.get("raw_text", "") if isinstance(document_data, dict) else str(document_data)
            logger.warning(f"Using fallback text chunking. Text type: {type(fallback_text)}, length: {len(fallback_text) if isinstance(fallback_text, str) else 'N/A'}")
            # If document_data is not a dict or doesn't have raw_text, we have a problem
            if not isinstance(document_data, dict) or not document_data.get("raw_text"):
                logger.error(f"Document data is not in expected format. Type: {type(document_data)}")
                # Convert the whole thing to string as last resort
                if not isinstance(fallback_text, str):
                    fallback_text = str(document_data)
            return self._chunk_by_text(fallback_text, document_id)
    
    def _chunk_by_sections(self, sections: List[Dict], document_id: str) -> List[ContractChunk]:
        """
        Chunk by identified document sections.
        
        Args:
            sections: List of section dictionaries
            document_id: Document identifier
            
        Returns:
            List of chunks
        """
        chunks = []
        
        for i, section in enumerate(sections):
            content = section.get("content", "")
            if not content or len(content.strip()) < 50:  # Skip very short sections
                continue
            
            # Identify section type
            section_type, section_title = self._identify_section_type(content)
            
            # If section is too long, split it further
            if len(content) > self.chunk_size:
                sub_chunks = self.text_splitter.split_text(content)
                for j, sub_chunk in enumerate(sub_chunks):
                    chunk_id = f"{document_id}_section_{i}_chunk_{j}"
                    chunk = ContractChunk(
                        content=sub_chunk,
                        section_type=section_type,
                        section_title=section_title,
                        document_id=document_id,
                        chunk_id=chunk_id
                    )
                    chunks.append(chunk)
            else:
                chunk_id = f"{document_id}_section_{i}"
                chunk = ContractChunk(
                    content=content,
                    section_type=section_type,
                    section_title=section_title,
                    document_id=document_id,
                    chunk_id=chunk_id
                )
                chunks.append(chunk)
        
        return chunks
    
    def _chunk_by_text(self, text: str, document_id: str) -> List[ContractChunk]:
        """
        Fallback chunking by text splitting.
        
        Args:
            text: Full document text
            document_id: Document identifier
            
        Returns:
            List of chunks
        """
        if not text:
            return []
        
        chunks = []
        text_chunks = self.text_splitter.split_text(text)
        
        for i, chunk_text in enumerate(text_chunks):
            section_type, section_title = self._identify_section_type(chunk_text)
            chunk_id = f"{document_id}_text_chunk_{i}"
            
            chunk = ContractChunk(
                content=chunk_text,
                section_type=section_type,
                section_title=section_title or f"Section {i+1}",
                document_id=document_id,
                chunk_id=chunk_id
            )
            chunks.append(chunk)
        
        return chunks
    
    def _identify_section_type(self, content: str) -> Tuple[str, Optional[str]]:
        """
        Identify the type of contract section based on content.
        
        Args:
            content: Section content
            
        Returns:
            Tuple of (section_type, section_title)
        """
        content_lower = content.lower()
        
        # Check each section type pattern
        for section_type, patterns in self.section_patterns.items():
            for pattern in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    # Try to extract section title
                    title_match = re.search(r'^([^\n]{10,80})', content.strip())
                    section_title = title_match.group(1).strip() if title_match else None
                    return section_type, section_title
        
        # Default classification
        if len(content) < 200:
            return "clause", None
        elif "shall" in content_lower or "agrees" in content_lower:
            return "terms", None
        else:
            return "general", None
    
    def _extract_cross_references(self, chunks: List[ContractChunk]):
        """
        Extract cross-references and definitions across chunks.
        
        Args:
            chunks: List of chunks to process
        """
        definitions_map = {}
        
        # First pass: extract definitions
        for chunk in chunks:
            if chunk.section_type == "definitions":
                definitions = self._extract_definitions_from_text(chunk.content)
                definitions_map.update(definitions)
                chunk.definitions = definitions
        
        # Second pass: find cross-references
        for chunk in chunks:
            if chunk.section_type != "definitions":
                # Find references to defined terms
                for term, definition in definitions_map.items():
                    if term.lower() in chunk.content.lower():
                        chunk.cross_references.append({
                            "term": term,
                            "definition": definition,
                            "type": "definition_reference"
                        })
                
                # Find section references
                section_refs = re.findall(
                    r'(?i)(?:section|article|paragraph|clause)\s+(\d+(?:\.\d+)*)',
                    chunk.content
                )
                for ref in section_refs:
                    chunk.cross_references.append({
                        "reference": ref,
                        "type": "section_reference"
                    })
    
    def _extract_definitions_from_text(self, text: str) -> Dict[str, str]:
        """
        Extract term definitions from definition sections.
        
        Args:
            text: Definition section text
            
        Returns:
            Dictionary mapping terms to definitions
        """
        definitions = {}
        
        # Pattern for "Term" means/shall mean definition format
        pattern1 = re.compile(
            r'"([^"]+)"\s+(?:means?|shall\s+mean)\s+([^.]+\.)',
            re.IGNORECASE | re.MULTILINE
        )
        
        # Pattern for term: definition format
        pattern2 = re.compile(
            r'([A-Z][A-Za-z\s]+):\s+([^.]+\.)',
            re.MULTILINE
        )
        
        for pattern in [pattern1, pattern2]:
            matches = pattern.findall(text)
            for term, definition in matches:
                term = term.strip().strip('"')
                definition = definition.strip()
                if len(term) > 2 and len(definition) > 10:
                    definitions[term] = definition
        
        return definitions
    
    def get_chunk_metadata(self, chunk: ContractChunk) -> Dict[str, Any]:
        """
        Get metadata for a chunk suitable for search indexing.
        
        Args:
            chunk: ContractChunk object
            
        Returns:
            Metadata dictionary
        """
        return {
            "chunk_id": chunk.chunk_id,
            "document_id": chunk.document_id,
            "section_type": chunk.section_type,
            "section_title": chunk.section_title,
            "content_length": len(chunk.content),
            "has_definitions": len(chunk.definitions) > 0,
            "has_cross_references": len(chunk.cross_references) > 0,
            "page_refs": chunk.page_refs
        }