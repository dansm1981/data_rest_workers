"""
Admin API endpoints for data management and pipeline operations.
"""

from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException, UploadFile, File
from app.models.common import APIResponse
from app.database import DatabaseManager, supabase
import structlog
import csv
import io

logger = structlog.get_logger()
router = APIRouter()


@router.get("/stats/overview")
async def get_admin_stats():
    """Get comprehensive admin statistics."""
    try:
        # Venue stats
        total_venues = supabase.table("venues").select("count", count="exact").execute()
        pending_urls = supabase.table("url_seeds").select("count", count="exact").eq("status", "pending").execute()
        failed_urls = supabase.table("url_seeds").select("count", count="exact").eq("status", "failed").execute()
        
        # Pipeline stats
        recent_runs = supabase.table("pipeline_runs").select("*").order("started_at", desc=True).limit(5).execute()
        
        # Error stats
        recent_errors = supabase.table("error_buckets").select("*").order("count", desc=True).limit(10).execute()
        
        return {
            "venues": {
                "total": total_venues.count or 0,
                "pending_urls": pending_urls.count or 0,
                "failed_urls": failed_urls.count or 0
            },
            "pipeline": {
                "recent_runs": recent_runs.data,
                "recent_errors": recent_errors.data
            }
        }
        
    except Exception as e:
        logger.error("Error fetching admin stats", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/urls/import")
async def import_urls(
    file: UploadFile = File(...),
    source_hint: str = Query(..., description="Source hint for the URLs"),
    entity_hint: str = Query("venue", description="Entity type hint")
):
    """Import URLs from CSV file."""
    try:
        if not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail="File must be a CSV")
        
        content = await file.read()
        csv_text = content.decode('utf-8')
        
        # Parse CSV
        csv_reader = csv.DictReader(io.StringIO(csv_text))
        
        imported = 0
        errors = []
        
        for row in csv_reader:
            try:
                url = row.get('url') or row.get('URL') or row.get('website')
                if not url:
                    continue
                
                # Insert URL seed
                url_id = await DatabaseManager.insert_url_seed(url, source_hint, entity_hint)
                if url_id:
                    imported += 1
                else:
                    errors.append({"url": url, "error": "Failed to insert"})
                    
            except Exception as e:
                errors.append({"url": url, "error": str(e)})
        
        return {
            "imported": imported,
            "errors": errors,
            "total_processed": len(list(csv.DictReader(io.StringIO(csv_text))))
        }
        
    except Exception as e:
        logger.error("Error importing URLs", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/urls/pending")
async def get_pending_urls(
    limit: int = Query(50, ge=1, le=100, description="Number of URLs to fetch")
):
    """Get pending URLs for crawling."""
    try:
        urls = await DatabaseManager.get_pending_urls(limit)
        return {"urls": urls, "count": len(urls)}
        
    except Exception as e:
        logger.error("Error fetching pending URLs", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/urls/{url_id}/status")
async def update_url_status(
    url_id: str,
    status: str = Query(..., description="New status"),
    error_msg: Optional[str] = Query(None, description="Error message if failed")
):
    """Update URL seed status."""
    try:
        success = await DatabaseManager.update_url_status(url_id, status, error_msg)
        if not success:
            raise HTTPException(status_code=404, detail="URL not found")
        
        return {"success": True, "url_id": url_id, "status": status}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error updating URL status", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/pipeline/trigger")
async def trigger_pipeline(
    pipeline_name: str = Query(..., description="Name of pipeline to trigger")
):
    """Trigger a pipeline run."""
    try:
        # Create pipeline run record
        run_data = {
            "name": pipeline_name,
            "status": "running",
            "started_at": "now()"
        }
        
        response = supabase.table("pipeline_runs").insert(run_data).execute()
        run_id = response.data[0]["id"] if response.data else None
        
        if not run_id:
            raise HTTPException(status_code=500, detail="Failed to create pipeline run")
        
        # In a real implementation, you'd trigger the actual pipeline here
        # For now, we'll just return the run ID
        
        return {
            "run_id": run_id,
            "status": "triggered",
            "message": f"Pipeline {pipeline_name} triggered successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error triggering pipeline", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pipeline/runs")
async def get_pipeline_runs(
    limit: int = Query(20, ge=1, le=100, description="Number of runs to fetch")
):
    """Get recent pipeline runs."""
    try:
        response = supabase.table("pipeline_runs").select("*").order("started_at", desc=True).limit(limit).execute()
        return {"runs": response.data}
        
    except Exception as e:
        logger.error("Error fetching pipeline runs", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pipeline/runs/{run_id}")
async def get_pipeline_run(run_id: str):
    """Get specific pipeline run details."""
    try:
        response = supabase.table("pipeline_runs").select("*").eq("id", run_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Pipeline run not found")
        
        # Get errors for this run
        errors_response = supabase.table("error_buckets").select("*").eq("run_id", run_id).execute()
        
        return {
            "run": response.data[0],
            "errors": errors_response.data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching pipeline run", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/venues/{venue_id}/recrawl")
async def recrawl_venue(venue_id: str):
    """Trigger recrawl for a specific venue."""
    try:
        # Get venue URLs
        response = supabase.table("url_seeds").select("*").eq("entity_hint", "venue").execute()
        
        # Find URLs for this venue (this is simplified - in reality you'd need a proper relationship)
        venue_urls = [url for url in response.data if venue_id in str(url)]
        
        if not venue_urls:
            raise HTTPException(status_code=404, detail="No URLs found for venue")
        
        # Reset URL status to pending
        for url in venue_urls:
            await DatabaseManager.update_url_status(url["id"], "pending")
        
        return {
            "venue_id": venue_id,
            "urls_reset": len(venue_urls),
            "message": "Venue marked for recrawl"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error triggering venue recrawl", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/errors/recent")
async def get_recent_errors(
    limit: int = Query(50, ge=1, le=100, description="Number of errors to fetch")
):
    """Get recent errors from the pipeline."""
    try:
        response = supabase.table("error_buckets").select("*").order("count", desc=True).limit(limit).execute()
        return {"errors": response.data}
        
    except Exception as e:
        logger.error("Error fetching recent errors", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
