"""
Crawler service for fetching web pages and storing raw data.
"""

import asyncio
import hashlib
import time
from typing import Dict, Any, Optional
from urllib.parse import urlparse
import aiohttp
from bs4 import BeautifulSoup
import structlog

from app.config import settings
from app.database import supabase

logger = structlog.get_logger()


class CrawlerService:
    """Service for crawling web pages and storing raw data."""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "User-Agent": settings.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def crawl_url(self, url_seed: Dict[str, Any]) -> Dict[str, Any]:
        """Crawl a single URL and store the results."""
        url = url_seed["url"]
        url_id = url_seed["id"]
        
        try:
            logger.info(f"Starting crawl for URL: {url}")
            
            # Check robots.txt and rate limiting
            await self._check_robots_txt(url)
            
            # Fetch the page
            start_time = time.time()
            response = await self._fetch_page(url)
            fetch_time = time.time() - start_time
            
            if not response:
                await self._update_url_status(url_id, "failed", "Failed to fetch page")
                return {"success": False, "error": "Failed to fetch page"}
            
            # Store raw body
            body_sha256 = await self._store_raw_body(response["content"], response["content_type"])
            
            # Store fetch record
            fetch_data = {
                "url_id": url_id,
                "http_status": response["status"],
                "fetch_ms": int(fetch_time * 1000),
                "fetch_status": "success" if response["status"] == 200 else "error",
                "body_sha256": body_sha256,
                "meta_json": {
                    "content_type": response["content_type"],
                    "content_length": len(response["content"]),
                    "headers": dict(response["headers"])
                }
            }
            
            fetch_response = supabase.table("raw_fetches").insert(fetch_data).execute()
            fetch_id = fetch_response.data[0]["id"] if fetch_response.data else None
            
            # Update URL status
            await self._update_url_status(url_id, "completed", None, fetch_id)
            
            logger.info(f"Successfully crawled URL: {url} (status: {response['status']})")
            
            return {
                "success": True,
                "fetch_id": fetch_id,
                "status": response["status"],
                "content_length": len(response["content"]),
                "fetch_time_ms": int(fetch_time * 1000)
            }
            
        except Exception as e:
            error_msg = f"Crawl failed for {url}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            await self._update_url_status(url_id, "failed", error_msg)
            return {"success": False, "error": error_msg}
    
    async def _fetch_page(self, url: str) -> Optional[Dict[str, Any]]:
        """Fetch a web page."""
        try:
            async with self.session.get(url, timeout=30) as response:
                content = await response.read()
                content_type = response.headers.get("content-type", "text/html")
                
                return {
                    "status": response.status,
                    "content": content,
                    "content_type": content_type,
                    "headers": response.headers
                }
                
        except asyncio.TimeoutError:
            logger.error(f"Timeout fetching URL: {url}")
            return None
        except Exception as e:
            logger.error(f"Error fetching URL {url}: {str(e)}")
            return None
    
    async def _store_raw_body(self, content: bytes, content_type: str) -> str:
        """Store raw body content and return SHA256 hash."""
        content_hash = hashlib.sha256(content).hexdigest()
        
        # Check if content already exists
        existing = supabase.table("raw_bodies").select("*").eq("sha256", content_hash).execute()
        if existing.data:
            return content_hash
        
        # Store new content
        body_data = {
            "sha256": content_hash,
            "bytes": len(content),
            "content_type": content_type,
            "storage_path": f"raw_bodies/{content_hash[:2]}/{content_hash}"
        }
        
        supabase.table("raw_bodies").insert(body_data).execute()
        
        # In a real implementation, you'd also store the content in S3 or similar
        # For now, we'll just store the metadata
        
        return content_hash
    
    async def _check_robots_txt(self, url: str):
        """Check robots.txt for crawling permissions."""
        try:
            parsed_url = urlparse(url)
            robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
            
            # Check if we already have robots.txt data for this domain
            domain = parsed_url.netloc
            existing = supabase.table("sources").select("*").eq("domain", domain).execute()
            
            if existing.data:
                source = existing.data[0]
                if source.get("robots_checked_at"):
                    # Respect crawl delay if set
                    if source.get("crawl_delay_ms"):
                        await asyncio.sleep(source["crawl_delay_ms"] / 1000)
                    return
            
            # Fetch robots.txt
            async with self.session.get(robots_url, timeout=10) as response:
                if response.status == 200:
                    robots_content = await response.text()
                    
                    # Parse robots.txt (simplified)
                    crawl_delay = self._parse_robots_txt(robots_content)
                    
                    # Store robots.txt data
                    source_data = {
                        "domain": domain,
                        "robots_txt": robots_content,
                        "robots_checked_at": "now()",
                        "crawl_delay_ms": crawl_delay * 1000 if crawl_delay else 0
                    }
                    
                    supabase.table("sources").upsert(source_data).execute()
                    
                    # Respect crawl delay
                    if crawl_delay:
                        await asyncio.sleep(crawl_delay)
                        
        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {str(e)}")
    
    def _parse_robots_txt(self, content: str) -> Optional[int]:
        """Parse robots.txt content for crawl delay."""
        try:
            lines = content.lower().split('\n')
            for line in lines:
                if line.startswith('crawl-delay:'):
                    try:
                        return int(line.split(':', 1)[1].strip())
                    except ValueError:
                        pass
            return None
        except Exception:
            return None
    
    async def _update_url_status(self, url_id: str, status: str, error_msg: Optional[str] = None, fetch_id: Optional[str] = None):
        """Update URL seed status."""
        update_data = {
            "status": status,
            "last_crawled_at": "now()"
        }
        
        if error_msg:
            update_data["error_msg"] = error_msg
        
        if fetch_id:
            update_data["last_fetch_id"] = fetch_id
        
        supabase.table("url_seeds").update(update_data).eq("id", url_id).execute()
    
    async def crawl_batch(self, urls: list, max_concurrent: int = None) -> Dict[str, Any]:
        """Crawl a batch of URLs with concurrency control."""
        if max_concurrent is None:
            max_concurrent = settings.max_concurrent_crawls
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def crawl_with_semaphore(url_seed):
            async with semaphore:
                return await self.crawl_url(url_seed)
        
        tasks = [crawl_with_semaphore(url_seed) for url_seed in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        successful = sum(1 for r in results if isinstance(r, dict) and r.get("success"))
        failed = len(results) - successful
        
        return {
            "total": len(urls),
            "successful": successful,
            "failed": failed,
            "results": results
        }


# Convenience function for single URL crawling
async def crawl_url(url_seed: Dict[str, Any]) -> Dict[str, Any]:
    """Crawl a single URL."""
    async with CrawlerService() as crawler:
        return await crawler.crawl_url(url_seed)


# Convenience function for batch crawling
async def crawl_batch(urls: list, max_concurrent: int = None) -> Dict[str, Any]:
    """Crawl a batch of URLs."""
    async with CrawlerService() as crawler:
        return await crawler.crawl_batch(urls, max_concurrent)
