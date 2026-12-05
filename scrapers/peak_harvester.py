import requests
import pandas as pd
import re
import urllib.parse
from datetime import datetime

OUTPUT_FILE = "peak_leads.csv"

# --- 1. YC COMPANIES (ACTIVELY HIRING) ---
def fetch_yc():
    print("🚀 Fetching YC hiring companies...")
    leads = []
    try:
        resp = requests.get("https://yc-oss.github.io/api/companies/hiring.json", timeout=15)
        if resp.status_code == 200:
            companies = resp.json()
            for comp in companies:
                name = comp.get("name")
                website = comp.get("website", "")
                one_liner = comp.get("one_liner", "building a startup")
                batch = comp.get("batch", "Unknown")
                domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                
                if name and domain:
                    leads.append({
                        "Source": f"YC ({batch})",
                        "Company": name,
                        "Context": one_liner,
                        "Domain": domain,
                        "Email": f"founder@{domain}",
                        "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{name}\" founder')}",
                        "Pitch": f"Hey {name} team,\n\nSaw you're hiring on YC. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                    })
            print(f"  ✅ Found {len(leads)} YC leads.")
    except Exception as e:
        print(f"  ❌ YC failed: {e}")
    return leads

# --- 2. HACKER NEWS (ROBUST ALGOLIA PARSER) ---
def fetch_hn():
    print("📥 Fetching HackerNews GTM/Sales roles...")
    leads = []
    try:
        # Step 1: Find the latest "Who is hiring?" thread
        thread_resp = requests.get(
            "https://hn.algolia.com/api/v1/search_by_date",
            params={"tags": "story,author_whoishiring", "query": "Who is hiring", "hitsPerPage": 1},
            timeout=15
        ).json()
        thread = thread_resp["hits"][0]
        thread_id = int(thread["objectID"])
        
        # Step 2: Fetch all top-level comments (job posts)
        posts_resp = requests.get(
            "https://hn.algolia.com/api/v1/search_by_date",
            params={"tags": f"comment,story_{thread_id}", "hitsPerPage": 1000},
            timeout=15
        ).json()
        
        keywords = ["gtm", "sales", "growth", "founding ae", "outbound", "revops"]
        
        for post in posts_resp.get("hits", []):
            if post.get("parent_id") != thread_id:
                continue  # Skip replies, keep only top-level job posts
            
            text = post.get("comment_text", "")
            # Decode HTML
            text = re.sub(r"<[^>]+>", " ", text)
            text = text.replace("&#x27;", "'").replace("&quot;", '"')
            lines = text.split("\n")
            if not lines:
                continue
                
            first_line = lines[0].lower()
            if any(kw in first_line for kw in keywords):
                parts = [x.strip() for x in lines[0].split("|")]
                company = parts[0] if parts else "Unknown"
                role = parts[1] if len(parts) > 1 else "GTM"
                
                # Extract domain from any URL in the post
                urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
                domain = urls[0].lower() if urls else None
                
                if domain and company != "Unknown":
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

# --- 3. REMOTEOK (GTM/SALES) ---
def fetch_remoteok():
    print("🌍 Fetching RemoteOK jobs...")
    leads = []
    try:
        resp = requests.get("https://remoteok.com/api", timeout=15)
        if resp.status_code == 200:
            jobs = resp.json()
            for job in jobs[1:]:  # Skip metadata
                title = job.get("position", "").lower()
                if any(kw in title for kw in ["gtm", "sales", "growth", "outbound", "revenue"]):
                    company = job.get("company")
                    # Extract domain from company_logo URL (e.g., https://remoteok.com/assets/img/companies/1234/acme.png)
                    logo_url = job.get("company_logo", "")
                    domain = None
                    if logo_url:
                        match = re.search(r'/companies/\d+/([^\.]+)\.', logo_url)
                        if match:
                            domain = match.group(1) + ".com"  # Heuristic
                    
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

# --- 4. FREEHIRE (MASSIVE JOB BOARD) ---
def fetch_freehire():
    print("🌐 Fetching freehire.me jobs...")
    leads = []
    try:
        resp = requests.get("https://freehire.me/api/v1/jobs", params={"limit": 100}, timeout=20)
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            for job in data:
                title = job.get("title", "").lower()
                if any(kw in title for kw in ["gtm", "sales", "growth", "outbound"]):
                    company = job.get("company")
                    # freehire doesn't always provide domain; try to extract from apply URL or company name
                    apply_url = job.get("apply_url", "")
                    domain = re.sub(r'https?://(?:www\.)?', '', apply_url).split('/')[0] if apply_url else None
                    
                    if company and domain:
                        leads.append({
                            "Source": "Freehire",
                            "Company": company,
                            "Context": job.get("title"),
                            "Domain": domain,
                            "Email": f"founder@{domain}",
                            "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{company}\" founder')}",
                            "Pitch": f"Hey {company} team,\n\nSaw you're hiring a {job.get('title')} on Freehire. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                        })
            print(f"  ✅ Found {len(leads)} Freehire leads.")
    except Exception as e:
        print(f"  ❌ Freehire failed: {e}")
    return leads

# --- MAIN ---
def main():
    print(f"🌐 PEAK HARVESTER: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    all_leads = []
    all_leads.extend(fetch_yc())
    all_leads.extend(fetch_hn())
    all_leads.extend(fetch_remoteok())
    all_leads.extend(fetch_freehire())
    
    if all_leads:
        df = pd.DataFrame(all_leads)
        # Deduplicate by email (not domain) so we can have multiple roles from same company
        df = df.drop_duplicates(subset=['Email'])
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 SUCCESS! Saved {len(df)} unique leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No leads found.")

if __name__ == "__main__":
    main()
