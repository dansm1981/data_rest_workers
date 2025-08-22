"""
Venue-related Pydantic models.
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl
from .common import Location, Contact, VenueTaxonomy, SearchFilters


class VenueBase(BaseModel):
    """Base venue model."""
    name: str = Field(..., min_length=1, max_length=255)
    status: str = Field(default="open", description="Venue status")
    price_band: Optional[str] = None
    tzid: Optional[str] = None
    cuisines: List[str] = []
    features: Dict[str, Any] = {}
    booking_provider: Optional[str] = None
    booking_url: Optional[HttpUrl] = None
    website: Optional[HttpUrl] = None
    phone_e164: Optional[str] = None
    email: Optional[str] = None
    socials: Dict[str, Any] = {}
    opening_date: Optional[date] = None
    closure_date: Optional[date] = None
    seating_capacity: Optional[int] = None


class VenueCreate(VenueBase):
    """Model for creating a new venue."""
    location: Optional[Location] = None
    contacts: Optional[List[Contact]] = None


class VenueUpdate(BaseModel):
    """Model for updating a venue."""
    name: Optional[str] = None
    status: Optional[str] = None
    price_band: Optional[str] = None
    tzid: Optional[str] = None
    cuisines: Optional[List[str]] = None
    features: Optional[Dict[str, Any]] = None
    booking_provider: Optional[str] = None
    booking_url: Optional[HttpUrl] = None
    website: Optional[HttpUrl] = None
    phone_e164: Optional[str] = None
    email: Optional[str] = None
    socials: Optional[Dict[str, Any]] = None
    opening_date: Optional[date] = None
    closure_date: Optional[date] = None
    seating_capacity: Optional[int] = None
    location: Optional[Location] = None


class VenueResponse(VenueBase):
    """Model for venue API responses."""
    id: str
    brand_id: Optional[str] = None
    operator_id: Optional[str] = None
    location_id: Optional[str] = None
    primary_chef_id: Optional[str] = None
    delivery_available: Optional[bool] = None
    ubereats_url: Optional[HttpUrl] = None
    deliveroo_url: Optional[HttpUrl] = None
    justeat_url: Optional[HttpUrl] = None
    halal: Optional[bool] = None
    kosher: Optional[bool] = None
    vegan_friendly: Optional[bool] = None
    gluten_free: Optional[bool] = None
    wheelchair_accessible: Optional[bool] = None
    step_free_access: Optional[bool] = None
    accessible_toilet: Optional[bool] = None
    cashless: Optional[bool] = None
    amex_accepted: Optional[bool] = None
    service_charge_policy: Optional[str] = None
    service_charge_pct: Optional[float] = None
    highchairs: Optional[bool] = None
    kids_menu: Optional[bool] = None
    pram_friendly: Optional[bool] = None
    vibe: Optional[str] = None
    dress_code: Optional[str] = None
    music_level: Optional[str] = None
    has_private_room: Optional[bool] = None
    has_function_room: Optional[bool] = None
    exclusive_hire: Optional[bool] = None
    private_hire_info_url: Optional[HttpUrl] = None
    michelin: Optional[bool] = None
    michelin_level: Optional[str] = None
    michelin_year: Optional[int] = None
    last_observed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    # Related data
    location: Optional[Location] = None
    contacts: Optional[List[Contact]] = None
    venue_taxonomy: Optional[List[VenueTaxonomy]] = None


class VenueSearchParams(BaseModel):
    """Parameters for venue search."""
    query: Optional[str] = Field(None, description="Search query")
    near: Optional[str] = Field(None, description="Location to search near")
    within_km: int = Field(default=5, ge=1, le=100, description="Search radius in km")
    filters: Optional[SearchFilters] = None
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=50, ge=1, le=100, description="Items per page")


class VenueSearchResponse(BaseModel):
    """Response for venue search."""
    venues: List[VenueResponse]
    total: int
    page: int
    limit: int
    pages: int
    has_next: bool
    has_prev: bool


class VenueChange(BaseModel):
    """Model for venue changes."""
    id: int
    entity_type: str
    entity_id: str
    updated_at: datetime
    changed_fields: List[str]


class VenueChangesResponse(BaseModel):
    """Response for venue changes."""
    changes: List[VenueChange]
    cursor: Optional[str] = None
    has_more: bool


class VenueStats(BaseModel):
    """Venue statistics."""
    total_venues: int
    open_venues: int
    closed_venues: int
    michelin_venues: int
    venues_with_website: int
    venues_with_phone: int
    venues_with_booking: int
    top_cities: List[Dict[str, Any]]
    top_cuisines: List[Dict[str, Any]]


class VenueImportRequest(BaseModel):
    """Model for bulk venue import."""
    venues: List[VenueCreate]
    source_hint: str = Field(..., description="Source of the data")
    overwrite_existing: bool = Field(default=False, description="Overwrite existing venues")


class VenueImportResponse(BaseModel):
    """Response for venue import."""
    total_processed: int
    created: int
    updated: int
    errors: List[Dict[str, Any]]
    import_id: str
