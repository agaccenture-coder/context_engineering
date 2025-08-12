name: "Contract Analysis System v4 - RAG-Powered Document Processing with Azure AI"
description: |

## Purpose
Implementation of a comprehensive contract analysis system using Azure AI services (Document Intelligence, AI Search, OpenAI) with RAG-powered extraction, supporting both solo and batch processing modes with a modern React/Material UI frontend and Flask backend.

## Core Principles
1. **Context is King**: Include ALL necessary documentation, examples, and caveats
2. **Validation Loops**: Provide executable tests/lints the AI can run and fix
3. **Information Dense**: Use keywords and patterns from the codebase
4. **Progressive Success**: Start simple, validate, then enhance
5. **Global rules**: Be sure to follow all rules in CLAUDE.md

---

## Goal
Build a contract analysis system that processes legal contracts (PDFs) to extract structured data including client information, contract metadata, dates, COLA clauses, and financial information using RAG-powered semantic search and LLM extraction.

## Why
- **Business value**: Automate manual contract review process, reducing hours of work to minutes
- **Integration**: Leverages Azure AI services for enterprise-grade document processing
- **Problems solved**: Manual data extraction is error-prone and time-consuming; this system provides consistent, accurate extraction with confidence scoring

## What
A dual-mode contract analysis system featuring:
- **Solo Mode**: Interactive single-document processing with drag-and-drop
- **Batch Mode**: Automated multi-document processing with progress tracking
- **RAG Pipeline**: Intelligent chunking by contract sections with semantic search
- **Structured Extraction**: LLM-powered extraction with confidence scoring
- **Export Capabilities**: CSV/JSON export with source citations

### Success Criteria
- [ ] Process contracts up to 1000+ pages efficiently
- [ ] Extract all required fields with >90% accuracy on test contracts
- [ ] Support batch processing of 10+ documents simultaneously
- [ ] Provide confidence scores and source citations for all extractions
- [ ] Export results to CSV with proper formatting

## All Needed Context

### Documentation & References
```yaml
# MUST READ - Include these in your context window
- url: https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/contract?view=doc-intel-4.0.0
  why: Contract model extraction capabilities and field mapping
  
- url: https://learn.microsoft.com/en-us/python/api/overview/azure/ai-documentintelligence-readme?view=azure-python
  why: Azure Document Intelligence Python SDK usage patterns
  
- url: https://learn.microsoft.com/en-us/azure/search/vector-search-overview
  why: Vector search implementation for RAG retrieval
  
- url: https://learn.microsoft.com/en-us/azure/search/search-get-started-rag
  why: RAG implementation patterns with Azure AI Search
  
- url: https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/structured-outputs
  why: Structured outputs for consistent extraction with GPT-4o
  
- file: examples/BTMF_objectives_analyser-main/BE/app.py
  why: Flask patterns with Azure services, blob storage integration
  
- file: examples/BTMF_objectives_analyser-main/FE/src/App.jsx
  why: React component patterns and Material UI integration
  
- file: examples/contract-analysis-system/backend/src/models/contract_data.py
  why: Pydantic model patterns for contract data structures
  
- doc: https://github.com/Azure/azure-search-vector-samples
  section: Python examples for hybrid search
  critical: Shows proper vector + keyword search implementation
  
- doc: https://mui.com/material-ui/getting-started/
  section: Component demos
  critical: Material UI component usage and theming
```

### Current Codebase tree
```bash
context-engineering-intro/
├── examples/
│   ├── BTMF_objectives_analyser-main/
│   │   ├── BE/
│   │   │   ├── app.py
│   │   │   └── requirements.txt
│   │   └── FE/
│   │       ├── src/
│   │       │   ├── App.jsx
│   │       │   └── components/
│   │       └── package.json
│   ├── contract-analysis-system/
│   └── sample_contracts/
│       └── synthetic_contract.pdf
└── PRPs/
    └── templates/
        └── prp_base.md
```

