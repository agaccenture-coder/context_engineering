"""
Azure AI Search service for contract analysis.

Handles search index creation, document embedding, hybrid search,
and semantic retrieval for RAG-powered contract analysis.
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.models import VectorizedQuery
from azure.search.documents.indexes.models import (
    SearchIndex,
    SimpleField,
    SearchableField,
    VectorSearch,
    VectorSearchProfile,
    VectorSearchAlgorithmConfiguration,
    HnswAlgorithmConfiguration,
    SemanticConfiguration,
    SemanticSearch,
    SemanticPrioritizedFields,
    SemanticField,
    SearchFieldDataType
)
import openai
from openai import AzureOpenAI

from ..config import AzureSearchConfig, AzureOpenAIConfig
from .chunking_service import ContractChunk

logger = logging.getLogger(__name__)

class AzureSearchService:
    """
    Azure AI Search service for contract analysis.
    
    Provides hybrid search capabilities combining vector similarity
    and keyword search with semantic reranking.
    """
    
    def __init__(self, search_config: AzureSearchConfig, openai_config: AzureOpenAIConfig):
        """
        Initialize the Azure Search service.
        
        Args:
            search_config: Azure Search configuration
            openai_config: Azure OpenAI configuration for embeddings
        """
        self.search_config = search_config
        self.openai_config = openai_config
        
        # Initialize search clients
        self.search_client = SearchClient(
            endpoint=search_config.endpoint,
            index_name=search_config.index_name,
            credential=AzureKeyCredential(search_config.api_key)
        )
        
        self.index_client = SearchIndexClient(
            endpoint=search_config.endpoint,
            credential=AzureKeyCredential(search_config.api_key)
        )
        
        # Initialize OpenAI client for embeddings
        self.openai_client = AzureOpenAI(
            azure_endpoint=openai_config.endpoint,
            api_key=openai_config.api_key,
            api_version=openai_config.api_version
        )
        
        logger.info("Azure Search service initialized")
    
    async def create_index_if_not_exists(self) -> bool:
        """
        Create the search index if it doesn't exist.
        
        Returns:
            True if index was created or already exists
        """
        try:
            # Check if index exists
            try:
                existing_index = self.index_client.get_index(self.search_config.index_name)
                logger.info(f"Index {self.search_config.index_name} already exists")
                return True
            except Exception:
                logger.info(f"Creating new index: {self.search_config.index_name}")
            
            # Define index fields
            fields = [
                SimpleField(name="chunk_id", type=SearchFieldDataType.String, key=True),
                SimpleField(name="document_id", type=SearchFieldDataType.String, filterable=True),
                SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
                SimpleField(name="section_type", type=SearchFieldDataType.String, filterable=True, facetable=True),
                SearchableField(name="section_title", type=SearchFieldDataType.String),
                SimpleField(name="content_length", type=SearchFieldDataType.Int32, filterable=True),
                SimpleField(name="has_definitions", type=SearchFieldDataType.Boolean, filterable=True),
                SimpleField(name="has_cross_references", type=SearchFieldDataType.Boolean, filterable=True),
                SearchableField(name="definitions", type=SearchFieldDataType.String),
                SearchableField(name="cross_references", type=SearchFieldDataType.String),
                # Vector field for embeddings
                SearchableField(
                    name="content_vector",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True,
                    vector_search_dimensions=1536,  # text-embedding-ada-002 dimensions
                    vector_search_profile_name="myHnswProfile"
                )
            ]
            
            # Configure vector search
            vector_search = VectorSearch(
                profiles=[
                    VectorSearchProfile(
                        name="myHnswProfile",
                        algorithm_configuration_name="myHnsw"
                    )
                ],
                algorithms=[
                    HnswAlgorithmConfiguration(
                        name="myHnsw"
                    )
                ]
            )
            
            # Configure semantic search
            semantic_config = SemanticConfiguration(
                name="default",
                prioritized_fields=SemanticPrioritizedFields(
                    title_field=SemanticField(field_name="section_title"),
                    content_fields=[SemanticField(field_name="content")],
                    keywords_fields=[SemanticField(field_name="section_type")]
                )
            )
            
            semantic_settings = SemanticSearch(configurations=[semantic_config])
            
            # Create the index
            index = SearchIndex(
                name=self.search_config.index_name,
                fields=fields,
                vector_search=vector_search,
                semantic_search=semantic_settings
            )
            
            result = self.index_client.create_index(index)
            logger.info(f"Index created successfully: {result.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create index: {str(e)}")
            raise
    
    async def index_chunks(self, chunks: List[ContractChunk]) -> bool:
        """
        Index contract chunks in Azure Search.
        
        Args:
            chunks: List of ContractChunk objects to index
            
        Returns:
            True if indexing succeeded
        """
        try:
            if not chunks:
                logger.warning("No chunks to index")
                return True
            
            logger.info(f"Indexing {len(chunks)} chunks")
            
            # Prepare documents for indexing
            documents = []
            for chunk in chunks:
                # Generate embedding for chunk content
                embedding = await self._generate_embedding(chunk.content)
                
                # Prepare document
                doc = {
                    "chunk_id": chunk.chunk_id,
                    "document_id": chunk.document_id,
                    "content": chunk.content,
                    "section_type": chunk.section_type,
                    "section_title": chunk.section_title or "",
                    "content_length": len(chunk.content),
                    "has_definitions": len(chunk.definitions) > 0,
                    "has_cross_references": len(chunk.cross_references) > 0,
                    "definitions": " | ".join([f"{k}: {v}" for k, v in chunk.definitions.items()]),
                    "cross_references": " | ".join([str(ref) for ref in chunk.cross_references]),
                    "content_vector": embedding
                }
                documents.append(doc)
            
            # Upload documents in batches
            batch_size = 50

            VALID_FIELDS = {
                "id", "chunk_id", "document_id",
                "content", "content_vector",
                "section_type", "section_title",
                "page_numbers", "cross_references",
                "confidence_score",
                "is_definition", "is_cola_clause",
                "is_financial", "is_date_reference",
                "extraction_timestamp",
            }

            COLLECTION_FIELDS = {"content_vector", "page_numbers", "cross_references"}

            # This basically makes sure its all in the expected input for the index (found from get_schema.py)

            def normalise(doc: dict) -> dict:
                # strip anything the index doesn’t recognise
                doc = {key: value for key, value in doc.items() if key in VALID_FIELDS}

                # make sure collection fields are arrays
                for name in COLLECTION_FIELDS:
                    if name in doc and not isinstance(doc[name], list):
                        doc[name] = [doc[name]]

                return doc

            for i in range(0, len(documents), batch_size):
                batch = [normalise(d) for d in documents[i : i + batch_size]]

                result = self.search_client.upload_documents(documents=batch)
                
                # Check for failures
                failed_docs = [doc for doc in result if not doc.succeeded]
                if failed_docs:
                    logger.warning(f"Failed to index {len(failed_docs)} documents in batch {i//batch_size + 1}")
                else:
                    logger.info(f"Successfully indexed batch {i//batch_size + 1} ({len(batch)} documents)")
            
            logger.info(f"Indexing completed for {len(chunks)} chunks")
            return True
            
        except Exception as e:
            logger.error(f"Indexing failed: {str(e)}")
            raise
    
    async def search_relevant_sections(self, query: str, document_id: Optional[str] = None, 
                                     k: int = 5, section_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant contract sections using hybrid search.
        
        Args:
            query: Search query
            document_id: Optional document ID to filter by
            k: Number of results to return
            section_types: Optional list of section types to filter by
            
        Returns:
            List of search results with content and metadata
        """
        try:
            # Generate query embedding
            query_vector = await self._generate_embedding(query)
            
            # Build vector query
            vector_query = VectorizedQuery(
                vector=query_vector,
                k_nearest_neighbors=k,
                fields="content_vector"
            )
            
            # Build filter
            filters = []
            if document_id:
                filters.append(f"document_id eq '{document_id}'")
            if section_types:
                section_filter = " or ".join([f"section_type eq '{st}'" for st in section_types])
                filters.append(f"({section_filter})")
            
            filter_expression = " and ".join(filters) if filters else None
            
            # Perform hybrid search
            results = self.search_client.search(
                search_text=query,
                vector_queries=[vector_query],
                query_type="semantic",
                semantic_configuration_name="default",
                select=["chunk_id", "document_id", "content", "section_type", "section_title", 
                       "definitions", "cross_references"],
                filter=filter_expression,
                top=k
            )
            
            # Process results
            search_results = []
            for result in results:
                search_results.append({
                    "chunk_id": result["chunk_id"],
                    "document_id": result["document_id"],
                    "content": result["content"],
                    "section_type": result["section_type"],
                    "section_title": result.get("section_title", ""),
                    "definitions": result.get("definitions", ""),
                    "cross_references": result.get("cross_references", ""),
                    "score": result.get("@search.score", 0.0),
                    "reranker_score": result.get("@search.reranker_score")
                })
            
            logger.info(f"Found {len(search_results)} relevant sections for query: {query[:50]}...")
            return search_results
            
        except Exception as e:
            logger.error(f"Search failed for query '{query}': {str(e)}")
            return []
    
    async def search_by_section_type(self, section_type: str, document_id: str, 
                                   k: int = 10) -> List[Dict[str, Any]]:
        """
        Search for specific section types within a document.
        
        Args:
            section_type: Type of section to search for
            document_id: Document ID to search within
            k: Maximum number of results
            
        Returns:
            List of matching sections
        """
        try:
            results = self.search_client.search(
                search_text="*",
                filter=f"document_id eq '{document_id}' and section_type eq '{section_type}'",
                select=["chunk_id", "content", "section_title", "definitions", "cross_references"],
                top=k
            )
            
            return [dict(result) for result in results]
            
        except Exception as e:
            logger.error(f"Section type search failed: {str(e)}")
            return []
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using Azure OpenAI.
        
        Args:
            text: Text to embed
            
        Returns:
            List of embedding values
        """
        try:
            # Truncate text if too long (ada-002 has 8192 token limit)
            if len(text) > 8000:  # Conservative limit
                text = text[:8000]
            
            response = self.openai_client.embeddings.create(
                input=text,
                model=self.openai_config.embedding_deployment
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"Embedding generation failed: {str(e)}")
            # Return zero vector as fallback
            return [0.0] * 1536
    
    async def delete_document_chunks(self, document_id: str) -> bool:
        """
        Delete all chunks for a specific document.
        
        Args:
            document_id: Document ID to delete
            
        Returns:
            True if deletion succeeded
        """
        try:
            # Search for all chunks of the document
            results = self.search_client.search(
                search_text="*",
                filter=f"document_id eq '{document_id}'",
                select=["chunk_id"],
                top=1000
            )
            
            # Delete the chunks
            chunk_ids = [{"chunk_id": result["chunk_id"]} for result in results]
            if chunk_ids:
                self.search_client.delete_documents(documents=chunk_ids)
                logger.info(f"Deleted {len(chunk_ids)} chunks for document {document_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete chunks for document {document_id}: {str(e)}")
            return False
    
    def index_exists(self) -> bool:
        """
        Check if the search index exists.
        
        Returns:
            True if index exists
        """
        try:
            self.index_client.get_index(self.search_config.index_name) 
            return True
        except Exception:
            return False