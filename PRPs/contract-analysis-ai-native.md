name: "Contract Analysis System - AI-Native Document Intelligence PRP"
description: |

## Purpose
Implementation of a next-generation contract analysis system leveraging Azure Document Intelligence's native contract model and Layout API for superior document understanding, combined with LangChain orchestration and Azure AI Search hybrid retrieval.

## Core Principles
1. **Context is King**: Include ALL necessary documentation, examples, and caveats
2. **Validation Loops**: Provide executable tests/lints the AI can run and fix
3. **Information Dense**: Use keywords and patterns from the codebase
4. **Progressive Success**: Start simple, validate, then enhance
5. **Global rules**: Be sure to follow all rules in CLAUDE.md

---

## Goal
Build an AI-native contract analysis system that uses Azure Document Intelligence's pre-built contract model and Layout API for intelligent document processing, with markdown-based semantic chunking, LangChain orchestration, and Azure AI Search hybrid retrieval to deliver superior accuracy and performance compared to traditional PDF parsing approaches.

## Why
- **Business value**: Leverage Microsoft's pre-trained AI models for better contract understanding without custom training
- **User impact**: Achieve >95% accuracy on contract field extraction with built-in confidence scoring
- **Integration**: Native Azure ecosystem integration for enterprise scalability
- **Problems solved**: Handles multi-modal content (text, tables, images), complex layouts, and cross-language contracts

## What
A Flask-based backend with React frontend that:
- Uses Azure Document Intelligence's pre-built contract model for specialized extraction
- Implements Layout API with markdown output for semantic chunking
- Orchestrates processing with LangChain for flexible pipeline management
- Provides hybrid search (vector + keyword) via Azure AI Search
- Supports multi-modal analysis including figure understanding
- Delivers both GUI and batch processing with real-time progress tracking

### Success Criteria
- [ ] Process synthetic_contract.pdf using Document Intelligence contract model
- [ ] Extract all fields with >95% accuracy using native AI capabilities
- [ ] Implement semantic chunking via markdown headers
- [ ] Enable hybrid search with RRF ranking
- [ ] Support multi-modal content extraction (tables, images, formulas)
- [ ] Generate CSV/JSON exports with confidence scores and source citations

## All Needed Context

### Documentation & References
```yaml
# MUST READ - Include these in your context window
- url: https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/contract
  why: Pre-built contract model API reference and field mappings
  
- url: https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout?view=doc-intel-4.0.0
  why: Layout API for markdown output and semantic structure
  
- url: https://python.langchain.com/docs/integrations/document_loaders/azure_document_intelligence/
  why: LangChain AzureAIDocumentIntelligenceLoader implementation
  
- url: https://learn.microsoft.com/en-us/azure/search/hybrid-search-how-to-query
  why: Hybrid search implementation with RRF ranking
  
- url: https://github.com/Azure-Samples/document-intelligence-code-samples
  why: Official Azure Document Intelligence Python samples
  
- url: https://medium.com/@nachiketlanjewar/optimizing-document-ingestion-and-retrieval-with-azure-document-intelligence-ai-search-and-durable-e273435a6e5f
  why: Real-world RAG implementation pattern with Document Intelligence
  
- file: examples/BTMF_objectives_analyser-main/BE/app.py
  why: Flask backend patterns, Azure integration reference
  
- file: examples/BTMF_objectives_analyser-main/FE/src/App.jsx
  why: React frontend patterns, API integration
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
    ├── contract-analysis-system.md  # Existing PRP (different approach)
    └── templates/
        └── prp_base.md
```

