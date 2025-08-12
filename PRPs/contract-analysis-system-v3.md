name: "Contract Analysis System v3 - Enterprise-Ready with Modern UI & Auto-Documentation"
description: |

## Purpose
Implementation of an enterprise-ready contract analysis system with modern Material UI frontend, auto-generated API documentation, highly configurable backend, and comprehensive accessibility features, building upon RAG-powered document processing capabilities.

## Core Principles
1. **Context is King**: Include ALL necessary documentation, examples, and caveats
2. **Validation Loops**: Provide executable tests/lints the AI can run and fix
3. **Information Dense**: Use keywords and patterns from the codebase
4. **Progressive Success**: Start simple, validate, then enhance
5. **Global rules**: Be sure to follow all rules in CLAUDE.md

---

## Goal
Build a production-ready contract analysis system featuring a modern, accessible Material UI interface, Flask-RESTX auto-documented APIs, enterprise-grade configurability, and comprehensive validation throughout the stack. The system leverages Azure AI services for intelligent document processing while providing exceptional developer and user experiences.

## Why
- **Business value**: Enterprise-ready solution with professional UI, comprehensive API documentation, and flexible configuration
- **User impact**: Accessible interface following WCAG guidelines, intuitive drag-and-drop, real-time feedback
- **Developer experience**: Auto-generated API docs, type safety, configurable deployments
- **Maintainability**: Modular architecture, comprehensive testing, clear documentation

## What
A React Material UI frontend with Flask-RESTX backend that:
- Implements modern, responsive, and accessible UI with Material UI components
- Provides auto-generated Swagger/OpenAPI documentation via Flask-RESTX
- Features environment-based configuration for all deployment scenarios
- Supports UI theming and customization through Material UI's CSS variables
- Validates file uploads comprehensively before processing
- Processes contracts using Azure AI Search, Document Intelligence, and OpenAI
- Delivers both single document and batch processing with progress tracking

### Success Criteria
- [ ] WCAG 2.1 AA compliant accessible interface
- [ ] Auto-generated API documentation with try-it-out functionality
- [ ] Environment-based configuration working across dev/staging/prod
- [ ] UI theme customization without code changes
- [ ] Comprehensive file validation (size, type, content)
- [ ] >95% test coverage with automated accessibility tests
- [ ] Sub-3 second page load times
- [ ] Mobile-responsive design working on all devices

## All Needed Context

### Documentation & References
```yaml
# MUST READ - Include these in your context window
- url: https://mui.com/material-ui/getting-started/
  why: Material UI v5+ documentation, component library, theming system
  
- url: https://mui.com/material-ui/react-file-upload/
  why: Material UI file upload patterns and validation
  
- url: https://flask-restx.readthedocs.io/en/latest/
  why: Flask-RESTX documentation for auto-generated API docs
  
- url: https://flask-restx.readthedocs.io/en/latest/swagger.html
  why: Swagger UI integration and customization
  
- url: https://mui.com/material-ui/customization/css-theme-variables/usage/
  why: CSS theme variables for dynamic theming
  
- url: https://legacy.reactjs.org/docs/accessibility.html
  why: React accessibility best practices
  
- url: https://pypi.org/project/python-dotenv/
  why: Environment variable management for Flask
  
- url: https://flask.palletsprojects.com/en/stable/config/
  why: Flask configuration best practices
  
- file: examples/BTMF_objectives_analyser-main/BE/app.py
  why: Flask backend patterns, Azure integration reference
  
- file: examples/BTMF_objectives_analyser-main/FE/src/App.jsx
  why: React patterns, component structure
```

### Current Codebase tree
```bash
context-engineering-intro/
├── CLAUDE.md                 # Project instructions and conventions
├── INITIAL.md               # Updated feature requirements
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
    ├── contract-analysis-system.md     # Version 1
    ├── contract-analysis-ai-native.md  # Version 2
    └── templates/
        └── prp_base.md
```

