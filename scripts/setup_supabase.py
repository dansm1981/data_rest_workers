#!/usr/bin/env python3
"""
Supabase database setup script for the UK Restaurants Data Platform.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from app.database import supabase
from app.config import settings
import structlog

logger = structlog.get_logger()


async def setup_supabase():
    """Set up the Supabase database with the required schema."""
    try:
        logger.info("Starting Supabase database setup...")
        
        # Test connection
        logger.info("Testing database connection...")
        response = supabase.table("venues").select("count", count="exact").limit(1).execute()
        logger.info("Database connection successful")
        
        # Create the database schema
        await create_schema()
        
        # Seed initial data
        await seed_initial_data()
        
        logger.info("Supabase database setup completed successfully")
        
    except Exception as e:
        logger.error(f"Supabase setup failed: {str(e)}")
        raise


async def create_schema():
    """Create the database schema."""
    logger.info("Creating database schema...")
    
    # Note: In a real implementation, you would use SQL migrations
    # For now, we'll just verify the tables exist by trying to query them
    
    tables_to_check = [
        "venues", "locations", "contacts", "url_seeds", "raw_fetches",
        "raw_bodies", "page_extractions", "observations", "chefs",
        "chef_employments", "chef_awards", "taxonomies", "taxonomy_nodes",
        "venue_taxonomy", "booking_providers", "venue_booking_integrations",
        "guides", "venue_awards", "pipeline_runs", "error_buckets",
        "match_candidates", "entity_updates", "sources", "exports",
        "webhooks", "accounts", "api_keys", "usage_events", "takedowns"
    ]
    
    for table in tables_to_check:
        try:
            response = supabase.table(table).select("count", count="exact").limit(1).execute()
            logger.info(f"✓ Table '{table}' exists")
        except Exception as e:
            logger.error(f"✗ Table '{table}' not found or not accessible: {str(e)}")
            logger.error("Please ensure you have run the SQL schema in your Supabase project")


async def seed_initial_data():
    """Seed initial data into the database."""
    logger.info("Seeding initial data...")
    
    # Seed booking providers
    await seed_booking_providers()
    
    # Seed guides
    await seed_guides()
    
    # Seed taxonomies
    await seed_taxonomies()
    
    # Seed refresh policies
    await seed_refresh_policies()
    
    # Seed sources
    await seed_sources()


async def seed_booking_providers():
    """Seed booking providers data."""
    logger.info("Seeding booking providers...")
    
    providers = [
        {"code": "opentable", "name": "OpenTable"},
        {"code": "resdiary", "name": "ResDiary"},
        {"code": "sevenrooms", "name": "SevenRooms"},
        {"code": "quandoo", "name": "Quandoo"},
        {"code": "designmynight", "name": "DesignMyNight"},
        {"code": "bookatable", "name": "BookATable"},
        {"code": "toptable", "name": "TopTable"},
    ]
    
    for provider in providers:
        try:
            # Check if provider already exists
            existing = supabase.table("booking_providers").select("*").eq("code", provider["code"]).execute()
            if not existing.data:
                supabase.table("booking_providers").insert(provider).execute()
                logger.info(f"✓ Added booking provider: {provider['name']}")
            else:
                logger.info(f"✓ Booking provider already exists: {provider['name']}")
        except Exception as e:
            logger.error(f"✗ Error seeding booking provider {provider['code']}: {str(e)}")


async def seed_guides():
    """Seed guides data."""
    logger.info("Seeding guides...")
    
    guides = [
        {"code": "michelin", "name": "Michelin Guide"},
        {"code": "aa", "name": "AA Restaurant Guide"},
        {"code": "good_food_guide", "name": "Good Food Guide"},
        {"code": "hardens", "name": "Harden's Restaurant Guide"},
        {"code": "squaremeal", "name": "SquareMeal"},
    ]
    
    for guide in guides:
        try:
            # Check if guide already exists
            existing = supabase.table("guides").select("*").eq("code", guide["code"]).execute()
            if not existing.data:
                supabase.table("guides").insert(guide).execute()
                logger.info(f"✓ Added guide: {guide['name']}")
            else:
                logger.info(f"✓ Guide already exists: {guide['name']}")
        except Exception as e:
            logger.error(f"✗ Error seeding guide {guide['code']}: {str(e)}")


async def seed_taxonomies():
    """Seed taxonomies data."""
    logger.info("Seeding taxonomies...")
    
    taxonomies = [
        {"code": "cuisine", "name": "Cuisine Types", "description": "Types of cuisine served"},
        {"code": "dining_style", "name": "Dining Styles", "description": "Dining style and atmosphere"},
        {"code": "dietary", "name": "Dietary Options", "description": "Dietary requirements and options"},
        {"code": "service_model", "name": "Service Models", "description": "Service and business models"},
        {"code": "occasion", "name": "Occasions", "description": "Suitable occasions and events"},
    ]
    
    for taxonomy in taxonomies:
        try:
            # Check if taxonomy already exists
            existing = supabase.table("taxonomies").select("*").eq("code", taxonomy["code"]).execute()
            if not existing.data:
                response = supabase.table("taxonomies").insert(taxonomy).execute()
                taxonomy_id = response.data[0]["id"] if response.data else None
                
                if taxonomy_id:
                    # Seed taxonomy nodes
                    await seed_taxonomy_nodes(taxonomy["code"], taxonomy_id)
                    logger.info(f"✓ Added taxonomy: {taxonomy['name']}")
            else:
                logger.info(f"✓ Taxonomy already exists: {taxonomy['name']}")
        except Exception as e:
            logger.error(f"✗ Error seeding taxonomy {taxonomy['code']}: {str(e)}")


async def seed_taxonomy_nodes(taxonomy_code: str, taxonomy_id: str):
    """Seed taxonomy nodes for a specific taxonomy."""
    nodes = get_taxonomy_nodes(taxonomy_code)
    
    for node in nodes:
        try:
            node["taxonomy_id"] = taxonomy_id
            supabase.table("taxonomy_nodes").insert(node).execute()
        except Exception as e:
            logger.error(f"✗ Error seeding taxonomy node {node['code']}: {str(e)}")


def get_taxonomy_nodes(taxonomy_code: str):
    """Get taxonomy nodes for a specific taxonomy."""
    if taxonomy_code == "cuisine":
        return [
            {"code": "british", "label": "British", "depth": 0, "sort_order": 1},
            {"code": "italian", "label": "Italian", "depth": 0, "sort_order": 2},
            {"code": "indian", "label": "Indian", "depth": 0, "sort_order": 3},
            {"code": "chinese", "label": "Chinese", "depth": 0, "sort_order": 4},
            {"code": "french", "label": "French", "depth": 0, "sort_order": 5},
            {"code": "japanese", "label": "Japanese", "depth": 0, "sort_order": 6},
            {"code": "thai", "label": "Thai", "depth": 0, "sort_order": 7},
            {"code": "mediterranean", "label": "Mediterranean", "depth": 0, "sort_order": 8},
            {"code": "american", "label": "American", "depth": 0, "sort_order": 9},
            {"code": "mexican", "label": "Mexican", "depth": 0, "sort_order": 10},
        ]
    elif taxonomy_code == "dining_style":
        return [
            {"code": "fine_dining", "label": "Fine Dining", "depth": 0, "sort_order": 1},
            {"code": "casual_dining", "label": "Casual Dining", "depth": 0, "sort_order": 2},
            {"code": "fast_casual", "label": "Fast Casual", "depth": 0, "sort_order": 3},
            {"code": "pub", "label": "Pub", "depth": 0, "sort_order": 4},
            {"code": "cafe", "label": "Café", "depth": 0, "sort_order": 5},
            {"code": "street_food", "label": "Street Food", "depth": 0, "sort_order": 6},
        ]
    elif taxonomy_code == "dietary":
        return [
            {"code": "vegetarian", "label": "Vegetarian", "depth": 0, "sort_order": 1},
            {"code": "vegan", "label": "Vegan", "depth": 0, "sort_order": 2},
            {"code": "gluten_free", "label": "Gluten Free", "depth": 0, "sort_order": 3},
            {"code": "halal", "label": "Halal", "depth": 0, "sort_order": 4},
            {"code": "kosher", "label": "Kosher", "depth": 0, "sort_order": 5},
            {"code": "dairy_free", "label": "Dairy Free", "depth": 0, "sort_order": 6},
        ]
    else:
        return []


async def seed_refresh_policies():
    """Seed refresh policies."""
    logger.info("Seeding refresh policies...")
    
    policies = [
        {"entity_type": "venue", "default_ttl_days": 90, "volatility_hint": "medium"},
        {"entity_type": "chef", "default_ttl_days": 180, "volatility_hint": "low"},
        {"entity_type": "menu", "default_ttl_days": 30, "volatility_hint": "high"},
    ]
    
    for policy in policies:
        try:
            # Check if policy already exists
            existing = supabase.table("refresh_policies").select("*").eq("entity_type", policy["entity_type"]).execute()
            if not existing.data:
                supabase.table("refresh_policies").insert(policy).execute()
                logger.info(f"✓ Added refresh policy: {policy['entity_type']}")
            else:
                logger.info(f"✓ Refresh policy already exists: {policy['entity_type']}")
        except Exception as e:
            logger.error(f"✗ Error seeding refresh policy {policy['entity_type']}: {str(e)}")


async def seed_sources():
    """Seed initial sources data."""
    logger.info("Seeding sources...")
    
    sources = [
        {
            "domain": "opentable.co.uk",
            "robots_checked_at": "now()",
            "crawl_delay_ms": 1000,
            "is_allowed": True,
            "user_agent_used": settings.user_agent
        },
        {
            "domain": "resdiary.com",
            "robots_checked_at": "now()",
            "crawl_delay_ms": 1000,
            "is_allowed": True,
            "user_agent_used": settings.user_agent
        },
        {
            "domain": "sevenrooms.com",
            "robots_checked_at": "now()",
            "crawl_delay_ms": 1000,
            "is_allowed": True,
            "user_agent_used": settings.user_agent
        }
    ]
    
    for source in sources:
        try:
            # Check if source already exists
            existing = supabase.table("sources").select("*").eq("domain", source["domain"]).execute()
            if not existing.data:
                supabase.table("sources").insert(source).execute()
                logger.info(f"✓ Added source: {source['domain']}")
            else:
                logger.info(f"✓ Source already exists: {source['domain']}")
        except Exception as e:
            logger.error(f"✗ Error seeding source {source['domain']}: {str(e)}")


def main():
    """Main function for command line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Set up Supabase database")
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
    
    # Run setup
    asyncio.run(setup_supabase())


if __name__ == "__main__":
    main()