### Desired Codebase tree with files to be added
```bash
context-engineering-intro/
├── contract-analysis-ai-native/
│   ├── backend/
│   │   ├── app.py                    # Main Flask application
│   │   ├── requirements.txt          # Python dependencies
│   │   ├── .env.example             # Environment variables template
│   │   ├── src/
│   │   │   ├── __init__.py
│   │   │   ├── config.py            # Configuration management
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── contract_schema.py # Pydantic models for DI fields
│   │   │   │   └── extraction_models.py # Response models
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── document_intelligence.py # Azure DI integration
│   │   │   │   ├── langchain_processor.py  # LangChain orchestration
│   │   │   │   ├── semantic_chunker.py     # Markdown-based chunking
│   │   │   │   ├── azure_search_hybrid.py  # Hybrid search implementation
│   │   │   │   └── multi_modal_analyzer.py # Image/table analysis
│   │   │   ├── api/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── routes.py         # API endpoints
│   │   │   │   └── websocket.py      # Real-time progress updates
│   │   │   └── utils/
│   │   │       ├── __init__.py
│   │   │       ├── confidence_scorer.py # Confidence calculation
│   │   │       └── export_formatter.py  # CSV/JSON formatting
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── test_document_intelligence.py
│   │       ├── test_langchain_processor.py
│   │       ├── test_hybrid_search.py
│   │       └── fixtures/
│   │           └── mock_contracts.py
│   ├── frontend/
│   │   ├── package.json
│   │   ├── vite.config.js
│   │   ├── index.html
│   │   └── src/
│   │       ├── App.jsx              # Main React component
│   │       ├── App.css
│   │       ├── main.jsx
│   │       ├── components/
│   │       │   ├── ContractUploader.jsx  # Drag-drop with preview
│   │       │   ├── BatchManager.jsx      # Batch processing UI
│   │       │   ├── ResultsDashboard.jsx  # Interactive results
│   │       │   ├── ConfidenceIndicator.jsx # Visual confidence
│   │       │   └── ProgressWebSocket.jsx # Real-time updates
│   │       ├── hooks/
│   │       │   └── useWebSocket.js   # WebSocket connection
│   │       └── api/
│   │           └── client.js         # API client with retry
│   └── README.md                     # Comprehensive documentation
```

### Known Gotchas & Library Quirks
```python
# CRITICAL: Azure Document Intelligence API versions
# Use 2024-11-30 (GA) for production, 2024-02-29-preview for markdown features
# api_version="2024-11-30" for stable features
# api_version="2024-02-29-preview" for markdown output

# GOTCHA: LangChain Document Intelligence loader defaults
# Default output is markdown format - perfect for semantic chunking
# Use mode="page" for page-by-page processing of large documents

# CRITICAL: Azure AI Search field naming
# Vector fields must be Collection(Edm.Single) with specific dimensions
# Field names are case-sensitive and immutable after index creation

# GOTCHA: Document Intelligence contract model limitations
# Currently supports English-language contracts only
# For multi-language, use Layout model with custom prompts

# CRITICAL: Hybrid search configuration
# Must set both "k" (vector results) and "maxTextRecallSize" (keyword results)
# For semantic ranking, k + maxTextRecallSize should be >= 50

# GOTCHA: WebSocket connections with Flask
# Use Flask-SocketIO for production WebSocket support
# Regular Flask dev server doesn't support WebSockets properly

# CRITICAL: Rate limiting and costs
# Document Intelligence: 15 requests per second limit
# Implement exponential backoff for batch processing
# High-resolution OCR increases processing time and cost
```

## Implementation Blueprint

### Data models and structure
```python
# Contract schema matching Document Intelligence output
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum

class ConfidenceLevel(str, Enum):
    """Confidence level categories"""
    HIGH = "high"       # > 0.9
    MEDIUM = "medium"   # 0.7 - 0.9
    LOW = "low"         # < 0.7

class DocumentIntelligenceField(BaseModel):
    """Base field from Document Intelligence"""
    content: Optional[str] = None
    confidence: float = Field(ge=0, le=1)
    bounding_box: Optional[List[float]] = None
    page_number: Optional[int] = None
    
    @property
    def confidence_level(self) -> ConfidenceLevel:
        if self.confidence > 0.9:
            return ConfidenceLevel.HIGH
        elif self.confidence > 0.7:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW

class ContractParty(BaseModel):
    """Contract party information"""
    role: Literal["party1", "party2", "buyer", "seller", "vendor", "customer"]
    name: Optional[DocumentIntelligenceField] = None
    address: Optional[DocumentIntelligenceField] = None

class ContractDocument(BaseModel):
    """Document Intelligence contract model output"""
    contract_id: Optional[DocumentIntelligenceField] = None
    contract_title: Optional[DocumentIntelligenceField] = None
    parties: List[ContractParty] = []
    execution_date: Optional[DocumentIntelligenceField] = None
    effective_date: Optional[DocumentIntelligenceField] = None
    expiration_date: Optional[DocumentIntelligenceField] = None
    contract_value: Optional[DocumentIntelligenceField] = None
    jurisdiction: Optional[DocumentIntelligenceField] = None
    
    # Custom fields extracted via Layout + LLM
    cola_clauses: List[Dict[str, Any]] = []
    payment_terms: Optional[Dict[str, Any]] = None
    
    # Metadata
    total_pages: int
    processing_time: float
    api_version: str
    model_used: Literal["prebuilt-contract", "prebuilt-layout"]

class SemanticChunk(BaseModel):
    """Semantic chunk for vector storage"""
    chunk_id: str
    document_id: str
    content: str
    section_headers: List[str]  # Hierarchy of headers
    chunk_type: Literal["text", "table", "list", "image_description"]
    page_numbers: List[int]
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None
    
class HybridSearchResult(BaseModel):
    """Search result from Azure AI Search"""
    document_id: str
    chunk_id: str
    content: str
    vector_score: float
    keyword_score: float
    hybrid_score: float  # RRF combined score
    highlights: List[str]
    section_context: List[str]
```