### Desired Codebase tree with files to be added
```bash
context-engineering-intro/
├── contract-analysis-v3/
│   ├── backend/
│   │   ├── app.py                    # Flask app with Flask-RESTX
│   │   ├── requirements.txt          # Python dependencies
│   │   ├── config.py                 # Configuration classes
│   │   ├── .env.example              # Environment template
│   │   ├── .flaskenv                 # Flask-specific config
│   │   ├── src/
│   │   │   ├── __init__.py
│   │   │   ├── api/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── namespaces/      # API namespaces
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── contracts.py # Contract endpoints
│   │   │   │   │   ├── batch.py     # Batch processing
│   │   │   │   │   ├── search.py    # Search endpoints
│   │   │   │   │   └── config.py    # Config endpoints
│   │   │   │   ├── models.py        # API models for docs
│   │   │   │   ├── validators.py    # Request validators
│   │   │   │   └── errors.py        # Error handlers
│   │   │   ├── core/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── config_manager.py # Dynamic config
│   │   │   │   ├── file_validator.py # Upload validation
│   │   │   │   └── extensions.py     # Flask extensions
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── contract.py      # SQLAlchemy models
│   │   │   │   └── schemas.py       # Marshmallow schemas
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── document_processor.py
│   │   │   │   ├── azure_integration.py
│   │   │   │   ├── search_service.py
│   │   │   │   └── export_service.py
│   │   │   └── utils/
│   │   │       ├── __init__.py
│   │   │       ├── decorators.py    # Custom decorators
│   │   │       └── helpers.py
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── conftest.py          # Pytest fixtures
│   │       ├── test_api/
│   │       ├── test_services/
│   │       └── test_validators/
│   ├── frontend/
│   │   ├── package.json
│   │   ├── vite.config.js
│   │   ├── .env.example
│   │   ├── public/
│   │   │   └── theme/               # Custom themes
│   │   │       ├── default.json
│   │   │       └── custom.json
│   │   └── src/
│   │       ├── App.jsx
│   │       ├── main.jsx
│   │       ├── theme/
│   │       │   ├── ThemeProvider.jsx # MUI theme setup
│   │       │   ├── palette.js       # Color definitions
│   │       │   └── overrides.js     # Component overrides
│   │       ├── components/
│   │       │   ├── common/
│   │       │   │   ├── Layout.jsx   # App layout
│   │       │   │   ├── Navigation.jsx
│   │       │   │   └── SkipLinks.jsx # Accessibility
│   │       │   ├── upload/
│   │       │   │   ├── FileUpload.jsx # MUI upload
│   │       │   │   ├── DragDrop.jsx
│   │       │   │   └── ValidationFeedback.jsx
│   │       │   ├── processing/
│   │       │   │   ├── ProcessingStatus.jsx
│   │       │   │   ├── ProgressStepper.jsx
│   │       │   │   └── BatchManager.jsx
│   │       │   ├── results/
│   │       │   │   ├── ResultsTable.jsx
│   │       │   │   ├── ConfidenceChip.jsx
│   │       │   │   └── ExportOptions.jsx
│   │       │   └── settings/
│   │       │       ├── ThemeCustomizer.jsx
│   │       │       └── ConfigPanel.jsx
│   │       ├── hooks/
│   │       │   ├── useApi.js        # API client hook
│   │       │   ├── useTheme.js      # Theme management
│   │       │   └── useAccessibility.js
│   │       ├── services/
│   │       │   ├── api.js           # Axios setup
│   │       │   └── validation.js    # Client validation
│   │       └── utils/
│   │           ├── constants.js
│   │           └── helpers.js
│   ├── docker/
│   │   ├── Dockerfile.backend
│   │   ├── Dockerfile.frontend
│   │   └── docker-compose.yml
│   └── README.md
```

### Known Gotchas & Library Quirks
```python
# CRITICAL: Flask-RESTX namespace registration
# Must register namespaces before first request
# api.add_namespace(contracts_ns) must come after api init

# GOTCHA: Material UI CSS injection order
# Custom styles may be overridden by MUI defaults
# Use theme.components for reliable overrides

# CRITICAL: Flask configuration loading order
# 1. Instance folder config
# 2. Environment variables via python-dotenv
# 3. Config class based on FLASK_ENV
# Never use app.config.from_envvar() with dotenv

# GOTCHA: MUI file upload limitations
# No native file upload component in MUI
# Must combine Button + input type="file"

# CRITICAL: Flask-RESTX and CORS
# CORS must be configured before Flask-RESTX init
# Use flask-cors with supports_credentials=True for auth

# GOTCHA: Environment variable naming
# Flask expects FLASK_ prefix for its vars
# Keep app-specific vars without prefix
# Only UPPERCASE vars are loaded into config

# CRITICAL: Accessibility testing
# aria-label doesn't work on all MUI components
# Some require title or component-specific props

# GOTCHA: Flask-RESTX model inheritance
# Models don't support true inheritance
# Use model.clone() and model.inherit() instead

# CRITICAL: Material UI v5 vs v6
# v6 uses Pigment CSS (zero-runtime)
# v5 uses Emotion (runtime CSS-in-JS)
# This PRP assumes v5 for stability
```