### Desired Codebase tree with files to be added
```bash
contract-analysis-ai-native/
├── backend/
│   ├── app.py                    # Main Flask application
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example             # Environment variables template
│   ├── src/
│   │   ├── __init__.py
│   │   ├── config.py            # Configuration management
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes.py        # API endpoints
│   │   │   └── validators.py   # Request validation
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── contract_data.py # Pydantic models
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── document_processor.py  # Document Intelligence integration
│   │   │   ├── chunking_service.py    # Intelligent chunking
│   │   │   ├── azure_search.py       # AI Search integration
│   │   │   ├── extractor.py          # LLM extraction with structured outputs
│   │   │   └── batch_processor.py    # Batch processing logic
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── helpers.py       # Utility functions
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_document_processor.py
│   │   ├── test_azure_search.py
│   │   └── test_extractor.py
│   ├── uploads/                 # Temporary upload storage
│   └── processed/              # Processed documents
├── frontend/
│   ├── package.json            # NPM dependencies
│   ├── vite.config.js         # Vite configuration
│   ├── index.html
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx            # Main app component
│   │   ├── App.css
│   │   ├── config.js          # Frontend config
│   │   ├── api/
│   │   │   ├── api.js         # API configuration
│   │   │   └── contractApi.js # Contract API calls
│   │   ├── components/
│   │   │   ├── FileUpload.jsx      # Drag-drop upload
│   │   │   ├── ProcessingStatus.jsx # Progress tracking
│   │   │   ├── ResultsTable.jsx    # Results display
│   │   │   ├── BatchUpload.jsx     # Batch mode UI
│   │   │   └── ExportOptions.jsx   # Export functionality
│   │   └── utils/
│   │       └── helpers.js
│   └── public/
│       └── favicon.ico
└── README.md                   # Project documentation
```

### Known Gotchas & Library Quirks
```python
# CRITICAL: Azure Document Intelligence requires API version 2024-10-21 for latest features
# Example: Document Intelligence file size limit is 500MB for S0 tier, 4MB for F0
# Example: Azure AI Search index must be created before first document upload
# Example: OpenAI structured outputs require pydantic models with proper validation
# Example: Flask CORS must be configured for React frontend communication
# Example: Batch processing requires background task queue (APScheduler or Celery)
# Example: Vector embeddings use text-embedding-ada-002 deployment
# Example: Material UI theming requires proper provider setup
```

## Implementation Blueprint

### Data models and structure

Create the core data models for type safety and validation.

```python
# src/models/contract_data.py
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date

class ContractParty(BaseModel):
    name: str
    role: str
    address: Optional[str] = None

class ContractDates(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    first_cola_date: Optional[date] = None
    subsequent_cola_dates: List[date] = Field(default_factory=list)

class COLAClause(BaseModel):
    has_cola: bool = False
    full_text: Optional[str] = None
    cola_index: Optional[str] = None
    cola_percentages: Optional[dict[str, float]] = None  # year: percentage
    confidence: float = Field(ge=0, le=1)

class ContractAnalysisResult(BaseModel):
    client_name: str
    contract_name: str
    contract_id: Optional[str] = None
    contract_owner: Optional[str] = None
    contract_value: Optional[float] = None
    yearly_values: Optional[dict[str, float]] = None
    dates: ContractDates
    cola_details: COLAClause
    source_citations: dict[str, str]  # field: source_section
    confidence_scores: dict[str, float]  # field: confidence

class ProcessingStatus(BaseModel):
    document_id: str
    filename: str
    status: str  # pending, processing, completed, failed
    progress: int = Field(ge=0, le=100)
    result: Optional[ContractAnalysisResult] = None
    error: Optional[str] = None
```

### List of tasks to be completed in order