### List of tasks to be completed to fulfill the PRP in order

```yaml
Task 1: Project Setup and Configuration
CREATE contract-analysis-ai-native/ directory structure:
  - Initialize Flask backend with proper structure
  - Setup requirements.txt with specific versions:
    azure-ai-documentintelligence==1.0.0b3
    langchain==0.2.16
    langchain-community==0.2.16
    azure-search-documents==11.4.0
    flask==3.0.0
    flask-socketio==5.3.6
    pydantic==2.5.3
  - Create comprehensive .env.example with all Azure configurations

Task 2: Document Intelligence Service Implementation
CREATE src/services/document_intelligence.py:
  - IMPLEMENT DocumentIntelligenceClient initialization
  - ADD contract model analysis method
  - ADD layout model with markdown output
  - INCLUDE retry logic with exponential backoff
  - ADD progress callback for real-time updates

Task 3: LangChain Orchestration Layer
CREATE src/services/langchain_processor.py:
  - IMPLEMENT AzureAIDocumentIntelligenceLoader wrapper
  - ADD dynamic model selection (contract vs layout)
  - CREATE processing pipeline with error handling
  - INTEGRATE progress tracking via callbacks
  - ADD caching for processed documents

Task 4: Semantic Chunking Service
CREATE src/services/semantic_chunker.py:
  - IMPLEMENT MarkdownHeaderTextSplitter configuration
  - ADD contract-specific header hierarchy
  - CREATE table/image extraction logic
  - PRESERVE cross-references and definitions
  - ADD chunk metadata enrichment

Task 5: Azure AI Search Hybrid Implementation
CREATE src/services/azure_search_hybrid.py:
  - DESIGN index schema with vector and keyword fields
  - IMPLEMENT index creation with proper field types
  - ADD document embedding generation
  - CREATE hybrid search with RRF ranking
  - INCLUDE semantic ranking configuration

Task 6: Multi-Modal Analysis Service
CREATE src/services/multi_modal_analyzer.py:
  - IMPLEMENT table extraction and structuring
  - ADD image/figure analysis with GPT-4V
  - CREATE formula recognition handling
  - ADD barcode/QR code detection
  - INTEGRATE results into main extraction

Task 7: Contract-Specific Data Models
CREATE src/models/contract_schema.py:
  - IMPLEMENT comprehensive Pydantic models
  - ADD validation for Document Intelligence fields
  - CREATE confidence score calculations
  - ADD export serialization methods

Task 8: API Layer with WebSocket Support
CREATE src/api/routes.py and websocket.py:
  - IMPLEMENT file upload endpoints
  - ADD batch processing with queue
  - CREATE WebSocket for progress updates
  - ADD search and retrieval endpoints
  - INCLUDE export endpoints (CSV/JSON)

Task 9: Confidence Scoring System
CREATE src/utils/confidence_scorer.py:
  - IMPLEMENT multi-level confidence calculation
  - ADD field-specific confidence thresholds
  - CREATE overall document confidence
  - ADD confidence visualization helpers

Task 10: Frontend Implementation
CREATE frontend components:
  - IMPLEMENT ContractUploader with file preview
  - ADD real-time progress via WebSocket
  - CREATE interactive results dashboard
  - ADD confidence indicators
  - IMPLEMENT export functionality

Task 11: Testing Suite
CREATE comprehensive tests:
  - MOCK Document Intelligence responses
  - TEST LangChain pipeline integration
  - VALIDATE hybrid search functionality
  - ADD end-to-end integration tests
  - INCLUDE performance benchmarks

Task 12: Documentation and Deployment
CREATE deployment artifacts:
  - WRITE comprehensive README
  - ADD API documentation with examples
  - CREATE deployment guide
  - INCLUDE troubleshooting section
  - ADD performance tuning guide
```

