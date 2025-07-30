# Contract Analysis System v4

A comprehensive contract analysis system powered by Azure AI services that provides RAG-based document processing, intelligent contract parsing, and automated data extraction with confidence scoring.

## Features

### 🚀 Dual Operation Modes
- **Solo Mode**: Interactive single contract processing with drag-and-drop functionality
- **Batch Mode**: Automated processing of multiple contracts simultaneously for high-volume analysis

### 🧠 RAG-Powered Document Processing
- **Azure Document Intelligence**: Advanced PDF processing with prebuilt contract models
- **Intelligent Chunking**: Contracts segmented by semantic sections (definitions, terms, schedules, exhibits)
- **Vector Database**: Azure AI Search integration for semantic search and retrieval
- **Cross-Reference Resolution**: Automatic linking of defined terms to usage throughout contracts
- **Large Document Handling**: Efficient processing of contracts up to 1000+ pages

### 📊 Comprehensive Data Extraction
- Client identification and contract metadata capture
- Contract naming, ID recognition, and owner assignment
- Context-aware date extraction (start/end dates, COLA adjustment dates)
- Semantic COLA detection with full clause text and index identification
- Contract value extraction with year-by-year breakdowns
- Confidence scoring for all extracted fields

### 🔍 Advanced Retrieval System
- Hybrid search combining vector similarity and keyword matching
- Semantic reranking for improved relevance
- Definition linking and cross-reference resolution
- Multi-section analysis for complete data extraction

### 📈 Modern User Interface
- React 18 with Material-UI 5 components
- Responsive design with drag-and-drop file upload
- Real-time processing status with progress tracking
- Interactive results table with detailed views
- Bulk export options (CSV/JSON) with field selection

## Technology Stack

### Backend
- **Framework**: Python Flask with async support
- **Data Validation**: Pydantic v2 with structured schemas
- **Azure Services**: 
  - Document Intelligence (prebuilt-contract model)
  - AI Search (hybrid vector + keyword search)  
  - OpenAI GPT-4o with structured outputs
- **Background Processing**: APScheduler for batch operations
- **Testing**: Pytest with async support

### Frontend
- **Framework**: React 18 with Vite
- **UI Library**: Material-UI 5 with custom theming
- **HTTP Client**: Axios with interceptors
- **File Upload**: react-dropzone for drag-and-drop
- **State Management**: React hooks and context

## Prerequisites

### Azure Services Required
1. **Azure Document Intelligence** (Standard S0 tier recommended)
2. **Azure AI Search** (Standard tier with semantic search)
3. **Azure OpenAI** with GPT-4o and text-embedding-ada-002 deployments

### Development Environment
- Python 3.8+ 
- Node.js 16+
- Git

## Quick Start

### 1. Clone the Repository
```bash
git clone <repository-url>
cd contract-analysis-ai-native
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv_linux
source venv_linux/bin/activate  # On Windows: venv_linux\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env with your Azure service credentials
# AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-instance.cognitiveservices.azure.com/
# AZURE_DOCUMENT_INTELLIGENCE_API_KEY=your-api-key
# AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
# AZURE_SEARCH_API_KEY=your-search-admin-key
# AZURE_OPENAI_ENDPOINT=https://your-openai-instance.openai.azure.com/
# AZURE_OPENAI_API_KEY=your-openai-key
```

### 3. Frontend Setup
```bash
cd ../frontend

# Install dependencies
npm install

# Create environment file (optional)
echo "VITE_API_URL=http://localhost:5000" > .env
```

### 4. Run the Application

#### Start Backend (Terminal 1)
```bash
cd backend
source venv_linux/bin/activate
python app.py
```

#### Start Frontend (Terminal 2)
```bash
cd frontend
npm run dev
```

The application will be available at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000

## Azure Service Configuration

### Document Intelligence Setup
1. Create Azure Document Intelligence resource
2. Get endpoint and API key
3. Ensure you have access to the prebuilt-contract model

### AI Search Setup
1. Create Azure AI Search service (Standard tier)
2. Enable semantic search in the service configuration
3. Get endpoint and admin API key
4. The search index will be created automatically on first run

### OpenAI Setup
1. Create Azure OpenAI resource
2. Deploy GPT-4o model (for structured extraction)
3. Deploy text-embedding-ada-002 model (for vector embeddings)
4. Get endpoint and API key

## API Documentation

### Core Endpoints

#### Upload Single Document
```http
POST /api/upload
Content-Type: multipart/form-data

file: <PDF file>
```