```yaml
Task 1: Project Setup and Configuration
  - 1.1 CREATE backend/requirements.txt:
    - 1.1.1 Add Flask==2.3.3, flask-cors==4.0.0
    - 1.1.2 Add azure-ai-documentintelligence==1.0.2
    - 1.1.3 Add azure-search-documents, azure-identity
    - 1.1.4 Add openai>=1.42.0, langchain, pydantic>=2.8.2
    - 1.1.5 Add pandas, python-dotenv, apscheduler
    
  - 1.2 CREATE backend/.env.example:
    - 1.2.1 Add Azure Document Intelligence settings
    - 1.2.2 Add Azure AI Search settings
    - 1.2.3 Add Azure OpenAI settings
    - 1.2.4 Add file processing settings
    
  - 1.3 CREATE frontend/package.json:
    - 1.3.1 Initialize with React 18, Material UI 5
    - 1.3.2 Add axios, react-dropzone
    - 1.3.3 Add vite and development dependencies

Task 2: Backend Core Structure
  - 2.1 CREATE backend/src/config.py:
    - 2.1.1 Load environment variables with python-dotenv
    - 2.1.2 Define configuration classes for each service
    - 2.1.3 Add validation for required settings
    
  - 2.2 CREATE backend/src/models/contract_data.py:
    - 2.2.1 Copy the data models from blueprint above
    - 2.2.2 Add validation methods
    - 2.2.3 Add serialization helpers

Task 3: Azure Services Integration
  - 3.1 CREATE backend/src/services/document_processor.py:
    - 3.1.1 Initialize Document Intelligence client
    - 3.1.2 Implement analyze_contract method using prebuilt-contract
    - 3.1.3 Add PDF validation and size checking
    - 3.1.4 Extract text and initial structure
    
  - 3.2 CREATE backend/src/services/chunking_service.py:
    - 3.2.1 Implement intelligent chunking by contract sections
    - 3.2.2 Identify and tag sections (definitions, terms, schedules)
    - 3.2.3 Maintain cross-reference mappings
    - 3.2.4 Create chunk metadata for retrieval
    
  - 3.3 CREATE backend/src/services/azure_search.py:
    - 3.3.1 Create search index with vector and keyword fields
    - 3.3.2 Implement document embedding using text-embedding-ada-002
    - 3.3.3 Add hybrid search method (vector + keyword)
    - 3.3.4 Implement semantic reranking

Task 4: Extraction Service with RAG
  - 4.1 CREATE backend/src/services/extractor.py:
    - 4.1.1 Implement RAG retrieval for each field
    - 4.1.2 Create structured output schemas with Pydantic
    - 4.1.3 Use GPT-4o with structured outputs for extraction
    - 4.1.4 Add confidence scoring based on retrieval relevance
    - 4.1.5 Implement cross-reference resolution

Task 5: API Layer Implementation
  - 5.1 CREATE backend/src/api/routes.py:
    - 5.1.1 POST /api/upload - single file upload
    - 5.1.2 POST /api/batch-upload - multiple files
    - 5.1.3 GET /api/status/{document_id} - processing status
    - 5.1.4 GET /api/results/{document_id} - get results
    - 5.1.5 POST /api/export - export to CSV/JSON
    - 5.1.6 GET /api/documents - list processed documents
    
  - 5.2 CREATE backend/src/api/validators.py:
    - 5.2.1 Validate file types (PDF only)
    - 5.2.2 Check file size limits
    - 5.2.3 Validate request parameters

Task 6: Batch Processing
  - 6.1 CREATE backend/src/services/batch_processor.py:
    - 6.1.1 Implement async processing with APScheduler
    - 6.1.2 Add job queue management
    - 6.1.3 Track progress for each document
    - 6.1.4 Handle failures gracefully
    
  - 6.2 MODIFY backend/app.py:
    - 6.2.1 Initialize Flask app with CORS
    - 6.2.2 Register blueprints
    - 6.2.3 Start background scheduler
    - 6.2.4 Add error handlers

Task 7: Frontend Foundation
  - 7.1 CREATE frontend/src/App.jsx:
    - 7.1.1 Set up Material UI theme provider
    - 7.1.2 Create app layout with navigation
    - 7.1.3 Add mode switcher (Solo/Batch)
    - 7.1.4 Implement routing for different views
    
  - 7.2 CREATE frontend/src/api/contractApi.js:
    - 7.2.1 Configure axios with base URL
    - 7.2.2 Add upload methods (single/batch)
    - 7.2.3 Add status polling
    - 7.2.4 Add results retrieval

Task 8: Frontend Components
  - 8.1 CREATE frontend/src/components/FileUpload.jsx:
    - 8.1.1 Implement react-dropzone for drag-drop
    - 8.1.2 Add file validation
    - 8.1.3 Show upload progress
    - 8.1.4 Handle upload errors
    
  - 8.2 CREATE frontend/src/components/ProcessingStatus.jsx:
    - 8.2.1 Show processing progress bar
    - 8.2.2 Display current extraction step
    - 8.2.3 Auto-refresh status
    - 8.2.4 Show completion notification
    
  - 8.3 CREATE frontend/src/components/ResultsTable.jsx:
    - 8.3.1 Display extracted data in Material UI DataGrid
    - 8.3.2 Show confidence scores
    - 8.3.3 Highlight low-confidence fields
    - 8.3.4 Add source citation tooltips
    
  - 8.4 CREATE frontend/src/components/BatchUpload.jsx:
    - 8.4.1 Multi-file selection and upload
    - 8.4.2 Show progress for each file
    - 8.4.3 Aggregate status display
    - 8.4.4 Batch actions (retry, cancel)

Task 9: Export and Utils
  - 9.1 CREATE backend/src/utils/helpers.py:
    - 9.1.1 Generate unique document IDs
    - 9.1.2 Create CSV from results
    - 9.1.3 Format dates consistently
    - 9.1.4 Add logging utilities
    
  - 9.2 CREATE frontend/src/components/ExportOptions.jsx:
    - 9.2.1 Export format selection (CSV/JSON)
    - 9.2.2 Field selection for export
    - 9.2.3 Download handling
    - 9.2.4 Batch export support

Task 10: Testing and Documentation
  - 10.1 CREATE backend/tests/test_document_processor.py:
    - 10.1.1 Test PDF validation
    - 10.1.2 Test Document Intelligence integration
    - 10.1.3 Test error handling
    
  - 10.2 CREATE backend/tests/test_extractor.py:
    - 10.2.1 Test field extraction accuracy
    - 10.2.2 Test confidence scoring
    - 10.2.3 Test structured output validation
    
  - 10.3 CREATE README.md:
    - 10.3.1 Project overview and features
    - 10.3.2 Azure service setup instructions
    - 10.3.3 Local development setup
    - 10.3.4 API documentation
    - 10.3.5 Deployment guide
```

