"""
Azure Search integration service for contract analysis.

This service provides hybrid search capabilities (vector + keyword) for contract
documents using Azure AI Search, as specified in the PRP.
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional, Union
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.models import VectorizedQuery, SearchResults
from azure.search.documents.indexes.models import (
    SearchIndex,
    SearchField,
    SearchFieldDataType,
    VectorSearch,
    VectorSearchConfiguration,
    VectorSearchAlgorithmKind,
    VectorSearchProfile,
    VectorSearchAlgorithmMetric,
    HnswAlgorithmConfiguration,
    SimpleField,
    SearchableField,
    ComplexField,
)
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import ResourceNotFoundError
import openai
from ..config import config
from .chunking import DocumentChunk

logger = logging.getLogger(__name__)


class AzureSearchManager:
    """
    Azure Search manager for contract analysis with hybrid search capabilities.
    
    Implements vector search, keyword search, and hybrid search patterns
    as recommended in the PRP for optimal retrieval performance.
    """
    
    def __init__(self, endpoint: str = None, key: str = None, index_name: str = None):
        self.endpoint = endpoint or config.AZURE_SEARCH_ENDPOINT
        self.key = key or config.AZURE_SEARCH_KEY
        self.index_name = index_name or config.AZURE_SEARCH_INDEX
        
        # Validate configuration
        if not all([self.endpoint, self.key, self.index_name]):
            raise ValueError("Azure Search configuration is incomplete")
        
        # Initialize clients
        self.credential = AzureKeyCredential(self.key)
        self.search_client = SearchClient(
            endpoint=self.endpoint,
            index_name=self.index_name,
            credential=self.credential
        )
        self.index_client = SearchIndexClient(
            endpoint=self.endpoint,
            credential=self.credential
        )
        
        # Initialize OpenAI for embeddings
        self._initialize_openai()
        
        self.logger = logging.getLogger(__name__)
    
    def _initialize_openai(self):
        """Initialize OpenAI client for embeddings."""
        openai.api_type = "azure"
        openai.api_base = config.AZURE_OPENAI_ENDPOINT
        openai.api_version = config.AZURE_OPENAI_API_VERSION
        openai.api_key = config.AZURE_OPENAI_KEY
    
    async def create_index_if_not_exists(self) -> bool:
        """
        Create Azure Search index if it doesn't exist.
        
        Returns:
            True if index was created or already exists, False otherwise
        """
        try:
            # Check if index exists
            if await self._index_exists():
                self.logger.info(f"Search index '{self.index_name}' already exists")
                return True
            
            # Create index
            index = self._create_index_definition()
            self.index_client.create_index(index)
            
            self.logger.info(f"Created search index '{self.index_name}'")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating search index: {str(e)}")
            return False
    
    def _index_exists(self) -> bool:
        """Check if the search index exists."""
        try:
            self.index_client.get_index(self.index_name)
            return True
        except ResourceNotFoundError:
            return False
        except Exception as e:
            self.logger.error(f"Error checking if index exists: {str(e)}")
            return False
    
    def _create_index_definition(self) -> SearchIndex:
        """
        Create the search index definition with vector search capabilities.
        
        Returns:
            SearchIndex object with proper field mappings
        """
        # Define index fields
        fields = [
            SimpleField(name="id", type=SearchFieldDataType.String, key=True),
            SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="standard.lucene"),
            SearchField(
                name="content_vector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=config.VECTOR_DIMENSIONS,
                vector_search_profile_name="myHnswProfile"
            ),
            SimpleField(name="document_id", type=SearchFieldDataType.String, filterable=True),
            SimpleField(name="section", type=SearchFieldDataType.String, filterable=True, facetable=True),
            SearchableField(name="section_title", type=SearchFieldDataType.String),
            SimpleField(name="pages", type=SearchFieldDataType.Collection(SearchFieldDataType.Int32), filterable=True),
            SimpleField(name="cross_references", type=SearchFieldDataType.Collection(SearchFieldDataType.String), filterable=True),
            SimpleField(name="confidence", type=SearchFieldDataType.Double, filterable=True),
            SimpleField(name="start_pos", type=SearchFieldDataType.Int32),
            SimpleField(name="end_pos", type=SearchFieldDataType.Int32),
            SimpleField(name="definition_term", type=SearchFieldDataType.String, filterable=True),
            SimpleField(name="cola_clause", type=SearchFieldDataType.Boolean, filterable=True),
        ]
        
        # Configure vector search
        vector_search = VectorSearch(
            algorithms=[
                HnswAlgorithmConfiguration(
                    name="myHnsw",
                    kind=VectorSearchAlgorithmKind.HNSW,
                    parameters={
                        "m": 4,
                        "efConstruction": 400,
                        "efSearch": 500,
                        "metric": VectorSearchAlgorithmMetric.COSINE
                    }
                )
            ],
            profiles=[
                VectorSearchProfile(
                    name="myHnswProfile",
                    algorithm_configuration_name="myHnsw",
                )
            ]
        )
        
        # Create index
        index = SearchIndex(
            name=self.index_name,
            fields=fields,
            vector_search=vector_search
        )
        
        return index
    
    async def index_documents(self, chunks: List[DocumentChunk]) -> bool:
        """
        Index document chunks in Azure Search.
        
        Args:
            chunks: List of DocumentChunk objects to index
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not chunks:
                self.logger.warning("No chunks to index")
                return True
            
            # Convert chunks to search documents
            documents = []
            for chunk in chunks:
                # Generate embedding for chunk content
                embedding = await self._generate_embedding(chunk.content)
                
                # Create search document
                doc = chunk.to_dict()
                doc['content_vector'] = embedding
                
                documents.append(doc)
            
            # Index documents in batches
            batch_size = 1000  # Azure Search limit
            for i in range(0, len(documents), batch_size):
                batch = documents[i:i + batch_size]
                
                result = self.search_client.upload_documents(documents=batch)
                
                # Check for errors
                failed_docs = [doc for doc in result if not doc.succeeded]
                if failed_docs:
                    self.logger.warning(f"Failed to index {len(failed_docs)} documents")
                    for doc in failed_docs:
                        self.logger.error(f"Index error: {doc.error_message}")
                
                self.logger.info(f"Indexed batch {i//batch_size + 1}: {len(batch)} documents")
            
            self.logger.info(f"Successfully indexed {len(documents)} documents")
            return True
            
        except Exception as e:
            self.logger.error(f"Error indexing documents: {str(e)}")
            return False
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using Azure OpenAI.
        
        Args:
            text: Text to generate embedding for
            
        Returns:
            List of embedding values
        """
        try:
            response = openai.Embedding.create(
                deployment_id=config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
                input=text
            )
            
            return response['data'][0]['embedding']
            
        except Exception as e:
            self.logger.error(f"Error generating embedding: {str(e)}")
            # Return zero vector as fallback
            return [0.0] * config.VECTOR_DIMENSIONS
    
    async def hybrid_search(self, query: str, filter_expr: str = None, top: int = None) -> List[Dict[str, Any]]:
        """
        Perform hybrid search (vector + keyword) for optimal results.
        
        Args:
            query: Search query string
            filter_expr: Optional filter expression
            top: Number of results to return
            
        Returns:
            List of search results with relevance scores
        """
        try:
            top = top or config.SEARCH_TOP_K
            
            # Generate query embedding
            query_embedding = await self._generate_embedding(query)
            
            # Create vector query
            vector_query = VectorizedQuery(
                vector=query_embedding,
                k_nearest_neighbors=top,
                fields="content_vector"
            )
            
            # Perform hybrid search
            results = self.search_client.search(
                search_text=query,
                vector_queries=[vector_query],
                filter=filter_expr,
                top=top,
                select=[
                    "id", "content", "document_id", "section", "section_title",
                    "pages", "cross_references", "confidence", "definition_term", "cola_clause"
                ]
            )
            
            # Convert results to list
            search_results = []
            for result in results:
                search_result = {
                    'id': result.get('id'),
                    'content': result.get('content'),
                    'document_id': result.get('document_id'),
                    'section': result.get('section'),
                    'section_title': result.get('section_title'),
                    'pages': result.get('pages', []),
                    'cross_references': result.get('cross_references', []),
                    'confidence': result.get('confidence', 0.0),
                    'definition_term': result.get('definition_term'),
                    'cola_clause': result.get('cola_clause', False),
                    'search_score': result.get('@search.score', 0.0),
                    'search_reranker_score': result.get('@search.reranker_score')
                }
                search_results.append(search_result)
            
            self.logger.info(f"Hybrid search returned {len(search_results)} results")
            return search_results
            
        except Exception as e:
            self.logger.error(f"Error in hybrid search: {str(e)}")
            return []
    
    async def vector_search(self, query: str, filter_expr: str = None, top: int = None) -> List[Dict[str, Any]]:
        """
        Perform pure vector search for semantic similarity.
        
        Args:
            query: Search query string
            filter_expr: Optional filter expression
            top: Number of results to return
            
        Returns:
            List of search results with similarity scores
        """
        try:
            top = top or config.SEARCH_TOP_K
            
            # Generate query embedding
            query_embedding = await self._generate_embedding(query)
            
            # Create vector query
            vector_query = VectorizedQuery(
                vector=query_embedding,
                k_nearest_neighbors=top,
                fields="content_vector"
            )
            
            # Perform vector search
            results = self.search_client.search(
                search_text=None,  # No keyword search
                vector_queries=[vector_query],
                filter=filter_expr,
                top=top,
                select=[
                    "id", "content", "document_id", "section", "section_title",
                    "pages", "cross_references", "confidence", "definition_term", "cola_clause"
                ]
            )
            
            # Convert results to list
            search_results = []
            for result in results:
                search_result = {
                    'id': result.get('id'),
                    'content': result.get('content'),
                    'document_id': result.get('document_id'),
                    'section': result.get('section'),
                    'section_title': result.get('section_title'),
                    'pages': result.get('pages', []),
                    'cross_references': result.get('cross_references', []),
                    'confidence': result.get('confidence', 0.0),
                    'definition_term': result.get('definition_term'),
                    'cola_clause': result.get('cola_clause', False),
                    'search_score': result.get('@search.score', 0.0),
                    'search_reranker_score': result.get('@search.reranker_score')
                }
                search_results.append(search_result)
            
            self.logger.info(f"Vector search returned {len(search_results)} results")
            return search_results
            
        except Exception as e:
            self.logger.error(f"Error in vector search: {str(e)}")
            return []
    
    async def keyword_search(self, query: str, filter_expr: str = None, top: int = None) -> List[Dict[str, Any]]:
        """
        Perform keyword search for exact term matches.
        
        Args:
            query: Search query string
            filter_expr: Optional filter expression
            top: Number of results to return
            
        Returns:
            List of search results with relevance scores
        """
        try:
            top = top or config.SEARCH_TOP_K
            
            # Perform keyword search
            results = self.search_client.search(
                search_text=query,
                filter=filter_expr,
                top=top,
                select=[
                    "id", "content", "document_id", "section", "section_title",
                    "pages", "cross_references", "confidence", "definition_term", "cola_clause"
                ]
            )
            
            # Convert results to list
            search_results = []
            for result in results:
                search_result = {
                    'id': result.get('id'),
                    'content': result.get('content'),
                    'document_id': result.get('document_id'),
                    'section': result.get('section'),
                    'section_title': result.get('section_title'),
                    'pages': result.get('pages', []),
                    'cross_references': result.get('cross_references', []),
                    'confidence': result.get('confidence', 0.0),
                    'definition_term': result.get('definition_term'),
                    'cola_clause': result.get('cola_clause', False),
                    'search_score': result.get('@search.score', 0.0),
                    'search_reranker_score': result.get('@search.reranker_score')
                }
                search_results.append(search_result)
            
            self.logger.info(f"Keyword search returned {len(search_results)} results")
            return search_results
            
        except Exception as e:
            self.logger.error(f"Error in keyword search: {str(e)}")
            return []
    
    async def search_by_section(self, section_type: str, document_id: str = None, top: int = None) -> List[Dict[str, Any]]:
        """
        Search for content by section type.
        
        Args:
            section_type: Type of section to search for
            document_id: Optional document ID to filter by
            top: Number of results to return
            
        Returns:
            List of search results from specified section
        """
        # Build filter expression
        filter_expr = f"section eq '{section_type}'"
        if document_id:
            filter_expr += f" and document_id eq '{document_id}'"
        
        return await self.keyword_search(
            query="*",  # Match all
            filter_expr=filter_expr,
            top=top
        )
    
    async def search_definitions(self, term: str, document_id: str = None) -> List[Dict[str, Any]]:
        """
        Search for definition of a specific term.
        
        Args:
            term: Term to find definition for
            document_id: Optional document ID to filter by
            
        Returns:
            List of definition results
        """
        # Build filter expression
        filter_expr = f"section eq 'definitions'"
        if document_id:
            filter_expr += f" and document_id eq '{document_id}'"
        
        # Search for term in definitions
        return await self.hybrid_search(
            query=term,
            filter_expr=filter_expr,
            top=5
        )
    
    async def search_cola_clauses(self, document_id: str = None) -> List[Dict[str, Any]]:
        """
        Search for COLA clauses in documents.
        
        Args:
            document_id: Optional document ID to filter by
            
        Returns:
            List of COLA clause results
        """
        # Build filter expression
        filter_expr = "cola_clause eq true"
        if document_id:
            filter_expr += f" and document_id eq '{document_id}'"
        
        return await self.hybrid_search(
            query="COLA cost of living adjustment salary increase",
            filter_expr=filter_expr,
            top=10
        )
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete all chunks for a specific document.
        
        Args:
            document_id: Document ID to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Search for all chunks of this document
            results = await self.keyword_search(
                query="*",
                filter_expr=f"document_id eq '{document_id}'",
                top=10000  # Large number to get all chunks
            )
            
            if not results:
                self.logger.info(f"No chunks found for document {document_id}")
                return True
            
            # Delete chunks
            documents_to_delete = [{'id': result['id']} for result in results]
            
            result = self.search_client.delete_documents(documents=documents_to_delete)
            
            # Check for errors
            failed_docs = [doc for doc in result if not doc.succeeded]
            if failed_docs:
                self.logger.warning(f"Failed to delete {len(failed_docs)} documents")
                return False
            
            self.logger.info(f"Successfully deleted {len(documents_to_delete)} chunks for document {document_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting document {document_id}: {str(e)}")
            return False
    
    async def get_document_statistics(self, document_id: str) -> Dict[str, Any]:
        """
        Get statistics for a document.
        
        Args:
            document_id: Document ID to get statistics for
            
        Returns:
            Dictionary with document statistics
        """
        try:
            # Get all chunks for document
            results = await self.keyword_search(
                query="*",
                filter_expr=f"document_id eq '{document_id}'",
                top=10000
            )
            
            if not results:
                return {'error': 'Document not found'}
            
            # Calculate statistics
            sections = set(result['section'] for result in results)
            pages = set()
            total_confidence = 0
            cola_clauses = 0
            definitions = 0
            
            for result in results:
                pages.update(result.get('pages', []))
                total_confidence += result.get('confidence', 0)
                if result.get('cola_clause'):
                    cola_clauses += 1
                if result.get('section') == 'definitions':
                    definitions += 1
            
            stats = {
                'document_id': document_id,
                'total_chunks': len(results),
                'sections': list(sections),
                'section_count': len(sections),
                'pages': sorted(list(pages)),
                'page_count': len(pages),
                'average_confidence': total_confidence / len(results) if results else 0,
                'cola_clauses': cola_clauses,
                'definitions': definitions
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting document statistics: {str(e)}")
            return {'error': str(e)}
    
    def get_index_statistics(self) -> Dict[str, Any]:
        """
        Get statistics for the search index.
        
        Returns:
            Dictionary with index statistics
        """
        try:
            index_stats = self.index_client.get_index_statistics(self.index_name)
            
            return {
                'document_count': index_stats.document_count,
                'storage_size': index_stats.storage_size,
                'index_name': self.index_name,
                'endpoint': self.endpoint
            }
            
        except Exception as e:
            self.logger.error(f"Error getting index statistics: {str(e)}")
            return {'error': str(e)}