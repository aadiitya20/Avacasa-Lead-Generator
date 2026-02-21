from duckduckgo_search import DDGS
import json

def test_xray():
    ddgs = DDGS()
    query = 'site:linkedin.com/in/ "founder" OR "ceo" "SaaS" "London"'
    results = ddgs.text(query, max_results=50)
    
    parsed = []
    for r in results:
        parsed.append({
            'title': r.get('title'),
            'url': r.get('href'),
            'snippet': r.get('body')
        })
        
    print(f"Found {len(parsed)} results")
    print(json.dumps(parsed[:3], indent=2))

if __name__ == "__main__":
    test_xray()
