"""
Test suite for contract analysis system.
"""

import pytest
import os
from pathlib import Path

# Test configuration
TEST_DATA_DIR = Path(__file__).parent / "test_data"
SAMPLE_CONTRACT_PATH = Path(__file__).parent.parent.parent.parent / "examples" / "sample_contracts" / "synthetic_contract.pdf"

# Test fixtures and utilities
@pytest.fixture
def sample_contract_path():
    """Fixture providing path to sample contract for testing."""
    return str(SAMPLE_CONTRACT_PATH)

@pytest.fixture
def test_config():
    """Fixture providing test configuration."""
    return {
        "AZURE_SEARCH_ENDPOINT": "https://test-search.search.windows.net",
        "AZURE_SEARCH_KEY": "test-key",
        "AZURE_SEARCH_INDEX": "test-contracts-index",
        "CHUNK_SIZE": 800,
        "CHUNK_OVERLAP": 200,
        "CONFIDENCE_THRESHOLD": 0.7,
    }