### Per task pseudocode for critical components

```python
# Task 2: Document Intelligence Service
class DocumentIntelligenceService:
    def __init__(self, endpoint: str, key: str, api_version: str = "2024-11-30"):
        self.client = DocumentIntelligenceClient(
            endpoint=endpoint,
            credential=AzureKeyCredential(key),
            api_version=api_version
        )
        self.api_version = api_version
    
    async def analyze_contract(self, file_path: str, progress_callback=None) -> ContractDocument:
        # PATTERN: Use contract model for specialized extraction
        try:
            with open(file_path, "rb") as f:
                poller = self.client.begin_analyze_document(
                    model_id="prebuilt-contract",
                    document=f,
                    features=[AnalysisFeature.OCR_HIGH_RESOLUTION]  # Better accuracy
                )
            
            # CRITICAL: Track progress for real-time updates
            while not poller.done():
                if progress_callback:
                    progress_callback(poller.status())
                await asyncio.sleep(1)
            
            result = poller.result()
            
            # GOTCHA: Contract model returns specific field structure
            contract_data = self._parse_contract_result(result)
            
            # PATTERN: Fallback to layout model for missing fields
            if self._needs_additional_extraction(contract_data):
                additional_data = await self._extract_with_layout(file_path)
                contract_data = self._merge_results(contract_data, additional_data)
            
            return contract_data
            
        except Exception as e:
            logger.error(f"Document Intelligence error: {str(e)}")
            # PATTERN: Graceful degradation to layout model
            return await self._fallback_to_layout(file_path)
    
    async def extract_with_layout_markdown(self, file_path: str) -> str:
        # CRITICAL: Use preview API for markdown output
        preview_client = DocumentIntelligenceClient(
            endpoint=self.endpoint,
            credential=AzureKeyCredential(self.key),
            api_version="2024-02-29-preview"  # Required for markdown
        )
        
        with open(file_path, "rb") as f:
            poller = preview_client.begin_analyze_document(
                model_id="prebuilt-layout",
                document=f,
                output_content_format=ContentFormat.MARKDOWN  # Key parameter
            )
        
        result = poller.result()
        return result.content  # Returns markdown string

# Task 3: LangChain Orchestration
class LangChainProcessor:
    def __init__(self, di_service: DocumentIntelligenceService, search_service: AzureSearchHybrid):
        self.di_service = di_service
        self.search_service = search_service
        self.embeddings = AzureOpenAIEmbeddings(
            deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
            chunk_size=16  # Batch embedding for efficiency
        )
    
    async def process_contract_with_rag(self, file_path: str) -> Dict[str, Any]:
        # PATTERN: Use LangChain loader for flexibility
        loader = AzureAIDocumentIntelligenceLoader(
            file_path=file_path,
            api_endpoint=os.getenv("AZURE_DI_ENDPOINT"),
            api_key=os.getenv("AZURE_DI_KEY"),
            api_model="prebuilt-layout",
            mode="single"  # Get full document as markdown
        )
        
        # CRITICAL: Load and chunk semantically
        docs = loader.load()
        markdown_content = docs[0].page_content
        
        # PATTERN: Semantic chunking with contract-specific headers
        chunks = self._semantic_chunk_contract(markdown_content)
        
        # GOTCHA: Embed in batches to avoid rate limits
        embedded_chunks = await self._embed_chunks_batch(chunks)
        
        # PATTERN: Index for hybrid search
        await self.search_service.index_chunks(embedded_chunks)
        
        # CRITICAL: Extract fields using RAG
        extraction_results = await self._extract_fields_with_rag(
            document_id=docs[0].metadata['document_id'],
            contract_fields=CONTRACT_FIELD_PROMPTS
        )
        
        return extraction_results
    
    def _semantic_chunk_contract(self, markdown: str) -> List[SemanticChunk]:
        # PATTERN: Contract-specific header hierarchy
        headers_to_split_on = [
            ("#", "Section"),
            ("##", "Subsection"),
            ("###", "Clause"),
            ("####", "Subclause")
        ]
        
        splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on,
            strip_headers=False  # Keep headers for context
        )
        
        splits = splitter.split_text(markdown)
        
        # CRITICAL: Enrich chunks with metadata
        chunks = []
        for i, split in enumerate(splits):
            chunk = SemanticChunk(
                chunk_id=f"{document_id}_{i}",
                document_id=document_id,
                content=split.page_content,
                section_headers=split.metadata.get('headers', []),
                chunk_type=self._identify_chunk_type(split.page_content),
                page_numbers=self._extract_page_numbers(split.page_content),
                metadata=split.metadata
            )
            chunks.append(chunk)
        
        return chunks

# Task 5: Azure AI Search Hybrid Implementation
class AzureSearchHybrid:
    def __init__(self, endpoint: str, key: str, index_name: str):
        self.search_client = SearchClient(endpoint, index_name, AzureKeyCredential(key))
        self.index_client = SearchIndexClient(endpoint, AzureKeyCredential(key))
        self.index_name = index_name
        
    async def create_contract_index(self):
        # CRITICAL: Define schema for hybrid search
        fields = [
            SearchField(
                name="chunk_id",
                type=SearchFieldDataType.String,
                key=True
            ),
            SearchField(
                name="document_id",
                type=SearchFieldDataType.String,
                filterable=True
            ),
            SearchField(
                name="content",
                type=SearchFieldDataType.String,
                searchable=True,  # For keyword search
                analyzer_name="en.lucene"
            ),
            SearchField(
                name="content_vector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                vector_search_dimensions=1536,  # OpenAI embedding size
                vector_search_profile_name="vector-profile"
            ),
            SearchField(
                name="section_headers",
                type=SearchFieldDataType.Collection(SearchFieldDataType.String),
                filterable=True
            ),
            SearchField(
                name="chunk_type",
                type=SearchFieldDataType.String,
                filterable=True,
                facetable=True
            ),
            SearchField(
                name="page_numbers",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Int32),
                filterable=True
            )
        ]
        
        # PATTERN: Configure vector search
        vector_search = VectorSearch(
            algorithms=[
                HnswAlgorithmConfiguration(
                    name="hnsw-config",
                    parameters=HnswParameters(
                        m=4,
                        ef_construction=400,
                        ef_search=500,
                        metric="cosine"
                    )
                )
            ],
            profiles=[
                VectorSearchProfile(
                    name="vector-profile",
                    algorithm_configuration_name="hnsw-config"
                )
            ]
        )
        
        # GOTCHA: Semantic configuration for ranking
        semantic_config = SemanticConfiguration(
            name="semantic-config",
            prioritized_fields=SemanticPrioritizedFields(
                title_field=None,
                content_fields=[SemanticField(field_name="content")],
                keywords_fields=[SemanticField(field_name="section_headers")]
            )
        )
        
        index = SearchIndex(
            name=self.index_name,
            fields=fields,
            vector_search=vector_search,
            semantic_search=SemanticSearch(configurations=[semantic_config])
        )
        
        await self.index_client.create_or_update_index(index)
    
    async def hybrid_search(
        self,
        query: str,
        query_vector: List[float],
        document_id: Optional[str] = None,
        top: int = 10
    ) -> List[HybridSearchResult]:
        # PATTERN: Combine vector and keyword queries
        vector_query = VectorizedQuery(
            vector=query_vector,
            k_nearest_neighbors=50,  # Get more for RRF
            fields="content_vector"
        )
        
        # CRITICAL: Configure for optimal hybrid results
        search_options = {
            "search_text": query,  # Keyword search
            "vector_queries": [vector_query],  # Vector search
            "select": ["chunk_id", "document_id", "content", "section_headers"],
            "top": top,
            "query_type": QueryType.SEMANTIC,  # Enable semantic ranking
            "semantic_configuration_name": "semantic-config"
        }
        
        # GOTCHA: Add document filter if specified
        if document_id:
            search_options["filter"] = f"document_id eq '{document_id}'"
        
        results = self.search_client.search(**search_options)
        
        # PATTERN: Process and score results
        hybrid_results = []
        for result in results:
            hybrid_results.append(HybridSearchResult(
                document_id=result["document_id"],
                chunk_id=result["chunk_id"],
                content=result["content"],
                vector_score=result.get("@search.score", 0),
                keyword_score=result.get("@search.reranker_score", 0),
                hybrid_score=self._calculate_rrf_score(result),
                highlights=result.get("@search.highlights", {}).get("content", []),
                section_context=result.get("section_headers", [])
            ))
        
        return sorted(hybrid_results, key=lambda x: x.hybrid_score, reverse=True)

# Task 6: Multi-Modal Analysis
class MultiModalAnalyzer:
    def __init__(self, openai_client: AzureOpenAI):
        self.openai_client = openai_client
        
    async def analyze_contract_figures(self, document_result: AnalyzeResult) -> List[Dict[str, Any]]:
        # PATTERN: Extract and analyze figures/images
        analyzed_figures = []
        
        for page in document_result.pages:
            if not page.figures:
                continue
                
            for figure in page.figures:
                # CRITICAL: Get figure image data
                figure_image = self._extract_figure_image(figure, page)
                
                # PATTERN: Use GPT-4V for understanding
                analysis = await self._analyze_with_gpt4v(
                    image=figure_image,
                    caption=figure.caption.content if figure.caption else None,
                    context="contract document figure"
                )
                
                analyzed_figures.append({
                    "page_number": page.page_number,
                    "figure_id": figure.id,
                    "caption": figure.caption.content if figure.caption else None,
                    "analysis": analysis,
                    "confidence": figure.confidence
                })
        
        return analyzed_figures
    
    async def extract_tables_structured(self, document_result: AnalyzeResult) -> List[Dict[str, Any]]:
        # PATTERN: Convert tables to structured format
        structured_tables = []
        
        for table in document_result.tables:
            # GOTCHA: Tables may span multiple pages
            df = self._table_to_dataframe(table)
            
            # CRITICAL: Identify table type
            table_type = self._classify_table_content(df)
            
            structured_tables.append({
                "table_id": table.id,
                "table_type": table_type,
                "row_count": table.row_count,
                "column_count": table.column_count,
                "data": df.to_dict('records'),
                "spans_pages": len(set(cell.page_number for cell in table.cells)) > 1,
                "confidence": min(cell.confidence for cell in table.cells)
            })
        
        return structured_tables
```

