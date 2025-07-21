"""
Test suite for Azure Search integration.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from src.services.azure_search import AzureSearchManager
from src.services.chunking import DocumentChunk, ChunkMetadata


class TestAzureSearchManager:
    """Test cases for Azure Search manager."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.endpoint = "https://test-search.search.windows.net"
        self.key = "test-key"
        self.index_name = "test-index"
        
        with patch('src.services.azure_search.SearchClient'), \
             patch('src.services.azure_search.SearchIndexClient'), \
             patch('src.services.azure_search.openai'):
            self.search_manager = AzureSearchManager(
                endpoint=self.endpoint,
                key=self.key,
                index_name=self.index_name
            )
    
    def test_init(self):
        """Test AzureSearchManager initialization."""
        assert self.search_manager.endpoint == self.endpoint
        assert self.search_manager.key == self.key
        assert self.search_manager.index_name == self.index_name
    
    def test_init_missing_config(self):
        """Test initialization with missing configuration."""
        with pytest.raises(ValueError):
            AzureSearchManager(endpoint="", key="", index_name="")
    
    @patch('src.services.azure_search.SearchIndexClient')
    def test_index_exists(self, mock_index_client):
        """Test index existence check."""
        # Mock successful index retrieval
        mock_client = Mock()
        mock_client.get_index.return_value = Mock()
        mock_index_client.return_value = mock_client
        
        self.search_manager.index_client = mock_client
        
        exists = self.search_manager._index_exists()
        assert exists is True
        
        # Mock index not found
        from azure.core.exceptions import ResourceNotFoundError
        mock_client.get_index.side_effect = ResourceNotFoundError("Index not found")
        
        exists = self.search_manager._index_exists()
        assert exists is False
    
    def test_create_index_definition(self):
        """Test search index definition creation."""
        index_def = self.search_manager._create_index_definition()
        
        assert index_def.name == self.index_name
        assert len(index_def.fields) > 0
        
        # Check for required fields
        field_names = [field.name for field in index_def.fields]
        assert 'id' in field_names
        assert 'content' in field_names
        assert 'content_vector' in field_names
        assert 'document_id' in field_names
        assert 'section' in field_names
        
        # Check vector search configuration
        assert index_def.vector_search is not None
    
    @pytest.mark.asyncio
    async def test_create_index_if_not_exists(self):
        """Test index creation."""
        # Mock index doesn't exist
        with patch.object(self.search_manager, '_index_exists', return_value=False):
            with patch.object(self.search_manager.index_client, 'create_index') as mock_create:
                success = await self.search_manager.create_index_if_not_exists()
                
                assert success is True
                mock_create.assert_called_once()
        
        # Mock index already exists
        with patch.object(self.search_manager, '_index_exists', return_value=True):
            with patch.object(self.search_manager.index_client, 'create_index') as mock_create:
                success = await self.search_manager.create_index_if_not_exists()
                
                assert success is True
                mock_create.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_generate_embedding(self):
        """Test embedding generation."""
        test_text = "This is a test document"
        expected_embedding = [0.1, 0.2, 0.3] * 512  # 1536 dimensions
        
        with patch('src.services.azure_search.openai.Embedding.create') as mock_create:
            mock_create.return_value = {
                'data': [{'embedding': expected_embedding}]
            }
            
            embedding = await self.search_manager._generate_embedding(test_text)
            
            assert embedding == expected_embedding
            mock_create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_embedding_error(self):
        """Test embedding generation error handling."""
        with patch('src.services.azure_search.openai.Embedding.create') as mock_create:
            mock_create.side_effect = Exception("API Error")
            
            embedding = await self.search_manager._generate_embedding("test")
            
            # Should return zero vector on error
            assert len(embedding) == 1536
            assert all(x == 0.0 for x in embedding)
    
    @pytest.mark.asyncio
    async def test_index_documents(self):
        """Test document indexing."""
        # Create test chunks
        chunks = [
            DocumentChunk(
                content="Test contract content",
                metadata=ChunkMetadata(
                    chunk_id="test-1",
                    document_id="doc-1",
                    section_type="terms",
                    section_title="Contract Terms",
                    page_numbers=[1],
                    cross_references=[],
                    confidence_score=0.8,
                    start_position=0,
                    end_position=100
                )
            )
        ]
        
        with patch.object(self.search_manager, '_generate_embedding', return_value=[0.1] * 1536):
            with patch.object(self.search_manager.search_client, 'upload_documents') as mock_upload:
                mock_upload.return_value = [Mock(succeeded=True)]
                
                success = await self.search_manager.index_documents(chunks)
                
                assert success is True
                mock_upload.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_index_documents_empty(self):
        """Test indexing empty document list."""
        success = await self.search_manager.index_documents([])
        assert success is True
    
    @pytest.mark.asyncio
    async def test_index_documents_failure(self):
        """Test document indexing failure."""
        chunks = [
            DocumentChunk(
                content="Test content",
                metadata=ChunkMetadata(
                    chunk_id="test-1",
                    document_id="doc-1",
                    section_type="terms",
                    section_title=None,
                    page_numbers=[1],
                    cross_references=[],
                    confidence_score=0.8,
                    start_position=0,
                    end_position=100
                )
            )
        ]
        
        with patch.object(self.search_manager, '_generate_embedding', return_value=[0.1] * 1536):
            with patch.object(self.search_manager.search_client, 'upload_documents') as mock_upload:
                mock_upload.side_effect = Exception("Index error")
                
                success = await self.search_manager.index_documents(chunks)
                
                assert success is False
    
    @pytest.mark.asyncio
    async def test_hybrid_search(self):
        """Test hybrid search functionality."""
        query = "contract terms"
        
        # Mock search results
        mock_results = [
            {
                'id': 'doc-1-chunk-1',
                'content': 'Test contract content',
                'document_id': 'doc-1',
                'section': 'terms',
                'confidence': 0.9,
                '@search.score': 8.5
            }
        ]
        
        with patch.object(self.search_manager, '_generate_embedding', return_value=[0.1] * 1536):
            with patch.object(self.search_manager.search_client, 'search') as mock_search:
                mock_search.return_value = mock_results
                
                results = await self.search_manager.hybrid_search(query)
                
                assert len(results) == 1
                assert results[0]['id'] == 'doc-1-chunk-1'
                assert results[0]['content'] == 'Test contract content'
                mock_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_vector_search(self):
        """Test vector search functionality."""
        query = "cost of living adjustment"
        
        mock_results = [
            {
                'id': 'doc-1-chunk-2',
                'content': 'COLA clause content',
                'section': 'cola',
                'confidence': 0.95,
                '@search.score': 9.2
            }
        ]
        
        with patch.object(self.search_manager, '_generate_embedding', return_value=[0.1] * 1536):
            with patch.object(self.search_manager.search_client, 'search') as mock_search:
                mock_search.return_value = mock_results
                
                results = await self.search_manager.vector_search(query)
                
                assert len(results) == 1
                assert results[0]['section'] == 'cola'
                mock_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_keyword_search(self):
        """Test keyword search functionality."""
        query = "client obligations"
        
        mock_results = [
            {
                'id': 'doc-1-chunk-3',
                'content': 'Client obligations are defined...',
                'section': 'definitions',
                'confidence': 0.85,
                '@search.score': 7.8
            }
        ]
        
        with patch.object(self.search_manager.search_client, 'search') as mock_search:
            mock_search.return_value = mock_results
            
            results = await self.search_manager.keyword_search(query)
            
            assert len(results) == 1
            assert results[0]['section'] == 'definitions'
            mock_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_by_section(self):
        """Test section-based search."""
        section_type = "definitions"
        document_id = "doc-1"
        
        with patch.object(self.search_manager, 'keyword_search') as mock_search:
            mock_search.return_value = [{'section': 'definitions'}]
            
            results = await self.search_manager.search_by_section(section_type, document_id)
            
            assert len(results) == 1
            mock_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_definitions(self):
        """Test definition search."""
        term = "Client"
        document_id = "doc-1"
        
        with patch.object(self.search_manager, 'hybrid_search') as mock_search:
            mock_search.return_value = [{'definition_term': 'Client'}]
            
            results = await self.search_manager.search_definitions(term, document_id)
            
            assert len(results) == 1
            mock_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_cola_clauses(self):
        """Test COLA clause search."""
        document_id = "doc-1"
        
        with patch.object(self.search_manager, 'hybrid_search') as mock_search:
            mock_search.return_value = [{'cola_clause': True}]
            
            results = await self.search_manager.search_cola_clauses(document_id)
            
            assert len(results) == 1
            mock_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_document(self):
        """Test document deletion."""
        document_id = "doc-1"
        
        # Mock search results for deletion
        mock_search_results = [
            {'id': 'doc-1-chunk-1'},
            {'id': 'doc-1-chunk-2'}
        ]
        
        with patch.object(self.search_manager, 'keyword_search', return_value=mock_search_results):
            with patch.object(self.search_manager.search_client, 'delete_documents') as mock_delete:
                mock_delete.return_value = [
                    Mock(succeeded=True),
                    Mock(succeeded=True)
                ]
                
                success = await self.search_manager.delete_document(document_id)
                
                assert success is True
                mock_delete.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_document_not_found(self):
        """Test deleting non-existent document."""
        document_id = "non-existent"
        
        with patch.object(self.search_manager, 'keyword_search', return_value=[]):
            success = await self.search_manager.delete_document(document_id)
            assert success is True
    
    @pytest.mark.asyncio
    async def test_get_document_statistics(self):
        """Test document statistics retrieval."""
        document_id = "doc-1"
        
        mock_results = [
            {
                'id': 'doc-1-chunk-1',
                'section': 'terms',
                'pages': [1, 2],
                'confidence': 0.9,
                'cola_clause': False
            },
            {
                'id': 'doc-1-chunk-2',
                'section': 'cola',
                'pages': [3],
                'confidence': 0.95,
                'cola_clause': True
            }
        ]
        
        with patch.object(self.search_manager, 'keyword_search', return_value=mock_results):
            stats = await self.search_manager.get_document_statistics(document_id)
            
            assert stats['document_id'] == document_id
            assert stats['total_chunks'] == 2
            assert stats['section_count'] == 2
            assert stats['page_count'] == 3
            assert stats['cola_clauses'] == 1
            assert stats['average_confidence'] == 0.925
    
    @pytest.mark.asyncio
    async def test_get_document_statistics_not_found(self):
        """Test statistics for non-existent document."""
        document_id = "non-existent"
        
        with patch.object(self.search_manager, 'keyword_search', return_value=[]):
            stats = await self.search_manager.get_document_statistics(document_id)
            
            assert 'error' in stats
            assert stats['error'] == 'Document not found'
    
    def test_get_index_statistics(self):
        """Test index statistics retrieval."""
        mock_stats = Mock()
        mock_stats.document_count = 100
        mock_stats.storage_size = 1024
        
        with patch.object(self.search_manager.index_client, 'get_index_statistics', return_value=mock_stats):
            stats = self.search_manager.get_index_statistics()
            
            assert stats['document_count'] == 100
            assert stats['storage_size'] == 1024
            assert stats['index_name'] == self.index_name
    
    def test_get_index_statistics_error(self):
        """Test index statistics error handling."""
        with patch.object(self.search_manager.index_client, 'get_index_statistics') as mock_stats:
            mock_stats.side_effect = Exception("API Error")
            
            stats = self.search_manager.get_index_statistics()
            
            assert 'error' in stats
    
    @pytest.mark.asyncio
    async def test_search_error_handling(self):
        """Test search error handling."""
        with patch.object(self.search_manager, '_generate_embedding', side_effect=Exception("Embedding error")):
            results = await self.search_manager.hybrid_search("test query")
            
            assert results == []
    
    @pytest.mark.asyncio
    async def test_search_with_filters(self):
        """Test search with filter expressions."""
        query = "contract"
        filter_expr = "document_id eq 'doc-1' and section eq 'terms'"
        
        with patch.object(self.search_manager, '_generate_embedding', return_value=[0.1] * 1536):
            with patch.object(self.search_manager.search_client, 'search') as mock_search:
                mock_search.return_value = [{'id': 'filtered-result'}]
                
                results = await self.search_manager.hybrid_search(query, filter_expr)
                
                assert len(results) == 1
                # Verify filter was passed to search
                call_args = mock_search.call_args
                assert call_args[1]['filter'] == filter_expr