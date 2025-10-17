import logging
import time
import re
import requests
import xml.etree.ElementTree as ET
import json
import os
import asyncio
import sys
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright
from app.models.tenant_site import TenantSite


logger = logging.getLogger(__name__)


class ScraperService:
    
    def __init__(self, storage_dir: str = "scraped_content"):
        self.storage_dir = storage_dir
        self.ensure_storage_dir()

    def ensure_storage_dir(self):
        """Create storage directory if it doesn't exist"""
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)

    def get_site_storage_path(self, base_url: str) -> str:
        """Get storage path for a specific site"""
        domain = urlparse(base_url).netloc.replace('www.', '')
        safe_domain = re.sub(r'[^\w\-.]', '_', domain)
        site_dir = os.path.join(self.storage_dir, safe_domain)
        
        if not os.path.exists(site_dir):
            os.makedirs(site_dir)
            
        return site_dir
    
    def scrape_site(self, tenant_site: TenantSite) -> Dict[str, Any]:
        """Main scraping entry point"""
        logger.info(f"Starting scrape for: {tenant_site.base_url}")
        
        start_time = time.time()
        scraper = SimpleScraper(tenant_site.base_url, self.get_site_storage_path(tenant_site.base_url), tenant_site)
        
        saved_files = scraper.scrape()
        duration = time.time() - start_time
        
        logger.info(f"Completed scraping {len(saved_files)} pages in {duration:.2f}s")
        
        return {
            "pages_scraped": len(saved_files),
            "duration_seconds": duration,
            "storage_path": self.get_site_storage_path(tenant_site.base_url),
            "saved_files": saved_files,
            "tenant_site": tenant_site
        }


