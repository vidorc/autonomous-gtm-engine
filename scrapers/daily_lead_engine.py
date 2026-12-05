import csv, html, json, re, time, urllib.request, urllib.parse
import dns.resolver
import pandas as pd
from datetime import datetime

API = "https://hn.algolia.com/api/v1"
OUTPUT_FILE = "daily_gtm_leads.csv"

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gtm-daily-engine/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res: return json.load(res)
    except: return None

def verify_domain(domain):
    try:
        dns.resolver.resolve(domain, "MX", lifetime=2)
        return True
    except:
        return False

def main():
    print(f"🚀 RUNNING DAILY GTM LEAD ENGINE: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    # 1. Fetch recent hiring threads
    data = get_json(f"{API}/search_by_date?tags=story,author_whoishiring&hitsPerPage=3")
    if not data: return print("❌ Failed to fetch HN data.")
    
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
                
                # The Reddit Guy's Workflow:
                # 1. Find Job
                # 2. Find Founder LinkedIn (via Google Dork)
                # 3. Write Message
                
                linkedin_search = f'https://www.google.com/search?q={urllib.parse.quote(f"site:linkedin.com/in {company} founder OR CEO")}'
                
                message = f"Hey {company} team,\n\nSaw you're hiring a {role}. I'm a technical GTM engineer (Python/AI). I built a custom outbound engine that scrapes HN signals. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"
                
                leads.append({
                    "Company": company,
                    "Role": role,
                    "Email": f"founder@{domain}",
                    "LinkedIn_Search": linkedin_search,
                    "Draft_Message": message
                })
                print(f"  ✅ Found: {company} ({domain})")

    # Save to CSV
    if leads:
        df = pd.DataFrame(leads)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 Saved {len(leads)} leads to {OUTPUT_FILE}")
        print("👉 Open the CSV to view the emails, LinkedIn search links, and draft messages.")
    else:
        print("\n💤 No valid GTM leads found today.")

if __name__ == "__main__":
    main()
