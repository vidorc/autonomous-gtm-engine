import csv, html, json, re, time, urllib.request
import dns.resolver
import pandas as pd
from ddgs import DDGS
from datetime import datetime

API = "https://hn.algolia.com/api/v1"
OUTPUT_FILE = "exact_replica_leads.csv"

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gtm-replica/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res: return json.load(res)
    except: return None

def verify_domain(domain):
    try:
        dns.resolver.resolve(domain, "MX", lifetime=2)
        return True
    except:
        return False

def find_linkedin(company):
    """Searches DuckDuckGo for the founder's LinkedIn profile."""
    query = f'site:linkedin.com/in "{company}" (founder OR CEO OR "Head of GTM")'
    try:
        results = DDGS().text(query, max_results=2)
        for res in results:
            url = res.get("href", "")
            if "linkedin.com/in/" in url:
                return url.split("?")[0] # Clean URL
    except Exception as e:
        pass
    return "Not Found"

def main():
    print(f"🚀 RUNNING EXACT REPLICA ENGINE: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    # 1. Fetch recent hiring threads
    data = get_json(f"{API}/search_by_date?tags=story,author_whoishiring&hitsPerPage=3")
    thread = None
    for hit in data.get("hits", []):
        if hit.get("title", "").startswith("Ask HN: Who is hiring?"):
            thread = hit
            break
            
    if not thread: return print("❌ No hiring thread found.")

    print(f"📥 Scraping: {thread['title']}")
    posts = get_json(f"{API}/items/{thread['objectID']}").get("children", [])
    
    keywords = ["gtm", "sales", "growth", "founding ae", "outbound", "revops"]
    leads = []
    seen_domains = set()

    for p in posts:
        text = html.unescape(re.sub(r"<p>", "\n", p.get("text", "")))
        text = re.sub(r"<[^>]+>", "", text).strip()
        lines = text.split("\n")
        
        first_line = lines[0].lower()
        if any(kw in first_line for kw in keywords):
            parts = [x.strip() for x in lines[0].split("|")]
            company = parts[0] if parts else "Unknown"
            role = parts[1] if len(parts) > 1 else "GTM Lead"
            
            # Extract domain
            urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
            domain = urls[0].lower() if urls else None
            
            if domain and domain not in seen_domains and verify_domain(domain):
                seen_domains.add(domain)
                print(f"  ✅ Found Domain: {company} ({domain})")
                
                # THE MAGIC: Automatically find the LinkedIn URL
                print(f"     🔍 Searching LinkedIn for {company} founder...")
                linkedin_url = find_linkedin(company)
                
                if linkedin_url != "Not Found":
                    print(f"     🎯 Found: {linkedin_url}")
                else:
                    print(f"     ⚠️ Could not find LinkedIn automatically.")
                
                # Generate Messages
                conn_note = f"Hey [Name], saw {company} is hiring a {role}. I'm a technical GTM engineer (Python/AI). Would love to connect."
                
                follow_up = f"Hey [Name],\n\nThanks for connecting. Saw {company} is hiring a {role}. I'm a technical GTM engineer (Python/AI).\n\nI built a custom Python outbound engine that scrapes HN and finds signals. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"
                
                leads.append({
                    "Company": company,
                    "Role": role,
                    "Email": f"founder@{domain}",
                    "Founder_LinkedIn": linkedin_url,
                    "Connection_Note": conn_note,
                    "Follow_Up_DM": follow_up
                })
                
                time.sleep(2) # Be polite to DuckDuckGo

    # Save to CSV
    if leads:
        df = pd.DataFrame(leads)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 Saved {len(leads)} fully enriched leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No valid leads found today.")

if __name__ == "__main__":
    main()