### Per task pseudocode

```python
# Task 3.1 - Document Processor
class DocumentProcessor:
    def __init__(self, config):
        # PATTERN: Use DefaultAzureCredential for production
        self.client = DocumentIntelligenceClient(
            endpoint=config.endpoint,
            credential=AzureKeyCredential(config.api_key),
            api_version="2024-10-21"  # CRITICAL: Latest version
        )
    
    async def analyze_contract(self, file_path: str) -> dict:
        # PATTERN: Validate file size before processing
        if os.path.getsize(file_path) > config.max_file_size:
            raise ValueError("File too large")
        
        # GOTCHA: Document Intelligence has 2min timeout
        with open(file_path, "rb") as f:
            poller = self.client.begin_analyze_document(
                "prebuilt-contract",
                AnalyzeDocumentRequest(bytes_source=f.read()),
                features=["OCR_HIGH_RESOLUTION"]  # Better for scanned docs
            )
        
        result = poller.result()
        # PATTERN: Extract and structure initial data
        return self._structure_results(result)

# Task 3.3 - Azure Search Integration
class AzureSearchService:
    def __init__(self, config):
        # PATTERN: Initialize both search and index clients
        self.search_client = SearchClient(
            endpoint=config.endpoint,
            index_name=config.index_name,
            credential=AzureKeyCredential(config.api_key)
        )
        self.index_client = SearchIndexClient(...)
        
    async def create_index_if_not_exists(self):
        # CRITICAL: Define hybrid fields for vector + keyword search
        fields = [
            SimpleField(name="id", type=SearchFieldDataType.String, key=True),
            SearchableField(name="content", type=SearchFieldDataType.String),
            VectorSearchField(name="embedding", type="Collection(Edm.Single)", 
                            dimensions=1536)  # ada-002 dimensions
        ]
        
    async def search_relevant_sections(self, query: str, k: int = 5):
        # PATTERN: Hybrid search with semantic reranking
        vector = await self._generate_embedding(query)
        results = self.search_client.search(
            search_text=query,
            vector_queries=[{
                "vector": vector,
                "fields": "embedding",
                "k": k
            }],
            query_type="semantic",
            semantic_configuration_name="default"
        )
        return results

# Task 4.1 - RAG Extractor
class ContractExtractor:
    def __init__(self, search_service, openai_client):
        self.search = search_service
        self.llm = openai_client
        
    async def extract_contract_data(self, document_id: str) -> ContractAnalysisResult:
        # PATTERN: Extract each field with targeted retrieval
        extraction_prompts = {
            "client_name": "Find the client or customer name in this contract",
            "contract_dates": "Extract start date, end date from this contract",
            "cola_clause": "Find any Cost of Living Adjustment (COLA) clauses"
        }
        
        results = {}
        confidence_scores = {}
        
        for field, prompt in extraction_prompts.items():
            # CRITICAL: Retrieve relevant context first
            context = await self.search.search_relevant_sections(prompt)
            
            # PATTERN: Use structured outputs for consistency
            response = await self.llm.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Extract contract information"},
                    {"role": "user", "content": f"{prompt}\n\nContext:\n{context}"}
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "contract_extraction",
                        "schema": ContractFieldSchema[field].model_json_schema()
                    }
                }
            )
            
            results[field] = response.choices[0].message.content
            # GOTCHA: Calculate confidence based on retrieval score
            confidence_scores[field] = self._calculate_confidence(context)
```

