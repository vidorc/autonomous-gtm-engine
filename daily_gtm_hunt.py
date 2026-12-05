import csv, html, json, re, time, urllib.request, urllib.parse
import dns.resolver
import pandas as pd
from ddgs import DDGS
from datetime import datetime

OUTPUT_FILE = "daily_outreach_portal.csv"

def get_json(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "gtm-hunter/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as res: return json.load(res)
    except: return None

def find_linkedin(company_or_user):
    query = f'site:linkedin.com/in "{company_or_user}" (founder OR CEO OR GTM)'
    try:
        results = DDGS().text(query, max_results=1)
        for res in results:
            url = res.get("href", "")
            if "linkedin.com/in/" in url:
                return url.split("?")[0]
    except Exception:
        pass
    return "Not Found"

def verify_domain(domain):
    try:
        dns.resolver.resolve(domain, "MX", lifetime=2)
        return True
    except:
        return False

def main():
    print(f"🎯 HUNTING FOR GTM OPPORTUNITIES: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    leads = []
    
    # --- 1. HACKERNEWS ---
    print("📥 Scraping HackerNews 'Who is Hiring'...")
    hn_data = get_json("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=3")
    thread = None
    if hn_data:
        for hit in hn_data.get("hits", []):
            if hit.get("title", "").startswith("Ask HN: Who is hiring?"):
                thread = hit
                break
                
    if thread:
        posts = get_json(f"https://hn.algolia.com/api/v1/items/{thread['objectID']}").get("children", [])
        keywords = ["gtm", "sales", "growth", "founding ae", "outbound", "revops"]
        
        for p in posts:
            text = html.unescape(re.sub(r"<p>", "\n", p.get("text", "")))
            text = re.sub(r"<[^>]+>", "", text).strip()
            lines = text.split("\n")
            first_line = lines[0].lower()
            
            if any(kw in first_line for kw in keywords):
                parts = [x.strip() for x in lines[0].split("|")]
                company = parts[0] if parts else "Unknown"
                role = parts[1] if len(parts) > 1 else "GTM Lead"
                urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
                domain = urls[0].lower() if urls else None
                
                if domain and verify_domain(domain):
                    linkedin = find_linkedin(company)
                    leads.append({
                        "Source": "HackerNews",
                        "Company": company,
                        "Role": role,
                        "Email": f"founder@{domain}",
                        "LinkedIn": linkedin,
                        "Context": f"Hiring a {role}",
                        "Pitch": f"Hey [Name], saw {company} is hiring a {role}. Instead of paying a $150k salary + agency fees, I can build your entire outbound engine (scrapers, AI enrichment, sending infra) as a fractional pilot. Let me know if you want to see a demo."
                    })
                    print(f"  ✅ HN Lead: {company}")
                    time.sleep(2)

    # --- 2. REDDIT ---
    print("👽 Scraping Reddit (r/GTMbuilders & r/gtmengineering)...")
    subs = ["GTMbuilders", "gtmengineering"]
    for sub in subs:
        url = f"https://www.reddit.com/r/{sub}/new.json?limit=30"
        resp = get_json(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        
        if resp:
            posts = resp.get("data", {}).get("children", [])
            for post in posts:
                data = post.get("data", {})
                title = data.get("title", "")
                body = data.get("selftext", "")
                author = data.get("author", "")
                
                # Look for people asking for help or hiring
                intent_words = ["hiring", "looking for", "need help", "need a", "seeking", "can someone", "how do i"]
                if any(kw in title.lower() or kw in body.lower() for kw in intent_words):
                    leads.append({
                        "Source": "Reddit",
                        "Company": f"u/{author}",
                        "Role": "Looking for GTM Help",
                        "Email": "DM on Reddit",
                        "LinkedIn": f"https://reddit.com/user/{author}",
                        "Context": title,
                        "Pitch": f"Hey {author}, saw your post '{title[:30]}...'. I'm a technical GTM engineer. I actually built a custom Python engine that does exactly what you're asking for. Happy to share the script for free or chat about building it for you. Let me know!"
                    })
                    print(f"  ✅ Reddit Lead: u/{author} - {title[:30]}...")

    # Save
    if leads:
        pd.DataFrame(leads).drop_duplicates(subset=['Company']).to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 Found {len(leads)} high-intent opportunities.")
    else:
        print("\n💤 No leads found today.")

if __name__ == "__main__":
    main()
