"""
Common Pydantic models used across the application.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl


class PaginationParams(BaseModel):
    """Pagination parameters for API endpoints."""
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=50, ge=1, le=100, description="Items per page")
    
    @property
    def offset(self) -> int:
        """Calculate offset for database queries."""
        return (self.page - 1) * self.limit


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper."""
    data: List[Any]
    total: int
    page: int
    limit: int
    pages: int
    
    @property
    def has_next(self) -> bool:
        """Check if there's a next page."""
        return self.page < self.pages
    
    @property
    def has_prev(self) -> bool:
        """Check if there's a previous page."""
        return self.page > 1


class Location(BaseModel):
    """Location model."""
    id: Optional[str] = None
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    admin_area1: Optional[str] = None
    admin_area2: Optional[str] = None
    postcode: Optional[str] = None
    country_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class Contact(BaseModel):
    """Contact information model."""
    id: Optional[str] = None
    venue_id: Optional[str] = None
    type: str = Field(..., description="Contact type (phone, email, website)")
    value: str = Field(..., description="Contact value")
    created_at: Optional[datetime] = None


class TaxonomyNode(BaseModel):
    """Taxonomy node model."""
    id: Optional[str] = None
    taxonomy_id: Optional[str] = None
    code: str
    label: str
    parent_id: Optional[str] = None
    depth: int = 0
    synonyms: List[str] = []
    sort_order: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class VenueTaxonomy(BaseModel):
    """Venue taxonomy association model."""
    venue_id: str
    node_id: str
    confidence: Optional[float] = Field(None, ge=0, le=1)
    source: Optional[str] = None
    observed_at: Optional[datetime] = None
    node: Optional[TaxonomyNode] = None


class SearchFilters(BaseModel):
    """Search filters for venues."""
    cuisine: Optional[str] = None
    price_band: Optional[str] = None
    wheelchair_accessible: Optional[bool] = None
    vegan_friendly: Optional[bool] = None
    gluten_free: Optional[bool] = None
    halal: Optional[bool] = None
    kosher: Optional[bool] = None
    delivery_available: Optional[bool] = None
    michelin: Optional[bool] = None
    amex_accepted: Optional[bool] = None


class APIResponse(BaseModel):
    """Generic API response wrapper."""
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    error: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


class HealthCheck(BaseModel):
    """Health check response model."""
    status: str
    timestamp: datetime
    version: str
    database: str
    redis: Optional[str] = None
