"""
Deduplicator service for finding and merging duplicate venues.
"""

import re
from typing import Dict, Any, List, Tuple, Optional
from difflib import SequenceMatcher
import structlog

from app.database import supabase

logger = structlog.get_logger()


class DeduplicatorService:
    """Service for deduplicating venues."""
    
    def __init__(self):
        self.name_similarity_threshold = 0.7
        self.address_similarity_threshold = 0.8
        self.phone_match_threshold = 0.9
        self.website_match_threshold = 0.9
    
    async def find_duplicates(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Find potential duplicate venues."""
        try:
            # Get venues with basic information
            response = supabase.table("venues").select(
                "id, name, phone_e164, website, location_id, locations(postcode, city)"
            ).limit(limit).execute()
            
            venues = response.data
            if len(venues) < 2:
                return []
            
            # Find potential duplicates
            duplicates = []
            
            for i, venue1 in enumerate(venues):
                for venue2 in venues[i+1:]:
                    similarity_score = self._calculate_similarity(venue1, venue2)
                    
                    if similarity_score > 0.8:  # High confidence threshold
                        duplicates.append({
                            "venue1": venue1,
                            "venue2": venue2,
                            "score": similarity_score,
                            "reasons": self._get_similarity_reasons(venue1, venue2)
                        })
            
            # Sort by similarity score
            duplicates.sort(key=lambda x: x["score"], reverse=True)
            
            return duplicates[:50]  # Return top 50 matches
            
        except Exception as e:
            logger.error(f"Error finding duplicates: {str(e)}")
            return []
    
    def _calculate_similarity(self, venue1: Dict[str, Any], venue2: Dict[str, Any]) -> float:
        """Calculate similarity score between two venues."""
        scores = []
        
        # Name similarity
        name_score = self._calculate_name_similarity(venue1.get("name", ""), venue2.get("name", ""))
        scores.append(("name", name_score))
        
        # Phone similarity
        phone_score = self._calculate_phone_similarity(venue1.get("phone_e164"), venue2.get("phone_e164"))
        scores.append(("phone", phone_score))
        
        # Website similarity
        website_score = self._calculate_website_similarity(venue1.get("website"), venue2.get("website"))
        scores.append(("website", website_score))
        
        # Address similarity
        address_score = self._calculate_address_similarity(venue1, venue2)
        scores.append(("address", address_score))
        
        # Weighted average
        weights = {
            "name": 0.4,
            "phone": 0.3,
            "website": 0.2,
            "address": 0.1
        }
        
        total_score = 0
        total_weight = 0
        
        for field, score in scores:
            weight = weights.get(field, 0)
            total_score += score * weight
            total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0
    
    def _calculate_name_similarity(self, name1: str, name2: str) -> float:
        """Calculate similarity between venue names."""
        if not name1 or not name2:
            return 0.0
        
        # Normalize names
        name1_norm = self._normalize_name(name1)
        name2_norm = self._normalize_name(name2)
        
        # Exact match
        if name1_norm == name2_norm:
            return 1.0
        
        # Sequence matcher
        similarity = SequenceMatcher(None, name1_norm, name2_norm).ratio()
        
        # Boost for partial matches
        if name1_norm in name2_norm or name2_norm in name1_norm:
            similarity += 0.2
        
        return min(similarity, 1.0)
    
    def _normalize_name(self, name: str) -> str:
        """Normalize venue name for comparison."""
        if not name:
            return ""
        
        # Convert to lowercase
        name = name.lower()
        
        # Remove common words and punctuation
        name = re.sub(r'[^\w\s]', '', name)
        
        # Remove common words
        common_words = ['the', 'and', '&', 'restaurant', 'bar', 'cafe', 'pub', 'bistro', 'brasserie']
        words = name.split()
        words = [w for w in words if w not in common_words]
        
        return ' '.join(words).strip()
    
    def _calculate_phone_similarity(self, phone1: str, phone2: str) -> float:
        """Calculate similarity between phone numbers."""
        if not phone1 or not phone2:
            return 0.0
        
        # Normalize phone numbers
        phone1_norm = self._normalize_phone(phone1)
        phone2_norm = self._normalize_phone(phone2)
        
        # Exact match
        if phone1_norm == phone2_norm:
            return 1.0
        
        # Check if one is a subset of the other (e.g., with/without country code)
        if phone1_norm.endswith(phone2_norm) or phone2_norm.endswith(phone1_norm):
            return 0.9
        
        return 0.0
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number for comparison."""
        if not phone:
            return ""
        
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        # Remove country code if present
        if digits.startswith('44'):
            digits = digits[2:]
        
        return digits
    
    def _calculate_website_similarity(self, website1: str, website2: str) -> float:
        """Calculate similarity between websites."""
        if not website1 or not website2:
            return 0.0
        
        # Normalize URLs
        domain1 = self._extract_domain(website1)
        domain2 = self._extract_domain(website2)
        
        if not domain1 or not domain2:
            return 0.0
        
        # Exact domain match
        if domain1 == domain2:
            return 1.0
        
        # Subdomain match
        if domain1.endswith(domain2) or domain2.endswith(domain1):
            return 0.8
        
        return 0.0
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        if not url:
            return ""
        
        # Remove protocol
        domain = re.sub(r'^https?://', '', url.lower())
        
        # Remove path and query parameters
        domain = domain.split('/')[0]
        
        # Remove www prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        return domain
    
    def _calculate_address_similarity(self, venue1: Dict[str, Any], venue2: Dict[str, Any]) -> float:
        """Calculate similarity between addresses."""
        location1 = venue1.get("locations", {})
        location2 = venue2.get("locations", {})
        
        if not location1 or not location2:
            return 0.0
        
        # Postcode match
        postcode1 = location1.get("postcode", "")
        postcode2 = location2.get("postcode", "")
        
        if postcode1 and postcode2:
            if postcode1 == postcode2:
                return 1.0
            elif self._similar_postcode(postcode1, postcode2):
                return 0.8
        
        # City match
        city1 = location1.get("city", "")
        city2 = location2.get("city", "")
        
        if city1 and city2:
            if city1.lower() == city2.lower():
                return 0.6
        
        return 0.0
    
    def _similar_postcode(self, postcode1: str, postcode2: str) -> bool:
        """Check if postcodes are similar (same area)."""
        if not postcode1 or not postcode2:
            return False
        
        # Extract outward code (first part)
        outward1 = postcode1.split()[0] if ' ' in postcode1 else postcode1[:4]
        outward2 = postcode2.split()[0] if ' ' in postcode2 else postcode2[:4]
        
        return outward1 == outward2
    
    def _get_similarity_reasons(self, venue1: Dict[str, Any], venue2: Dict[str, Any]) -> List[str]:
        """Get reasons why venues are considered similar."""
        reasons = []
        
        # Name similarity
        name_score = self._calculate_name_similarity(venue1.get("name", ""), venue2.get("name", ""))
        if name_score > 0.8:
            reasons.append(f"Similar names (score: {name_score:.2f})")
        
        # Phone match
        phone_score = self._calculate_phone_similarity(venue1.get("phone_e164"), venue2.get("phone_e164"))
        if phone_score > 0.8:
            reasons.append("Same phone number")
        
        # Website match
        website_score = self._calculate_website_similarity(venue1.get("website"), venue2.get("website"))
        if website_score > 0.8:
            reasons.append("Same website")
        
        # Address match
        address_score = self._calculate_address_similarity(venue1, venue2)
        if address_score > 0.8:
            reasons.append("Same address")
        
        return reasons
    
    async def create_match_candidate(self, venue1_id: str, venue2_id: str, score: float, reasons: List[str]) -> str:
        """Create a match candidate record."""
        try:
            match_data = {
                "left_entity_type": "venue",
                "left_entity_id": venue1_id,
                "right_entity_type": "venue",
                "right_entity_id": venue2_id,
                "method": "automated",
                "score": score
            }
            
            response = supabase.table("match_candidates").insert(match_data).execute()
            match_id = response.data[0]["id"] if response.data else None
            
            logger.info(f"Created match candidate {match_id} between venues {venue1_id} and {venue2_id}")
            
            return match_id
            
        except Exception as e:
            logger.error(f"Error creating match candidate: {str(e)}")
            return None
    
    async def merge_venues(self, primary_venue_id: str, secondary_venue_id: str) -> bool:
        """Merge two venues, keeping the primary one."""
        try:
            # Get venue data
            primary_response = supabase.table("venues").select("*").eq("id", primary_venue_id).execute()
            secondary_response = supabase.table("venues").select("*").eq("id", secondary_venue_id).execute()
            
            if not primary_response.data or not secondary_response.data:
                logger.error("One or both venues not found")
                return False
            
            primary_venue = primary_response.data[0]
            secondary_venue = secondary_response.data[0]
            
            # Merge data (keep primary venue's data, fill in missing fields from secondary)
            merged_data = self._merge_venue_data(primary_venue, secondary_venue)
            
            # Update primary venue
            supabase.table("venues").update(merged_data).eq("id", primary_venue_id).execute()
            
            # Mark secondary venue as closed
            supabase.table("venues").update({
                "status": "closed",
                "closure_date": "now()"
            }).eq("id", secondary_venue_id).execute()
            
            # Update any references to the secondary venue
            await self._update_references(secondary_venue_id, primary_venue_id)
            
            logger.info(f"Successfully merged venue {secondary_venue_id} into {primary_venue_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error merging venues: {str(e)}")
            return False
    
    def _merge_venue_data(self, primary: Dict[str, Any], secondary: Dict[str, Any]) -> Dict[str, Any]:
        """Merge venue data, preferring primary venue's data."""
        merged = primary.copy()
        
        # Fill in missing fields from secondary venue
        for key, value in secondary.items():
            if key not in merged or not merged[key]:
                merged[key] = value
        
        # Special handling for lists (e.g., cuisines)
        if secondary.get("cuisines") and primary.get("cuisines"):
            primary_cuisines = set(primary["cuisines"])
            secondary_cuisines = set(secondary["cuisines"])
            merged["cuisines"] = list(primary_cuisines.union(secondary_cuisines))
        
        return merged
    
    async def _update_references(self, old_venue_id: str, new_venue_id: str):
        """Update references to the old venue ID."""
        try:
            # Update contacts
            supabase.table("contacts").update({"venue_id": new_venue_id}).eq("venue_id", old_venue_id).execute()
            
            # Update chef employments
            supabase.table("chef_employments").update({"venue_id": new_venue_id}).eq("venue_id", old_venue_id).execute()
            
            # Update venue awards
            supabase.table("venue_awards").update({"venue_id": new_venue_id}).eq("venue_id", old_venue_id).execute()
            
            # Update venue booking integrations
            supabase.table("venue_booking_integrations").update({"venue_id": new_venue_id}).eq("venue_id", old_venue_id).execute()
            
            # Update venue taxonomy
            supabase.table("venue_taxonomy").update({"venue_id": new_venue_id}).eq("venue_id", old_venue_id).execute()
            
        except Exception as e:
            logger.error(f"Error updating references: {str(e)}")


# Convenience functions
async def find_duplicates(limit: int = 100) -> List[Dict[str, Any]]:
    """Find potential duplicate venues."""
    deduplicator = DeduplicatorService()
    return await deduplicator.find_duplicates(limit)


async def merge_venues(primary_venue_id: str, secondary_venue_id: str) -> bool:
    """Merge two venues."""
    deduplicator = DeduplicatorService()
    return await deduplicator.merge_venues(primary_venue_id, secondary_venue_id)
