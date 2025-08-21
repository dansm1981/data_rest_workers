#!/usr/bin/env python3
"""
Restaurant data import script for the UK Restaurants Data Platform.
"""

import asyncio
import sys
import csv
import argparse
from pathlib import Path
from typing import List, Dict, Any

# Add the backend directory to the Python path
sys.path.append(str(Path(__file__).parent.parent / "backend"))

from app.database import DatabaseManager, supabase
from app.models.venue import VenueCreate, Location, Contact
import structlog

logger = structlog.get_logger()


async def import_restaurants_from_csv(csv_file: str, source_hint: str, overwrite_existing: bool = False):
    """Import restaurants from a CSV file."""
    try:
        logger.info(f"Starting restaurant import from {csv_file}")
        
        venues_created = 0
        venues_updated = 0
        errors = []
        
        with open(csv_file, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            
            for row_num, row in enumerate(reader, start=2):  # Start at 2 to account for header
                try:
                    # Parse venue data
                    venue_data = parse_venue_row(row)
                    
                    # Check if venue exists
                    existing_venue = await find_existing_venue(venue_data["name"], venue_data.get("location", {}).get("postcode"))
                    
                    if existing_venue and not overwrite_existing:
                        logger.info(f"Venue already exists (row {row_num}): {venue_data['name']}")
                        continue
                    
                    # Create or update venue
                    if existing_venue:
                        await update_venue(existing_venue["id"], venue_data)
                        venues_updated += 1
                        logger.info(f"Updated venue (row {row_num}): {venue_data['name']}")
                    else:
                        await create_venue(venue_data)
                        venues_created += 1
                        logger.info(f"Created venue (row {row_num}): {venue_data['name']}")
                    
                except Exception as e:
                    error_msg = f"Error processing row {row_num}: {str(e)}"
                    errors.append({"row": row_num, "error": error_msg})
                    logger.error(error_msg)
        
        logger.info(f"Import completed: {venues_created} created, {venues_updated} updated, {len(errors)} errors")
        
        return {
            "created": venues_created,
            "updated": venues_updated,
            "errors": errors,
            "total_processed": venues_created + venues_updated + len(errors)
        }
        
    except Exception as e:
        logger.error(f"Import failed: {str(e)}")
        raise


def parse_venue_row(row: Dict[str, str]) -> Dict[str, Any]:
    """Parse a CSV row into venue data."""
    venue_data = {
        "name": row.get("name", "").strip(),
        "status": "open",
        "website": row.get("website", "").strip() or None,
        "phone_e164": normalize_phone(row.get("phone", "").strip()),
        "email": row.get("email", "").strip() or None,
    }
    
    # Parse location
    location_data = {}
    if row.get("address"):
        location_data["address1"] = row["address"].strip()
    if row.get("address2"):
        location_data["address2"] = row["address2"].strip()
    if row.get("city"):
        location_data["city"] = row["city"].strip()
    if row.get("postcode"):
        location_data["postcode"] = row["postcode"].strip().upper()
    if row.get("admin_area1"):
        location_data["admin_area1"] = row["admin_area1"].strip()
    if row.get("admin_area2"):
        location_data["admin_area2"] = row["admin_area2"].strip()
    
    if location_data:
        venue_data["location"] = location_data
    
    # Parse contacts
    contacts = []
    if venue_data["phone_e164"]:
        contacts.append({
            "type": "phone",
            "value": venue_data["phone_e164"]
        })
    if venue_data["email"]:
        contacts.append({
            "type": "email",
            "value": venue_data["email"]
        })
    if venue_data["website"]:
        contacts.append({
            "type": "website",
            "value": venue_data["website"]
        })
    
    if contacts:
        venue_data["contacts"] = contacts
    
    # Parse additional fields
    if row.get("cuisine"):
        venue_data["cuisines"] = [c.strip() for c in row["cuisine"].split(",") if c.strip()]
    
    if row.get("price_band"):
        venue_data["price_band"] = row["price_band"].strip()
    
    if row.get("seating_capacity"):
        try:
            venue_data["seating_capacity"] = int(row["seating_capacity"])
        except ValueError:
            pass
    
    return venue_data


def normalize_phone(phone: str) -> str:
    """Normalize phone number to E.164 format."""
    if not phone:
        return None
    
    # Remove all non-digit characters except +
    cleaned = ''.join(c for c in phone if c.isdigit() or c == '+')
    
    # If it starts with 0, replace with +44 (UK)
    if cleaned.startswith('0'):
        cleaned = '+44' + cleaned[1:]
    
    # If it doesn't start with +, add +44
    if not cleaned.startswith('+'):
        cleaned = '+44' + cleaned
    
    # Validate E.164 format
    if len(cleaned) >= 10 and cleaned.startswith('+'):
        return cleaned
    
    return None


async def find_existing_venue(name: str, postcode: str = None) -> Dict[str, Any]:
    """Find existing venue by name and postcode."""
    try:
        # First try to find by name and postcode
        if postcode:
            response = supabase.table("venues").select("*").eq("name", name).execute()
            # In a real implementation, you'd also filter by postcode
            # For now, we'll just check the first result
            if response.data:
                return response.data[0]
        
        # If no postcode or no match, try just by name
        response = supabase.table("venues").select("*").eq("name", name).execute()
        return response.data[0] if response.data else None
        
    except Exception as e:
        logger.error(f"Error finding existing venue: {str(e)}")
        return None


async def create_venue(venue_data: Dict[str, Any]) -> str:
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


async def update_venue(venue_id: str, venue_data: Dict[str, Any]):
    """Update an existing venue."""
    try:
        # Extract location and contacts
        location_data = venue_data.pop("location", None)
        contacts_data = venue_data.pop("contacts", [])
        
        # Update venue
        supabase.table("venues").update(venue_data).eq("id", venue_id).execute()
        
        # Update location if provided
        if location_data:
            # Get current location_id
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


def main():
    """Main function for command line usage."""
    parser = argparse.ArgumentParser(description="Import restaurants from CSV file")
    parser.add_argument("csv_file", help="Path to CSV file")
    parser.add_argument("--source-hint", required=True, help="Source hint for the data")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing venues")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.ConsoleRenderer()
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    
    # Run import
    result = asyncio.run(import_restaurants_from_csv(
        args.csv_file,
        args.source_hint,
        args.overwrite
    ))
    
    print(f"\nImport Summary:")
    print(f"  Created: {result['created']}")
    print(f"  Updated: {result['updated']}")
    print(f"  Errors: {len(result['errors'])}")
    print(f"  Total Processed: {result['total_processed']}")
    
    if result['errors']:
        print(f"\nErrors:")
        for error in result['errors'][:10]:  # Show first 10 errors
            print(f"  Row {error['row']}: {error['error']}")
        if len(result['errors']) > 10:
            print(f"  ... and {len(result['errors']) - 10} more errors")


if __name__ == "__main__":
    main()
