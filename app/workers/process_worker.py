"""
Process worker for handling extracted data and normalizing it.
"""

import asyncio
import time
from typing import List, Dict, Any
import structlog

from app.database import DatabaseManager, supabase
from app.services.extractor import ExtractorService
from app.services.normalizer import NormalizerService
from app.config import settings

logger = structlog.get_logger()


class ProcessWorker:
    """Background worker for processing extracted data."""
    
    def __init__(self):
        self.running = False
        self.extractor = ExtractorService()
        self.normalizer = NormalizerService()
    
    async def start(self):
        """Start the process worker."""
        self.running = True
        logger.info("Process worker started")
        
        try:
            while self.running:
                await self._process_batch()
                await asyncio.sleep(5)  # Process every 5 seconds
                
        except Exception as e:
            logger.error(f"Process worker error: {str(e)}")
            self.running = False
            raise
    
    async def stop(self):
        """Stop the process worker."""
        self.running = False
        logger.info("Process worker stopped")
    
    async def _process_batch(self):
        """Process a batch of raw fetches."""
        try:
            # Get unprocessed fetches
            unprocessed_fetches = await self._get_unprocessed_fetches(limit=10)
            
            if not unprocessed_fetches:
                logger.debug("No unprocessed fetches to process")
                return
            
            logger.info(f"Processing batch of {len(unprocessed_fetches)} fetches")
            
            for fetch in unprocessed_fetches:
                try:
                    await self._process_fetch(fetch)
                except Exception as e:
                    logger.error(f"Error processing fetch {fetch['id']}: {str(e)}")
                    await self._mark_fetch_failed(fetch["id"], str(e))
                    
        except Exception as e:
            logger.error(f"Error processing batch: {str(e)}")
    
    async def _get_unprocessed_fetches(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get fetches that haven't been processed yet."""
        try:
            # Get fetches that don't have corresponding extractions
            response = supabase.table("raw_fetches").select(
                "*, url_seeds(*)"
            ).eq("fetch_status", "success").limit(limit).execute()
            
            if not response.data:
                return []
            
            # Filter out fetches that already have extractions
            unprocessed = []
            for fetch in response.data:
                # Check if extraction exists
                extraction_response = supabase.table("page_extractions").select("id").eq("fetch_id", fetch["id"]).execute()
                if not extraction_response.data:
                    unprocessed.append(fetch)
            
            return unprocessed
            
        except Exception as e:
            logger.error(f"Error getting unprocessed fetches: {str(e)}")
            return []
    
    async def _process_fetch(self, fetch: Dict[str, Any]):
        """Process a single fetch."""
        fetch_id = fetch["id"]
        
        try:
            logger.info(f"Processing fetch {fetch_id}")
            
            # Extract data from the fetch
            extraction_result = await self.extractor.extract_from_fetch(fetch_id)
            
            if not extraction_result.get("success"):
                raise Exception(f"Extraction failed: {extraction_result.get('error')}")
            
            extraction_id = extraction_result.get("extraction_id")
            
            # Normalize the extracted data
            if extraction_id:
                await self._normalize_extraction(extraction_id, fetch)
            
            logger.info(f"Successfully processed fetch {fetch_id}")
            
        except Exception as e:
            logger.error(f"Error processing fetch {fetch_id}: {str(e)}")
            raise
    
    async def _normalize_extraction(self, extraction_id: str, fetch: Dict[str, Any]):
        """Normalize extracted data and create/update venues."""
        try:
            # Get extraction data
            extraction_response = supabase.table("page_extractions").select("*").eq("id", extraction_id).execute()
            if not extraction_response.data:
                raise Exception(f"Extraction not found: {extraction_id}")
            
            extraction = extraction_response.data[0]
            extracted_data = extraction.get("json_payload", {})
            
            # Normalize the data
            normalized_data = await self.normalizer.normalize_venue_data(extracted_data, fetch)
            
            if normalized_data:
                # Create or update venue
                await self._create_or_update_venue(normalized_data, fetch)
            
        except Exception as e:
            logger.error(f"Error normalizing extraction {extraction_id}: {str(e)}")
            raise
    
    async def _create_or_update_venue(self, venue_data: Dict[str, Any], fetch: Dict[str, Any]):
        """Create or update a venue from normalized data."""
        try:
            venue_name = venue_data.get("name")
            if not venue_name:
                logger.warning("No venue name in normalized data")
                return
            
            # Check if venue exists
            existing_venue = await self._find_existing_venue(venue_name, venue_data.get("location", {}).get("postcode"))
            
            if existing_venue:
                # Update existing venue
                await self._update_venue(existing_venue["id"], venue_data)
                logger.info(f"Updated venue: {venue_name}")
            else:
                # Create new venue
                venue_id = await self._create_venue(venue_data)
                logger.info(f"Created venue: {venue_name} (ID: {venue_id})")
            
        except Exception as e:
            logger.error(f"Error creating/updating venue: {str(e)}")
            raise
    
    async def _find_existing_venue(self, name: str, postcode: str = None) -> Dict[str, Any]:
        """Find existing venue by name and postcode."""
        try:
            # Search by name
            response = supabase.table("venues").select("*").eq("name", name).execute()
            
            if response.data:
                # If postcode provided, try to match by postcode too
                if postcode:
                    for venue in response.data:
                        if venue.get("location_id"):
                            location_response = supabase.table("locations").select("postcode").eq("id", venue["location_id"]).execute()
                            if location_response.data and location_response.data[0].get("postcode") == postcode:
                                return venue
                
                # Return first match if no postcode match or no postcode provided
                return response.data[0]
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding existing venue: {str(e)}")
            return None
    
    async def _create_venue(self, venue_data: Dict[str, Any]) -> str:
        """Create a new venue."""
        try:
            # Extract location and contacts
            location_data = venue_data.pop("location", None)
            contacts_data = venue_data.pop("contacts", [])
            
            # Create location first
            location_id = None
            if location_data:
                location_id = await DatabaseManager.insert_location(location_data)
                venue_data["location_id"] = location_id
            
            # Create venue
            venue_id = await DatabaseManager.insert_venue(venue_data)
            
            # Create contacts
            if venue_id and contacts_data:
                for contact_data in contacts_data:
                    contact_data["venue_id"] = venue_id
                    await DatabaseManager.insert_contact(contact_data)
            
            return venue_id
            
        except Exception as e:
            logger.error(f"Error creating venue: {str(e)}")
            raise
    
    async def _update_venue(self, venue_id: str, venue_data: Dict[str, Any]):
        """Update an existing venue."""
        try:
            # Extract location and contacts
            location_data = venue_data.pop("location", None)
            contacts_data = venue_data.pop("contacts", [])
            
            # Update venue
            supabase.table("venues").update(venue_data).eq("id", venue_id).execute()
            
            # Update location if provided
            if location_data:
                venue_response = supabase.table("venues").select("location_id").eq("id", venue_id).execute()
                current_location_id = venue_response.data[0]["location_id"] if venue_response.data else None
                
                if current_location_id:
                    supabase.table("locations").update(location_data).eq("id", current_location_id).execute()
                else:
                    location_id = await DatabaseManager.insert_location(location_data)
                    supabase.table("venues").update({"location_id": location_id}).eq("id", venue_id).execute()
            
            # Update contacts if provided
            if contacts_data:
                # Delete existing contacts
                supabase.table("contacts").delete().eq("venue_id", venue_id).execute()
                
                # Create new contacts
                for contact_data in contacts_data:
                    contact_data["venue_id"] = venue_id
                    await DatabaseManager.insert_contact(contact_data)
            
        except Exception as e:
            logger.error(f"Error updating venue: {str(e)}")
            raise
    
    async def _mark_fetch_failed(self, fetch_id: str, error_msg: str):
        """Mark a fetch as failed."""
        try:
            supabase.table("raw_fetches").update({
                "fetch_status": "failed",
                "meta_json": {"error": error_msg}
            }).eq("id", fetch_id).execute()
        except Exception as e:
            logger.error(f"Error marking fetch as failed: {str(e)}")


async def run_process_worker():
    """Run the process worker."""
    worker = ProcessWorker()
    
    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        await worker.stop()


if __name__ == "__main__":
    # Run the worker directly
    asyncio.run(run_process_worker())
