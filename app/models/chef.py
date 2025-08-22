"""
Chef-related Pydantic models.
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl


class ChefBase(BaseModel):
    """Base chef model."""
    full_name: str = Field(..., min_length=1, max_length=255)
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    aka: Optional[str] = None
    bio: Optional[str] = None
    birth_date: Optional[date] = None
    nationality: Optional[str] = None
    website: Optional[HttpUrl] = None
    socials: Dict[str, Any] = {}


class ChefCreate(ChefBase):
    """Model for creating a new chef."""
    pass


class ChefUpdate(BaseModel):
    """Model for updating a chef."""
    full_name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    aka: Optional[str] = None
    bio: Optional[str] = None
    birth_date: Optional[date] = None
    nationality: Optional[str] = None
    website: Optional[HttpUrl] = None
    socials: Optional[Dict[str, Any]] = None


class ChefResponse(ChefBase):
    """Model for chef API responses."""
    id: str
    created_at: datetime
    updated_at: datetime


class ChefEmployment(BaseModel):
    """Chef employment model."""
    id: Optional[str] = None
    chef_id: str
    venue_id: Optional[str] = None
    brand_id: Optional[str] = None
    title: str
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_primary_role: bool = False
    notes: Optional[str] = None
    source_url: Optional[HttpUrl] = None
    observed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


class ChefAward(BaseModel):
    """Chef award model."""
    id: Optional[str] = None
    chef_id: Optional[str] = None
    venue_id: Optional[str] = None
    name: str
    level: Optional[str] = None
    year: Optional[int] = None
    issuer: Optional[str] = None
    source_url: Optional[HttpUrl] = None
    observed_at: Optional[datetime] = None


class ChefDetailResponse(ChefResponse):
    """Detailed chef response with employments and awards."""
    employments: Optional[List[ChefEmployment]] = []
    awards: Optional[List[ChefAward]] = []


class ChefSearchParams(BaseModel):
    """Parameters for chef search."""
    query: Optional[str] = Field(None, description="Search query")
    venue_id: Optional[str] = Field(None, description="Filter by venue")
    is_primary_role: Optional[bool] = Field(None, description="Filter by primary role")
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=50, ge=1, le=100, description="Items per page")


class ChefSearchResponse(BaseModel):
    """Response for chef search."""
    chefs: List[ChefResponse]
    total: int
    page: int
    limit: int
    pages: int
    has_next: bool
    has_prev: bool


class ChefImportRequest(BaseModel):
    """Model for bulk chef import."""
    chefs: List[ChefCreate]
    source_hint: str = Field(..., description="Source of the data")
    overwrite_existing: bool = Field(default=False, description="Overwrite existing chefs")


class ChefImportResponse(BaseModel):
    """Response for chef import."""
    total_processed: int
    created: int
    updated: int
    errors: List[Dict[str, Any]]
    import_id: str
