import os
import json
from src.apify_scraper import ApifyScraper
from dotenv import load_dotenv

load_dotenv()
try:
    scraper = ApifyScraper()
    payload = {
        "search": "Founder in London",
        "maxResults": 1,
        "jobTitles": ["Founder"],
        "profileScraperMode": "Full + email search"
    }
    results = scraper.search_linkedin_profiles(payload)
    if results:
        print(json.dumps(results[0], indent=2))
    else:
        print("No results")
except Exception as e:
    print(f"Error: {e}")
