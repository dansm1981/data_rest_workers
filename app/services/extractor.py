"""
Extractor service for parsing HTML content and extracting structured data.
"""

import re
import json
from typing import Dict, Any, Optional, List
from bs4 import BeautifulSoup
import structlog

from app.database import supabase

logger = structlog.get_logger()


class ExtractorService:
    """Service for extracting structured data from HTML content."""
    
    def __init__(self):
        self.parser_version = "1.0.0"
    
    async def extract_from_fetch(self, fetch_id: str) -> Dict[str, Any]:
        """Extract data from a raw fetch record."""
        try:
            # Get fetch record
            fetch_response = supabase.table("raw_fetches").select("*").eq("id", fetch_id).execute()
            if not fetch_response.data:
                raise ValueError(f"Fetch record not found: {fetch_id}")
            
            fetch_record = fetch_response.data[0]
            
            # Get raw body content
            body_response = supabase.table("raw_bodies").select("*").eq("sha256", fetch_record["body_sha256"]).execute()
            if not body_response.data:
                raise ValueError(f"Raw body not found: {fetch_record['body_sha256']}")
            
            body_record = body_response.data[0]
            
            # Extract data from HTML
            extraction_result = await self._extract_from_html(
                body_record.get("content", ""),
                fetch_record["url_id"]
            )
            
            # Store extraction record
            extraction_data = {
                "fetch_id": fetch_id,
                "method": "html_parser",
                "parser_version": self.parser_version,
                "lang": extraction_result.get("lang", "en"),
                "text_content": extraction_result.get("text_content", ""),
                "json_payload": extraction_result.get("extracted_data", {}),
                "links": extraction_result.get("links", []),
                "confidence": extraction_result.get("confidence", 0.0)
            }
            
            extraction_response = supabase.table("page_extractions").insert(extraction_data).execute()
            extraction_id = extraction_response.data[0]["id"] if extraction_response.data else None
            
            logger.info(f"Extraction completed for fetch {fetch_id}")
            
            return {
                "success": True,
                "extraction_id": extraction_id,
                "confidence": extraction_result.get("confidence", 0.0),
                "extracted_fields": list(extraction_result.get("extracted_data", {}).keys())
            }
            
        except Exception as e:
            logger.error(f"Extraction failed for fetch {fetch_id}: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _extract_from_html(self, html_content: str, url_id: str) -> Dict[str, Any]:
        """Extract structured data from HTML content."""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract basic text content
            text_content = self._extract_text_content(soup)
            
            # Extract structured data
            extracted_data = {}
            
            # Extract venue name
            venue_name = self._extract_venue_name(soup)
            if venue_name:
                extracted_data["venue_name"] = venue_name
            
            # Extract address
            address = self._extract_address(soup)
            if address:
                extracted_data["address"] = address
            
            # Extract phone number
            phone = self._extract_phone(soup)
            if phone:
                extracted_data["phone"] = phone
            
            # Extract email
            email = self._extract_email(soup)
            if email:
                extracted_data["email"] = email
            
            # Extract website
            website = self._extract_website(soup)
            if website:
                extracted_data["website"] = website
            
            # Extract booking information
            booking_info = self._extract_booking_info(soup)
            if booking_info:
                extracted_data["booking"] = booking_info
            
            # Extract opening hours
            hours = self._extract_opening_hours(soup)
            if hours:
                extracted_data["opening_hours"] = hours
            
            # Extract cuisine information
            cuisine = self._extract_cuisine(soup)
            if cuisine:
                extracted_data["cuisine"] = cuisine
            
            # Extract links
            links = self._extract_links(soup)
            
            # Calculate confidence score
            confidence = self._calculate_confidence(extracted_data)
            
            return {
                "lang": self._detect_language(soup),
                "text_content": text_content,
                "extracted_data": extracted_data,
                "links": links,
                "confidence": confidence
            }
            
        except Exception as e:
            logger.error(f"HTML extraction failed: {str(e)}")
            return {
                "lang": "en",
                "text_content": "",
                "extracted_data": {},
                "links": [],
                "confidence": 0.0
            }
    
    def _extract_text_content(self, soup: BeautifulSoup) -> str:
        """Extract clean text content from HTML."""
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text and clean it up
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def _extract_venue_name(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract venue name from HTML."""
        # Try various selectors for venue name
        selectors = [
            "h1",
            ".restaurant-name",
            ".venue-name",
            "[class*='name']",
            "title"
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text().strip()
                if text and len(text) > 2 and len(text) < 100:
                    return text
        
        return None
    
    def _extract_address(self, soup: BeautifulSoup) -> Optional[Dict[str, str]]:
        """Extract address information from HTML."""
        address_data = {}
        
        # Look for address elements
        address_selectors = [
            "[itemtype*='PostalAddress']",
            ".address",
            ".location",
            "[class*='address']",
            "address"
        ]
        
        for selector in address_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text().strip()
                if text and len(text) > 10:
                    # Parse address components
                    address_parts = self._parse_address(text)
                    if address_parts:
                        return address_parts
        
        return None
    
    def _parse_address(self, address_text: str) -> Optional[Dict[str, str]]:
        """Parse address text into components."""
        # Simple UK address parsing
        lines = [line.strip() for line in address_text.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        address = {}
        
        # Last line is usually postcode
        if lines:
            last_line = lines[-1]
            postcode_match = re.search(r'[A-Z]{1,2}[0-9][A-Z0-9]?\s*[0-9][A-Z]{2}', last_line, re.IGNORECASE)
            if postcode_match:
                address["postcode"] = postcode_match.group().upper()
                lines = lines[:-1]  # Remove postcode line
        
        # Second to last line is usually city
        if len(lines) >= 2:
            address["city"] = lines[-1]
            lines = lines[:-1]
        
        # Remaining lines are address
        if lines:
            address["address1"] = lines[0]
            if len(lines) > 1:
                address["address2"] = lines[1]
        
        return address if address else None
    
    def _extract_phone(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract phone number from HTML."""
        # Look for phone numbers in various formats
        phone_patterns = [
            r'\+44\s*\d{1,4}\s*\d{3,4}\s*\d{3,4}',  # +44 format
            r'0\d{1,4}\s*\d{3,4}\s*\d{3,4}',        # 0 format
            r'\d{5}\s*\d{6}',                        # 5+6 format
            r'\d{4}\s*\d{3}\s*\d{4}',                # 4+3+4 format
        ]
        
        text = soup.get_text()
        
        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            if matches:
                # Clean up the phone number
                phone = re.sub(r'\s+', '', matches[0])
                return phone
        
        return None
    
    def _extract_email(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract email address from HTML."""
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        
        # Look in text content
        text = soup.get_text()
        matches = re.findall(email_pattern, text)
        if matches:
            return matches[0]
        
        # Look in href attributes
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.startswith('mailto:'):
                email = href[7:]  # Remove 'mailto:'
                if re.match(email_pattern, email):
                    return email
        
        return None
    
    def _extract_website(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract website URL from HTML."""
        # Look for canonical URL
        canonical = soup.find('link', rel='canonical')
        if canonical and canonical.get('href'):
            return canonical['href']
        
        # Look for Open Graph URL
        og_url = soup.find('meta', property='og:url')
        if og_url and og_url.get('content'):
            return og_url['content']
        
        return None
    
    def _extract_booking_info(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Extract booking information from HTML."""
        booking_data = {}
        
        # Look for booking links
        booking_selectors = [
            "a[href*='opentable']",
            "a[href*='resdiary']",
            "a[href*='sevenrooms']",
            "a[href*='book']",
            "a[href*='reserve']",
            ".booking",
            ".reservation"
        ]
        
        for selector in booking_selectors:
            elements = soup.select(selector)
            for element in elements:
                href = element.get('href', '')
                text = element.get_text().strip().lower()
                
                if 'book' in text or 'reserve' in text or any(provider in href for provider in ['opentable', 'resdiary', 'sevenrooms']):
                    booking_data["booking_url"] = href
                    booking_data["booking_text"] = text
                    break
        
        return booking_data if booking_data else None
    
    def _extract_opening_hours(self, soup: BeautifulSoup) -> Optional[List[Dict[str, str]]]:
        """Extract opening hours from HTML."""
        hours = []
        
        # Look for opening hours elements
        hours_selectors = [
            ".opening-hours",
            ".hours",
            "[class*='hour']",
            "time"
        ]
        
        for selector in hours_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text().strip()
                if text and ('am' in text.lower() or 'pm' in text.lower()):
                    # Parse opening hours (simplified)
                    parsed_hours = self._parse_opening_hours(text)
                    if parsed_hours:
                        hours.extend(parsed_hours)
        
        return hours if hours else None
    
    def _parse_opening_hours(self, hours_text: str) -> List[Dict[str, str]]:
        """Parse opening hours text."""
        # This is a simplified parser - in a real implementation you'd want something more robust
        hours = []
        
        # Look for day patterns
        days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        
        for day in days:
            if day in hours_text.lower():
                # Extract time for this day
                time_match = re.search(r'(\d{1,2}:\d{2}\s*[ap]m)\s*-\s*(\d{1,2}:\d{2}\s*[ap]m)', hours_text, re.IGNORECASE)
                if time_match:
                    hours.append({
                        "day": day.capitalize(),
                        "open": time_match.group(1),
                        "close": time_match.group(2)
                    })
        
        return hours
    
    def _extract_cuisine(self, soup: BeautifulSoup) -> Optional[List[str]]:
        """Extract cuisine information from HTML."""
        cuisines = []
        
        # Look for cuisine-related text
        cuisine_keywords = [
            'cuisine', 'food', 'restaurant', 'dining', 'kitchen'
        ]
        
        text = soup.get_text().lower()
        
        # Common cuisine types
        cuisine_types = [
            'british', 'italian', 'indian', 'chinese', 'french', 'japanese',
            'thai', 'mediterranean', 'american', 'mexican', 'spanish',
            'greek', 'turkish', 'lebanese', 'vietnamese', 'korean'
        ]
        
        for cuisine in cuisine_types:
            if cuisine in text:
                cuisines.append(cuisine)
        
        return cuisines if cuisines else None
    
    def _extract_links(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract links from HTML."""
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            text = link.get_text().strip()
            
            if href and text:
                links.append({
                    "url": href,
                    "text": text
                })
        
        return links
    
    def _detect_language(self, soup: BeautifulSoup) -> str:
        """Detect language of the page."""
        # Check lang attribute
        lang_attr = soup.get('lang')
        if lang_attr:
            return lang_attr[:2]  # Return first two characters
        
        # Check meta tag
        meta_lang = soup.find('meta', attrs={'http-equiv': 'content-language'})
        if meta_lang and meta_lang.get('content'):
            return meta_lang['content'][:2]
        
        return 'en'  # Default to English
    
    def _calculate_confidence(self, extracted_data: Dict[str, Any]) -> float:
        """Calculate confidence score for extraction."""
        confidence = 0.0
        total_fields = 0
        
        # Weight different fields
        field_weights = {
            "venue_name": 0.3,
            "address": 0.25,
            "phone": 0.15,
            "email": 0.1,
            "website": 0.1,
            "booking": 0.05,
            "opening_hours": 0.05
        }
        
        for field, weight in field_weights.items():
            total_fields += 1
            if field in extracted_data and extracted_data[field]:
                confidence += weight
        
        return confidence


# Convenience function
async def extract_from_fetch(fetch_id: str) -> Dict[str, Any]:
    """Extract data from a fetch record."""
    extractor = ExtractorService()
    return await extractor.extract_from_fetch(fetch_id)
