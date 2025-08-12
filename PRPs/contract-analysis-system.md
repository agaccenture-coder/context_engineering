name: "Contract Analysis System PRP - RAG-Powered Document Processing"
description: |

## Purpose
Complete implementation of a dual-mode contract analysis system with RAG-powered document processing, semantic chunking, and intelligent data extraction capabilities.

## Core Principles
1. **Context is King**: Include ALL necessary documentation, examples, and caveats
2. **Validation Loops**: Provide executable tests/lints the AI can run and fix
3. **Information Dense**: Use keywords and patterns from the codebase
4. **Progressive Success**: Start simple, validate, then enhance
5. **Global rules**: Be sure to follow all rules in CLAUDE.md

---

## Goal
Build a complete contract analysis system that processes legal documents through RAG-powered intelligent chunking, extracts comprehensive data (client info, dates, COLA clauses), and provides dual operation modes: GUI for single document processing and Batch mode for high-volume analysis.

## Why
- **Business value**: Automate tedious contract review processes that currently require manual legal analysis
- **User impact**: Reduce contract processing time from hours to minutes while maintaining accuracy
- **Integration**: Leverages Azure Search for enterprise-grade vector storage and retrieval
- **Problems solved**: Handles complex legal documents with cross-references, definitions, and exhibits

## What
A Flask-based backend with React frontend that:
- Processes PDF contracts up to 1000+ pages through intelligent chunking
- Extracts client data, contract metadata, dates, and COLA clauses
- Provides semantic search across contract sections
- Outputs structured CSV with confidence scoring and source citations
- Handles exhibits, schedules, and cross-references automatically

### Success Criteria
- [ ] Successfully process synthetic_contract.pdf from examples folder
- [ ] Extract all required fields (client, dates, COLA terms) with >90% accuracy
- [ ] Generate structured CSV output with source citations
- [ ] Handle both GUI drag-and-drop and batch processing modes
- [ ] Maintain cross-reference linking between contract sections
- [ ] Process documents up to 1000+ pages without performance degradation

## All Needed Context

### Documentation & References
```yaml
# MUST READ - Include these in your context window
- url: https://learn.microsoft.com/en-us/azure/search/
  why: Azure Search API documentation and best practices
  
- url: https://learn.microsoft.com/en-us/azure/search/search-get-started-python
  why: Python SDK implementation patterns
  
- url: https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-query
  why: Vector search and hybrid search implementation
  
- file: examples/BTMF_objectives_analyser-main/BE/app.py
  why: Flask backend patterns, Azure integration, LangChain usage
  
- file: examples/BTMF_objectives_analyser-main/FE/src/App.jsx
  why: React frontend patterns, API integration
  
- file: examples/sample_contracts/synthetic_contract.pdf
  why: Sample contract format and structure to handle
  
- url: https://github.com/Azure-Samples/azure-search-python-samples
  why: Official Azure Search Python implementation examples
  
- url: https://python.langchain.com/docs/integrations/vectorstores/azuresearch
  why: LangChain Azure Search integration patterns
```

### Current Codebase tree
```bash
context-engineering-intro/
├── CLAUDE.md                 # Project instructions and conventions
├── INITIAL.md               # Feature requirements
├── examples/
│   ├── BTMF_objectives_analyser-main/
│   │   ├── BE/
│   │   │   ├── app.py      # Flask backend example
│   │   │   └── requirements.txt
│   │   └── FE/
│   │       ├── src/
│   │       │   ├── App.jsx
│   │       │   └── components/
│   │       └── package.json
│   └── sample_contracts/
│       └── synthetic_contract.pdf
└── PRPs/
    └── templates/
        └── prp_base.md
```