## Implementation Blueprint

### Data models and structure
```python
# Flask-RESTX API models for auto-documentation
from flask_restx import Namespace, Resource, fields, Model
from werkzeug.datastructures import FileStorage
from marshmallow import Schema, fields as ma_fields, validate

# API namespace with versioning
contracts_ns = Namespace('contracts', 
    description='Contract processing operations',
    path='/api/v1/contracts'
)

# Define API models for Swagger documentation
file_upload_parser = contracts_ns.parser()
file_upload_parser.add_argument('file', 
    location='files',
    type=FileStorage,
    required=True,
    help='PDF contract file'
)
file_upload_parser.add_argument('processing_mode',
    location='form',
    type=str,
    choices=['quick', 'detailed', 'comprehensive'],
    default='detailed',
    help='Processing depth'
)

# Response models for documentation
contract_metadata_model = contracts_ns.model('ContractMetadata', {
    'client_name': fields.String(description='Client organization name'),
    'contract_id': fields.String(description='Unique contract identifier'),
    'contract_name': fields.String(description='Contract title'),
    'confidence': fields.Float(min=0, max=1, description='Extraction confidence')
})

processing_status_model = contracts_ns.model('ProcessingStatus', {
    'document_id': fields.String(required=True),
    'status': fields.String(enum=['queued', 'processing', 'completed', 'failed']),
    'progress': fields.Integer(min=0, max=100),
    'stage': fields.String(description='Current processing stage'),
    'estimated_time': fields.Integer(description='ETA in seconds')
})

# Configuration models
class AppConfig:
    """Base configuration with sensible defaults"""
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')
    
    # File upload
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_FILE_SIZE', 100 * 1024 * 1024))  # 100MB
    ALLOWED_EXTENSIONS = os.environ.get('ALLOWED_EXTENSIONS', '.pdf').split(',')
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
    
    # Azure services (loaded from .env)
    AZURE_SEARCH_ENDPOINT = os.environ.get('AZURE_SEARCH_ENDPOINT')
    AZURE_SEARCH_KEY = os.environ.get('AZURE_SEARCH_KEY')
    AZURE_DI_ENDPOINT = os.environ.get('AZURE_DI_ENDPOINT')
    AZURE_DI_KEY = os.environ.get('AZURE_DI_KEY')
    AZURE_OPENAI_ENDPOINT = os.environ.get('AZURE_OPENAI_ENDPOINT')
    AZURE_OPENAI_KEY = os.environ.get('AZURE_OPENAI_KEY')
    
    # Processing configuration
    CHUNK_SIZE = int(os.environ.get('CHUNK_SIZE', 800))
    CHUNK_OVERLAP = int(os.environ.get('CHUNK_OVERLAP', 200))
    CONFIDENCE_THRESHOLD = float(os.environ.get('CONFIDENCE_THRESHOLD', 0.7))
    
    # API documentation
    RESTX_MASK_SWAGGER = False
    SWAGGER_UI_DOC_EXPANSION = 'list'
    SWAGGER_UI_OPERATION_ID = True
    SWAGGER_UI_REQUEST_DURATION = True
    
    # Feature flags
    ENABLE_BATCH_PROCESSING = os.environ.get('ENABLE_BATCH_PROCESSING', 'true').lower() == 'true'
    ENABLE_EXPORT_API = os.environ.get('ENABLE_EXPORT_API', 'true').lower() == 'true'

class DevelopmentConfig(AppConfig):
    """Development configuration"""
    DEBUG = True
    TESTING = False
    
class ProductionConfig(AppConfig):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    # Override with production values
    SWAGGER_UI_DOC_EXPANSION = 'none'  # Collapse by default in prod

# Validation schemas
class FileUploadSchema(Schema):
    """Validates file upload requests"""
    file = ma_fields.Raw(required=True)
    processing_mode = ma_fields.Str(
        validate=validate.OneOf(['quick', 'detailed', 'comprehensive']),
        missing='detailed'
    )
    
    def validate_file(self, file):
        if not file.filename.lower().endswith(tuple(current_app.config['ALLOWED_EXTENSIONS'])):
            raise ValidationError(f"File type not allowed. Allowed types: {current_app.config['ALLOWED_EXTENSIONS']}")
        
        # Check file size (Flask handles this too, but we want custom message)
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)
        
        if size > current_app.config['MAX_CONTENT_LENGTH']:
            max_mb = current_app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)
            raise ValidationError(f"File too large. Maximum size: {max_mb}MB")
```