#### Upload Multiple Documents
```http
POST /api/batch-upload
Content-Type: multipart/form-data

files: <PDF files>
```

#### Get Processing Status
```http
GET /api/status/{document_id}
```

#### Get Analysis Results
```http
GET /api/results/{document_id}
```

#### Export Results
```http
POST /api/export
Content-Type: application/json

{
  "document_ids": ["doc1", "doc2"],
  "format": "csv",
  "fields": ["client_name", "contract_value"],
  "include_confidence": true,
  "include_sources": false
}
```

## Testing

### Run Backend Tests
```bash
cd backend
source venv_linux/bin/activate

# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ -v --cov=src

# Run specific test file
python -m pytest tests/test_document_processor.py -v
```

### Run Frontend Tests
```bash
cd frontend
npm test
```

## Validation Commands

### Backend Validation
```bash
cd backend

# Install dependencies
python -m pip install -r requirements.txt

# Format code
python -m black src/

# Linting
python -m flake8 src/

# Type checking
python -m mypy src/

# Run tests
python -m pytest tests/ -v
```

### Frontend Validation
```bash
cd frontend

# Install dependencies
npm install

# Linting
npm run lint

# Build validation
npm run build
```

## Project Structure

```
contract-analysis-ai-native/
├── backend/
│   ├── app.py                    # Main Flask application
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example             # Environment template
│   ├── src/
│   │   ├── config.py            # Configuration management
│   │   ├── models/              # Pydantic data models
│   │   ├── services/            # Business logic services
│   │   ├── api/                 # REST API endpoints
│   │   └── utils/               # Utility functions
│   ├── tests/                   # Unit tests
│   ├── uploads/                 # Temporary upload storage
│   └── processed/               # Processed documents
├── frontend/
│   ├── package.json             # NPM dependencies
│   ├── vite.config.js          # Vite configuration
│   ├── src/
│   │   ├── App.jsx             # Main application component
│   │   ├── components/         # React components
│   │   ├── api/                # API client functions
│   │   └── utils/              # Frontend utilities
│   └── public/                 # Static assets
└── README.md                   # This file
```

## Configuration Options

### Backend Configuration (.env)
- `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT`: Document Intelligence service endpoint
- `AZURE_DOCUMENT_INTELLIGENCE_API_KEY`: Document Intelligence API key
- `AZURE_SEARCH_ENDPOINT`: AI Search service endpoint  
- `AZURE_SEARCH_API_KEY`: AI Search admin key
- `AZURE_OPENAI_ENDPOINT`: OpenAI service endpoint
- `AZURE_OPENAI_API_KEY`: OpenAI API key
- `AZURE_OPENAI_DEPLOYMENT_NAME`: GPT-4o deployment name
- `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`: Embedding model deployment name
- `MAX_FILE_SIZE_MB`: Maximum file size (default: 500MB)
- `CHUNK_SIZE`: Text chunk size for processing (default: 1000)
- `CONFIDENCE_THRESHOLD`: Minimum confidence threshold (default: 0.8)

### Frontend Configuration (.env)
- `VITE_API_URL`: Backend API URL (default: http://localhost:5000)

## Deployment

### Backend Deployment (Docker)
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["python", "app.py"]
```

### Frontend Deployment
```bash
# Build for production
npm run build

# Serve with any static file server
# Build output will be in dist/ directory
```

## Troubleshooting

### Common Issues

1. **Azure Service Authentication Errors**
   - Verify your API keys and endpoints are correct
   - Check that your Azure resources are in the same region
   - Ensure you have proper permissions on the resources

2. **File Upload Failures**
   - Check file size limits (500MB default)
   - Ensure files are valid PDFs
   - Verify disk space for uploads directory

3. **Processing Timeouts**
   - Large documents may take several minutes to process
   - Check Azure service quotas and throttling limits
   - Monitor backend logs for detailed error messages

4. **Search Index Issues**
   - Ensure Azure AI Search has semantic search enabled
   - Check that the search service tier supports vector search
   - Verify index creation permissions

### Logs
- Backend logs: Check console output and `contract_analysis.log`
- Frontend logs: Check browser developer console
- Azure service logs: Monitor through Azure portal

## Contributing

1. Follow the existing code style and patterns
2. Add tests for new features
3. Update documentation as needed
4. Run validation commands before submitting

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review Azure service documentation
3. Check existing issues in the repository
4. Create a new issue with detailed information about the problem