### Desired Codebase tree with files to be added
```bash
context-engineering-intro/
├── contract-analysis-system/
│   ├── backend/
│   │   ├── app.py                    # Main Flask application
│   │   ├── requirements.txt          # Python dependencies
│   │   ├── .env.example             # Environment variables template
│   │   ├── src/
│   │   │   ├── __init__.py
│   │   │   ├── config.py            # Configuration management
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   └── contract_data.py  # Pydantic models
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── pdf_processor.py  # PDF processing logic
│   │   │   │   ├── azure_search.py   # Azure Search integration
│   │   │   │   ├── chunking.py       # Document chunking strategies
│   │   │   │   └── extractor.py      # Data extraction logic
│   │   │   ├── api/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── routes.py         # API endpoints
│   │   │   │   └── validators.py     # Input validation
│   │   │   └── utils/
│   │   │       ├── __init__.py
│   │   │       └── helpers.py        # Utility functions
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── test_pdf_processor.py
│   │       ├── test_azure_search.py
│   │       └── test_extractor.py
│   ├── frontend/
│   │   ├── package.json
│   │   ├── vite.config.js
│   │   ├── index.html
│   │   └── src/
│   │       ├── App.jsx              # Main React component
│   │       ├── App.css
│   │       ├── main.jsx
│   │       ├── components/
│   │       │   ├── FileUpload.jsx   # Drag-and-drop component
│   │       │   ├── BatchProcessor.jsx # Batch processing UI
│   │       │   ├── ResultsViewer.jsx # Results display
│   │       │   └── ProgressTracker.jsx # Processing progress
│   │       └── api/
│   │           └── client.js        # API client
│   └── README.md                    # Setup and usage instructions
```

### Known Gotchas & Library Quirks
```python
# CRITICAL: Azure Search requires specific field mappings for vector search
# Vector fields must be configured in index schema before indexing
# Example: Content field cannot be both searchable and vector-enabled

# GOTCHA: LangChain Azure Search integration requires specific version compatibility
# langchain==0.0.334 works with azure-search-documents==11.4.0

# CRITICAL: PDF processing libraries have different strengths
# PyMuPDF: Fast, handles complex layouts, good for structure
# pdfplumber: Better for tables and forms, slower
# Use hybrid approach: PyMuPDF for structure, pdfplumber for complex extractions

# GOTCHA: Azure Search vector queries require exact field names
# Field names are case-sensitive and must match index schema

# CRITICAL: Document chunking affects retrieval quality
# Overlap between chunks essential for cross-reference preservation
# Semantic chunking by contract sections performs better than fixed-size

# GOTCHA: Flask-CORS configuration needed for React frontend
# Must explicitly allow file upload content types
```

## Implementation Blueprint

### Data models and structure
```python
# Core Pydantic models for type safety and validation
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime

class ContractMetadata(BaseModel):
    """Contract identification and metadata"""
    client_name: Optional[str] = None
    contract_id: Optional[str] = None
    contract_name: Optional[str] = None
    contract_owner: Optional[str] = None
    confidence_score: float = Field(ge=0, le=1)
    source_section: Optional[str] = None

class ContractDates(BaseModel):
    """Contract timeline information"""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    first_cola_date: Optional[datetime] = None
    confidence_score: float = Field(ge=0, le=1)
    source_section: Optional[str] = None

class COLAClause(BaseModel):
    """COLA clause information"""
    clause_text: str
    adjustment_percentage: Optional[float] = None
    adjustment_frequency: Optional[str] = None
    first_adjustment_date: Optional[datetime] = None
    confidence_score: float = Field(ge=0, le=1)
    source_section: str

class ContractAnalysisResult(BaseModel):
    """Complete analysis result"""
    document_id: str
    metadata: ContractMetadata
    dates: ContractDates
    cola_clauses: List[COLAClause]
    processing_time: float
    total_pages: int
    chunks_processed: int
    
    @validator('confidence_score')
    def validate_confidence(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Confidence score must be between 0 and 1')
        return v
```

### List of tasks to be completed to fulfill the PRP in order