### Integration Points
```yaml
AZURE_DOCUMENT_INTELLIGENCE:
  - endpoint: "https://<resource-name>.cognitiveservices.azure.com/"
  - key: "Set in .env as AZURE_DI_KEY"
  - api_version: "2024-11-30"  # GA version
  - preview_api_version: "2024-02-29-preview"  # For markdown
  - models:
    - contract: "prebuilt-contract"
    - layout: "prebuilt-layout"
  - features:
    - ocr_high_resolution: true
    - formulas: true
    - barcodes: true

AZURE_OPENAI:
  - endpoint: "https://<resource-name>.openai.azure.com/"
  - key: "Set in .env as AZURE_OPENAI_KEY"
  - deployments:
    - embedding: "text-embedding-ada-002"
    - chat: "gpt-4o"
    - vision: "gpt-4-vision"
  - api_version: "2024-02-01"

AZURE_AI_SEARCH:
  - endpoint: "https://<resource-name>.search.windows.net"
  - key: "Set in .env as AZURE_SEARCH_KEY"
  - index: "contracts-hybrid-index"
  - api_version: "2024-05-01-preview"
  - features:
    - vector_search: true
    - semantic_ranking: true
    - hybrid_scoring: "RRF"

LANGCHAIN_CONFIGURATION:
  - document_loader: "AzureAIDocumentIntelligenceLoader"
  - text_splitter: "MarkdownHeaderTextSplitter"
  - embeddings: "AzureOpenAIEmbeddings"
  - vector_store: "AzureSearch"
  - llm: "AzureChatOpenAI"

WEBSOCKET_CONFIGURATION:
  - library: "flask-socketio"
  - transport: ["websocket", "polling"]
  - cors_allowed_origins: "*"
  - namespace: "/progress"
```

