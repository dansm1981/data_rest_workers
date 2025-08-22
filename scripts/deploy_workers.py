#!/usr/bin/env python3
"""
Background workers deployment script for Railway.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from app.workers.crawl_worker import CrawlWorker
from app.workers.process_worker import ProcessWorker
from app.config import settings
import structlog

logger = structlog.get_logger()


async def run_workers():
    """Run all background workers."""
    logger.info("Starting background workers...")
    
    # Create worker instances
    crawl_worker = CrawlWorker()
    process_worker = ProcessWorker()
    
    try:
        # Run workers concurrently
        await asyncio.gather(
            crawl_worker.start(),
            process_worker.start()
        )
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down workers...")
    except Exception as e:
        logger.error(f"Worker error: {str(e)}")
        raise
    finally:
        # Clean shutdown
        await crawl_worker.stop()
        await process_worker.stop()
        logger.info("All workers stopped")


async def run_crawl_worker_only():
    """Run only the crawl worker."""
    logger.info("Starting crawl worker...")
    
    worker = CrawlWorker()
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down crawl worker...")
    except Exception as e:
        logger.error(f"Crawl worker error: {str(e)}")
        raise
    finally:
        await worker.stop()
        logger.info("Crawl worker stopped")


async def run_process_worker_only():
    """Run only the process worker."""
    logger.info("Starting process worker...")
    
    worker = ProcessWorker()
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down process worker...")
    except Exception as e:
        logger.error(f"Process worker error: {str(e)}")
        raise
    finally:
        await worker.stop()
        logger.info("Process worker stopped")


def main():
    """Main function for command line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run background workers")
    parser.add_argument(
        "--worker",
        choices=["all", "crawl", "process"],
        default="all",
        help="Which worker to run (default: all)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose logging"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.ConsoleRenderer()
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    
    # Run the appropriate worker
    if args.worker == "all":
        asyncio.run(run_workers())
    elif args.worker == "crawl":
        asyncio.run(run_crawl_worker_only())
    elif args.worker == "process":
        asyncio.run(run_process_worker_only())


if __name__ == "__main__":
    main()