### List of tasks to be completed to fulfill the PRP in order

```yaml
Task 1: Backend Foundation with Flask-RESTX
CREATE backend structure:
  - Initialize Flask app with application factory pattern
  - Setup Flask-RESTX with versioned API blueprint
  - Configure python-dotenv for environment management
  - Create configuration classes (Dev, Prod, Test)
  - Setup .env.example with all required variables
  - Implement comprehensive error handling

Task 2: Auto-Generated API Documentation
IMPLEMENT Flask-RESTX documentation:
  - Define all API models for request/response
  - Create namespaces for logical grouping
  - Add detailed descriptions and examples
  - Configure Swagger UI customization
  - Add request/response validators
  - Implement API versioning strategy

Task 3: File Upload Validation System
CREATE comprehensive validation:
  - Implement FileValidator service class
  - Add file type validation (magic bytes)
  - Add file size validation with streaming
  - Implement virus scanning integration point
  - Add content validation (readable PDF)
  - Create detailed error responses

Task 4: Configurable Backend Services
IMPLEMENT configuration management:
  - Create ConfigManager for runtime updates
  - Add feature flags system
  - Implement rate limiting configuration
  - Add processing parameter tuning
  - Create admin API for config updates
  - Add configuration validation

Task 5: Frontend Foundation with Material UI
SETUP React with Material UI:
  - Initialize Vite + React project
  - Install and configure Material UI v5
  - Setup theme provider with CSS variables
  - Create base layout components
  - Implement routing with React Router
  - Add error boundary components

Task 6: Accessible UI Implementation
CREATE accessible components:
  - Implement skip navigation links
  - Add ARIA labels and roles
  - Create keyboard navigation system
  - Add focus management
  - Implement screen reader announcements
  - Add high contrast mode support

Task 7: Modern File Upload Component
BUILD Material UI upload:
  - Create accessible drag-and-drop zone
  - Add file preview functionality
  - Implement upload progress tracking
  - Add validation feedback UI
  - Create retry mechanism
  - Support multiple file selection

Task 8: Theme Customization System
IMPLEMENT theming:
  - Create theme configuration UI
  - Add color palette customization
  - Implement component style overrides
  - Add theme persistence
  - Create theme export/import
  - Add live preview functionality

Task 9: Results Display Components
CREATE results interface:
  - Build responsive data tables
  - Add confidence score visualizations
  - Create export options UI
  - Implement filtering and sorting
  - Add detail view modals
  - Create print-friendly views

Task 10: Processing Status System
IMPLEMENT progress tracking:
  - Create status dashboard
  - Add real-time updates
  - Implement progress steppers
  - Add time estimates
  - Create notification system
  - Add batch monitoring

Task 11: Integration Testing
CREATE comprehensive tests:
  - Add API endpoint tests
  - Implement UI component tests
  - Add accessibility tests (jest-axe)
  - Create E2E tests (Cypress)
  - Add performance tests
  - Implement visual regression tests

Task 12: Documentation and Deployment
FINALIZE deployment:
  - Create comprehensive README
  - Add API usage examples
  - Document theme customization
  - Create deployment guides
  - Add troubleshooting section
  - Create video tutorials
```

### Per task pseudocode for critical components

