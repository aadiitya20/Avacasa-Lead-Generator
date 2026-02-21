import re
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from typing import Dict, Tuple, Set

class DataEnricher:
    def __init__(self):
        self.ddgs = DDGS()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5'
        }
        
        # Regex for generic Emails
        self.email_pattern = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
        # Basic Regex for international and US phone numbers, looking for minimum lengths and typical formats
        self.phone_pattern = re.compile(r'(?:(?:\+?1\s*(?:[.-]\s*)?)?(?:\(\s*([2-9]1[02-9]|[2-9][02-8]1|[2-9][02-8][02-9])\s*\)|([2-9]1[02-9]|[2-9][02-8]1|[2-9][02-8][02-9]))\s*(?:[.-]\s*)?)?([2-9]1[02-9]|[2-9][02-9]1|[2-9][02-9]{2})\s*(?:[.-]\s*)?([0-9]{4})(?:\s*(?:#|x\.?|ext\.?|extension)\s*(\d+))?')

    def _clean_phones(self, raw_phones: Set[str]) -> str:
        """Heuristically filter out garbage regex matches like years or generic numbers."""
        valid = []
        for p in raw_phones:
            # Flatten to just digits to check length
            digits = re.sub(r'\D', '', p)
            if 10 <= len(digits) <= 15:
                valid.append(p)
        # Return the best looking one or first
        return valid[0] if valid else ""

    def _clean_emails(self, raw_emails: Set[str], bad_domains: list = ['sentry.io', 'w3.org', 'example.com']) -> str:
        """Filter out image files posing as emails and known garbage domains."""
        valid = []
        for e in raw_emails:
            e = e.lower()
            if any(e.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']): continue
            if any(bad in e for bad in bad_domains): continue
            # Avoid no-reply
            if e.startswith('no-reply') or e.startswith('noreply'): continue
            valid.append(e)
            
        # Prioritize actual names over generic ones if possible (basic heuristic)
        for v in valid:
            if not any(g in v for g in ['info@', 'contact@', 'hello@', 'sales@', 'support@']):
                return v # Returns the first non-generic email found
                
        return valid[0] if valid else ""

    def search_for_company_website(self, company_name: str) -> str:
        """Finds the most likely official domain for a company."""
        if not company_name: return ""
        try:
            results = self.ddgs.text(f"{company_name} official website", max_results=5)
            for r in results:
                url = r.get('href', '')
                url_lower = url.lower()
                # Aggressive blocklist for directories
                blocklist = [
                    'linkedin.com', 'facebook.com', 'crunchbase.com', 'zoominfo.com', 
                    'yelp.com', 'glassdoor.com', 'bloomberg.com', 'wikipedia.org',
                    'instagram.com', 'twitter.com', 'x.com', 'youtube.com', 'tiktok.com',
                    'pitchbook.com', 'craft.co', 'g2.com', 'capterra.com', 'trustpilot.com',
                    'zhihu.com', 'reddit.com', 'quora.com', 'medium.com'
                ]
                if any(x in url_lower for x in blocklist):
                    continue
                    
                # Return the very first valid hit which is usually the homepage
                return url
        except Exception as e:
            print(f"DDG Search failed for {company_name}: {e}")
        return ""

    def scrape_contact_info(self, url: str) -> Tuple[str, str]:
        """Crawls a given URL explicitly looking for emails and matching phones."""
        if not url: return "", ""
        
        emails = set()
        phones = set()
        
        try:
            # Add timeout to aggressively skip hanging sites
            response = requests.get(url, headers=self.headers, timeout=5, verify=False)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                text_content = soup.get_text(separator=' ')
                
                # 1. Regex search across all visible text
                found_emails = set(self.email_pattern.findall(text_content))
                emails.update(found_emails)
                
                # 2. Look explicitly in mailto: tags (most reliable)
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    if 'mailto:' in href.lower():
                        clean_email = href.replace('mailto:', '').split('?')[0].strip()
                        if self.email_pattern.match(clean_email):
                            emails.add(clean_email)
                            
                # 3. Find Phone Numbers in text
                # phone_pattern returns tuples for groups, we want the raw match
                for match in re.finditer(self.phone_pattern, text_content):
                    raw = match.group(0).strip()
                    if len(raw) > 8: # Arbitrary min length
                        phones.add(raw)
                        
                # 4. Find explicitly linked tel: tags
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    if 'tel:' in href.lower():
                        clean_tel = href.replace('tel:', '').strip()
                        phones.add(clean_tel)

        except Exception as e:
            print(f"Failed to scrape {url}: {e}")
            
        final_email = self._clean_emails(emails)
        final_phone = self._clean_phones(phones)
            
        return final_email, final_phone

    def enrich_lead(self, name: str, company: str, domain_hint: str = "") -> Dict[str, str]:
        """
        Attempts to find contact info for a specific person.
        Returns a dict with 'email' and 'phone' keys.
        """
        target_url = domain_hint
        if not target_url and company:
            target_url = self.search_for_company_website(company)
            
        if not target_url:
            return {"email": "", "phone": ""}
            
        email, phone = self.scrape_contact_info(target_url)
        
        # If we failed to find an email on the homepage, specifically search DuckDuckGo for their exact email
        if not email and name and company:
            try:
                # "John Doe" "Company" email OR contact
                query = f'"{name}" "{company}" email'
                results = self.ddgs.text(query, max_results=3)
                for r in results:
                    snippet = r.get('body', '') + " " + r.get('title', '')
                    found = set(self.email_pattern.findall(snippet))
                    clean = self._clean_emails(found)
                    if clean:
                        email = clean
                        break
            except:
                pass

        return {
            "email": email,
            "phone": phone,
            "discovered_website": target_url
        }

if __name__ == "__main__":
    # Quick Test
    enricher = DataEnricher()
    import urllib3
    urllib3.disable_warnings() # Ignore unverified HTTPS warnings for testing
    print(enricher.enrich_lead("Sam Altman", "OpenAI"))
