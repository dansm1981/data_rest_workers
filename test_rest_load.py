#!/usr/bin/env python3
"""
Corrected test script for the deployed UK Restaurants Data Platform.
Tests the system with your Railway deployment.
"""

import requests
import json
import time
import csv
import tempfile
import os

# Your deployed application URL
BASE_URL = "https://datarestv1-production.up.railway.app"

def test_system_health():
    """Test if the system is running."""
    print("🔍 Testing system health...")
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ System is healthy!")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {str(e)}")
        return False

def test_admin_stats():
    """Test admin statistics endpoint."""
    print("\n📊 Testing admin statistics...")
    
    try:
        response = requests.get(f"{BASE_URL}/api/v1/admin/stats/overview")
        if response.status_code == 200:
            stats = response.json()
            print("✅ Admin stats retrieved!")
            print(f"   Total venues: {stats.get('venues', {}).get('total', 0)}")
            print(f"   Pending URLs: {stats.get('venues', {}).get('pending_urls', 0)}")
            print(f"   Failed URLs: {stats.get('venues', {}).get('failed_urls', 0)}")
            return stats
        else:
            print(f"❌ Admin stats failed: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Admin stats error: {str(e)}")
        return None

def test_single_url_import(url="https://www.restaurantpine.co.uk/restaurant"):
    """Test importing a single URL via CSV."""
    print(f"\n Testing single URL import: {url}")
    
    try:
        # Create a temporary CSV file
        csv_content = f"url,source_hint,entity_hint\n{url},test_import,venue"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            csv_file = f.name
        
        # Import via API - FIXED: source_hint is a query parameter, not form data
        with open(csv_file, 'rb') as f:
            files = {'file': ('test_urls.csv', f, 'text/csv')}
            
            # The API expects source_hint as a query parameter
            response = requests.post(
                f"{BASE_URL}/api/v1/admin/urls/import?source_hint=test_import&entity_hint=venue",
                files=files
            )
        
        # Clean up temporary file
        os.unlink(csv_file)
        
        if response.status_code == 200:
            result = response.json()
            print("✅ URL import successful!")
            print(f"   Imported: {result.get('imported', 0)}")
            print(f"   Errors: {len(result.get('errors', []))}")
            return result.get('imported', 0) > 0
        else:
            print(f"❌ URL import failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ URL import error: {str(e)}")
        return False

def test_pending_urls():
    """Test getting pending URLs."""
    print("\n📋 Testing pending URLs...")
    
    try:
        response = requests.get(f"{BASE_URL}/api/v1/admin/urls/pending?limit=10")
        if response.status_code == 200:
            result = response.json()
            urls = result.get('urls', [])
            print(f"✅ Found {len(urls)} pending URLs")
            
            for url_data in urls:
                print(f"   - {url_data.get('url')} (ID: {url_data.get('id')})")
            
            return urls
        else:
            print(f"❌ Pending URLs failed: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Pending URLs error: {str(e)}")
        return []

def test_pipeline_trigger():
    """Test triggering the pipeline."""
    print("\n🚀 Testing pipeline trigger...")
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/admin/pipeline/trigger?pipeline_name=crawl"
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Pipeline triggered successfully!")
            print(f"   Run ID: {result.get('run_id')}")
            print(f"   Status: {result.get('status')}")
            return result.get('run_id')
        else:
            print(f"❌ Pipeline trigger failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Pipeline trigger error: {str(e)}")
        return None

def test_venue_search():
    """Test venue search functionality."""
    print("\n🔍 Testing venue search...")
    
    try:
        # FIXED: The correct endpoint is /api/v1/venues/ (not /api/v1/venues/search)
        response = requests.get(f"{BASE_URL}/api/v1/venues/?limit=5")
        if response.status_code == 200:
            result = response.json()
            venues = result.get('venues', [])
            print(f"✅ Found {len(venues)} venues in search")
            
            for venue in venues[:3]:  # Show first 3
                print(f"   - {venue.get('name', 'Unknown')} (ID: {venue.get('id')})")
            
            return len(venues)
        else:
            print(f"❌ Venue search failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return 0
    except Exception as e:
        print(f"❌ Venue search error: {str(e)}")
        return 0

def test_api_documentation():
    """Test if API documentation is accessible."""
    print("\n📚 Testing API documentation...")
    
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code == 200:
            print("✅ API documentation is accessible!")
            print(f"   URL: {BASE_URL}/docs")
            return True
        else:
            print(f"❌ API documentation failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ API documentation error: {str(e)}")
        return False

def main():
    """Main test function."""
    print("🚀 UK Restaurants Data Platform - Corrected Test")
    print("=" * 60)
    print(f" Testing deployment at: {BASE_URL}")
    print("=" * 60)
    
    # Test 1: Health check
    if not test_system_health():
        print("❌ System is not healthy. Stopping tests.")
        return
    
    # Test 2: Admin stats
    stats = test_admin_stats()
    
    # Test 3: API documentation
    test_api_documentation()
    
    # Test 4: Import a test URL
    if test_single_url_import():
        print("\n⏳ Waiting 5 seconds for processing...")
        time.sleep(5)
        
        # Test 5: Check pending URLs
        pending_urls = test_pending_urls()
        
        # Test 6: Trigger pipeline
        run_id = test_pipeline_trigger()
        
        if run_id:
            print(f"\n⏳ Pipeline triggered. Run ID: {run_id}")
            print("   Note: You'll need to start the crawl worker separately")
    
    # Test 7: Venue search
    venue_count = test_venue_search()
    
    # Final status
    print("\n" + "=" * 60)
    print(" Test Summary")
    print("=" * 60)
    print(f"✅ System is deployed and running at: {BASE_URL}")
    print(f"📊 Current venues in system: {stats.get('venues', {}).get('total', 0) if stats else 'Unknown'}")
    print(f"🔍 Venues found in search: {venue_count}")
    print("\n📝 Next steps:")
    print("   1. Start the crawl worker: railway run python scripts/deploy_workers.py --worker crawl")
    print("   2. Monitor progress: curl https://datarestv1-production.up.railway.app/api/v1/admin/stats/overview")
    print("   3. View API docs: https://datarestv1-production.up.railway.app/docs")
    print("\n🔧 Issues Fixed:")
    print("   - URL import now uses correct query parameters")
    print("   - Venue search uses correct endpoint path")

if __name__ == "__main__":
    main()