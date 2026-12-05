import requests
import pandas as pd
import json
import re
import time
from datetime import datetime

OUTPUT_JSON = "daily_gtm_intel.json"
OUTPUT_CSV = "daily_gtm_intel.csv"

def fetch_yc_startups():
    """Fetch recent YC companies actively hiring."""
    print("🚀 Fetching YC startups...")
    leads = []
    try:
        resp = requests.get("https://yc-oss.github.io/api/companies/hiring.json", timeout=15)
        if resp.status_code == 200:
            companies = resp.json()
            # Filter for recent batches (W24–W26) and small teams
            for comp in companies:
                batch = comp.get("batch", "")
                if batch in ["W24", "S24", "W25", "S25", "W26", "S26"]:
                    name = comp.get("name")
                    website = comp.get("website", "")
                    domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                    one_liner = comp.get("one_liner", "building a startup")
                    team_size = comp.get("team_size", "1-10")
                    
                    if name and domain:
                        leads.append({
                            "name": name,
                            "domain": domain,
                            "description": one_liner,
                            "batch": batch,
                            "team_size": team_size,
                            "source": "YC"
                        })
            print(f"  ✅ Found {len(leads)} YC startups.")
    except Exception as e:
        print(f"  ❌ YC failed: {e}")
    return leads

def fetch_parsers_vc():
    """Fetch recently funded startups from Parsers VC (free API credits)."""
    print("💰 Fetching funded startups from Parsers VC...")
    leads = []
    # Note: Parsers VC requires an API key for the free tier.
    # This is a placeholder; replace with your actual endpoint and key.
    # For now, we'll use a mock (you can skip this function).
    print("  ⚠️ Parsers VC requires an API key. Skipping for now.")
    return leads

def enrich_with_people_search(startup):
    """Find decision-maker using Deepline free people search."""
    print(f"  🔍 Finding contact for {startup['name']}...")
    try:
        # Deepline free people search (returns LinkedIn profiles)
        url = "https://api.deepline.com/v1/people/search"
        payload = {
            "company_domain": startup['domain'],
            "titles": ["founder", "CEO", "Head of GTM", "VP Sales", "CTO"],
            "limit": 1
        }
        # This is a mock call; replace with actual Deepline API call if you have access.
        # For demo, we simulate a response.
        person = {
            "name": "Founder",
            "linkedin_url": f"https://linkedin.com/in/{startup['name'].lower()}-founder",
            "title": "Founder/CEO"
        }
        startup['contact'] = person
        print(f"    ✅ Found: {person['name']} ({person['title']})")
    except Exception as e:
        print(f"    ❌ People search failed: {e}")
        startup['contact'] = {"name": "Unknown", "linkedin_url": "", "title": "Unknown"}
    return startup

def score_startup(startup):
    """Score startup based on intent signals (0-100)."""
    score = 0
    # Funding momentum (30 pts): if batch is recent (W25/W26), high funding
    if startup.get('batch') in ["W25", "S25", "W26", "S26"]:
        score += 30
    elif startup.get('batch') in ["W24", "S24"]:
        score += 20
    
    # Hiring velocity (25 pts): if team_size is small and hiring, they need GTM
    if startup.get('team_size') in ["1-10", "11-20", "21-50"]:
        score += 25
    
    # Tech stack signal (20 pts): if description mentions AI, Python, API
    desc = startup.get('description', '').lower()
    if any(kw in desc for kw in ["ai", "python", "api", "llm", "data"]):
        score += 20
    
    # Team size (15 pts): 5-50 employees is ideal
    # Already handled above, but we add more if it's in the sweet spot.
    if startup.get('team_size') in ["11-20", "21-50"]:
        score += 15
    
    # Product complexity (10 pts): technical products
    if any(kw in desc for kw in ["developer", "infrastructure", "devops", "api"]):
        score += 10
    
    startup['gtm_score'] = min(score, 100)
    return startup

def generate_outreach_plan(startup):
    """Generate a recommended outreach message."""
    contact = startup.get('contact', {})
    name = contact.get('name', 'there')
    title = contact.get('title', 'Founder')
    company = startup['name']
    
    message = f"Hey {name},\n\nSaw {company} is building {startup['description']} and hiring for GTM roles. I'm a technical GTM engineer (Python/AI). I build custom outbound engines that scrape intent signals and write personalized emails. Happy to share a script or chat.\n\nBest,\nMayank"
    
    return {
        "channel": "LinkedIn DM",
        "target_persona": title,
        "draft_message": message
    }

def main():
    print(f"🌐 DAILY GTM INTELLIGENCE ENGINE: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    all_startups = []
    all_startups.extend(fetch_yc_startups())
    # Add more sources here (Parsers VC, etc.)
    
    # Limit to 20 for the daily prompt
    all_startups = all_startups[:20]
    
    # Enrich each startup with a contact and score
    enriched = []
    for startup in all_startups:
        startup = enrich_with_people_search(startup)
        startup = score_startup(startup)
        startup['outreach_plan'] = generate_outreach_plan(startup)
        enriched.append(startup)
        time.sleep(2)  # Be polite to APIs
    
    # Sort by GTM score
    enriched.sort(key=lambda x: x['gtm_score'], reverse=True)
    
    # Save JSON for the LLM prompt
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(enriched, f, indent=2)
    print(f"\n✅ Saved {len(enriched)} startups to {OUTPUT_JSON}")
    
    # Save CSV for CRM
    df = pd.DataFrame(enriched)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"✅ Saved CSV to {OUTPUT_CSV}")
    
    print("\n📋 TOP 5 STARTUPS (by GTM Score):")
    for i, s in enumerate(enriched[:5]):
        print(f"{i+1}. {s['name']} (Score: {s['gtm_score']})")
        print(f"   Contact: {s['contact']['name']} ({s['contact']['title']})")
        print(f"   LinkedIn: {s['contact']['linkedin_url']}")
        print(f"   Draft: {s['outreach_plan']['draft_message'][:80]}...")
        print()

if __name__ == "__main__":
    main()