## Validation Loop

### Level 1: Syntax & Style
```bash
# Run these FIRST - fix any errors before proceeding
cd contract-analysis-ai-native/backend
ruff check src/ --fix                    # Auto-fix what's possible
mypy src/ --strict                      # Strict type checking
black src/ --line-length 100            # Code formatting

# Expected: No errors. If errors, READ the error and fix.
```

### Level 2: Unit Tests
```python
# CREATE comprehensive test suite with mocked Azure services
import pytest
from unittest.mock import Mock, patch
from azure.ai.documentintelligence import DocumentIntelligenceClient

@pytest.fixture
def mock_di_client():
    """Mock Document Intelligence client"""
    with patch('azure.ai.documentintelligence.DocumentIntelligenceClient') as mock:
        client = Mock()
        # Mock contract analysis result
        contract_result = Mock()
        contract_result.documents = [{
            "fields": {
                "ContractId": {"content": "CTR-2024-001", "confidence": 0.95},
                "Parties": [
                    {"role": "buyer", "name": {"content": "ACME Corp", "confidence": 0.92}}
                ],
                "ExecutionDate": {"content": "2024-01-15", "confidence": 0.89}
            }
        }]
        client.begin_analyze_document.return_value.result.return_value = contract_result
        mock.return_value = client
        yield client

def test_document_intelligence_contract_extraction(mock_di_client):
    """Test contract model extraction"""
    service = DocumentIntelligenceService("endpoint", "key")
    result = service.analyze_contract("test.pdf")
    
    assert result.contract_id.content == "CTR-2024-001"
    assert result.contract_id.confidence > 0.9
    assert len(result.parties) > 0
    assert result.parties[0].name.content == "ACME Corp"

def test_langchain_markdown_chunking():
    """Test semantic chunking of contracts"""
    markdown = """# CONTRACT AGREEMENT
## 1. PARTIES
This agreement is between ACME Corp ("Buyer") and XYZ Ltd ("Seller").

## 2. TERMS AND CONDITIONS
### 2.1 Payment Terms
Payment shall be made within 30 days.

### 2.2 COLA Clause
Annual adjustment based on CPI increase."""
    
    processor = LangChainProcessor(None, None)
    chunks = processor._semantic_chunk_contract(markdown)
    
    assert len(chunks) >= 3
    assert any("PARTIES" in chunk.section_headers for chunk in chunks)
    assert any("COLA" in chunk.content for chunk in chunks)

def test_hybrid_search_integration():
    """Test hybrid search with RRF ranking"""
    search = AzureSearchHybrid("endpoint", "key", "test-index")
    
    # Mock search results
    mock_results = [
        {"chunk_id": "1", "content": "COLA adjustment 3%", "@search.score": 0.85},
        {"chunk_id": "2", "content": "Annual price increase", "@search.score": 0.75}
    ]
    
    with patch.object(search.search_client, 'search', return_value=mock_results):
        results = search.hybrid_search("COLA clause", [0.1] * 1536)
        
        assert len(results) == 2
        assert results[0].content == "COLA adjustment 3%"
        assert results[0].hybrid_score > results[1].hybrid_score

def test_confidence_scoring():
    """Test multi-level confidence calculation"""
    scorer = ConfidenceScorer()
    
    fields = [
        DocumentIntelligenceField(content="ACME", confidence=0.95),
        DocumentIntelligenceField(content="2024-01-01", confidence=0.82),
        DocumentIntelligenceField(content="$100,000", confidence=0.78)
    ]
    
    overall_confidence = scorer.calculate_overall_confidence(fields)
    assert 0.8 < overall_confidence < 0.9
    
    confidence_level = scorer.get_confidence_level(overall_confidence)
    assert confidence_level == ConfidenceLevel.MEDIUM

@pytest.mark.asyncio
async def test_end_to_end_processing():
    """Test complete processing pipeline"""
    # This test validates the entire flow
    with patch('azure.ai.documentintelligence.DocumentIntelligenceClient'):
        processor = create_test_processor()
        result = await processor.process_contract("synthetic_contract.pdf")
        
        assert result['status'] == 'success'
        assert 'contract_data' in result
        assert 'chunks_indexed' in result
        assert result['confidence_score'] > 0.7
```

