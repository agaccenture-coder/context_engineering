"""
Configuration management for the contract analysis system.
"""

import os
import logging
from typing import Optional
from python_dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Config:
    """Application configuration class."""
    
    # Azure Search Configuration
    AZURE_SEARCH_ENDPOINT: str = os.environ.get("AZURE_SEARCH_ENDPOINT", "")
    AZURE_SEARCH_KEY: str = os.environ.get("AZURE_SEARCH_KEY", "")
    AZURE_SEARCH_INDEX: str = os.environ.get("AZURE_SEARCH_INDEX", "contracts-index")
    
    # Azure OpenAI Configuration
    AZURE_OPENAI_ENDPOINT: str = os.environ.get("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_KEY: str = os.environ.get("AZURE_OPENAI_KEY", "")
    AZURE_OPENAI_DEPLOYMENT: str = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = os.environ.get("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-ada-002")
    AZURE_OPENAI_API_VERSION: str = os.environ.get("AZURE_OPENAI_API_VERSION", "2023-05-15")
    
    # File Storage Configuration
    UPLOAD_FOLDER: str = os.environ.get("UPLOAD_FOLDER", "uploads")
    PROCESSED_FOLDER: str = os.environ.get("PROCESSED_FOLDER", "processed")
    MAX_FILE_SIZE: int = int(os.environ.get("MAX_FILE_SIZE", "104857600"))  # 100MB
    ALLOWED_EXTENSIONS: str = os.environ.get("ALLOWED_EXTENSIONS", ".pdf")
    
    # Flask Configuration
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    
    # PDF Processing Configuration
    CHUNK_SIZE: int = int(os.environ.get("CHUNK_SIZE", "800"))
    CHUNK_OVERLAP: int = int(os.environ.get("CHUNK_OVERLAP", "200"))
    MAX_BATCH_SIZE: int = int(os.environ.get("MAX_BATCH_SIZE", "100"))
    CONFIDENCE_THRESHOLD: float = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.7"))
    
    # Vector Search Configuration
    VECTOR_DIMENSIONS: int = 1536  # text-embedding-ada-002 dimensions
    SEARCH_TOP_K: int = 3
    VECTOR_SEARCH_CONFIG: str = "default"
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that all required configuration is present."""
        required_configs = [
            "AZURE_SEARCH_ENDPOINT",
            "AZURE_SEARCH_KEY", 
            "AZURE_OPENAI_ENDPOINT",
            "AZURE_OPENAI_KEY",
        ]
        
        missing_configs = []
        for config_key in required_configs:
            if not getattr(cls, config_key):
                missing_configs.append(config_key)
        
        if missing_configs:
            logger.error(f"Missing required configuration: {', '.join(missing_configs)}")
            return False
        
        return True
    
    @classmethod
    def get_allowed_extensions(cls) -> list[str]:
        """Get list of allowed file extensions."""
        return [ext.strip() for ext in cls.ALLOWED_EXTENSIONS.split(',')]

# Global configuration instance
config = Config()

# Validate configuration on import
if not config.validate_config():
    logger.warning("Configuration validation failed. Some features may not work properly.")