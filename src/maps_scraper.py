import os
import requests
from typing import List, Dict, Any

class GoogleMapsScraper:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY")
        
        # We don't raise ValueError immediately so the UI can prompt the user if missing
        self.base_url = "https://places.googleapis.com/v1/places:searchText"

    def search_places(self, category: str, location: str) -> List[Dict[str, Any]]:
        """
        Uses the Google Places API (New) Text Search to find local businesses.
        """
        if not self.api_key:
            raise ValueError("Google Maps API Key is missing. Please provide it in the UI or .env limits.")
            
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.nationalPhoneNumber,places.websiteUri,places.rating,places.userRatingCount,places.primaryTypeDisplayName"
        }
        
        payload = {
            "textQuery": f"{category} in {location}",
            "pageSize": 20 # Can increase if needed
        }
        
        response = requests.post(self.base_url, json=payload, headers=headers)
        
        if response.status_code != 200:
            print(f"Maps API Error: {response.text}")
            response.raise_for_status()
            
        data = response.json()
        return data.get("places", [])