```python
# Task 1: Flask Application Factory
def create_app(config_name='development'):
    """Application factory pattern"""
    # PATTERN: Load env vars before app creation
    load_dotenv('.env')
    load_dotenv('.flaskenv')
    
    app = Flask(__name__)
    
    # CRITICAL: Load config based on environment
    config_map = {
        'development': DevelopmentConfig,
        'production': ProductionConfig,
        'testing': TestingConfig
    }
    app.config.from_object(config_map.get(config_name, DevelopmentConfig))
    
    # PATTERN: Initialize extensions
    init_extensions(app)
    
    # GOTCHA: Register blueprints after extensions
    register_blueprints(app)
    
    return app

def init_extensions(app):
    """Initialize Flask extensions"""
    # CRITICAL: CORS before Flask-RESTX
    CORS(app, supports_credentials=True)
    
    # PATTERN: Configure Flask-RESTX
    api.init_app(app, 
        title='Contract Analysis API',
        version='1.0',
        description='Intelligent contract processing with Azure AI',
        doc='/api/docs'  # Swagger UI location
    )
    
    # Add namespaces
    api.add_namespace(contracts_ns)
    api.add_namespace(batch_ns)
    api.add_namespace(config_ns)

# Task 2: Flask-RESTX Documentation
@contracts_ns.route('/')
class ContractList(Resource):
    @contracts_ns.doc('list_contracts')
    @contracts_ns.marshal_list_with(contract_model)
    @contracts_ns.response(200, 'Success')
    @contracts_ns.response(401, 'Unauthorized')
    def get(self):
        """List all processed contracts"""
        # PATTERN: Docstring becomes API description
        return ContractService.get_all()
    
    @contracts_ns.doc('upload_contract')
    @contracts_ns.expect(file_upload_parser)
    @contracts_ns.marshal_with(processing_status_model)
    @contracts_ns.response(201, 'Upload successful')
    @contracts_ns.response(400, 'Validation error')
    @contracts_ns.response(413, 'File too large')
    def post(self):
        """Upload a new contract for processing"""
        # PATTERN: Parse and validate with parser
        args = file_upload_parser.parse_args()
        
        # CRITICAL: Validate file before processing
        try:
            validator = FileValidator()
            validation_result = validator.validate(args['file'])
            if not validation_result.is_valid:
                contracts_ns.abort(400, validation_result.errors)
        except Exception as e:
            contracts_ns.abort(500, f"Validation error: {str(e)}")
        
        # Process upload
        result = ContractService.process_upload(
            file=args['file'],
            mode=args['processing_mode']
        )
        
        return result, 201

# Task 3: File Validation Service
class FileValidator:
    """Comprehensive file validation"""
    
    def __init__(self):
        self.config = current_app.config
        self.allowed_types = self.config['ALLOWED_EXTENSIONS']
        self.max_size = self.config['MAX_CONTENT_LENGTH']
    
    def validate(self, file: FileStorage) -> ValidationResult:
        """Complete file validation pipeline"""
        result = ValidationResult()
        
        # PATTERN: Chain validations
        validators = [
            self._validate_extension,
            self._validate_size,
            self._validate_mime_type,
            self._validate_pdf_structure,
            self._validate_content_readable
        ]
        
        for validator in validators:
            if not validator(file, result):
                break  # Stop on first failure
        
        return result
    
    def _validate_mime_type(self, file: FileStorage, result: ValidationResult) -> bool:
        """Check file magic bytes"""
        # CRITICAL: Check actual file content, not just extension
        file.seek(0)
        header = file.read(4)
        file.seek(0)
        
        if header != b'%PDF':
            result.add_error("Invalid file type: Not a PDF file")
            return False
        
        return True

# Task 6: Accessible React Components
const AccessibleFileUpload = () => {
    // PATTERN: Comprehensive accessibility features
    const [dragActive, setDragActive] = useState(false);
    const [files, setFiles] = useState([]);
    const [errors, setErrors] = useState([]);
    const fileInputRef = useRef(null);
    
    // CRITICAL: Announce changes to screen readers
    const announce = useAriaAnnouncer();
    
    const handleDrag = (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === "dragenter" || e.type === "dragover") {
            setDragActive(true);
        } else if (e.type === "dragleave") {
            setDragActive(false);
        }
    };
    
    const handleDrop = (e) => {
        e.preventDefault();
        e.stopPropagation();
        setDragActive(false);
        
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFiles(e.dataTransfer.files);
        }
    };
    
    const handleFiles = (fileList) => {
        // PATTERN: Client-side validation
        const validatedFiles = Array.from(fileList).map(file => {
            const validation = validateFile(file);
            if (!validation.isValid) {
                setErrors(prev => [...prev, validation.error]);
                announce(`Error: ${validation.error}`);
            }
            return { file, validation };
        });
        
        const validFiles = validatedFiles
            .filter(f => f.validation.isValid)
            .map(f => f.file);
        
        if (validFiles.length > 0) {
            setFiles(validFiles);
            announce(`${validFiles.length} files ready for upload`);
        }
    };
    
    return (
        <Box>
            {/* Skip link for keyboard users */}
            <SkipLink href="#upload-results">Skip to results</SkipLink>
            
            <Paper
                sx={{
                    p: 4,
                    border: theme => dragActive 
                        ? `2px dashed ${theme.palette.primary.main}`
                        : `2px dashed ${theme.palette.grey[400]}`,
                    backgroundColor: dragActive 
                        ? 'action.hover' 
                        : 'background.paper',
                    cursor: 'pointer',
                    transition: 'all 0.3s ease',
                    '&:hover': {
                        backgroundColor: 'action.hover'
                    },
                    '&:focus-within': {
                        outline: theme => `3px solid ${theme.palette.primary.main}`,
                        outlineOffset: 2
                    }
                }}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                role="button"
                tabIndex={0}
                aria-label="Upload contract files. Drag and drop or click to browse"
                onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        fileInputRef.current?.click();
                    }
                }}
            >
                <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    accept=".pdf"
                    onChange={(e) => handleFiles(e.target.files)}
                    style={{ display: 'none' }}
                    aria-hidden="true"
                />
                
                <Stack spacing={2} alignItems="center">
                    <CloudUploadIcon 
                        sx={{ fontSize: 48 }} 
                        aria-hidden="true"
                    />
                    <Typography variant="h6" component="div">
                        Drag and drop contracts here
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                        or click to browse files
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                        Supported formats: PDF (max {MAX_FILE_SIZE}MB)
                    </Typography>
                </Stack>
            </Paper>
            
            {/* Error announcements */}
            <Alert 
                severity="error" 
                sx={{ mt: 2, display: errors.length ? 'flex' : 'none' }}
                role="alert"
            >
                <AlertTitle>Upload Errors</AlertTitle>
                <ul>
                    {errors.map((error, idx) => (
                        <li key={idx}>{error}</li>
                    ))}
                </ul>
            </Alert>
        </Box>
    );
};

# Task 8: Theme Customization System
const ThemeCustomizer = () => {
    const [themeConfig, setThemeConfig] = useState(defaultTheme);
    const [previewMode, setPreviewMode] = useState(false);
    
    // PATTERN: Dynamic theme with CSS variables
    const generateTheme = (config) => {
        return createTheme({
            cssVariables: true,
            palette: {
                mode: config.mode,
                primary: {
                    main: config.primaryColor,
                },
                secondary: {
                    main: config.secondaryColor,
                },
                // CRITICAL: Ensure contrast ratios
                ...generateAccessiblePalette(config)
            },
            typography: {
                fontFamily: config.fontFamily,
                fontSize: config.baseFontSize,
            },
            components: {
                // GOTCHA: Component overrides for consistency
                MuiButton: {
                    styleOverrides: {
                        root: {
                            textTransform: config.buttonTextTransform,
                            borderRadius: config.borderRadius,
                        }
                    }
                },
                MuiPaper: {
                    styleOverrides: {
                        root: {
                            borderRadius: config.borderRadius,
                        }
                    }
                }
            }
        });
    };
    
    const saveTheme = async () => {
        // PATTERN: Persist to backend and localStorage
        try {
            await api.post('/api/v1/config/theme', themeConfig);
            localStorage.setItem('customTheme', JSON.stringify(themeConfig));
            announce('Theme saved successfully');
        } catch (error) {
            console.error('Failed to save theme:', error);
        }
    };
    
    return (
        <ThemeProvider theme={generateTheme(themeConfig)}>
            <Box sx={{ p: 3 }}>
                <Typography variant="h5" gutterBottom>
                    Theme Customization
                </Typography>
                
                <Grid container spacing={3}>
                    <Grid item xs={12} md={6}>
                        {/* Theme controls */}
                        <Stack spacing={2}>
                            <ColorPicker
                                label="Primary Color"
                                value={themeConfig.primaryColor}
                                onChange={(color) => 
                                    setThemeConfig(prev => ({
                                        ...prev,
                                        primaryColor: color
                                    }))
                                }
                            />
                            
                            <FormControl fullWidth>
                                <InputLabel>Font Family</InputLabel>
                                <Select
                                    value={themeConfig.fontFamily}
                                    onChange={(e) =>
                                        setThemeConfig(prev => ({
                                            ...prev,
                                            fontFamily: e.target.value
                                        }))
                                    }
                                >
                                    <MenuItem value="Roboto">Roboto</MenuItem>
                                    <MenuItem value="Inter">Inter</MenuItem>
                                    <MenuItem value="Open Sans">Open Sans</MenuItem>
                                </Select>
                            </FormControl>
                            
                            <Button
                                variant="contained"
                                onClick={saveTheme}
                                startIcon={<SaveIcon />}
                            >
                                Save Theme
                            </Button>
                        </Stack>
                    </Grid>
                    
                    <Grid item xs={12} md={6}>
                        {/* Live preview */}
                        <Paper sx={{ p: 2 }}>
                            <Typography variant="h6" gutterBottom>
                                Preview
                            </Typography>
                            <DemoComponents />
                        </Paper>
                    </Grid>
                </Grid>
            </Box>
        </ThemeProvider>
    );
};
```