```yaml
Task 1: Setup Project Structure
CREATE contract-analysis-system/ directory:
  - Initialize backend/ and frontend/ directories
  - Copy requirements.txt pattern from examples/BTMF_objectives_analyser-main/BE/
  - Add new dependencies: pymupdf, pdfplumber, azure-search-documents, azure-ai-formrecognizer
  - Create .env.example with Azure Search configuration

Task 2: Core Configuration and Models
CREATE src/config.py:
  - MIRROR pattern from: examples/BTMF_objectives_analyser-main/BE/app.py (lines 33-44)
  - MODIFY to include Azure Search configuration
  - ADD PDF processing settings

CREATE src/models/contract_data.py:
  - IMPLEMENT Pydantic models from blueprint above
  - INCLUDE comprehensive validation rules
  - ADD export methods for CSV generation

Task 3: PDF Processing Service
CREATE src/services/pdf_processor.py:
  - IMPLEMENT PyMuPDF for document structure analysis
  - ADD pdfplumber integration for complex table extraction
  - HANDLE exhibits and attachments extraction
  - PRESERVE document hierarchy and cross-references

Task 4: Semantic Chunking Service
CREATE src/services/chunking.py:
  - IMPLEMENT contract-specific chunking logic
  - PRESERVE section boundaries and definitions
  - ADD cross-reference resolution
  - MAINTAIN overlap between chunks for context

Task 5: Azure Search Integration
CREATE src/services/azure_search.py:
  - MIRROR pattern from: examples/BTMF_objectives_analyser-main/BE/app.py (lines 201-282)
  - MODIFY for Azure Search instead of ChromaDB
  - IMPLEMENT hybrid search (vector + keyword)
  - ADD index management and schema creation

Task 6: Data Extraction Service
CREATE src/services/extractor.py:
  - IMPLEMENT semantic search for contract fields
  - ADD confidence scoring based on retrieval relevance
  - HANDLE cross-reference resolution
  - INTEGRATE with Azure Search for context retrieval

Task 7: API Layer
CREATE src/api/routes.py:
  - MIRROR pattern from: examples/BTMF_objectives_analyser-main/BE/app.py (lines 361-423)
  - ADD file upload endpoint for single documents
  - ADD batch processing endpoint
  - ADD progress tracking endpoints

Task 8: Main Flask Application
CREATE app.py:
  - MIRROR pattern from: examples/BTMF_objectives_analyser-main/BE/app.py
  - INTEGRATE all services and routes
  - ADD error handling and logging
  - INCLUDE CORS configuration for React frontend

Task 9: Frontend Components
CREATE frontend/src/components/:
  - MIRROR pattern from: examples/BTMF_objectives_analyser-main/FE/src/App.jsx
  - MODIFY for file upload and batch processing
  - ADD progress tracking and results display
  - IMPLEMENT CSV download functionality

Task 10: Testing Suite
CREATE tests/:
  - IMPLEMENT unit tests for each service
  - ADD integration tests for API endpoints
  - INCLUDE test data and mock contracts
  - ENSURE >90% test coverage

Task 11: Documentation and Setup
CREATE README.md:
  - INCLUDE Azure Search setup instructions
  - ADD environment variable configuration
  - PROVIDE usage examples and API documentation
  - INCLUDE troubleshooting section

Task 12: End-to-End Integration
INTEGRATE all components:
  - TEST with synthetic_contract.pdf
  - VALIDATE all extracted fields
  - ENSURE CSV export functionality
  - VERIFY batch processing performance
```

### Per task pseudocode for critical components

