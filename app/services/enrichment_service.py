import logging
import os
import json
import time
import hashlib
from typing import List, Dict, Any, Optional
from mistralai import Mistral
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.config import settings
from app.models.document import Document
from app.models.enriched_document import EnrichedDocument
from app.models.tenant_site import TenantSite

logger = logging.getLogger(__name__)

class EnrichmentService:
    def __init__(self, scraped_content_dir: str = "scraped_content", enriched_content_dir: str = "enriched_content"):
        self.mistral_client = Mistral(api_key=settings.MISTRAL_API_KEY)
        self.scraped_content_dir = scraped_content_dir
        self.enriched_content_dir = enriched_content_dir
        self.model = "mistral-small-latest"
        self.ensure_output_dir()

    def ensure_output_dir(self):
        """Ensure the enriched content directory exists."""
        if not os.path.exists(self.enriched_content_dir):
            os.makedirs(self.enriched_content_dir)
            logger.info(f"Created enriched content directory: {self.enriched_content_dir}")

    def get_site_enriched_path(self, domain: str) -> str:
        """Get storage path for enriched content of a specific site."""
        site_dir = os.path.join(self.enriched_content_dir, domain)
        if not os.path.exists(site_dir):
            os.makedirs(site_dir)
        return site_dir

    def enrich_single_file(self, file_path: str, domain: str) -> bool:
        """
        Process a single scraped JSON file and enrich it with Mistral AI.
        Returns True if successful, False otherwise.
        """
        try:
            # Read the scraped content
            with open(file_path, 'r', encoding='utf-8') as infile:
                data = json.load(infile)
            
            # Construct the enrichment prompt
            prompt_content = f"""You are an expert content analyst for a customer support AI. Your task is to extract and summarize key information from the following webpage content to make it highly effective for an AI chatbot. Focus on providing clear, concise, and actionable data.

Original URL: {data.get('url', 'N/A')}
Page Title: {data.get('title', 'N/A')}
Meta Description: {data.get('meta_description', 'N/A')}

Main Content:
{data.get('content', 'No main content available.')}

---
Based on the above content, provide the following in a structured JSON format. Ensure all fields are present, even if empty.

{{
    "CLEAN_SUMMARY": "A concise, 2 line sentence summary of the main purpose and key takeaways of the page, removing any navigation or boilerplate text.",
    "KEY_TOPICS": ["List 5 main topics or themes covered on the page."],
    "USER_QUESTIONS": ["List 5 natural language questions a user might ask that this page directly answers."],
    "IMPORTANT_FACTS": ["Extract 5 critical facts, figures, features, or benefits mentioned on the page."],
    "SEARCH_KEYWORDS": ["List 10 relevant keywords and phrases a user might use to search for this content."],
    "RELATED_CONCEPTS": ["List 5 related concepts or entities that are not explicitly mentioned but are highly relevant to the page's content (e.g., for 'mortgage rates' -> 'home buying process', 'interest rates', 'loan types')."]
}}"""

            # Call Mistral API
            response = self.mistral_client.chat.complete(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt_content
                    }
                ],
                temperature=0.3,
                max_tokens=2000,
                response_format={"type": "json_object"}
            )

            # Extract the enrichment data
            enrichment_content = response.choices[0].message.content
            enrichment_data = {}
            
            try:
                enrichment_data = json.loads(enrichment_content)
            except json.JSONDecodeError:
                logger.error(f"LLM response was not valid JSON for {file_path}: {enrichment_content[:200]}...")
                enrichment_data = {"raw_llm_response": enrichment_content}

            # Merge enrichment data into original data
            data['enrichment'] = {
                **enrichment_data,
                "enriched_at": datetime.now(timezone.utc).isoformat(),
                "model_used": self.model
            }

            # Save the enriched data
            site_enriched_path = self.get_site_enriched_path(domain)
            filename = os.path.basename(file_path)
            enriched_file_path = os.path.join(site_enriched_path, filename)
            
            with open(enriched_file_path, 'w', encoding='utf-8') as outfile:
                json.dump(data, outfile, indent=2, ensure_ascii=False)
            
            logger.info(f"✅ Enriched and saved: {enriched_file_path}")
            return True

        except Exception as e:
            logger.error(f"❌ Error enriching file {file_path}: {e}")
            return False

    def enrich_domain_content(self, domain: str, delay_seconds: float = 3.0) -> Dict[str, Any]:
        """
        Process all scraped JSON files for a domain sequentially.
        
        Args:
            domain: The domain name to process
            delay_seconds: Delay between API calls to avoid rate limits
            
        Returns:
            Dictionary with success status and statistics
        """
        site_scraped_path = os.path.join(self.scraped_content_dir, domain)
        if not os.path.exists(site_scraped_path):
            logger.error(f"Scraped content directory not found for domain: {domain}")
            return {"success": False, "error": f"No scraped content found for {domain}"}

        # Get all JSON files
        json_files = [f for f in os.listdir(site_scraped_path) if f.endswith('.json')]
        
        if not json_files:
            logger.warning(f"No JSON files found in {site_scraped_path}")
            return {"success": False, "error": f"No JSON files found for {domain}"}

        logger.info(f"🚀 Starting enrichment for {domain}: {len(json_files)} files to process")
        
        successful = 0
        failed = 0
        
        for i, filename in enumerate(json_files, 1):
            file_path = os.path.join(site_scraped_path, filename)
            
            logger.info(f"📄 Processing {i}/{len(json_files)}: {filename}")
            
            if self.enrich_single_file(file_path, domain):
                successful += 1
            else:
                failed += 1
            
            # Add delay between API calls to avoid rate limits
            if i < len(json_files):  # Don't delay after the last file
                logger.info(f"⏳ Waiting {delay_seconds}s before next request...")
                time.sleep(delay_seconds)

        logger.info(f"🎉 Enrichment completed for {domain}")
        logger.info(f"📊 Results: {successful} successful, {failed} failed")
        
        return {
            "success": True,
            "domain": domain,
            "total_files": len(json_files),
            "successful": successful,
            "failed": failed,
            "enriched_content_path": self.get_site_enriched_path(domain)
        }

    def list_scraped_domains(self) -> List[str]:
        """List all domains that have scraped content available."""
        if not os.path.exists(self.scraped_content_dir):
            return []
        
        domains = []
        for item in os.listdir(self.scraped_content_dir):
            item_path = os.path.join(self.scraped_content_dir, item)
            if os.path.isdir(item_path):
                # Check if it has JSON files
                json_files = [f for f in os.listdir(item_path) if f.endswith('.json')]
                if json_files:
                    domains.append(item)
        
        return domains

    def enrich_tenant_documents(self, tenant_id: int, db: Session, delay_seconds: float = 1.0) -> Dict[str, Any]:
        """
        Enrich all documents for a tenant by reading from document_location and saving to enriched_documents table.
        
        Args:
            tenant_id: The tenant ID to process documents for
            db: Database session
            delay_seconds: Delay between API calls to avoid rate limits
            
        Returns:
            Dictionary with success status and statistics
        """
        start_time = time.time()
        
        # Get all documents for the tenant
        documents = db.query(Document).join(TenantSite).filter(
            TenantSite.tenant_id == tenant_id
        ).all()
        
        if not documents:
            return {
                "success": False,
                "error": f"No documents found for tenant {tenant_id}"
            }
        
        logger.info(f"🚀 Starting enrichment for tenant {tenant_id}: {len(documents)} documents to process")
        
        processed = 0
        enriched = 0
        failed = 0
        
        for i, document in enumerate(documents, 1):
            logger.info(f"📄 Processing {i}/{len(documents)}: {document.scraped_url}")
            
            try:
                # Check if already enriched
                existing_enriched = db.query(EnrichedDocument).filter(
                    EnrichedDocument.document_id == document.id
                ).first()
                
                # Get document location from metadata
                document_location = document.page_metadata.get('document_location') if document.page_metadata else None
                
                if not document_location or not os.path.exists(document_location):
                    logger.error(f"❌ Document location not found for {document.scraped_url}")
                    failed += 1
                    continue
                
                # Read the original JSON file
                with open(document_location, 'r', encoding='utf-8') as f:
                    content_data = json.load(f)
                
                # Enrich the content
                enrichment_result = self.enrich_single_content(content_data)
                
                if not enrichment_result:
                    logger.error(f"❌ Failed to enrich content for {document.scraped_url}")
                    failed += 1
                    continue
                
                # Save enriched data to file
                domain = content_data.get('tenant_site_url', '').replace('https://', '').replace('http://', '').replace('www.', '').split('/')[0]
                enriched_file_path = self.save_enriched_content(content_data, enrichment_result, domain)
                
                if not enriched_file_path:
                    logger.error(f"❌ Failed to save enriched content for {document.scraped_url}")
                    failed += 1
                    continue
                
                # Prepare enriched document metadata
                enriched_metadata = {
                    **document.page_metadata,
                    "enriched_at": datetime.now(timezone.utc).isoformat(),
                    "model_used": "mistral-small-latest",
                    "original_document_id": document.id,
                    "enriched_file_location": enriched_file_path
                }
                
                if existing_enriched:
                    # Update existing enriched document
                    existing_enriched.page_metadata = enriched_metadata
                    existing_enriched.updated_at = func.current_timestamp()
                    logger.info(f"✅ Updated enriched document: {document.scraped_url}")
                else:
                    # Create new enriched document
                    enriched_doc = EnrichedDocument(
                        document_id=document.id,
                        tenant_site_id=document.tenant_site_id,
                        scraped_url=document.scraped_url,
                        url_hash=document.url_hash,
                        title=document.title,
                        page_metadata=enriched_metadata
                    )
                    db.add(enriched_doc)
                    logger.info(f"✅ Created enriched document: {document.scraped_url}")
                
                enriched += 1
                processed += 1
                
                # Commit after each document to avoid losing work
                db.commit()
                
                # Add delay between API calls
                if i < len(documents):
                    logger.info(f"⏳ Waiting {delay_seconds}s before next request...")
                    time.sleep(delay_seconds)
                    
            except Exception as e:
                logger.error(f"❌ Error processing document {document.scraped_url}: {e}")
                failed += 1
                processed += 1
                db.rollback()
                continue
        
        duration = time.time() - start_time
        
        logger.info(f"🎉 Enrichment completed for tenant {tenant_id}")
        logger.info(f"📊 Results: {enriched} enriched, {failed} failed in {duration:.2f}s")
        
        return {
            "success": True,
            "tenant_id": tenant_id,
            "documents_processed": processed,
            "documents_enriched": enriched,
            "documents_failed": failed,
            "duration_seconds": duration
        }

    def enrich_single_content(self, content_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Enrich a single content using Mistral AI.
        Returns enrichment data or None if failed.
        """
        try:
            # Construct the enrichment prompt
            prompt_content = f"""You are an expert content analyst for a customer support AI. Your task is to extract and summarize key information from the following webpage content to make it highly effective for an AI chatbot. Focus on providing clear, concise, and actionable data.

Original URL: {content_data.get('url', 'N/A')}
Page Title: {content_data.get('title', 'N/A')}
Meta Description: {content_data.get('meta_description', 'N/A')}

Main Content:
{content_data.get('content', 'No main content available.')}

---
Based on the above content, provide the following in a structured JSON format. Ensure all fields are present, even if empty.

{{
    "CLEAN_SUMMARY": "A concise, 2-3 sentence summary of the main purpose and key takeaways of the page, removing any navigation or boilerplate text.",
    "KEY_TOPICS": ["List 5-7 main topics or themes covered on the page."],
    "USER_QUESTIONS": ["List 8-10 natural language questions a user might ask that this page directly answers."],
    "IMPORTANT_FACTS": ["Extract 5-10 critical facts, figures, features, or benefits mentioned on the page."],
    "CONTENT_TYPE": "Categorize the page (e.g., 'product_info', 'service_description', 'blog_article', 'FAQ', 'about_us', 'contact_us', 'legal_document', 'news_release', 'career_page', 'financial_advice').",
    "SEARCH_KEYWORDS": ["List 10-15 relevant keywords and phrases a user might use to search for this content."],
    "RELATED_CONCEPTS": ["List 3-5 related concepts or entities that are not explicitly mentioned but are highly relevant to the page's content (e.g., for 'mortgage rates' -> 'home buying process', 'interest rates', 'loan types')."]
}}"""

            # Call Mistral API
            response = self.mistral_client.chat.complete(
                model="mistral-small-latest",
                messages=[
                    {
                        "role": "user",
                        "content": prompt_content
                    }
                ],
                temperature=0.3,
                max_tokens=2000,
                response_format={"type": "json_object"}
            )

            # Extract the enrichment data
            enrichment_content = response.choices[0].message.content
            
            try:
                enrichment_data = json.loads(enrichment_content)
                return enrichment_data
            except json.JSONDecodeError:
                logger.error(f"LLM response was not valid JSON: {enrichment_content[:200]}...")
                return {"raw_llm_response": enrichment_content}

        except Exception as e:
            logger.error(f"Error enriching content: {e}")
            return None

    def save_enriched_content(self, original_content: Dict[str, Any], enrichment_data: Dict[str, Any], domain: str) -> Optional[str]:
        """
        Save enriched content to the enriched_content folder.
        Returns the file path if successful, None if failed.
        """
        try:
            # Get enriched content directory for domain
            site_enriched_path = self.get_site_enriched_path(domain)
            
            # Create filename from URL
            url = original_content.get('url', '')
            if url:
                from urllib.parse import urlparse
                import re
                parsed_url = urlparse(url)
                path_parts = parsed_url.path.strip('/').split('/')
                safe_path = '_'.join(part for part in path_parts if part)
                if not safe_path:
                    safe_path = 'index'
                if not safe_path.endswith('.json'):
                    safe_path += '.json'
                safe_path = re.sub(r'[^\w\-_.]', '_', safe_path)
            else:
                safe_path = 'unknown.json'
            
            # Prepare enriched content
            enriched_content = {
                **original_content,  # Keep original data
                'enrichment': {
                    **enrichment_data,
                    "enriched_at": datetime.now(timezone.utc).isoformat(),
                    "model_used": "mistral-small-latest"
                }
            }
            
            # Save to file
            enriched_file_path = os.path.join(site_enriched_path, safe_path)
            
            with open(enriched_file_path, 'w', encoding='utf-8') as f:
                json.dump(enriched_content, f, indent=2, ensure_ascii=False)
            
            logger.info(f"💾 Saved enriched content to: {enriched_file_path}")
            return enriched_file_path
            
        except Exception as e:
            logger.error(f"Error saving enriched content: {e}")
            return None

    def get_enrichment_status(self, domain: str) -> Dict[str, Any]:
        """Get enrichment status for a domain."""
        scraped_path = os.path.join(self.scraped_content_dir, domain)
        enriched_path = os.path.join(self.enriched_content_dir, domain)
        
        if not os.path.exists(scraped_path):
            return {"error": f"No scraped content found for {domain}"}
        
        scraped_files = [f for f in os.listdir(scraped_path) if f.endswith('.json')]
        
        enriched_files = []
        if os.path.exists(enriched_path):
            enriched_files = [f for f in os.listdir(enriched_path) if f.endswith('.json')]
        
        return {
            "domain": domain,
            "scraped_files": len(scraped_files),
            "enriched_files": len(enriched_files),
            "completion_percentage": round((len(enriched_files) / len(scraped_files)) * 100, 2) if scraped_files else 0,
            "scraped_path": scraped_path,
            "enriched_path": enriched_path if os.path.exists(enriched_path) else None
        }