### Integration Points
```yaml
BACKEND_CONFIGURATION:
  - framework: "Flask with Flask-RESTX"
  - config_management: "python-dotenv + config classes"
  - api_version: "v1"
  - documentation: "/api/docs"
  - file_upload:
    - max_size: "100MB (configurable)"
    - allowed_types: [".pdf"]
    - validation_levels: ["extension", "mime", "content"]
  
FRONTEND_CONFIGURATION:
  - framework: "React 18 with Vite"
  - ui_library: "Material UI v5"
  - styling: "CSS-in-JS with theme variables"
  - accessibility: "WCAG 2.1 AA"
  - state_management: "React Context + hooks"
  - api_client: "Axios with interceptors"

API_DOCUMENTATION:
  - framework: "Flask-RESTX (Swagger UI)"
  - specification: "OpenAPI 2.0"
  - features:
    - try_it_out: true
    - request_duration: true
    - syntax_highlighting: true
  - customization:
    - theme: "flattop"
    - logo: "custom"
    - favicon: "custom"

THEME_CUSTOMIZATION:
  - method: "Material UI theme + CSS variables"
  - persistence: "Backend API + localStorage"
  - features:
    - colors: "Full palette customization"
    - typography: "Font family, sizes, weights"
    - spacing: "Base unit customization"
    - components: "Individual overrides"
  - accessibility:
    - contrast_checking: true
    - color_blind_modes: true

DEPLOYMENT:
  - backend: "Gunicorn + nginx"
  - frontend: "Static build served by nginx"
  - docker: "Multi-stage builds"
  - environment: "dev, staging, production"
```

