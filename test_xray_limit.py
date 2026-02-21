from ddgs import DDGS

def test_xray_limit():
    ddgs = DDGS()
    query = 'site:linkedin.com/in "SaaS" "Founder" "New York"'
    results = ddgs.text(query, max_results=100)
    
    count = sum(1 for _ in results) if results else 0
    print(f"X-Ray returned {count} results for 100 max.")

if __name__ == "__main__":
    test_xray_limit()
