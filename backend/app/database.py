"""
Database connection and utilities for Supabase integration.
"""

from typing import Dict, List, Optional, Any
from supabase import create_client, Client
from app.config import settings
import structlog

logger = structlog.get_logger()

# Initialize Supabase client
supabase: Client = create_client(
    settings.supabase_url,
    settings.supabase_key
)


class DatabaseManager:
    """Database manager for common operations."""
    
    @staticmethod
    async def get_venue_by_id(venue_id: str) -> Optional[Dict[str, Any]]:
        """Get venue by ID with related data."""
        try:
            response = supabase.table("venues").select(
                "*, location:locations(*), contacts:contacts(*), "
                "venue_taxonomy:venue_taxonomy(*, taxonomy_nodes(*))"
            ).eq("id", venue_id).execute()
            
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error("Error fetching venue", venue_id=venue_id, error=str(e))
            return None
    
    @staticmethod
    async def search_venues(
        query: Optional[str] = None,
        near: Optional[str] = None,
        within_km: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Search venues with filters and location."""
        try:
            # Start with base query
            base_query = supabase.table("venues").select(
                "*, location:locations(*), venue_taxonomy:venue_taxonomy(*, taxonomy_nodes(*))"
            )
            
            # Add text search if query provided
            if query:
                base_query = base_query.text_search("name", query)
            
            # Add location filter if near provided
            if near:
                # This would need PostGIS extension and proper geospatial query
                # For now, we'll filter by city/postcode
                base_query = base_query.eq("location.city", near)
            
            # Add filters
            if filters:
                for key, value in filters.items():
                    if value is not None:
                        base_query = base_query.eq(key, value)
            
            # Add pagination
            base_query = base_query.range(offset, offset + limit - 1)
            
            response = base_query.execute()
            return response.data
            
        except Exception as e:
            logger.error("Error searching venues", error=str(e))
            return []
    
    @staticmethod
    async def get_venue_changes(since: str) -> List[Dict[str, Any]]:
        """Get venue changes since timestamp."""
        try:
            response = supabase.table("entity_updates").select("*").eq(
                "entity_type", "venue"
            ).gte("updated_at", since).execute()
            
            return response.data
        except Exception as e:
            logger.error("Error fetching venue changes", error=str(e))
            return []
    
    @staticmethod
    async def insert_url_seed(url: str, source_hint: str, entity_hint: str = "venue") -> Optional[str]:
        """Insert a new URL seed for crawling."""
        try:
            response = supabase.table("url_seeds").insert({
                "url": url,
                "source_hint": source_hint,
                "entity_hint": entity_hint,
                "status": "pending"
            }).execute()
            
            return response.data[0]["id"] if response.data else None
        except Exception as e:
            logger.error("Error inserting URL seed", url=url, error=str(e))
            return None
    
    @staticmethod
    async def get_pending_urls(limit: int = 10) -> List[Dict[str, Any]]:
        """Get pending URLs for crawling."""
        try:
            response = supabase.table("url_seeds").select("*").eq(
                "status", "pending"
            ).limit(limit).execute()
            
            return response.data
        except Exception as e:
            logger.error("Error fetching pending URLs", error=str(e))
            return []
    
    @staticmethod
    async def update_url_status(url_id: str, status: str, error_msg: Optional[str] = None) -> bool:
        """Update URL seed status."""
        try:
            update_data = {"status": status}
            if error_msg:
                update_data["error_msg"] = error_msg
            
            supabase.table("url_seeds").update(update_data).eq("id", url_id).execute()
            return True
        except Exception as e:
            logger.error("Error updating URL status", url_id=url_id, error=str(e))
            return False
    
    @staticmethod
    async def insert_venue(venue_data: Dict[str, Any]) -> Optional[str]:
        """Insert a new venue."""
        try:
            response = supabase.table("venues").insert(venue_data).execute()
            return response.data[0]["id"] if response.data else None
        except Exception as e:
            logger.error("Error inserting venue", error=str(e))
            return None
    
    @staticmethod
    async def insert_location(location_data: Dict[str, Any]) -> Optional[str]:
        """Insert a new location."""
        try:
            response = supabase.table("locations").insert(location_data).execute()
            return response.data[0]["id"] if response.data else None
        except Exception as e:
            logger.error("Error inserting location", error=str(e))
            return None
    
    @staticmethod
    async def insert_contact(contact_data: Dict[str, Any]) -> Optional[str]:
        """Insert a new contact."""
        try:
            response = supabase.table("contacts").insert(contact_data).execute()
            return response.data[0]["id"] if response.data else None
        except Exception as e:
            logger.error("Error inserting contact", error=str(e))
            return None


# Convenience functions
async def get_venue_by_id(venue_id: str) -> Optional[Dict[str, Any]]:
    """Get venue by ID."""
    return await DatabaseManager.get_venue_by_id(venue_id)


async def search_venues(
    query: Optional[str] = None,
    near: Optional[str] = None,
    within_km: int = 5,
    filters: Optional[Dict[str, Any]] = None,
    limit: int = 50,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Search venues."""
    return await DatabaseManager.search_venues(
        query, near, within_km, filters, limit, offset
    )


async def get_venue_changes(since: str) -> List[Dict[str, Any]]:
    """Get venue changes."""
    return await DatabaseManager.get_venue_changes(since)
