"""
Venues API endpoints.
"""

from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException, Depends
from app.models.venue import (
    VenueResponse, VenueSearchParams, VenueSearchResponse,
    VenueChangesResponse, VenueChange, VenueStats,
    VenueImportRequest, VenueImportResponse
)
from app.models.common import APIResponse, ErrorResponse
from app.database import (
    get_venue_by_id, search_venues, get_venue_changes,
    DatabaseManager
)
import structlog

logger = structlog.get_logger()
router = APIRouter()


@router.get("/", response_model=VenueSearchResponse)
async def search_venues_endpoint(
    query: Optional[str] = Query(None, description="Search query"),
    near: Optional[str] = Query(None, description="Location to search near"),
    within_km: int = Query(5, ge=1, le=100, description="Search radius in km"),
    cuisine: Optional[str] = Query(None, description="Filter by cuisine"),
    price_band: Optional[str] = Query(None, description="Filter by price band"),
    wheelchair_accessible: Optional[bool] = Query(None, description="Filter by wheelchair accessibility"),
    vegan_friendly: Optional[bool] = Query(None, description="Filter by vegan friendly"),
    gluten_free: Optional[bool] = Query(None, description="Filter by gluten free options"),
    halal: Optional[bool] = Query(None, description="Filter by halal"),
    kosher: Optional[bool] = Query(None, description="Filter by kosher"),
    delivery_available: Optional[bool] = Query(None, description="Filter by delivery availability"),
    michelin: Optional[bool] = Query(None, description="Filter by Michelin status"),
    amex_accepted: Optional[bool] = Query(None, description="Filter by Amex acceptance"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=100, description="Items per page")
):
    """Search venues with filters and location."""
    try:
        # Build filters
        filters = {}
        if cuisine:
            filters["cuisines"] = cuisine
        if price_band:
            filters["price_band"] = price_band
        if wheelchair_accessible is not None:
            filters["wheelchair_accessible"] = wheelchair_accessible
        if vegan_friendly is not None:
            filters["vegan_friendly"] = vegan_friendly
        if gluten_free is not None:
            filters["gluten_free"] = gluten_free
        if halal is not None:
            filters["halal"] = halal
        if kosher is not None:
            filters["kosher"] = kosher
        if delivery_available is not None:
            filters["delivery_available"] = delivery_available
        if michelin is not None:
            filters["michelin"] = michelin
        if amex_accepted is not None:
            filters["amex_accepted"] = amex_accepted
        
        # Get venues
        venues_data = await search_venues(
            query=query,
            near=near,
            within_km=within_km,
            filters=filters,
            limit=limit,
            offset=(page - 1) * limit
        )
        
        # For now, we'll assume we have the total count
        # In a real implementation, you'd get this from the database
        total = len(venues_data)  # This should be the actual total count
        pages = (total + limit - 1) // limit
        
        return VenueSearchResponse(
            venues=venues_data,
            total=total,
            page=page,
            limit=limit,
            pages=pages,
            has_next=page < pages,
            has_prev=page > 1
        )
        
    except Exception as e:
        logger.error("Error searching venues", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{venue_id}", response_model=VenueResponse)
async def get_venue_endpoint(venue_id: str):
    """Get a specific venue by ID."""
    try:
        venue = await get_venue_by_id(venue_id)
        if not venue:
            raise HTTPException(status_code=404, detail="Venue not found")
        
        return venue
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error fetching venue", venue_id=venue_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/changes", response_model=VenueChangesResponse)
async def get_venue_changes_endpoint(
    since: str = Query(..., description="ISO timestamp to get changes since"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of changes to return")
):
    """Get venue changes since a timestamp."""
    try:
        changes_data = await get_venue_changes(since)
        
        # Limit the results
        limited_changes = changes_data[:limit]
        
        return VenueChangesResponse(
            changes=limited_changes,
            cursor=limited_changes[-1]["id"] if limited_changes else None,
            has_more=len(changes_data) > limit
        )
        
    except Exception as e:
        logger.error("Error fetching venue changes", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/stats/overview", response_model=VenueStats)
async def get_venue_stats():
    """Get venue statistics overview."""
    try:
        # Get basic counts
        total_response = supabase.table("venues").select("count", count="exact").execute()
        total_venues = total_response.count or 0
        
        open_response = supabase.table("venues").select("count", count="exact").eq("status", "open").execute()
        open_venues = open_response.count or 0
        
        closed_response = supabase.table("venues").select("count", count="exact").eq("status", "closed").execute()
        closed_venues = closed_response.count or 0
        
        michelin_response = supabase.table("venues").select("count", count="exact").eq("michelin", True).execute()
        michelin_venues = michelin_response.count or 0
        
        website_response = supabase.table("venues").select("count", count="exact").not_.is_("website", "null").execute()
        venues_with_website = website_response.count or 0
        
        phone_response = supabase.table("venues").select("count", count="exact").not_.is_("phone_e164", "null").execute()
        venues_with_phone = phone_response.count or 0
        
        booking_response = supabase.table("venues").select("count", count="exact").not_.is_("booking_url", "null").execute()
        venues_with_booking = booking_response.count or 0
        
        # Get top cities (simplified for now)
        top_cities = [
            {"city": "London", "count": 0},
            {"city": "Manchester", "count": 0},
            {"city": "Edinburgh", "count": 0},
            {"city": "Birmingham", "count": 0},
            {"city": "Bristol", "count": 0}
        ]
        
        # Get top cuisines (simplified for now)
        top_cuisines = [
            {"cuisine": "British", "count": 0},
            {"cuisine": "Italian", "count": 0},
            {"cuisine": "Indian", "count": 0},
            {"cuisine": "Chinese", "count": 0},
            {"cuisine": "French", "count": 0}
        ]
        
        return VenueStats(
            total_venues=total_venues,
            open_venues=open_venues,
            closed_venues=closed_venues,
            michelin_venues=michelin_venues,
            venues_with_website=venues_with_website,
            venues_with_phone=venues_with_phone,
            venues_with_booking=venues_with_booking,
            top_cities=top_cities,
            top_cuisines=top_cuisines
        )
        
    except Exception as e:
        logger.error("Error fetching venue stats", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/import", response_model=VenueImportResponse)
async def import_venues(request: VenueImportRequest):
    """Import venues in bulk."""
    try:
        created = 0
        updated = 0
        errors = []
        
        for venue in request.venues:
            try:
                # Check if venue exists (by name and postcode)
                existing_venue = None
                if venue.location and venue.location.postcode:
                    response = supabase.table("venues").select("*").eq("name", venue.name).execute()
                    # In a real implementation, you'd also check postcode
                    existing_venue = response.data[0] if response.data else None
                
                if existing_venue and not request.overwrite_existing:
                    errors.append({
                        "venue": venue.name,
                        "error": "Venue already exists and overwrite_existing is False"
                    })
                    continue
                
                # Insert or update venue
                venue_data = venue.dict(exclude={"location", "contacts"})
                
                if existing_venue:
                    supabase.table("venues").update(venue_data).eq("id", existing_venue["id"]).execute()
                    updated += 1
                else:
                    response = supabase.table("venues").insert(venue_data).execute()
                    created += 1
                
            except Exception as e:
                errors.append({
                    "venue": venue.name,
                    "error": str(e)
                })
        
        return VenueImportResponse(
            total_processed=len(request.venues),
            created=created,
            updated=updated,
            errors=errors,
            import_id=f"import_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        )
        
    except Exception as e:
        logger.error("Error importing venues", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
