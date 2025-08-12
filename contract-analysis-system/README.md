# Contract Analysis System

A comprehensive RAG-powered contract analysis system that processes legal documents using Azure AI Search and OpenAI for intelligent data extraction.

## 🚀 Features

### Core Capabilities
- **RAG-Powered Analysis**: Semantic document chunking with Azure Search integration
- **Dual Operation Modes**: Single document processing and batch processing
- **Comprehensive Data Extraction**: Client info, contract metadata, dates, and COLA clauses
- **Cross-Reference Resolution**: Automatically links definitions to their usage
- **Confidence Scoring**: Multi-layered confidence calculation for all extractions
- **Large Document Support**: Handles contracts up to 1000+ pages efficiently

### Technical Features
- **Hybrid Search**: Combines vector similarity with keyword matching
- **Semantic Chunking**: Contract-aware chunking that preserves legal structure
- **Multiple Export Formats**: CSV and JSON export with source citations
- **Real-time Processing**: Live progress tracking and status updates
- **Error Handling**: Comprehensive error handling and validation
- **Type Safety**: Full Pydantic validation throughout the system

## 📋 Prerequisites

- Python 3.9+
- Node.js 16+
- Azure subscription with:
  - Azure AI Search service
  - Azure OpenAI service
- Git

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd contract-analysis-system
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install
```

### 4. Azure Services Configuration

#### Azure AI Search Setup

1. Create an Azure AI Search service in the Azure portal
2. Note the service endpoint and admin key
3. Ensure the service has sufficient capacity for your expected document volume

#### Azure OpenAI Setup

1. Create an Azure OpenAI resource
2. Deploy the following models:
   - `gpt-4o` (or `gpt-4`) for data extraction
   - `text-embedding-ada-002` for vector embeddings
3. Note the endpoint, API key, and deployment names

### 5. Environment Configuration

Create a `.env` file in the backend directory:

```bash
cd backend
cp .env.example .env
```

Edit the `.env` file with your Azure configuration:

```env
# Azure Search Configuration
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_KEY=your-search-admin-key
AZURE_SEARCH_INDEX=contracts-index

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-openai-service.openai.azure.com
AZURE_OPENAI_KEY=your-openai-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002
AZURE_OPENAI_API_VERSION=2023-05-15

# File Storage Configuration
UPLOAD_FOLDER=uploads
PROCESSED_FOLDER=processed
MAX_FILE_SIZE=104857600  # 100MB in bytes
ALLOWED_EXTENSIONS=.pdf

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here

# Application Configuration
CHUNK_SIZE=800
CHUNK_OVERLAP=200
MAX_BATCH_SIZE=100
CONFIDENCE_THRESHOLD=0.7
```

## 🚀 Running the Application

### Development Mode

#### Start Backend Server

```bash
cd backend
python app.py
```

The backend will be available at `http://localhost:5000`

#### Start Frontend Development Server

```bash
cd frontend
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Production Mode

#### Backend

```bash
cd backend
gunicorn --bind 0.0.0.0:5000 app:app
```

#### Frontend

```bash
cd frontend
npm run build
npm run preview
```

## 📖 API Documentation

### Core Endpoints

#### Health Check
```
GET /api/health
```

#### Single Document Upload
```
POST /api/upload
Content-Type: multipart/form-data

Form Data:
- file: PDF file
- mode: "single" (optional)
```

#### Batch Processing
```
POST /api/batch
Content-Type: multipart/form-data

Form Data:
- files: Multiple PDF files
```

#### Processing Status
```
GET /api/status/{document_id}
```

#### Analysis Results
```
GET /api/results/{document_id}
```

#### Search Documents
```
GET /api/search?q={query}&page={page}&page_size={size}
```

#### Export Results
```
GET /api/export/{document_id}?format={csv|json}
```

### Response Formats

#### Upload Response
```json
{
  "status": "success",
  "document_id": "document-123",
  "processing_started": true,
  "message": "Document uploaded and processing started"
}
```

#### Processing Status
```json
{
  "document_id": "document-123",
  "status": "processing",
  "progress": 0.7,
  "message": "Extracting contract data...",
  "started_at": "2023-01-01T10:00:00Z"
}
```

#### Analysis Results
```json
{
  "document_id": "document-123",
  "metadata": {
    "client_name": "ACME Corp",
    "contract_id": "CONTRACT-123",
    "confidence_score": 0.95
  },
  "dates": {
    "start_date": "2023-01-01T00:00:00Z",
    "end_date": "2025-12-31T00:00:00Z",
    "confidence_score": 0.88
  },
  "cola_clauses": [
    {
      "clause_text": "Annual COLA adjustment of 3%",
      "adjustment_percentage": 3.0,
      "confidence_score": 0.92,
      "source_section": "compensation"
    }
  ],
  "overall_confidence": 0.92
}
```

## 🧪 Testing

### Backend Tests

```bash
cd backend

# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ -v --cov=src --cov-report=html

# Run specific test file
python -m pytest tests/test_pdf_processor.py -v
```

### Frontend Tests

```bash
cd frontend

# Run tests
npm test