class SimpleScraper:    
    def __init__(self, base_url: str, storage_path: str, tenant_site: TenantSite):
        self.base_url = base_url
        self.domain = urlparse(base_url).netloc
        self.storage_path = storage_path
        self.tenant_site = tenant_site
        self.session = requests.Session()
        
        # Set comprehensive browser-like headers to avoid 403 blocks
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
        })

    



    def get_sitemap_urls(self) -> List[str]:
        """Get URLs from sitemap"""

        # Ensure base_url doesn't end with slash for proper URL construction
        base = self.base_url.rstrip('/')
        
        # Try to find sitemap
        sitemap_urls = [
            f"{base}/sitemap.xml",
            f"{base}/sitemap_index.xml",
            f"{base}/sitemap.xml.gz"
        ]
        
        # Try robots.txt first
        try:
            robots_url = f"{base}/robots.txt"
            logger.info(f"Checking robots.txt: {robots_url}")
            time.sleep(2)  # Longer delay to be respectful
            response = self.session.get(robots_url, timeout=15, allow_redirects=True)
            if response.status_code == 200:
                logger.info("Successfully fetched robots.txt")
                for line in response.text.split('\n'):
                    try:
                        line_clean = str(line).strip()
                        # Check for sitemap with case-insensitive matching
                        if line_clean.lower().startswith('sitemap:'):
                            sitemap_url = line_clean.split(':', 1)[1].strip()
                            if sitemap_url:
                                logger.info(f"Found sitemap in robots.txt: {sitemap_url}")
                                sitemap_urls.insert(0, sitemap_url)  # Prioritize robots.txt sitemap
                    except Exception as e:
                        logger.warning(f"Error parsing robots.txt line '{line}': {e}")
                        continue
            else:
                logger.warning(f"robots.txt returned status {response.status_code}")
        except Exception as e:
            logger.warning(f"Could not fetch robots.txt: {e}")
            
        # Try common sitemap URLs if not found in robots.txt
        logger.info(f"Trying sitemap URLs: {sitemap_urls}")
        for sitemap_url in sitemap_urls:
            try:
                logger.info(f"Fetching sitemap: {sitemap_url}")
                time.sleep(2)  # Longer delay between requests
                response = self.session.get(sitemap_url, timeout=15, allow_redirects=True)
                logger.info(f"Sitemap response status: {response.status_code}")
                if response.status_code == 200:
                    urls = self.parse_sitemap(response.content)
                    logger.info(f"Found {len(urls)} URLs in sitemap")
                    return urls
            except Exception as e:
                logger.warning(f"Could not fetch sitemap {sitemap_url}: {e}")
                continue
                
        logger.warning(f"No sitemap found for {self.base_url}")
        return []

    def parse_sitemap(self, xml_content: bytes) -> List[str]:
        """Parse sitemap XML and extract URLs"""
        urls = []
        try:
            # Parse XML
            root = ET.fromstring(xml_content)
            logger.info(f"Sitemap root tag: {root.tag}")
            
            # Check if it's a sitemap index
            if 'sitemapindex' in root.tag.lower():
                logger.info("Found sitemap index")
                # Find all sitemap entries
                for sitemap_elem in root.iter():
                    if 'sitemap' in sitemap_elem.tag.lower():
                        for child in sitemap_elem:
                            if 'loc' in child.tag.lower() and child.text:
                                logger.info(f"Processing sub-sitemap: {child.text}")
                                try:
                                    sub_response = self.session.get(child.text, timeout=10)
                                    if sub_response.status_code == 200:
                                        sub_urls = self.parse_sitemap(sub_response.content)
                                        urls.extend(sub_urls)
                                        logger.info(f"Found {len(sub_urls)} URLs in sub-sitemap")
                                except Exception as e:
                                    logger.warning(f"Failed to fetch sub-sitemap {child.text}: {e}")
            else:
                # Handle regular sitemap - extract all URLs
                logger.info("Found regular sitemap, extracting URLs")
                url_count = 0
                
                # Iterate through all elements to find loc tags
                for elem in root.iter():
                    if 'loc' in elem.tag.lower() and elem.text:
                        url = elem.text.strip()
                        if self.is_valid_url(url):
                            urls.append(url)
                            url_count += 1
                            if url_count <= 5:  # Log first few URLs for debugging
                                logger.info(f"Found URL: {url}")
                
                logger.info(f"Extracted {url_count} valid URLs from regular sitemap")
                        
        except Exception as e:
            logger.error(f"Error parsing sitemap: {e}")
            logger.error(f"XML content preview: {xml_content[:200]}...")
            
        return urls

    def is_valid_url(self, url: str) -> bool:
        """Check if URL should be scraped"""
        if not url or not isinstance(url, str):
            return False
            
        # Same domain only
        try:
            if urlparse(url).netloc != self.domain:
                return False
        except:
            return False
        
        # Skip files
        skip_extensions = {'.pdf', '.jpg', '.png', '.zip', '.doc', '.xls'}
        if any(url.lower().endswith(ext) for ext in skip_extensions):
            return False
            
        return True

    def scrape_page(self, page, url: str) -> Optional[Dict[str, Any]]:
        """Scrape a single page"""
        try:
            response = page.goto(url, timeout=30000)
            if not response or response.status >= 400:
                return None
            
            page.wait_for_timeout(1000)
            
            # Get title
            title = page.title() or ""
            
            # Get main content - try common selectors
            content = ""
            selectors = ['main', 'article', '.content', '.main-content', '#content', '#main', '#main-content', '.post-content', '.entry-content', '.article-content', '.page-content', '.container', '.wrapper', 'body']
            
            for selector in selectors:
                try:
                    element = page.query_selector(selector)
                    if element:
                        text = element.inner_text()
                        if text and len(text.strip()) > 50:
                             content+= "\n"+text.strip()
                            
                except:
                    continue
            
            if not content:
                return None
            
            # Get meta description
            meta_desc = ""
            meta_elem = page.query_selector('meta[name="description"]')
            if meta_elem:
                meta_desc = meta_elem.get_attribute('content') or ""
            
            return {
                'url': url,
                'title': title,
                'content': content,
                'meta_description': meta_desc,
                'scraped_at': datetime.now(timezone.utc).isoformat(),
                'word_count': len(content.split()),
                'tenant_id': self.tenant_site.tenant_id,
                'tenant_site_id': self.tenant_site.id,
                'tenant_site_url': self.tenant_site.base_url
            }
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None

    def save_to_json(self, data: Dict[str, Any], url: str) -> str:
        """Save page data to JSON file"""
        # Create filename from URL path
        parsed_url = urlparse(url)
        path_parts = parsed_url.path.strip('/').split('/')
        
        if path_parts and path_parts[0]:
            filename = '_'.join(part for part in path_parts if part) + '.json'
        else:
            filename = 'index.json'
        
        # Clean filename
        filename = re.sub(r'[^\w\-_.]', '_', filename)
        
        # Save file
        file_path = os.path.join(self.storage_path, filename)
        
        # Handle duplicates
        counter = 1
        original_path = file_path
        while os.path.exists(file_path):
            name, ext = os.path.splitext(original_path)
            file_path = f"{name}_{counter}{ext}"
            counter += 1
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return file_path

    def scrape(self) -> List[str]:
        """Main scraping method"""
        
        # Get URLs from sitemap
        urls = self.get_sitemap_urls()
        if not urls:
            logger.error("No URLs found in sitemap")
            return []
        
        logger.info(f"Found {len(urls)} URLs to scrape")
        
        saved_files = []
        
        # Fix Windows event loop issue with Playwright under Celery
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            for i, url in enumerate(urls, 1):
                logger.info(f"Scraping {i}/{len(urls)}: {url}")
                
                page_data = self.scrape_page(page, url)
                if page_data:
                    file_path = self.save_to_json(page_data, url)
                    saved_files.append(file_path)
                    logger.info(f"Saved: {file_path}")
                else:
                    logger.warning(f"No content extracted from: {url}")     
            browser.close()
        
        return saved_files


# Global instance
scraper_service = ScraperService()