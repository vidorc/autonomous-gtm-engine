import requests
import pandas as pd
import re
import urllib.parse
from datetime import datetime

OUTPUT_FILE = "fixed_web_leads.csv"

def fetch_recent_yc_startups():
    print("🚀 Fetching RECENT, SMALL YC startups...")
    leads = []
    try:
        # Fetch all companies from YC OSS
        resp = requests.get("https://yc-oss.github.io/api/companies/all.json", timeout=15)
        if resp.status_code == 200:
            companies = resp.json()
            
            # Filter for recent batches and small team sizes
            recent_batches = ["W24", "S24", "W25", "S25", "W26"]
            for comp in companies:
                batch = comp.get("batch", "")
                team_size = comp.get("team_size", 100) # Default to 100 if unknown
                
                if batch in recent_batches and team_size <= 50:
                    name = comp.get("name")
                    website = comp.get("website", "")
                    one_liner = comp.get("one_liner", "building a new startup")
                    domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                    
                    if name and domain:
                        leads.append({
                            "Source": f"YC ({batch})",
                            "Company": name,
                            "Context": one_liner,
                            "Domain": domain,
                            "Email": f"founder@{domain}",
                            "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{name}\" founder')}",
                            "Pitch": f"Hey {name} team,\n\nSaw you're building {one_liner} and are in the {batch} batch. I'm a technical GTM engineer (Python/AI). I build custom outbound engines that scrape signals and write personalized emails. Happy to share a script or chat about building your GTM system.\n\nBest,\nMayank"
                        })
            print(f"  ✅ Found {len(leads)} early-stage YC startups.")
    except Exception as e:
        print(f"  ❌ YC API failed: {e}")
    return leads

def fetch_hn_hiring():
    print("📥 Fetching HackerNews GTM/Sales roles...")
    leads = []
    try:
        # Use Algolia to get the latest "Who is hiring" thread
        data = requests.get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=3", timeout=15).json()
        thread = next((hit for hit in data.get("hits", []) if hit.get("title", "").startswith("Ask HN: Who is hiring?")), None)
        
        if thread:
            posts = requests.get(f"https://hn.algolia.com/api/v1/items/{thread['objectID']}", timeout=15).json().get("children", [])
            keywords = ["gtm", "sales", "growth", "founding ae", "outbound"]
            
            for p in posts:
                text = re.sub(r"<[^>]+>", "", p.get("text", "")).strip()
                lines = text.split("\n")
                if any(kw in lines[0].lower() for kw in keywords):
                    parts = [x.strip() for x in lines[0].split("|")]
                    company = parts[0]
                    role = parts[1] if len(parts) > 1 else "GTM"
                    
                    urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
                    domain = urls[0].lower() if urls else None
                    
                    if domain:
                        leads.append({
                            "Source": "HackerNews",
                            "Company": company,
                            "Context": role,
                            "Domain": domain,
                            "Email": f"founder@{domain}",
                            "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{company}\" founder')}",
                            "Pitch": f"Hey {company} team,\n\nSaw you're hiring a {role}. I'm a technical GTM engineer (Python/AI). I built a custom Python outbound engine that scrapes intent signals. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"
                        })
            print(f"  ✅ Found {len(leads)} HN hiring leads.")
    except Exception as e:
        print(f"  ❌ HN failed: {e}")
    return leads

def main():
    print(f"🌐 FIXED WEB HARVESTER: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    all_leads = []
    
    all_leads.extend(fetch_recent_yc_startups())
    all_leads.extend(fetch_hn_hiring())
    
    if all_leads:
        df = pd.DataFrame(all_leads).drop_duplicates(subset=['Domain'])
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 SUCCESS! Saved {len(df)} high-quality leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No leads found.")

if __name__ == "__main__":
    main()