```bash
# Run and iterate until passing:
python -m pytest tests/ -v --cov=src --cov-report=html
# Target: >95% test coverage
```

### Level 3: Integration Test
```bash
# Start the Flask backend with WebSocket support
python app.py

# Test contract upload with Document Intelligence
curl -X POST http://localhost:5000/api/upload/contract \
  -F "file=@examples/sample_contracts/synthetic_contract.pdf" \
  -F "mode=contract"

# Expected: {"status": "processing", "document_id": "...", "websocket_channel": "..."}

# Test layout processing for complex documents
curl -X POST http://localhost:5000/api/upload/layout \
  -F "file=@examples/sample_contracts/synthetic_contract.pdf" \
  -F "extract_images=true" \
  -F "extract_formulas=true"

# Test hybrid search
curl -X POST http://localhost:5000/api/search/hybrid \
  -H "Content-Type: application/json" \
  -d '{
    "query": "COLA adjustment clause",
    "document_id": "...",
    "top": 5,
    "include_semantic_ranking": true
  }'

# Expected: Hybrid search results with confidence scores
```

### Level 4: WebSocket Integration Test
```javascript
// Test real-time progress updates
const socket = io('http://localhost:5000/progress');

socket.on('connect', () => {
    console.log('Connected to progress updates');
    socket.emit('track_document', { document_id: 'test-doc-123' });
});

socket.on('processing_progress', (data) => {
    console.log(`Progress: ${data.stage} - ${data.percentage}%`);
    // Expected stages: uploading, analyzing, chunking, indexing, extracting, complete
});

socket.on('processing_complete', (data) => {
    console.log('Processing complete:', data.results);
});
```

