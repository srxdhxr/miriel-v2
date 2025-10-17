# Create: app/services/chunker_service.py

"""
Intelligent chunking service for creating semantically meaningful content chunks
"""

import logging
import re
import json
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class ChunkerService:
    """Service for creating intelligent chunks from structured content"""
    
    def create_enriched_chunks(self, enriched_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Create semantic chunks from enriched content data for optimal vector search.
        Each chunk focuses on specific semantic aspects with rich metadata.
        """
        chunks = []
        
        # Extract base info
        url = enriched_data.get('url', '')
        title = enriched_data.get('title', '')
        original_content = enriched_data.get('content', '')
        enrichment = enriched_data.get('enrichment', {})
        tenant_id = enriched_data.get('tenant_id')
        tenant_site_id = enriched_data.get('tenant_site_id')
        
        # Extract enrichment data
        clean_summary = enrichment.get('CLEAN_SUMMARY', '')
        key_topics = enrichment.get('KEY_TOPICS', [])
        user_questions = enrichment.get('USER_QUESTIONS', [])
        important_facts = enrichment.get('IMPORTANT_FACTS', [])
        content_type = enrichment.get('CONTENT_TYPE', 'unknown')
        search_keywords = enrichment.get('SEARCH_KEYWORDS', [])
        related_concepts = enrichment.get('RELATED_CONCEPTS', [])
        
        # Chunk 1: Summary & Overview
        summary_text = f"{title}. {clean_summary}"
        if key_topics:
            summary_text += f" Key topics covered: {', '.join(key_topics[:5])}."
        
        if len(summary_text.split()) > 20:
            chunks.append({
                'chunk_text': summary_text,
                'chunk_normalized': self.normalize_text(summary_text),
                'chunk_type': 'summary',
                'chunk_index': 0,
                'token_count': len(summary_text.split()),
                'chunk_metadata': {
                    'url': url,
                    'title': title,
                    'content_type': content_type,
                    'semantic_type': 'overview_summary',
                    'key_topics': key_topics[:3],
                    'search_keywords': search_keywords[:5],
                    'tenant_id': tenant_id,
                    'tenant_site_id': tenant_site_id
                }
            })
        
        # Chunk 2: FAQ & User Questions
        if user_questions:
            faq_text = f"Frequently asked questions about {title}: " + " ".join(user_questions[:6])
            if search_keywords:
                faq_text += f" Related keywords: {', '.join(search_keywords[:8])}."
            
            chunks.append({
                'chunk_text': faq_text,
                'chunk_normalized': self.normalize_text(faq_text),
                'chunk_type': 'faq',
                'chunk_index': len(chunks),
                'token_count': len(faq_text.split()),
                'chunk_metadata': {
                    'url': url,
                    'title': title,
                    'content_type': content_type,
                    'semantic_type': 'user_questions',
                    'user_questions': user_questions[:4],
                    'search_keywords': search_keywords[:8],
                    'tenant_id': tenant_id,
                    'tenant_site_id': tenant_site_id
                }
            })
        
        # Chunk 3: Important Facts & Details
        if important_facts:
            facts_text = f"Important facts about {title}: " + " ".join(important_facts[:5])
            # Add snippet of original content for context
            content_snippet = original_content[:200] if original_content else ""
            if content_snippet:
                facts_text += f" Additional details: {content_snippet}..."
            
            chunks.append({
                'chunk_text': facts_text,
                'chunk_normalized': self.normalize_text(facts_text),
                'chunk_type': 'facts',
                'chunk_index': len(chunks),
                'token_count': len(facts_text.split()),
                'chunk_metadata': {
                    'url': url,
                    'title': title,
                    'content_type': content_type,
                    'semantic_type': 'important_facts',
                    'important_facts': important_facts[:3],
                    'search_keywords': search_keywords[:5],
                    'tenant_id': tenant_id,
                    'tenant_site_id': tenant_site_id
                }
            })
        
        # Chunk 4: Concepts & Keywords
        if related_concepts or search_keywords:
            concepts_text = f"Related concepts for {title}: "
            if related_concepts:
                concepts_text += f"Related: {', '.join(related_concepts[:4])}. "
            if search_keywords:
                concepts_text += f"Keywords: {', '.join(search_keywords[:8])}."
            
            chunks.append({
                'chunk_text': concepts_text,
                'chunk_normalized': self.normalize_text(concepts_text),
                'chunk_type': 'concepts',
                'chunk_index': len(chunks),
                'token_count': len(concepts_text.split()),
                'chunk_metadata': {
                    'url': url,
                    'title': title,
                    'content_type': content_type,
                    'semantic_type': 'related_concepts',
                    'related_concepts': related_concepts[:4],
                    'search_keywords': search_keywords,
                    'tenant_id': tenant_id,
                    'tenant_site_id': tenant_site_id
                }
            })
        
        # Fallback: Original content chunk if no enrichment
        if not chunks and original_content:
            fallback_text = f"{title}. {original_content[:400]}..."
            chunks.append({
                'chunk_text': fallback_text,
                'chunk_normalized': self.normalize_text(fallback_text),
                'chunk_type': 'content',
                'chunk_index': 0,
                'token_count': len(fallback_text.split()),
                'chunk_metadata': {
                    'url': url,
                    'title': title,
                    'content_type': content_type,
                    'semantic_type': 'fallback_content',
                    'tenant_id': tenant_id,
                    'tenant_site_id': tenant_site_id
                }
            })
        
        return chunks

    def process_enriched_document_for_vectorization(self, enriched_file_path: str, document_id: int) -> List[Dict[str, Any]]:
        """
        Process an enriched JSON file and create chunks ready for DocumentChunk insertion.
        
        Args:
            enriched_file_path: Path to the enriched JSON file
            document_id: The document ID to associate chunks with
            
        Returns:
            List of chunk data ready for DocumentChunk model
        """
        try:
            # Read enriched file
            with open(enriched_file_path, 'r', encoding='utf-8') as f:
                enriched_data = json.load(f)
            
            # Create semantic chunks
            semantic_chunks = self.create_enriched_chunks(enriched_data)
            
            # Format for DocumentChunk model
            document_chunks = []
            for chunk in semantic_chunks:
                document_chunks.append({
                    'document_id': document_id,
                    'chunk_text': chunk['chunk_text'],
                    'chunk_normalized': chunk['chunk_normalized'],
                    'chunk_index': chunk['chunk_index'],
                    'chunk_type': chunk['chunk_type'],
                    'token_count': chunk['token_count'],
                    'chunk_metadata': chunk['chunk_metadata']
                })
            
            logger.info(f"✅ Created {len(document_chunks)} semantic chunks from {enriched_file_path}")
            return document_chunks
            
        except Exception as e:
            logger.error(f"❌ Error processing enriched file {enriched_file_path}: {e}")
            return []

    def create_vector_chunks(self, structured_data: Dict[str, Any], url: str) -> List[Dict[str, Any]]:
        """
        Create intelligent chunks from structured content for vectorization
        Each chunk contains semantically related content with rich metadata
        """
        chunks = []
        
        # Extract base info
        title = structured_data.get('title', '')
        main_content = structured_data.get('main_content', {})
        headings = main_content.get('headings', [])
        content = main_content.get('content', '')
        key_points = main_content.get('key_points', [])
        contact_info = main_content.get('contact_info', {})
        
        # Chunk 1: Page Overview (Title + Key Points)
        overview_text = f"{title}. " + " ".join(key_points)
        if overview_text.strip() and len(overview_text.split()) > 5:
            chunks.append({
                'chunk_text': overview_text,
                'chunk_type': 'title',
                'chunk_index': 0,
                'token_count': len(overview_text.split()),
                'chunk_metadata': {
                    'url': url,
                    'title': title,
                    'section_type': 'overview',
                    'contact_info': contact_info
                }
            })
        
        # Chunk 2: Contact Information (if substantial)
        if contact_info:
            contact_text = f"Contact information for {title}: "
            contact_parts = []
            if 'phone' in contact_info:
                contact_parts.append(f"Phone: {contact_info['phone']}")
            if 'email' in contact_info:
                contact_parts.append(f"Email: {contact_info['email']}")
            
            if contact_parts:
                contact_text += ", ".join(contact_parts)
                chunks.append({
                    'chunk_text': contact_text,
                    'chunk_type': 'contact',
                    'chunk_index': len(chunks),
                    'token_count': len(contact_text.split()),
                    'chunk_metadata': {
                        'url': url,
                        'title': title,
                        'section_type': 'contact',
                        'contact_info': contact_info
                    }
                })
        
        # Chunk 3+: Content by sections (using headings as natural breaks)
        if headings and content:
            content_chunks = self.split_content_by_headings(content, headings, title)
            for i, chunk_content in enumerate(content_chunks):
                if len(chunk_content.split()) > 30:  # Only meaningful chunks
                    chunks.append({
                        'chunk_text': chunk_content,
                        'chunk_type': 'heading',
                        'chunk_index': len(chunks),
                        'token_count': len(chunk_content.split()),
                        'chunk_metadata': {
                            'url': url,
                            'title': title,
                            'section_type': 'content_section',
                            'section_number': i,
                            'contact_info': contact_info
                        }
                    })
        
        # Fallback: If no headings, chunk by paragraphs/sentences
        elif content:
            paragraph_chunks = self.split_content_by_paragraphs(content, max_words=300)
            for i, chunk_content in enumerate(paragraph_chunks):
                if len(chunk_content.split()) > 30:
                    final_content = f"{title}. {chunk_content}" if title else chunk_content
                    chunks.append({
                        'chunk_text': final_content,
                        'chunk_type': 'paragraph',
                        'chunk_index': len(chunks),
                        'token_count': len(final_content.split()),
                        'chunk_metadata': {
                            'url': url,
                            'title': title,
                            'section_type': 'paragraph',
                            'paragraph_number': i,
                            'contact_info': contact_info
                        }
                    })
        
        # Normalize chunks with proper text processing
        for chunk in chunks:
            chunk['chunk_normalized'] = self.normalize_text(chunk['chunk_text'])
        
        return chunks

    def split_content_by_headings(self, content: str, headings: List[str], title: str) -> List[str]:
        """Split content using headings as natural section boundaries"""
        chunks = []
        
        # Create sections based on headings
        current_chunk = f"{title}. " if title else ""
        content_lines = content.split('\n')
        
        for line in content_lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if this line is a heading (simple and pragmatic)
            is_heading = False
            for heading in headings:
                try:
                    if isinstance(heading, dict) and 'text' in heading:
                        heading_text = str(heading['text']).lower()
                        if heading_text in line.lower():
                            is_heading = True
                            break
                    elif isinstance(heading, str):
                        if heading.lower() in line.lower():
                            is_heading = True
                            break
                except:
                    continue
            
            if is_heading and len(current_chunk.split()) > 50:
                # Save current chunk and start new one
                chunks.append(current_chunk.strip())
                current_chunk = f"{title}. {line} " if title else f"{line} "
            else:
                current_chunk += line + " "
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks

    def split_content_by_paragraphs(self, content: str, max_words: int = 300) -> List[str]:
        """Split content by paragraphs, combining small ones"""
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        chunks = []
        current_chunk = ""
        
        for paragraph in paragraphs:
            # If adding this paragraph would exceed max_words, save current chunk
            if current_chunk and len((current_chunk + " " + paragraph).split()) > max_words:
                chunks.append(current_chunk.strip())
                current_chunk = paragraph
            else:
                current_chunk = current_chunk + " " + paragraph if current_chunk else paragraph
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks

    def normalize_text(self, text: str) -> str:
        """Normalize text for vectorization"""
        if not text:
            return ""
        
        # Ensure text is a string and convert to lowercase
        try:
            text = str(text).lower()
            # Remove special characters
            text = re.sub(r'[^\w\s]', ' ', text)
        except:
            return ""
        
        # Remove stop words
        stop_words = {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
            'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
            'to', 'was', 'were', 'will', 'with', 'this', 'but', 'they'
        }
        
        words = [word for word in text.split() if word not in stop_words and len(word) > 2]
        return ' '.join(words)


# Global chunker service instance
chunker_service = ChunkerService()