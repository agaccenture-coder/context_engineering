"""
Configuration management for the contract analysis system.

Handles environment variables and provides typed configuration classes.
"""

import os
from dataclasses import dataclass
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class AzureDocumentIntelligenceConfig:
    """Configuration for Azure Document Intelligence service."""
    endpoint: str
    api_key: str
    api_version: str = "2024-10-21"
    
    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT is required")
        if not self.api_key:
            raise ValueError("AZURE_DOCUMENT_INTELLIGENCE_API_KEY is required")

@dataclass
class AzureSearchConfig:
    """Configuration for Azure AI Search service."""
    endpoint: str
    api_key: str
    index_name: str
    
    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("AZURE_SEARCH_ENDPOINT is required")
        if not self.api_key:
            raise ValueError("AZURE_SEARCH_API_KEY is required")
        if not self.index_name:
            raise ValueError("AZURE_SEARCH_INDEX_NAME is required")

@dataclass
class AzureOpenAIConfig:
    """Configuration for Azure OpenAI service."""
    endpoint: str
    api_key: str
    deployment_name: str
    embedding_deployment: str
    api_version: str
    
    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")
        if not self.api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not self.deployment_name:
            raise ValueError("AZURE_OPENAI_DEPLOYMENT_NAME is required")
        if not self.embedding_deployment:
            raise ValueError("AZURE_OPENAI_EMBEDDING_DEPLOYMENT is required")

@dataclass
class FileProcessingConfig:
    """Configuration for file processing settings."""
    max_file_size_mb: int
    chunk_size: int
    chunk_overlap: int
    confidence_threshold: float
    uploads_dir: str = "uploads"
    processed_dir: str = "processed"
    
    def __post_init__(self):
        os.makedirs(self.uploads_dir, exist_ok=True)
        os.makedirs(self.processed_dir, exist_ok=True)

@dataclass
class FlaskConfig:
    """Configuration for Flask application."""
    env: str
    debug: bool
    cors_origins: List[str]
    log_level: str
    log_file: str

class Config:
    """Main configuration class that aggregates all service configurations."""
    
    def __init__(self):
        self.document_intelligence = AzureDocumentIntelligenceConfig(
            endpoint=os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", ""),
            api_key=os.getenv("AZURE_DOCUMENT_INTELLIGENCE_API_KEY", "")
        )
        
        self.search = AzureSearchConfig(
            endpoint=os.getenv("AZURE_SEARCH_ENDPOINT", ""),
            api_key=os.getenv("AZURE_SEARCH_API_KEY", ""),
            index_name=os.getenv("AZURE_SEARCH_INDEX_NAME", "contract-analysis")
        )
        
        self.openai = AzureOpenAIConfig(
            endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
            api_key=os.getenv("AZURE_OPENAI_API_KEY", ""),
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o"),
            embedding_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-ada-002"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "")
        )
        
        self.file_processing = FileProcessingConfig(
            max_file_size_mb=int(os.getenv("MAX_FILE_SIZE_MB", "500")),
            chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
            chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "200")),
            confidence_threshold=float(os.getenv("CONFIDENCE_THRESHOLD", "0.8"))
        )
        
        cors_origins_str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
        self.flask = FlaskConfig(
            env=os.getenv("FLASK_ENV", "development"),
            debug=os.getenv("FLASK_DEBUG", "True").lower() == "true",
            cors_origins=cors_origins_str.split(","),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_file=os.getenv("LOG_FILE", "contract_analysis.log")
        )

# Global configuration instance
config = Config()