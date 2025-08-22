"""
Crawl worker for processing URL seeds in the background.
"""

import asyncio
import time
from typing import List, Dict, Any
import structlog

from app.database import DatabaseManager
from app.services.crawler import CrawlerService
from app.config import settings

logger = structlog.get_logger()


class CrawlWorker:
    """Background worker for crawling URLs."""
    
    def __init__(self):
        self.running = False
        self.crawler = None
    
    async def start(self):
        """Start the crawl worker."""
        self.running = True
        logger.info("Crawl worker started")
        
        try:
            while self.running:
                await self._process_batch()
                await asyncio.sleep(settings.crawl_delay_ms / 1000)  # Convert to seconds
                
        except Exception as e:
            logger.error(f"Crawl worker error: {str(e)}")
            self.running = False
            raise
    
    async def stop(self):
        """Stop the crawl worker."""
        self.running = False
        logger.info("Crawl worker stopped")
    
    async def _process_batch(self):
        """Process a batch of pending URLs."""
        try:
            # Get pending URLs
            pending_urls = await DatabaseManager.get_pending_urls(limit=10)
            
            if not pending_urls:
                logger.debug("No pending URLs to process")
                return
            
            logger.info(f"Processing batch of {len(pending_urls)} URLs")
            
            # Crawl URLs
            async with CrawlerService() as crawler:
                results = await crawler.crawl_batch(pending_urls)
            
            # Log results
            successful = results.get("successful", 0)
            failed = results.get("failed", 0)
            
            logger.info(f"Batch completed: {successful} successful, {failed} failed")
            
            # Process failed URLs
            if failed > 0:
                await self._handle_failed_urls(results.get("results", []))
                
        except Exception as e:
            logger.error(f"Error processing batch: {str(e)}")
    
    async def _handle_failed_urls(self, results: List[Dict[str, Any]]):
        """Handle failed URL crawls."""
        for result in results:
            if isinstance(result, dict) and not result.get("success"):
                # In a real implementation, you might want to:
                # - Retry failed URLs with exponential backoff
                # - Move URLs to a dead letter queue after multiple failures
                # - Update error counts and last error timestamps
                logger.warning(f"URL crawl failed: {result.get('error', 'Unknown error')}")


async def run_crawl_worker():
    """Run the crawl worker."""
    worker = CrawlWorker()
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        await worker.stop()


if __name__ == "__main__":
    # Run the worker directly
    asyncio.run(run_crawl_worker())