# Run tests in watch mode
npm run test:watch
```

## 🔧 Configuration

### Backend Configuration

The system uses environment variables for configuration. Key settings include:

- **CHUNK_SIZE**: Size of document chunks for processing (default: 800)
- **CHUNK_OVERLAP**: Overlap between chunks (default: 200)
- **CONFIDENCE_THRESHOLD**: Minimum confidence for extraction (default: 0.7)
- **MAX_FILE_SIZE**: Maximum upload file size (default: 100MB)

### Frontend Configuration

Frontend configuration is handled through the Vite configuration in `vite.config.js`:

```javascript
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        secure: false,
      },
    },
  },
})
```

## 📁 Project Structure

```
contract-analysis-system/
├── backend/
│   ├── app.py                    # Main Flask application
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example             # Environment template
│   ├── src/
│   │   ├── config.py            # Configuration management
│   │   ├── models/
│   │   │   └── contract_data.py  # Pydantic models
│   │   ├── services/
│   │   │   ├── pdf_processor.py  # PDF processing
│   │   │   ├── azure_search.py   # Azure Search integration
│   │   │   ├── chunking.py       # Document chunking
│   │   │   └── extractor.py      # Data extraction
│   │   ├── api/
│   │   │   ├── routes.py         # API endpoints
│   │   │   └── validators.py     # Input validation
│   │   └── utils/
│   │       └── helpers.py        # Utility functions
│   └── tests/
│       ├── test_pdf_processor.py
│       ├── test_azure_search.py
│       └── test_extractor.py
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── src/
│   │   ├── App.jsx              # Main component
│   │   ├── components/
│   │   │   ├── FileUpload.jsx   # File upload
│   │   │   ├── BatchProcessor.jsx # Batch processing
│   │   │   ├── ResultsViewer.jsx # Results display
│   │   │   └── ProgressTracker.jsx # Progress tracking
│   │   └── api/
│   │       └── client.js        # API client
└── README.md
```

## 🔍 Monitoring and Debugging

### Logging

The system uses Python's logging module with the following levels:

- **DEBUG**: Detailed information for debugging
- **INFO**: General information about system operation
- **WARNING**: Warnings about potential issues
- **ERROR**: Error conditions that don't stop the application
- **CRITICAL**: Critical errors that may stop the application

Logs are written to:
- Console (stdout)
- File: `contract_analysis.log`

### Health Monitoring

Monitor system health using the health endpoint:

```bash
curl http://localhost:5000/api/health
```

### Performance Monitoring

Key metrics to monitor:

- **Processing Time**: Time taken to process documents
- **Confidence Scores**: Average confidence of extractions
- **Error Rates**: Rate of processing failures
- **Memory Usage**: Memory consumption during processing
- **Azure Search Usage**: Search query performance and costs

## 🔐 Security Considerations

### Authentication

The current implementation does not include authentication. For production use, implement:

- API key authentication
- JWT tokens for session management
- Role-based access control

### Data Security

- All uploaded files are stored temporarily and should be cleaned up
- Azure Search data is encrypted at rest
- API communications should use HTTPS in production
- Environment variables contain sensitive information - protect `.env` files

### Input Validation

The system includes comprehensive input validation:

- File type validation (PDF only)
- File size limits
- Input sanitization
- SQL injection prevention

## 🚨 Troubleshooting

### Common Issues

#### Azure Search Index Not Found
```
Error: Index 'contracts-index' not found
```
**Solution**: The system will automatically create the index on first run. Ensure your Azure Search service has proper permissions.

#### OpenAI API Rate Limits
```
Error: Rate limit exceeded
```
**Solution**: Implement exponential backoff or upgrade your Azure OpenAI subscription.

#### PDF Processing Errors
```
Error: Could not process PDF
```
**Solution**: Ensure the PDF is not corrupted and contains extractable text. Scanned PDFs may require OCR preprocessing.

#### Memory Issues with Large Documents
```
Error: Memory allocation failed
```
**Solution**: Increase system memory or reduce batch size in configuration.

### Debug Mode

Enable debug mode for detailed error information:

```bash
export FLASK_DEBUG=True
export FLASK_ENV=development
```

### Log Analysis

Check logs for detailed error information:

```bash
tail -f contract_analysis.log
```

## 📈 Performance Optimization

### Backend Optimization

1. **Chunk Size Tuning**: Adjust `CHUNK_SIZE` based on your document types
2. **Batch Processing**: Use appropriate batch sizes for your hardware
3. **Connection Pooling**: Configure Azure Search client connection pooling
4. **Caching**: Implement Redis caching for frequently accessed data

### Frontend Optimization

1. **Code Splitting**: Implement React lazy loading
2. **Memoization**: Use React.memo for expensive components
3. **Virtual Scrolling**: For large result sets
4. **Compression**: Enable gzip compression

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:

1. Check the troubleshooting section
2. Review the API documentation
3. Check existing issues in the repository
4. Create a new issue with detailed information

## 🔄 Updates and Maintenance

### Regular Maintenance

- Update dependencies regularly
- Monitor Azure service costs
- Review and rotate API keys
- Clean up processed files
- Monitor system performance

### Version Updates

- Follow semantic versioning
- Update documentation with changes
- Test thoroughly before deployment
- Backup data before major updates

## 📊 System Requirements

### Minimum Requirements

- **CPU**: 4 cores
- **RAM**: 8GB
- **Storage**: 50GB available space
- **Network**: Stable internet connection for Azure services

### Recommended Requirements

- **CPU**: 8 cores
- **RAM**: 16GB
- **Storage**: 100GB SSD
- **Network**: High-speed internet connection

### Azure Service Requirements

- **Azure AI Search**: Standard tier or higher
- **Azure OpenAI**: Standard deployment
- **Storage**: For file uploads and processing