"""
Simple Vectorization Service using FAISS and Sentence Transformers
"""

import logging
import os
import pickle
import numpy as np
import faiss
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from datetime import datetime

from app.models.document_chunk import DocumentChunk
from app.models.document import Document

logger = logging.getLogger(__name__)


class VectorizationService:
    """Simple service for vectorizing document chunks with FAISS"""
    
    def __init__(self):
        self.model_name = "all-MiniLM-L6-v2"
        self.model = None
        self.dimension = 384
        self.assets_dir = "assets/vectorstore"
        os.makedirs(self.assets_dir, exist_ok=True)
    
    def _load_model(self):
        """Load the model"""
        if self.model is None:
            logger.info(f"Loading model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
        return self.model
    
    def _get_tenant_path(self, tenant_id: int) -> str:
        """Get tenant vector store path"""
        path = os.path.join(self.assets_dir, str(tenant_id))
        os.makedirs(path, exist_ok=True)
        return path
    
    def create_vector_store(self, tenant_id: int, db_session) -> Dict[str, Any]:
        """Create vector store from document_chunks table"""
        logger.info(f"Creating vector store for tenant: {tenant_id}")
        
        try:
            # Load model
            model = self._load_model()
            
            # Get all chunks for this tenant
            chunks = db_session.query(DocumentChunk).join(
                DocumentChunk.document
            ).join(
                Document.tenant_site
            ).filter(
                Document.tenant_site.has(tenant_id=tenant_id)
            ).all()
            
            if not chunks:
                return {"status": "no_chunks", "message": "No chunks found for tenant"}
            
            logger.info(f"Found {len(chunks)} chunks for tenant {tenant_id}")
            
            # Extract texts and create embeddings
            texts = [chunk.chunk_text for chunk in chunks if chunk.chunk_text]
            if not texts:
                return {"status": "no_text", "message": "No valid text in chunks"}
            
            # Generate embeddings
            embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            embeddings = embeddings.astype('float32')
            
            # Normalize for cosine similarity
            faiss.normalize_L2(embeddings)
            
            # Create FAISS index
            index = faiss.IndexFlatIP(self.dimension)
            index.add(embeddings)
            
            # Prepare enhanced metadata for semantic chunks
            metadata = []
            for i, chunk in enumerate(chunks):
                if chunk.chunk_text:
                    # Extract additional metadata from chunk_metadata if available
                    chunk_meta = chunk.chunk_metadata or {}
                    
                    metadata.append({
                        'chunk_id': chunk.id,
                        'document_id': chunk.document_id,
                        'chunk_text': chunk.chunk_text,
                        'chunk_type': chunk.chunk_type,
                        'chunk_index': chunk.chunk_index,
                        'token_count': chunk.token_count,
                        'scraped_url': chunk.document.scraped_url if chunk.document else None,
                        'title': chunk.document.title if chunk.document else None,
                        # Enhanced metadata from enriched chunks
                        'content_type': chunk_meta.get('content_type'),
                        'semantic_type': chunk_meta.get('semantic_type'),
                        'search_keywords': chunk_meta.get('search_keywords', []),
                        'tenant_id': chunk_meta.get('tenant_id'),
                        'tenant_site_id': chunk_meta.get('tenant_site_id')
                    })
            
            # Save files
            tenant_path = self._get_tenant_path(tenant_id)
            
            # Save index
            faiss.write_index(index, os.path.join(tenant_path, "index.bin"))
            
            # Save metadata
            with open(os.path.join(tenant_path, "metadata.pkl"), 'wb') as f:
                pickle.dump(metadata, f)
            
            logger.info(f"Created vector store: {len(chunks)} chunks")
            return {
                "status": "success", 
                "total_chunks": len(chunks),
                "path": tenant_path
            }
            
        except Exception as e:
            logger.error(f"Error creating vector store: {str(e)}")
            raise
    
    def load_vector_store(self, tenant_id: int):
        """Load vector store for tenant"""
        tenant_path = self._get_tenant_path(tenant_id)
        index_path = os.path.join(tenant_path, "index.bin")
        metadata_path = os.path.join(tenant_path, "metadata.pkl")
        
        try:
            if not os.path.exists(index_path) or not os.path.exists(metadata_path):
                return None, None
            
            index = faiss.read_index(index_path)
            with open(metadata_path, 'rb') as f:
                metadata = pickle.load(f)
            
            logger.info(f"Loaded vector store for tenant {tenant_id}: {index.ntotal} vectors")
            return index, metadata
        except Exception as e:
            logger.error(f"Error loading vector store: {str(e)}")
            return None, None
    
    def search_similar(self, tenant_id: int, query: str, top_k: int = 5, chunk_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search for similar chunks with optional semantic filtering
        
        Args:
            tenant_id: Tenant ID
            query: Search query
            top_k: Number of results to return
            chunk_types: Optional list of chunk types to filter by (e.g., ['summary', 'faq'])
        """
        try:
            # Load vector store
            index, metadata = self.load_vector_store(tenant_id)
            if index is None or metadata is None:
                return []
            
            # Load model
            model = self._load_model()
            
            # Generate query embedding
            query_embedding = model.encode([query], convert_to_numpy=True, show_progress_bar=False)
            query_embedding = query_embedding.astype('float32')
            faiss.normalize_L2(query_embedding)
            
            # Search
            scores, indices = index.search(query_embedding, min(top_k * 2, len(metadata)))  # Get more results for filtering
            
            # Prepare results with metadata
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(metadata):
                    result = metadata[idx].copy()
                    result['similarity_score'] = float(score)
                    
                    # Filter by chunk types if specified
                    if chunk_types is None or result.get('chunk_type') in chunk_types:
                        results.append(result)
                    
                    # Stop when we have enough results
                    if len(results) >= top_k:
                        break
            
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Error searching vectors: {str(e)}")
            return []

    def delete_vector_store(self, tenant_id: int) -> bool:
        """Delete vector store for tenant"""
        tenant_path = self._get_tenant_path(tenant_id)
        
        try:
            import shutil
            if os.path.exists(tenant_path):
                shutil.rmtree(tenant_path)
                logger.info(f"Deleted vector store for tenant {tenant_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting vector store: {str(e)}")
            return False


# Global service instance
vectorization_service = VectorizationService()
