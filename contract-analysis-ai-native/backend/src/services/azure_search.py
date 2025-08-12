"""
Azure AI Search service for contract analysis.

Handles search index creation, document embedding, hybrid search,
and semantic retrieval for RAG-powered contract analysis.
"""

import logging
import asyncio
import json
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
    
    async def recreate_index_with_new_dimensions(self) -> bool:
        """
        Recreate the search index with updated vector dimensions.
        WARNING: This will delete all existing data.
        
        Returns:
            True if index was recreated successfully
        """
        try:
            # Delete existing index if it exists
            try:
                self.index_client.delete_index(self.search_config.index_name)
                logger.info(f"Deleted existing index: {self.search_config.index_name}")
            except Exception:
                logger.info(f"Index {self.search_config.index_name} did not exist or could not be deleted")
            
            # Create new index with correct dimensions
            return await self._create_index()
            
        except Exception as e:
            logger.error(f"Failed to recreate index: {str(e)}")
            raise

    async def _create_index(self) -> bool:
        """
        Create the search index with current configuration.
        
        Returns:
            True if index was created successfully
        """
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
                vector_search_dimensions=3072,  # text-embedding-3-large dimensions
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

    async def create_index_if_not_exists(self) -> bool:
        """
        Create the search index if it doesn't exist, or recreate if dimensions are wrong.
        
        Returns:
            True if index was created or already exists with correct dimensions
        """
        try:
            # Check if index exists
            try:
                existing_index = self.index_client.get_index(self.search_config.index_name)
                logger.info(f"Index {self.search_config.index_name} already exists")
                
                # Check if the existing index has the correct vector dimensions
                for field in existing_index.fields:
                    if field.name == "content_vector" and hasattr(field, 'vector_search_dimensions'):
                        current_dims = field.vector_search_dimensions
                        required_dims = 3072
                        
                        if current_dims != required_dims:
                            logger.warning(f"Index has {current_dims} dimensions, but we need {required_dims}. Recreating index...")
                            return await self.recreate_index_with_new_dimensions()
                        else:
                            logger.info(f"Index has correct dimensions ({current_dims})")
                
                return True
                
            except Exception as e:
                if "NotFound" in str(type(e)) or "ResourceNotFound" in str(e):
                    logger.info(f"Index {self.search_config.index_name} not found. Creating new index...")
                else:
                    logger.warning(f"Error checking existing index: {e}. Creating new index...")
            
            return await self._create_index()
            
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
            
            # Generate embeddings for all chunks in batch
            chunk_texts = []
            valid_chunks = []
            
            for chunk in chunks:
                if not chunk.chunk_id or chunk.chunk_id.strip() == "":
                    logger.error(f"Invalid chunk_id for document {chunk.document_id}: {chunk.chunk_id}")
                    continue
                
                valid_chunks.append(chunk)
                # Truncate text if too long (ada-002 has 8192 token limit)
                text = chunk.content
                if len(text) > 8000:  # Conservative limit
                    text = text[:8000]
                chunk_texts.append(text)
            
            if not valid_chunks:
                logger.error("No valid chunks to index")
                return False
            
            # Generate embeddings in batch
            logger.info(f"Generating embeddings for {len(chunk_texts)} chunks")
            embeddings = await self._generate_embeddings_batch(chunk_texts)
            
            if not embeddings:
                logger.error("Failed to generate embeddings - aborting indexing")
                return False
            
            # Prepare documents for indexing
            documents = []
            for chunk, embedding in zip(valid_chunks, embeddings):
                if embedding is None:  # Skip chunks where embedding failed
                    logger.warning(f"Skipping chunk {chunk.chunk_id} due to embedding failure")
                    continue
                    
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
                
                # Debug: Let's also include 'id' field pointing to chunk_id for Azure Search compatibility
                # Some Azure Search configurations expect the key field to be accessible as 'id'
                doc["id"] = chunk.chunk_id
                documents.append(doc)
            
            # Upload documents in batches
            batch_size = 50

            # These fields are from the actual index schema (found from get_schema.py)
            # Note: Only include fields we actually send
            VALID_FIELDS = {
                "id", "chunk_id", "document_id",
                "content", "content_vector",
                "section_type", "section_title",
                "content_length",
                "has_definitions", "has_cross_references",
                "definitions", "cross_references"
            }

            COLLECTION_FIELDS = {"content_vector"}  # Only content_vector is a Collection type in the schema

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
                # Debug: Log raw document before normalization
                if documents[i:i+1]:
                    logger.info("Raw document before normalization:")
                    for key, value in documents[i].items():
                        if isinstance(value, list) and key != 'content_vector':
                            logger.warning(f"PRE-NORM: Field '{key}' is already an array with {len(value)} items")
                
                batch = [normalise(d) for d in documents[i : i + batch_size]]
                
                # Debug logging
                if batch:
                    logger.info(f"Sample document keys in batch: {list(batch[0].keys())}")
                    logger.info(f"Sample chunk_id value: '{batch[0].get('chunk_id', 'MISSING')}'")
                    logger.info(f"Sample id value: '{batch[0].get('id', 'MISSING')}'")
                    
                    # Debug: Check what cross_references looks like after normalization
                    if 'cross_references' in batch[0]:
                        cr_value = batch[0]['cross_references']
                        logger.info(f"Sample cross_references type: {type(cr_value)}, value: {cr_value[:100] if isinstance(cr_value, str) else cr_value}")
                    
                    # Debug: Log all fields and their types to find the array issue
                    for key, value in batch[0].items():
                        if isinstance(value, list) and key != 'content_vector':
                            logger.warning(f"Field '{key}' is an array: {value[:2] if len(value) > 2 else value}")
                    
                    # Check if any documents have empty key fields
                    empty_chunk_ids = [i for i, doc in enumerate(batch) if not doc.get('chunk_id')]
                    empty_ids = [i for i, doc in enumerate(batch) if not doc.get('id')]
                    if empty_chunk_ids:
                        logger.error(f"Found {len(empty_chunk_ids)} documents with empty chunk_id in batch")
                    if empty_ids:
                        logger.error(f"Found {len(empty_ids)} documents with empty id in batch")
                
                try:
                    result = self.search_client.upload_documents(documents=batch)
                except Exception as e:
                    # Log the first document in the batch to see what's being sent
                    if batch:
                        logger.error(f"Upload failed. First document in batch: {json.dumps(batch[0], default=str)[:500]}")
                        # Log all fields to find the array
                        for key, value in batch[0].items():
                            if isinstance(value, list) and key != 'content_vector':
                                logger.error(f"Found array field '{key}': {value}")
                            logger.info(f"Field '{key}' type: {type(value).__name__}, len: {len(value) if isinstance(value, (list, str)) else 'N/A'}")
                    raise
                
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
    
    async def _generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch using Azure OpenAI.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors (None for failed embeddings)
        """
        try:
            if not texts:
                return []
            
            # Azure OpenAI embeddings API supports batch requests
            # But we still need to respect rate limits and token limits
            max_batch_size = 8  # Reduced batch size to prevent rate limiting
            all_embeddings = []
            
            for i in range(0, len(texts), max_batch_size):
                batch_texts = texts[i:i + max_batch_size]
                
                # Add delay between batches to prevent rate limiting
                if i > 0:  # Don't delay before the first batch
                    # logger.debug(f"Waiting 2 seconds between batches to prevent rate limiting...")
                    await asyncio.sleep(10)
                
                try:
                    logger.debug(f"Generating embeddings for batch {i//max_batch_size + 1} ({len(batch_texts)} texts)")
                    
                    response = self.openai_client.embeddings.create(
                        input=batch_texts,
                        model=self.openai_config.embedding_deployment
                    )
                    
                    # Extract embeddings from response
                    batch_embeddings = [data.embedding for data in response.data]
                    all_embeddings.extend(batch_embeddings)
                    
                except Exception as e:
                    logger.error(f"Batch embedding failed for batch {i//max_batch_size + 1}: {str(e)}")
                    # Add None for each failed embedding in this batch
                    all_embeddings.extend([None] * len(batch_texts))
                    
                    # If we get rate limited, wait longer and retry once
                    if "rate limit" in str(e).lower() or "429" in str(e):
                        logger.warning("Rate limit hit, waiting 10 seconds before retrying...")
                        await asyncio.sleep(15)
                        try:
                            response = self.openai_client.embeddings.create(
                                input=batch_texts,
                                model=self.openai_config.embedding_deployment
                            )
                            # Replace the None values with actual embeddings
                            batch_embeddings = [data.embedding for data in response.data]
                            all_embeddings[-len(batch_texts):] = batch_embeddings
                        except Exception as retry_e:
                            logger.error(f"Retry also failed: {str(retry_e)}")
                            # Keep the None values
            
            logger.info(f"Generated {len([e for e in all_embeddings if e is not None])}/{len(texts)} embeddings successfully")
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Batch embedding generation failed: {str(e)}")
            # Return None for all embeddings
            return [None] * len(texts)

    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for single text using Azure OpenAI.
        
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
            return [0.0] * 3072
    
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