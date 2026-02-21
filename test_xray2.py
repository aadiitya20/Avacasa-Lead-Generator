from ddgs import DDGS
import json

def test_xray():
    ddgs = DDGS()
    query = 'site:linkedin.com/in "SaaS" "Founder" "London"'
    results = ddgs.text(query, max_results=10)
    
    parsed = []
    if results:
        for r in results:
            parsed.append({
                'title': r.get('title'),
                'url': r.get('href'),
                'snippet': r.get('body')
            })
        
    print(f"Found {len(parsed)} results")
    if parsed:
        print(json.dumps(parsed, indent=2))

if __name__ == "__main__":
    test_xray()
