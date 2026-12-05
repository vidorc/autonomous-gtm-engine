import requests
import pandas as pd
import json
import re
import time
import urllib.parse
from datetime import datetime

OUTPUT_JSON = "daily_gtm_intel.json"
OUTPUT_CSV = "daily_gtm_intel.csv"

def fetch_yc_startups():
    print("🚀 Fetching recent YC startups (Master Directory)...")
    leads = []
    try:
        # Use the master list instead of the broken hiring.json
        resp = requests.get("https://yc-oss.github.io/api/companies/all.json", timeout=20)
        if resp.status_code == 200:
            companies = resp.json()
            recent_batches = ["W24", "S24", "W25", "S25", "W26", "S26"]
            
            for comp in companies:
                batch = comp.get("batch", "")
                if batch in recent_batches:
                    name = comp.get("name")
                    website = comp.get("website", "")
                    domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                    
                    if name and domain:
                        leads.append({
                            "name": name,
                            "domain": domain,
                            "description": comp.get("one_liner", "building a startup"),
                            "batch": batch,
                            "team_size": comp.get("team_size", "Unknown"),
                            "source": "YC"
                        })
            print(f"  ✅ Found {len(leads)} recent YC startups.")
    except Exception as e:
        print(f"  ❌ YC failed: {e}")
    return leads

def fetch_hn_startups():
    print("📥 Fetching HackerNews GTM roles...")
    leads = []
    try:
        data = requests.get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=3", timeout=15).json()
        thread = next((hit for hit in data.get("hits", []) if hit.get("title", "").startswith("Ask HN: Who is hiring?")), None)
        
        if thread:
            posts = requests.get(f"https://hn.algolia.com/api/v1/items/{thread['objectID']}", timeout=15).json().get("children", [])
            keywords = ["gtm", "sales", "growth", "founding ae", "outbound"]
            
            for p in posts:
                text = re.sub(r"<[^>]+>", " ", p.get("text", "")).strip()
                lines = text.split("\n")
                if lines and any(kw in lines[0].lower() for kw in keywords):
                    parts = [x.strip() for x in lines[0].split("|")]
                    company = parts[0]
                    role = parts[1] if len(parts) > 1 else "GTM"
                    
                    urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
                    domain = urls[0].lower() if urls else None
                    
                    if domain:
                        leads.append({
                            "name": company,
                            "domain": domain,
                            "description": role,
                            "batch": "HN Post",
                            "team_size": "Unknown",
                            "source": "HackerNews"
                        })
            print(f"  ✅ Found {len(leads)} HN hiring leads.")
    except Exception as e:
        print(f"  ❌ HN failed: {e}")
    return leads

def enrich_and_score(startup):
    """Generates LinkedIn search URL, scores lead, and drafts message."""
    name = startup['name']
    desc = startup['description'].lower()
    
    # 1. Generate LinkedIn Search URL (No API needed)
    query = urllib.parse.quote(f'site:linkedin.com/in "{name}" founder OR CEO')
    linkedin_search = f"https://www.google.com/search?q={query}"
    
    # 2. Score the startup (0-100)
    score = 0
    if startup['batch'] in ["W25", "S25", "W26", "S26"]: score += 30
    elif startup['batch'] in ["W24", "S24"]: score += 20
    
    if any(kw in desc for kw in ["ai", "python", "api", "llm", "data", "developer", "infrastructure"]): 
        score += 30
    
    if startup['team_size'] in ["1-10", "11-20", "21-50"]: 
        score += 20
        
    if startup['source'] == "HackerNews": 
        score += 20 # High intent since they are actively hiring
        
    startup['gtm_score'] = min(score, 100)
    startup['linkedin_search'] = linkedin_search
    
    # 3. Draft Message
    startup['draft_message'] = f"Hey {name} team,\n\nSaw you're building {startup['description'][:50]}... I'm a technical GTM engineer (Python/AI).\n\nI built a custom outbound engine that scrapes intent signals and writes personalized emails. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"
    
    return startup

def main():
    print(f"🌐 DAILY GTM INTELLIGENCE ENGINE: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    all_startups = []
    all_startups.extend(fetch_yc_startups())
    all_startups.extend(fetch_hn_startups())
    
    # Deduplicate by domain
    seen = set()
    unique_startups = []
    for s in all_startups:
        if s['domain'] not in seen:
            seen.add(s['domain'])
            unique_startups.append(s)
            
    # Enrich, score, and limit to 20
    enriched = [enrich_and_score(s) for s in unique_startups[:20]]
    
    if not enriched:
        print("\n💤 No startups found. Check your internet connection.")
        return
        
    # Sort by score
    enriched.sort(key=lambda x: x['gtm_score'], reverse=True)
    
    # Save JSON
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(enriched, f, indent=2)
    print(f"\n✅ Saved {len(enriched)} startups to {OUTPUT_JSON}")
    
    # Save CSV
    df = pd.DataFrame(enriched)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"✅ Saved CSV to {OUTPUT_CSV}")
    
    print("\n📋 TOP 5 STARTUPS FOR TODAY (by GTM Score):")
    for i, s in enumerate(enriched[:5]):
        print(f"\n{i+1}. {s['name']} (Score: {s['gtm_score']})")
        print(f"   Context: {s['description']}")
        print(f"   LinkedIn: {s['linkedin_search']}")
        print(f"   Draft: {s['draft_message'][:60]}...")

if __name__ == "__main__":
    main()