```python
# Task 3: PDF Processing Service
class PDFProcessor:
    def __init__(self):
        self.pymupdf_doc = None
        self.pdfplumber_doc = None
    
    async def process_document(self, file_path: str) -> Dict[str, Any]:
        # PATTERN: Use PyMuPDF for structure, pdfplumber for complex extractions
        doc_info = self._extract_structure(file_path)
        
        # CRITICAL: Batch process large documents
        chunks = []
        for page_batch in self._batch_pages(doc_info['pages'], batch_size=100):
            batch_content = self._extract_content_batch(page_batch)
            chunks.extend(batch_content)
        
        # GOTCHA: Handle exhibits and attachments separately
        exhibits = self._extract_exhibits(file_path)
        
        return {
            'content': chunks,
            'structure': doc_info,
            'exhibits': exhibits,
            'cross_references': self._build_cross_reference_map(chunks)
        }

# Task 4: Semantic Chunking Service
class ContractChunker:
    def __init__(self, chunk_size: int = 800, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_by_sections(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        # PATTERN: Preserve legal document structure
        sections = self._identify_contract_sections(document)
        
        chunks = []
        for section in sections:
            # CRITICAL: Maintain section boundaries
            section_chunks = self._chunk_section(section)
            
            # GOTCHA: Add cross-reference context to each chunk
            for chunk in section_chunks:
                chunk['cross_references'] = self._resolve_references(chunk, document)
            
            chunks.extend(section_chunks)
        
        return chunks

# Task 5: Azure Search Integration
class AzureSearchManager:
    def __init__(self, endpoint: str, key: str, index_name: str):
        self.search_client = SearchClient(endpoint, index_name, AzureKeyCredential(key))
        self.index_client = SearchIndexClient(endpoint, AzureKeyCredential(key))
    
    async def create_index_if_not_exists(self):
        # CRITICAL: Vector fields must be configured in schema
        fields = [
            SearchField(name="id", type=SearchFieldDataType.String, key=True),
            SearchField(name="content", type=SearchFieldDataType.String, searchable=True),
            SearchField(name="content_vector", type=SearchFieldDataType.Collection(SearchFieldDataType.Single), 
                       vector_search_dimensions=1536, vector_search_configuration="default"),
            SearchField(name="section", type=SearchFieldDataType.String, filterable=True),
            SearchField(name="document_id", type=SearchFieldDataType.String, filterable=True)
        ]
        
        # PATTERN: Use hybrid search for better results
        index = SearchIndex(name=self.index_name, fields=fields, vector_search=vector_search_config)
        
        if not await self._index_exists():
            await self.index_client.create_index(index)

# Task 6: Data Extraction Service
class ContractExtractor:
    def __init__(self, search_manager: AzureSearchManager):
        self.search_manager = search_manager
        self.extraction_prompts = self._load_extraction_prompts()
    
    async def extract_contract_data(self, document_id: str) -> ContractAnalysisResult:
        # PATTERN: Use semantic search for each field type
        metadata = await self._extract_metadata(document_id)
        dates = await self._extract_dates(document_id)
        cola_clauses = await self._extract_cola_clauses(document_id)
        
        # CRITICAL: Calculate confidence scores based on retrieval relevance
        return ContractAnalysisResult(
            document_id=document_id,
            metadata=metadata,
            dates=dates,
            cola_clauses=cola_clauses,
            processing_time=time.time() - start_time,
            total_pages=self._get_page_count(document_id),
            chunks_processed=self._get_chunk_count(document_id)
        )
    
    async def _extract_metadata(self, document_id: str) -> ContractMetadata:
        # PATTERN: Use hybrid search for better accuracy
        query = "client name party contracting organization"
        
        # GOTCHA: Include filters for document sections
        filter_expr = f"document_id eq '{document_id}' and (section eq 'header' or section eq 'parties')"
        
        results = await self.search_manager.hybrid_search(
            query=query,
            filter=filter_expr,
            top=3
        )
        
        # CRITICAL: Use LLM to extract structured data from search results
        extracted_data = await self._llm_extract_metadata(results)
        
        return ContractMetadata(
            **extracted_data,
            confidence_score=self._calculate_confidence(results),
            source_section=results[0].get('section') if results else None
        )
```

### Integration Points
```yaml
AZURE_SEARCH:
  - endpoint: "Set in .env as AZURE_SEARCH_ENDPOINT"
  - key: "Set in .env as AZURE_SEARCH_KEY"
  - index: "contracts-index"
  - embedding_model: "text-embedding-ada-002"

AZURE_OPENAI:
  - endpoint: "Set in .env as AZURE_OPENAI_ENDPOINT"
  - key: "Set in .env as AZURE_OPENAI_KEY"
  - deployment: "gpt-4o"
  - embedding_deployment: "text-embedding-ada-002"

FILE_STORAGE:
  - upload_path: "uploads/"
  - processed_path: "processed/"
  - max_file_size: "100MB"
  - allowed_extensions: [".pdf"]

FRONTEND_API:
  - base_url: "http://localhost:5000"
  - upload_endpoint: "/api/upload"
  - batch_endpoint: "/api/batch"
  - status_endpoint: "/api/status"
  - results_endpoint: "/api/results"
```

## Validation Loop

### Level 1: Syntax & Style
```bash
# Run these FIRST - fix any errors before proceeding
ruff check src/ --fix                    # Auto-fix what's possible
mypy src/                               # Type checking
black src/                              # Code formatting

# Expected: No errors. If errors, READ the error and fix.
```

