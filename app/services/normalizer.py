"""
Normalizer service for standardizing extracted data.
"""

import re
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse, urljoin
import structlog

logger = structlog.get_logger()


class NormalizerService:
    """Service for normalizing extracted data."""
    
    def __init__(self):
        self.phone_patterns = [
            r'\+44\s*\d{1,4}\s*\d{3,4}\s*\d{3,4}',  # +44 format
            r'0\d{1,4}\s*\d{3,4}\s*\d{3,4}',        # 0 format
            r'\d{5}\s*\d{6}',                        # 5+6 format
            r'\d{4}\s*\d{3}\s*\d{4}',                # 4+3+4 format
        ]
    
    async def normalize_venue_data(self, extracted_data: Dict[str, Any], fetch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize venue data from extracted content."""
        try:
            normalized = {}
            
            # Normalize venue name
            venue_name = self._normalize_venue_name(extracted_data.get("venue_name"))
            if venue_name:
                normalized["name"] = venue_name
            
            # Normalize address
            address = self._normalize_address(extracted_data.get("address"))
            if address:
                normalized["location"] = address
            
            # Normalize phone
            phone = self._normalize_phone(extracted_data.get("phone"))
            if phone:
                normalized["phone_e164"] = phone
            
            # Normalize email
            email = self._normalize_email(extracted_data.get("email"))
            if email:
                normalized["email"] = email
            
            # Normalize website
            website = self._normalize_website(extracted_data.get("website"), fetch.get("url"))
            if website:
                normalized["website"] = website
            
            # Normalize booking information
            booking_info = self._normalize_booking_info(extracted_data.get("booking"))
            if booking_info:
                normalized.update(booking_info)
            
            # Normalize opening hours
            hours = self._normalize_opening_hours(extracted_data.get("opening_hours"))
            if hours:
                normalized["opening_hours"] = hours
            
            # Normalize cuisine
            cuisine = self._normalize_cuisine(extracted_data.get("cuisine"))
            if cuisine:
                normalized["cuisines"] = cuisine
            
            # Set default status
            normalized["status"] = "open"
            
            return normalized if normalized else None
            
        except Exception as e:
            logger.error(f"Error normalizing venue data: {str(e)}")
            return None
    
    def _normalize_venue_name(self, name: str) -> Optional[str]:
        """Normalize venue name."""
        if not name:
            return None
        
        # Clean up the name
        name = name.strip()
        
        # Remove common prefixes/suffixes
        name = re.sub(r'^\s*(restaurant|bar|cafe|café|pub|bistro|brasserie|trattoria|pizzeria)\s+', '', name, flags=re.IGNORECASE)
        name = re.sub(r'\s+(restaurant|bar|cafe|café|pub|bistro|brasserie|trattoria|pizzeria)\s*$', '', name, flags=re.IGNORECASE)
        
        # Capitalize properly
        name = name.title()
        
        return name if len(name) > 2 else None
    
    def _normalize_address(self, address: Dict[str, str]) -> Optional[Dict[str, str]]:
        """Normalize address data."""
        if not address:
            return None
        
        normalized = {}
        
        # Normalize address lines
        if address.get("address1"):
            normalized["address1"] = address["address1"].strip().title()
        
        if address.get("address2"):
            normalized["address2"] = address["address2"].strip().title()
        
        # Normalize city
        if address.get("city"):
            normalized["city"] = address["city"].strip().title()
        
        # Normalize postcode
        if address.get("postcode"):
            postcode = address["postcode"].strip().upper()
            # Validate UK postcode format
            if re.match(r'^[A-Z]{1,2}[0-9][A-Z0-9]?\s*[0-9][A-Z]{2}$', postcode):
                normalized["postcode"] = postcode
        
        # Set country code
        normalized["country_code"] = "GB"
        
        return normalized if normalized else None
    
    def _normalize_phone(self, phone: str) -> Optional[str]:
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
    
    def _normalize_email(self, email: str) -> Optional[str]:
        """Normalize email address."""
        if not email:
            return None
        
        email = email.strip().lower()
        
        # Basic email validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(email_pattern, email):
            return email
        
        return None
    
    def _normalize_website(self, website: str, source_url: str = None) -> Optional[str]:
        """Normalize website URL."""
        if not website:
            return None
        
        try:
            # If it's a relative URL, make it absolute
            if website.startswith('/'):
                if source_url:
                    parsed_source = urlparse(source_url)
                    base_url = f"{parsed_source.scheme}://{parsed_source.netloc}"
                    website = urljoin(base_url, website)
                else:
                    return None
            
            # Ensure it has a scheme
            if not website.startswith(('http://', 'https://')):
                website = 'https://' + website
            
            # Parse and reconstruct the URL
            parsed = urlparse(website)
            
            # Remove UTM parameters and other tracking parameters
            query_params = []
            if parsed.query:
                for param in parsed.query.split('&'):
                    if not param.startswith(('utm_', 'fbclid', 'gclid')):
                        query_params.append(param)
            
            # Reconstruct URL
            normalized_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if query_params:
                normalized_url += '?' + '&'.join(query_params)
            
            # Remove trailing slash
            if normalized_url.endswith('/') and len(normalized_url) > 1:
                normalized_url = normalized_url[:-1]
            
            return normalized_url
            
        except Exception as e:
            logger.warning(f"Error normalizing website URL {website}: {str(e)}")
            return None
    
    def _normalize_booking_info(self, booking_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize booking information."""
        if not booking_info:
            return None
        
        normalized = {}
        
        # Normalize booking URL
        if booking_info.get("booking_url"):
            booking_url = self._normalize_website(booking_info["booking_url"])
            if booking_url:
                normalized["booking_url"] = booking_url
        
        # Determine booking provider
        if booking_url:
            provider = self._detect_booking_provider(booking_url)
            if provider:
                normalized["booking_provider"] = provider
        
        return normalized if normalized else None
    
    def _detect_booking_provider(self, url: str) -> Optional[str]:
        """Detect booking provider from URL."""
        url_lower = url.lower()
        
        providers = {
            'opentable': 'opentable',
            'resdiary': 'resdiary',
            'sevenrooms': 'sevenrooms',
            'quandoo': 'quandoo',
            'designmynight': 'designmynight',
            'bookatable': 'bookatable',
            'toptable': 'toptable'
        }
        
        for provider_name, provider_code in providers.items():
            if provider_name in url_lower:
                return provider_code
        
        return None
    
    def _normalize_opening_hours(self, hours: List[Dict[str, str]]) -> Optional[List[Dict[str, Any]]]:
        """Normalize opening hours."""
        if not hours:
            return None
        
        normalized_hours = []
        
        for hour in hours:
            try:
                day = hour.get("day", "").strip().lower()
                open_time = hour.get("open", "").strip()
                close_time = hour.get("close", "").strip()
                
                # Map day names to numbers (0=Monday, 6=Sunday)
                day_map = {
                    'monday': 0, 'mon': 0,
                    'tuesday': 1, 'tue': 1, 'tues': 1,
                    'wednesday': 2, 'wed': 2,
                    'thursday': 3, 'thu': 3, 'thurs': 3,
                    'friday': 4, 'fri': 4,
                    'saturday': 5, 'sat': 5,
                    'sunday': 6, 'sun': 6
                }
                
                day_num = day_map.get(day)
                if day_num is None:
                    continue
                
                # Normalize times
                open_normalized = self._normalize_time(open_time)
                close_normalized = self._normalize_time(close_time)
                
                if open_normalized and close_normalized:
                    normalized_hours.append({
                        "day_of_week": day_num,
                        "open_time": open_normalized,
                        "close_time": close_normalized
                    })
                    
            except Exception as e:
                logger.warning(f"Error normalizing opening hour {hour}: {str(e)}")
                continue
        
        return normalized_hours if normalized_hours else None
    
    def _normalize_time(self, time_str: str) -> Optional[str]:
        """Normalize time string to HH:MM format."""
        if not time_str:
            return None
        
        # Remove extra spaces and convert to lowercase
        time_str = time_str.strip().lower()
        
        # Handle various time formats
        patterns = [
            r'(\d{1,2}):(\d{2})\s*(am|pm)',  # 12:30 pm
            r'(\d{1,2})\.(\d{2})\s*(am|pm)',  # 12.30 pm
            r'(\d{1,2})\s*(am|pm)',           # 12 pm
            r'(\d{1,2}):(\d{2})',             # 24-hour format
        ]
        
        for pattern in patterns:
            match = re.match(pattern, time_str)
            if match:
                if len(match.groups()) == 3:  # 12-hour format
                    hour = int(match.group(1))
                    minute = int(match.group(2)) if match.group(2) else 0
                    period = match.group(3)
                    
                    # Convert to 24-hour format
                    if period == 'pm' and hour != 12:
                        hour += 12
                    elif period == 'am' and hour == 12:
                        hour = 0
                    
                    return f"{hour:02d}:{minute:02d}"
                
                elif len(match.groups()) == 2:  # 24-hour format
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    return f"{hour:02d}:{minute:02d}"
        
        return None
    
    def _normalize_cuisine(self, cuisines: List[str]) -> Optional[List[str]]:
        """Normalize cuisine types."""
        if not cuisines:
            return None
        
        normalized = []
        
        # Cuisine mapping for standardization
        cuisine_map = {
            'british': 'british',
            'english': 'british',
            'scottish': 'british',
            'welsh': 'british',
            'italian': 'italian',
            'indian': 'indian',
            'chinese': 'chinese',
            'french': 'french',
            'japanese': 'japanese',
            'thai': 'thai',
            'mediterranean': 'mediterranean',
            'american': 'american',
            'mexican': 'mexican',
            'spanish': 'spanish',
            'greek': 'greek',
            'turkish': 'turkish',
            'lebanese': 'lebanese',
            'vietnamese': 'vietnamese',
            'korean': 'korean',
        }
        
        for cuisine in cuisines:
            cuisine_lower = cuisine.strip().lower()
            normalized_cuisine = cuisine_map.get(cuisine_lower)
            if normalized_cuisine and normalized_cuisine not in normalized:
                normalized.append(normalized_cuisine)
        
        return normalized if normalized else None


# Convenience function
async def normalize_venue_data(extracted_data: Dict[str, Any], fetch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Normalize venue data."""
    normalizer = NormalizerService()
    return await normalizer.normalize_venue_data(extracted_data, fetch)