## Validation Loop

### Level 1: Syntax & Style
```bash
# Backend validation
cd contract-analysis-v3/backend
ruff check src/ --fix
mypy src/ --strict
black src/ --line-length 100

# Frontend validation
cd ../frontend
npm run lint
npm run type-check
npm run format

# Expected: No errors. Fix any issues before proceeding.
```

### Level 2: Unit Tests
```python
# Backend test examples
import pytest
from unittest.mock import Mock, patch

def test_file_validator_accepts_valid_pdf(app):
    """Test file validation accepts valid PDFs"""
    with app.app_context():
        validator = FileValidator()
        mock_file = Mock()
        mock_file.filename = "contract.pdf"
        mock_file.read.return_value = b'%PDF-1.4'
        mock_file.seek = Mock()
        
        result = validator.validate(mock_file)
        assert result.is_valid
        assert len(result.errors) == 0

def test_api_documentation_generated(client):
    """Test Swagger documentation is accessible"""
    response = client.get('/api/docs')
    assert response.status_code == 200
    assert b'swagger' in response.data.lower()

def test_config_endpoint_requires_auth(client):
    """Test configuration endpoints are protected"""
    response = client.post('/api/v1/config/theme', json={})
    assert response.status_code == 401

# Frontend test examples (Jest + Testing Library)
describe('AccessibleFileUpload', () => {
    it('announces file upload status to screen readers', async () => {
        const { getByRole, getByText } = render(<AccessibleFileUpload />);
        const uploadArea = getByRole('button', { name: /upload contract files/i });
        
        const file = new File(['content'], 'test.pdf', { type: 'application/pdf' });
        const event = createEvent.drop(uploadArea);
        Object.defineProperty(event, 'dataTransfer', {
            value: { files: [file] }
        });
        
        fireEvent(uploadArea, event);
        
        await waitFor(() => {
            expect(getByText(/1 files ready for upload/i)).toBeInTheDocument();
        });
    });
    
    it('meets WCAG contrast requirements', () => {
        const { container } = render(<App />);
        const results = axe(container);
        expect(results).toHaveNoViolations();
    });
});
```

