## FEATURE:

Dual Operation Modes
- GUI Mode: Interactive interface for single contract processing with drag-and-drop functionality
- Batch Mode: Automated processing of multiple contracts simultaneously for high-volume analysis
  
RAG-Powered Document Processing
- Intelligent Chunking: Contracts segmented by contractual sections (e.g., definitions, terms, schedules, exhibits) rather than arbitrary text blocks
- Vector Database Integration: Embedded contract sections for semantic search and retrieval of relevant clauses
- Cross-Reference Resolution: Automatically links defined terms in "Definitions" sections to their usage throughout the contract
- Large Document Handling: Efficiently processes contracts up to 1000+ pages through contextual chunking and retrieval

Comprehensive Data Extraction
- Client identification and contract metadata capture
- Contract naming and ID recognition
- Contract owner assignment tracking
- Context-Aware Date Extraction: Identifies contract start/end dates even when defined in separate definition sections
- Semantic COLA Detection: Finds COLA clauses regardless of location or varied terminology
- First COLA adjustment date identification with definition cross-referencing

Advanced Retrieval System
- Contextual Search: Retrieves relevant sections based on semantic similarity to target fields
- Definition Linking: Automatically resolves abbreviated terms and cross-references to full definitions
- Multi-Section Analysis: Correlates information across different contract sections for complete data extraction

Automated Output Generation
- Structured CSV export containing all extracted fields with source section references
- Confidence scoring based on retrieval relevance and extraction certainty
- Source citation showing which contract sections contributed to each extracted field

Quality Assurance
- Retrieval confidence scoring for each extracted data point
- Flagging of contracts with missing, ambiguous, or low-confidence COLA terms
- Section-level validation ensuring critical definitions are properly linked

## EXAMPLES:

- Use the examples provided in the "examples" folder for reference as how to write code and structure projects.
- the "BTMF_objectives_analyser-main" folder contains 
- it contains 2 folders: FE, containing all the frontend files, and BE containing all the backend files
- the main files in the FE folder are written in React using .jsx and .css files
- the main app.py file in the BE folder is wriiten in python using Flask and connects to Azure services.
- The sample_contracts folder contains sample contracts for reference. "synthetic_contract.pdf" file is an example of a contract that the system should accept.

## DOCUMENTATION:

Azure Search: https://learn.microsoft.com/en-us/azure/search/

## OTHER CONSIDERATIONS:

- Include a .env.example, README with instructions for setup including how to configure Azure Search.
- Include the project structure in the README.
- Virtual environment has already been set up with the necessary dependencies.
- Use python_dotenv and load_env() for environment variables

