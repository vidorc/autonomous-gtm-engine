import requests
import pandas as pd
import re
import urllib.parse
from datetime import datetime

OUTPUT_FILE = "ultimate_leads.csv"

def fetch_yc():
    print("🚀 Fetching YC companies (Actively Hiring)...")
    leads = []
    try:
        # The /hiring.json endpoint only returns companies hiring right now
        resp = requests.get("https://yc-oss.github.io/api/companies/hiring.json", timeout=15)
        if resp.status_code == 200:
            companies = resp.json()
            recent_batches = ["W24", "S24", "W25", "S25", "W26", "S26"]
            
            for comp in companies:
                batch = comp.get("batch", "")
                # Only keep recent, early-stage startups
                if batch in recent_batches:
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
                            "Pitch": f"Hey {name} team,\n\nSaw you're building {one_liner} and are in the {batch} batch. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                        })
            print(f"  ✅ Found {len(leads)} YC leads.")
    except Exception as e:
        print(f"  ❌ YC API failed: {e}")
    return leads

def fetch_remoteok():
    print("🌍 Fetching RemoteOK jobs (GTM/Sales)...")
    leads = []
    try:
        resp = requests.get("https://remoteok.com/api", timeout=15)
        if resp.status_code == 200:
            jobs = resp.json()
            # First item is usually legal/disclaimer
            for job in jobs[1:]:
                title = job.get("position", "").lower()
                if any(kw in title for kw in ["gtm", "sales", "growth", "outbound", "revenue"]):
                    company = job.get("company")
                    domain = job.get("company_logo", "").split('/')[4] if job.get("company_logo") else None
                    # If domain isn't in logo URL, try extracting from apply URL
                    if not domain and job.get("apply_url"):
                        domain = re.sub(r'https?://(?:www\.)?', '', job.get("apply_url")).split('/')[0]
                        
                    if company and domain:
                        leads.append({
                            "Source": "RemoteOK",
                            "Company": company,
                            "Context": job.get("position"),
                            "Domain": domain,
                            "Email": f"founder@{domain}",
                            "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{company}\" founder')}",
                            "Pitch": f"Hey {company} team,\n\nSaw you're hiring a {job.get('position')} on RemoteOK. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                        })
            print(f"  ✅ Found {len(leads)} RemoteOK leads.")
    except Exception as e:
        print(f"  ❌ RemoteOK failed: {e}")
    return leads

def fetch_hn():
    print("📥 Fetching HackerNews GTM roles...")
    leads = []
    try:
        data = requests.get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=5", timeout=15).json()
        thread = None
        for hit in data.get("hits", []):
            if hit.get("title", "").startswith("Ask HN: Who is hiring?"):
                thread = hit
                break
                
        if thread:
            posts = requests.get(f"https://hn.algolia.com/api/v1/items/{thread['objectID']}", timeout=15).json().get("children", [])
            keywords = ["gtm", "sales", "growth", "founding ae", "outbound"]
            
            for p in posts:
                text = re.sub(r"<[^>]+>", "", p.get("text", "")).strip()
                lines = text.split("\n")
                if lines and any(kw in lines[0].lower() for kw in keywords):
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
            print(f"  ✅ Found {len(leads)} HN leads.")
    except Exception as e:
        print(f"  ❌ HN failed: {e}")
    return leads

def main():
    print(f"🌐 ULTIMATE HARVESTER: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    all_leads = []
    
    all_leads.extend(fetch_yc())
    all_leads.extend(fetch_remoteok())
    all_leads.extend(fetch_hn())
    
    if all_leads:
        df = pd.DataFrame(all_leads).drop_duplicates(subset=['Domain'])
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 SUCCESS! Saved {len(df)} high-quality leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No leads found.")

if __name__ == "__main__":
    main()