```bash
# Run backend tests
pytest tests/ -v --cov=src --cov-report=html

# Run frontend tests
npm test -- --coverage
npm run test:a11y  # Accessibility tests
```

### Level 3: API Documentation Test
```bash
# Start Flask development server
python app.py

# Verify API documentation
curl http://localhost:5000/api/docs
# Expected: Swagger UI HTML

# Test API endpoints via Swagger UI
# 1. Navigate to http://localhost:5000/api/docs
# 2. Expand endpoints
# 3. Use "Try it out" feature
# 4. Verify responses match documentation
```

### Level 4: Accessibility Testing
```bash
# Automated accessibility testing
npm run test:a11y

# Manual testing checklist:
# [ ] Tab through entire interface
# [ ] Test with screen reader (NVDA/JAWS)
# [ ] Verify focus indicators visible
# [ ] Test keyboard shortcuts
# [ ] Verify color contrast (Chrome DevTools)
# [ ] Test with browser zoom at 200%
```

### Level 5: Configuration Testing
```bash
# Test environment-based configuration
FLASK_ENV=development python app.py
# Verify: Debug mode enabled, verbose logging

FLASK_ENV=production python app.py
# Verify: Debug disabled, optimized settings

# Test dynamic configuration
curl -X POST http://localhost:5000/api/v1/config \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"chunk_size": 1000, "confidence_threshold": 0.8}'

# Verify configuration updated without restart
```

### Level 6: Theme Customization Test
```bash
# Start frontend development server
npm run dev

# Test theme customization:
# 1. Navigate to settings/theme
# 2. Change primary color
# 3. Verify live preview updates
# 4. Save theme
# 5. Refresh page
# 6. Verify theme persisted
```

### Level 7: End-to-End Testing
```bash
# Run Cypress E2E tests
npm run cypress:open

# Test complete workflow:
# 1. Upload contract
# 2. Monitor progress
# 3. View results
# 4. Export data
# 5. Customize theme
# 6. Test batch upload
```

## Final Validation Checklist
- [ ] All tests pass: Backend coverage >95%, Frontend coverage >90%
- [ ] No linting errors in backend or frontend
- [ ] API documentation auto-generated and accessible
- [ ] Theme customization working with persistence
- [ ] File validation comprehensive (type, size, content)
- [ ] Accessibility: Passes automated tests, keyboard navigable
- [ ] Configuration: Environment-based settings working
- [ ] Mobile responsive: Works on phones and tablets
- [ ] Performance: <3 second initial page load
- [ ] Error handling: Graceful failures with clear messages
- [ ] Batch processing: Handles 10+ files simultaneously
- [ ] Export functionality: CSV and JSON formats working

---

## Anti-Patterns to Avoid
- ❌ Don't hardcode configuration values - use environment variables
- ❌ Don't skip accessibility testing - it's not optional
- ❌ Don't use Flask-RESTX models for database - they're for docs only
- ❌ Don't ignore Material UI theme system - use it for consistency
- ❌ Don't validate files by extension only - check content
- ❌ Don't put secrets in frontend code - use environment variables
- ❌ Don't skip error boundaries - React apps need them
- ❌ Don't use inline styles - use Material UI's sx prop or theme
- ❌ Don't forget CORS configuration - required for API access
- ❌ Don't skip loading states - users need feedback

## Confidence Score: 9.5/10

This PRP provides exceptional context for implementing a modern, enterprise-ready contract analysis system:
- ✅ Modern Material UI implementation with accessibility focus
- ✅ Comprehensive API auto-documentation via Flask-RESTX
- ✅ Enterprise-grade configuration management
- ✅ Theme customization with live preview
- ✅ Extensive validation throughout the stack
- ✅ Production-ready patterns and best practices
- ✅ Clear testing strategies for all components
- ✅ Detailed implementation blueprints with gotchas

The 9.5/10 confidence reflects the comprehensive research, modern tech stack, enterprise patterns, and exceptional focus on developer experience and accessibility for successful implementation.