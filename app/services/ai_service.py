"""
Simple AI Service for chat responses using Mistral AI with vector search
"""

import logging
import numpy as np
import faiss
from typing import List, Dict, Any
from mistralai import Mistral
from sentence_transformers import SentenceTransformer

from app.models.chat_session import ChatSession
from app.core.config import settings
from app.services.vectorization_service import vectorization_service

logger = logging.getLogger(__name__)


class AIService:
    """Simple AI service with vector search and LLM response"""
    
    def __init__(self):
        self.model_name = "mistral-medium-latest"
        self.client = Mistral(api_key=settings.MISTRAL_API_KEY)
        self.encoder = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("AI Service initialized")
    
    def generate_response(self, user_message: str, chat_session: ChatSession) -> Dict[str, Any]:
        """Generate AI response: user query -> vector search -> LLM response"""
        logger.info(f"Generating response for session: {chat_session.session_key}")
        
        try:
            # Step 1: Search vectors for relevant context
            context_chunks, source_urls = self._search_vectors(user_message, chat_session.tenant_id)
            
            # Step 2: Generate content for prompt
            context_text = "\n\n".join(context_chunks) if context_chunks else "No specific context available."
            
            # Step 3: Get LLM response
            response_content = self._get_llm_response(user_message, context_text)
            
            return {
                "content": response_content,
                "model": self.model_name,
                "context_chunks": len(context_chunks),
                "source_urls": source_urls
            }
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return {
                "content": "I'm having trouble generating a response right now. Please try again.",
                "model": "error",
                "context_chunks": 0,
                "source_urls": []
            }
    
    def _search_vectors(self, user_message: str, tenant_id: int, top_k: int = 5) -> tuple[List[str], List[str]]:
        """Search vectors for relevant context and return chunks + source URLs"""
        try:
            # Use the enhanced search method from vectorization service
            search_results = vectorization_service.search_similar(
                tenant_id=tenant_id, 
                query=user_message, 
                top_k=top_k
            )
            
            if not search_results:
                logger.warning(f"No relevant chunks found for tenant {tenant_id}")
                return [], []
            
            # Extract chunks and source URLs with adaptive quality filtering
            chunks = []
            source_urls = []
            for result in search_results:
                # Use more lenient similarity threshold - let LLM decide relevance
                similarity_score = result.get('similarity_score', 0)
                if similarity_score > 0.2:  # Much lower threshold
                    # Add semantic context to chunk text for better responses
                    chunk_text = result['chunk_text']
                    chunk_type = result.get('chunk_type', '')
                    
                    # Enhance chunk with type context for better LLM understanding
                    if chunk_type in ['summary', 'faq', 'facts', 'concepts']:
                        chunk_text = f"[{chunk_type.upper()}] {chunk_text}"
                    
                    # Add similarity score for LLM context
                    chunk_text = f"[RELEVANCE: {similarity_score:.2f}] {chunk_text}"
                    
                    chunks.append(chunk_text)
                    
                    # Collect source URLs
                    if result.get('scraped_url'):
                        source_urls.append(result['scraped_url'])
            
            # Remove duplicate URLs while preserving order
            unique_urls = list(dict.fromkeys(source_urls))
            
            logger.info(f"Found {len(chunks)} relevant semantic chunks from {len(unique_urls)} sources")
            return chunks, unique_urls
            
        except Exception as e:
            logger.error(f"Error searching vectors: {str(e)}")
            return [], []
    
    def _get_llm_response(self, user_message: str, context_text: str) -> str:
        """Get LLM response with context"""
        try:
            # Simple system prompt
            system_prompt = """You are a helpful assistant representing this organization. Use the provided context to answer questions accurately and helpfully. Speak as "we" and "our" when referring to the organization."""
            
            # User prompt with context
            user_prompt = f"""Context information:
{context_text}

User question: {user_message}

Please provide a helpful response based on the context above."""
            
            # Call Mistral API
            response = self.client.chat.complete(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=400
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error calling Mistral API: {str(e)}")
            return "I'm having trouble accessing our information right now. Please try again in a moment."
    

# Global AI service instance
ai_service = AIService()