### Level 2: Unit Tests
```python
# CREATE comprehensive test suite
def test_pdf_processor_basic():
    """Test basic PDF processing functionality"""
    processor = PDFProcessor()
    result = processor.process_document("examples/sample_contracts/synthetic_contract.pdf")
    assert result['content'] is not None
    assert result['structure']['pages'] > 0
    assert len(result['content']) > 0

def test_azure_search_integration():
    """Test Azure Search indexing and retrieval"""
    search_manager = AzureSearchManager(test_endpoint, test_key, "test-index")
    
    # Test document indexing
    chunks = [{"id": "test-1", "content": "Test contract content", "section": "test"}]
    success = search_manager.index_documents(chunks)
    assert success
    
    # Test search functionality
    results = search_manager.hybrid_search("contract", top=1)
    assert len(results) > 0

def test_contract_extraction():
    """Test end-to-end contract data extraction"""
    extractor = ContractExtractor(mock_search_manager)
    result = extractor.extract_contract_data("test-doc-id")
    
    assert result.metadata.client_name is not None
    assert result.dates.start_date is not None
    assert len(result.cola_clauses) > 0
    assert result.metadata.confidence_score > 0.7

def test_chunking_preservation():
    """Test that semantic chunking preserves cross-references"""
    chunker = ContractChunker()
    document = load_test_document()
    chunks = chunker.chunk_by_sections(document)
    
    # Verify cross-references are preserved
    ref_chunks = [c for c in chunks if c.get('cross_references')]
    assert len(ref_chunks) > 0
    
    # Verify section boundaries are respected
    sections = set(c['section'] for c in chunks)
    assert len(sections) > 1
```

```bash
# Run and iterate until passing:
python -m pytest tests/ -v --cov=src --cov-report=html
# Target: >90% test coverage
```

### Level 3: Integration Test
```bash
# Start the Flask backend
python app.py

# Test single document upload
curl -X POST http://localhost:5000/api/upload \
  -F "file=@examples/sample_contracts/synthetic_contract.pdf" \
  -F "mode=single"

# Expected: {"status": "success", "document_id": "...", "processing_started": true}

# Test batch processing
curl -X POST http://localhost:5000/api/batch \
  -F "files=@examples/sample_contracts/synthetic_contract.pdf" \
  -F "mode=batch"

# Expected: {"status": "success", "batch_id": "...", "documents_queued": 1}

# Test results retrieval
curl -X GET http://localhost:5000/api/results/{document_id}

# Expected: Complete ContractAnalysisResult JSON with all fields populated
```

### Level 4: Frontend Integration
```bash
# Start React frontend
cd frontend && npm run dev

# Test file upload interface
# Expected: Drag-and-drop functionality, progress tracking, results display

# Test batch processing interface
# Expected: Multiple file selection, batch progress, CSV download
```

## Final Validation Checklist
- [ ] All tests pass: `python -m pytest tests/ -v`
- [ ] No linting errors: `ruff check src/`
- [ ] No type errors: `mypy src/`
- [ ] PDF processing works: Process synthetic_contract.pdf successfully
- [ ] Azure Search integration: Index and search contract chunks
- [ ] Data extraction accuracy: >90% field extraction success
- [ ] Cross-references preserved: Definitions linked to usage
- [ ] CSV export functional: Structured output with confidence scores
- [ ] Frontend integration: Both GUI and batch modes working
- [ ] Performance acceptable: <30 seconds for 100-page document
- [ ] Error handling robust: Graceful failure modes
- [ ] Documentation complete: README with setup instructions

---

## Anti-Patterns to Avoid
- ❌ Don't use fixed-size chunking for legal documents - use semantic chunking
- ❌ Don't ignore document structure - contracts have meaningful sections
- ❌ Don't skip confidence scoring - users need to know extraction reliability
- ❌ Don't process entire large documents in memory - use batch processing
- ❌ Don't ignore cross-references - they're critical for legal understanding
- ❌ Don't hardcode search queries - make them configurable
- ❌ Don't skip exhibit processing - they contain important data
- ❌ Don't ignore Azure Search index schema - vector fields need proper configuration

## Confidence Score: 8/10

This PRP provides comprehensive context for implementing a contract analysis system with:
- ✅ Detailed technical specifications and architecture
- ✅ Complete implementation blueprint with pseudocode
- ✅ Extensive research on RAG patterns and PDF processing
- ✅ Clear validation loops and testing strategies
- ✅ Specific examples and patterns from existing codebase
- ✅ Azure Search integration details and gotchas
- ✅ End-to-end workflow from upload to CSV export

The high confidence score reflects the thorough research, clear implementation path, and comprehensive context provided for successful one-pass implementation.