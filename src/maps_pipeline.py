import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from src.maps_scraper import GoogleMapsScraper
from src.sheets_manager import SheetsManager
from src.notifications import SlackNotifier

class MapsPipeline:
    def __init__(self, api_key: str = None):
        self.scraper = GoogleMapsScraper(api_key=api_key)
        self.sheets = SheetsManager()
        self.notifier = SlackNotifier()

    def run(self, locations: str, categories: str, filters: dict = None, progress_callback=None):
        """
        Executes the Google Maps lead generation pipeline.
        locations: comma separated string (e.g. "90210, 10001")
        categories: comma separated string (e.g. "Plumber, Electrician")
        filters: dict containing min_rating, min_reviews, and must_have_website
        """
        if filters is None:
            filters = {}
        def log(msg, step=None):
            if progress_callback:
                 progress_callback(msg, step)
            print(msg)

        locations_list = [l.strip() for l in locations.split(",") if l.strip()]
        categories_list = [c.strip() for c in categories.split(",") if c.strip()]
        
        if not locations_list or not categories_list:
             log("⚠️ Please provide at least one Location and one Category.", step="error")
             return 0

        total_processed = 0
        all_places = []
        seen_addresses = set() # Simple deduplication for this run

        try:
            log(f"🗺️ Starting Maps Scrape across {len(locations_list)} locations and {len(categories_list)} categories...", step="init")
            
            # Loop similar to n8n logic
            for category in categories_list:
                for location in locations_list:
                    log(f"🔎 Searching for '{category}' in '{location}'...", step="scrape")
                    results = self.scraper.search_places(category, location)
                    
                    for place in results:
                         address = place.get('formattedAddress', '')
                         
                         if not address or address in seen_addresses:
                             continue
                             
                         # Extract metrics for filtering
                         name = place.get('displayName', {}).get('text', 'Unknown')
                         rating = place.get('rating', 0.0)
                         reviews = place.get('userRatingCount', 0)
                         website = place.get('websiteUri', '')
                         
                         # Apply Quality Filters
                         if filters.get('must_have_website') and not website:
                             log(f"⏭️ Discarding {name} (Missing Website)", step="info")
                             continue
                             
                         if rating < filters.get('min_rating', 1.0):
                             log(f"⏭️ Discarding {name} (Low Rating: {rating} stars)", step="info")
                             continue
                             
                         if reviews < filters.get('min_reviews', 0):
                             log(f"⏭️ Discarding {name} (Too Few Reviews: {reviews})", step="info")
                             continue
                             
                         # Passed all filters!
                         seen_addresses.add(address)
                         all_places.append(place)
                              
            log(f"✅ Google API returned {len(all_places)} highly-rated businesses.", step="scrape_done")
            
            if not all_places:
                log("⚠️ No businesses found. Exiting.", step="error")
                return total_processed

            log(f"💾 Batch saving {len(all_places)} businesses to Google Sheets 'MapsLeads' tab...", step="save")
            
            # Append to the Google Sheet (requires a 'MapsLeads' tab to exist)
            self.sheets.append_maps_batch(all_places)
            total_processed = len(all_places)
            
            log(f"✅ Processing complete! Added {total_processed} new business leads.", step="process_done")
            
            if total_processed > 0:
                 log("🔔 Sending Slack notification...", step="notify")
                 self.notifier.notify_success(total_processed)
            
            return total_processed

        except Exception as e:
            log(f"❌ Error in maps pipeline: {str(e)}", step="error")
            raise e
