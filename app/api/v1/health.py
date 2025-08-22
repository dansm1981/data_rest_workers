"""
Health check API endpoints.
"""

from datetime import datetime
from fastapi import APIRouter, HTTPException
from app.models.common import HealthCheck
from app.config import settings
from app.database import supabase
import structlog

logger = structlog.get_logger()
router = APIRouter()


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint."""
    try:
        # Test database connection
        response = supabase.table("venues").select("count", count="exact").limit(1).execute()
        database_status = "healthy"
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        database_status = "unhealthy"
    
    # Test Redis connection (if configured)
    redis_status = None
    if settings.redis_url and settings.redis_url != "redis://localhost:6379":
        try:
            import redis
            r = redis.from_url(settings.redis_url)
            r.ping()
            redis_status = "healthy"
        except Exception as e:
            logger.error("Redis health check failed", error=str(e))
            redis_status = "unhealthy"
    
    return HealthCheck(
        status="healthy" if database_status == "healthy" else "unhealthy",
        timestamp=datetime.utcnow(),
        version=settings.app_version,
        database=database_status,
        redis=redis_status
    )


@router.get("/health/simple")
async def simple_health_check():
    """Simple health check that doesn't require database connection."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.app_version,
        "message": "Application is running"
    }


@router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with component status."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.app_version,
        "components": {}
    }
    
    # Database health
    try:
        response = supabase.table("venues").select("count", count="exact").limit(1).execute()
        health_status["components"]["database"] = {
            "status": "healthy",
            "response_time_ms": 0  # Could add timing here
        }
    except Exception as e:
        health_status["components"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "unhealthy"
    
    # Redis health
    if settings.redis_url and settings.redis_url != "redis://localhost:6379":
        try:
            import redis
            r = redis.from_url(settings.redis_url)
            r.ping()
            health_status["components"]["redis"] = {
                "status": "healthy"
            }
        except Exception as e:
            health_status["components"]["redis"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            health_status["status"] = "unhealthy"
    
    # S3 health (if configured)
    if settings.aws_access_key_id and settings.s3_bucket:
        try:
            import boto3
            s3 = boto3.client(
                's3',
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.s3_region
            )
            s3.head_bucket(Bucket=settings.s3_bucket)
            health_status["components"]["s3"] = {
                "status": "healthy"
            }
        except Exception as e:
            health_status["components"]["s3"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            health_status["status"] = "unhealthy"
    
    return health_status
