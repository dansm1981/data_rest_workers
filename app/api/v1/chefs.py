"""
Chefs API endpoints.
"""

from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException
from app.models.chef import (
    ChefResponse, ChefDetailResponse, ChefSearchResponse,
    ChefImportRequest, ChefImportResponse
)
from app.database import supabase
import structlog
from datetime import datetime

logger = structlog.get_logger()
router = APIRouter()


@router.get("/", response_model=ChefSearchResponse)
async def search_chefs_endpoint(
    query: Optional[str] = Query(None, description="Search query"),
    venue_id: Optional[str] = Query(None, description="Filter by venue"),
    is_primary_role: Optional[bool] = Query(None, description="Filter by primary role"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=100, description="Items per page")
):
    """Search chefs with filters."""
    try:
        # Build query
        base_query = supabase.table("chefs").select("*")
        
        # Add text search if query provided
        if query:
            base_query = base_query.text_search("full_name", query)
        
        # Add venue filter if provided
        if venue_id:
            # This would need a join with chef_employments
            # For now, we'll just return all chefs
            pass
        
        # Add pagination
        base_query = base_query.range((page - 1) * limit, page * limit - 1)
        
        response = base_query.execute()
        chefs_data = response.data
        
        # For now, we'll assume we have the total count
        total = len(chefs_data)  # This should be the actual total count
        pages = (total + limit - 1) // limit
        
        return ChefSearchResponse(
            chefs=chefs_data,
            total=total,
            page=page,
            limit=limit,
            pages=pages,
            has_next=page < pages,
            has_prev=page > 1
        )
        
    except Exception as e:
        logger.error("Error searching chefs", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{chef_id}", response_model=ChefDetailResponse)
async def get_chef_endpoint(chef_id: str):
    """Get a specific chef by ID with employments and awards."""
    try:
        # Get chef details
        chef_response = supabase.table("chefs").select("*").eq("id", chef_id).execute()
        if not chef_response.data:
            raise HTTPException(status_code=404, detail="Chef not found")
        
        chef = chef_response.data[0]
        
        # Get employments
        employments_response = supabase.table("chef_employments").select("*").eq("chef_id", chef_id).execute()
        employments = employments_response.data
        
        # Get awards
        awards_response = supabase.table("chef_awards").select("*").eq("chef_id", chef_id).execute()
        awards = awards_response.data
        
        return ChefDetailResponse(
            **chef,
            employments=employments,
            awards=awards
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching chef", chef_id=chef_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/import", response_model=ChefImportResponse)
async def import_chefs(request: ChefImportRequest):
    """Import chefs in bulk."""
    try:
        created = 0
        updated = 0
        errors = []
        
        for chef in request.chefs:
            try:
                # Check if chef exists (by full name)
                existing_chef = None
                response = supabase.table("chefs").select("*").eq("full_name", chef.full_name).execute()
                existing_chef = response.data[0] if response.data else None
                
                if existing_chef and not request.overwrite_existing:
                    errors.append({
                        "chef": chef.full_name,
                        "error": "Chef already exists and overwrite_existing is False"
                    })
                    continue
                
                # Insert or update chef
                chef_data = chef.dict()
                
                if existing_chef:
                    supabase.table("chefs").update(chef_data).eq("id", existing_chef["id"]).execute()
                    updated += 1
                else:
                    response = supabase.table("chefs").insert(chef_data).execute()
                    created += 1
                
            except Exception as e:
                errors.append({
                    "chef": chef.full_name,
                    "error": str(e)
                })
        
        return ChefImportResponse(
            total_processed=len(request.chefs),
            created=created,
            updated=updated,
            errors=errors,
            import_id=f"import_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        )
        
    except Exception as e:
        logger.error("Error importing chefs", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