### Level 5: Performance Validation
```bash
# Load test with multiple documents
python tests/load_test.py --documents 10 --concurrent 3

# Expected benchmarks:
# - Single document (50 pages): < 30 seconds
# - Batch of 10 documents: < 5 minutes
# - Memory usage: < 2GB peak
# - API rate limits respected
```

## Final Validation Checklist
- [ ] All tests pass: `python -m pytest tests/ -v`
- [ ] No linting errors: `ruff check src/`
- [ ] No type errors: `mypy src/ --strict`
- [ ] Document Intelligence integration: Contract and Layout models working
- [ ] LangChain pipeline: Markdown chunking successful
- [ ] Hybrid search functional: Vector + keyword with RRF ranking
- [ ] WebSocket updates: Real-time progress tracking
- [ ] Multi-modal extraction: Tables, images, formulas processed
- [ ] Confidence scoring: All fields have accurate confidence
- [ ] Export functionality: CSV/JSON with proper formatting
- [ ] Performance targets met: <30s for 50-page document
- [ ] Error handling robust: Graceful fallbacks implemented
- [ ] Documentation complete: README with examples

---

## Anti-Patterns to Avoid
- ❌ Don't use local PDF libraries when Document Intelligence is available
- ❌ Don't skip the contract model - it's specifically trained for contracts
- ❌ Don't use only vector or only keyword search - hybrid is superior
- ❌ Don't chunk by fixed size - use semantic markdown headers
- ❌ Don't ignore confidence scores - they indicate extraction reliability
- ❌ Don't process images as text - use multi-modal analysis
- ❌ Don't use synchronous processing - leverage async/await
- ❌ Don't forget rate limiting - Document Intelligence has quotas
- ❌ Don't store embeddings locally - use Azure AI Search
- ❌ Don't skip WebSocket for long operations - users need feedback

## Confidence Score: 9/10

This PRP provides comprehensive context for implementing an AI-native contract analysis system:
- ✅ Leverages Azure Document Intelligence's specialized contract model
- ✅ Uses modern markdown-based semantic chunking
- ✅ Implements hybrid search with enterprise-grade Azure AI Search
- ✅ Includes multi-modal processing for complete document understanding
- ✅ Provides real-time progress updates via WebSocket
- ✅ Extensive testing and validation strategies
- ✅ Clear differentiation from existing PRP approach
- ✅ Production-ready with proper error handling and monitoring

The high confidence score reflects the use of Microsoft's pre-trained AI models, comprehensive documentation links, and battle-tested architectural patterns for one-pass implementation success.