### Integration Points
```yaml
DATABASE:
  - No database required - using Azure AI Search as primary storage
  - Local file system for temporary storage during processing
  
CONFIG:
  - add to: backend/src/config.py
  - pattern: "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT = os.getenv('AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT')"
  
ROUTES:
  - add to: backend/src/api/routes.py  
  - pattern: "bp = Blueprint('contracts', __name__, url_prefix='/api')"
  
FRONTEND:
  - add to: frontend/src/config.js
  - pattern: "export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'"
```

## Validation Loop

### Level 1: Syntax & Style
```bash
# Backend - Run these FIRST
cd backend
python -m pip install -r requirements.txt
python -m black src/         # Format code
python -m flake8 src/       # Linting
python -m mypy src/         # Type checking

# Frontend
cd frontend
npm install
npm run lint                # ESLint
npm run build              # Build validation
```

### Level 2: Unit Tests
```python
# CREATE test_document_processor.py
def test_pdf_validation():
    """Validates PDF files correctly"""
    processor = DocumentProcessor(test_config)
    # Valid PDF
    assert processor.validate_pdf("valid.pdf") == True
    # Invalid file type
    with pytest.raises(ValueError):
        processor.validate_pdf("document.docx")

def test_azure_search_integration():
    """Tests search index creation and retrieval"""
    search = AzureSearchService(test_config)
    await search.create_index_if_not_exists()
    # Verify index exists
    assert search.index_exists() == True

def test_extraction_with_mocked_services():
    """Tests extraction logic with mocked Azure services"""
    mock_search = Mock()
    mock_search.search_relevant_sections.return_value = ["Contract between ABC Corp..."]
    
    extractor = ContractExtractor(mock_search, mock_llm)
    result = await extractor.extract_contract_data("test-doc")
    assert result.client_name == "ABC Corp"
    assert result.confidence_scores["client_name"] > 0.8
```

```bash
# Run tests
cd backend
python -m pytest tests/ -v --cov=src
# Expected: All tests pass with >80% coverage
```

### Level 3: Integration Test
```bash
# Start backend
cd backend
python app.py

# Start frontend
cd frontend
npm run dev

# Test the full flow
curl -X POST http://localhost:5000/api/upload \
  -H "Content-Type: multipart/form-data" \
  -F "file=@../examples/sample_contracts/synthetic_contract.pdf"

# Expected: {"document_id": "xxx", "status": "processing"}

# Check status
curl http://localhost:5000/api/status/xxx
# Expected: {"status": "completed", "result": {...}}
```

## Final Validation Checklist
- [ ] All Python tests pass: `python -m pytest tests/ -v`
- [ ] No linting errors: `python -m black src/ && python -m flake8 src/`
- [ ] No type errors: `python -m mypy src/`
- [ ] Frontend builds: `npm run build`
- [ ] API endpoints respond correctly
- [ ] File upload works with drag-and-drop
- [ ] Batch processing handles 5+ files
- [ ] Export generates valid CSV
- [ ] Azure services properly configured
- [ ] Error messages are user-friendly

---

## Anti-Patterns to Avoid
- ❌ Don't hardcode Azure credentials - use environment variables
- ❌ Don't process files larger than tier limits without chunking
- ❌ Don't skip confidence scoring - users need transparency
- ❌ Don't use synchronous processing for batch mode
- ❌ Don't ignore Azure rate limits - implement retry logic
- ❌ Don't mix contract sections in chunks - maintain semantic boundaries

## Confidence Score: 9/10

This PRP provides comprehensive context for implementing a contract analysis system with:
- Clear architectural patterns from existing examples
- Detailed Azure service integration documentation
- Structured task breakdown with dependencies
- Executable validation steps
- Known gotchas and solutions

The only point deducted is for potential Azure service configuration complexity that may require user intervention for initial setup.