import requests
import pandas as pd
import re
import time
import urllib.parse
from ddgs import DDGS
from datetime import datetime
import dns.resolver

OUTPUT_FILE = "true_web_leads.csv"
SEEN_DOMAINS = set()

def verify_domain(domain):
    try:
        dns.resolver.resolve(domain, "MX", lifetime=2)
        return True
    except:
        return False

def extract_domain(url):
    match = re.search(r'https?://(?:www\.)?([^/\s]+)', url)
    if match:
        dom = match.group(1).lower()
        # Ignore common non-company domains
        if dom not in ["linkedin.com", "twitter.com", "x.com", "wellfound.com", "reddit.com", "ycombinator.com"]:
            return dom
    return None

def fetch_from_duckduckgo(query, source_name):
    print(f"🔍 Searching {source_name} for: {query}")
    leads = []
    try:
        results = DDGS().text(query, max_results=10)
        for res in results:
            title = res.get("title", "")
            body = res.get("body", "")
            href = res.get("href", "")
            
            # Try to extract a company domain from the URL or body
            domain = extract_domain(href)
            if not domain:
                # Look for domains in the body text
                urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', body)
                for u in urls:
                    d = extract_domain(u)
                    if d and verify_domain(d):
                        domain = d
                        break
            
            # If we found a valid domain, add it
            if domain and domain not in SEEN_DOMAINS and verify_domain(domain):
                SEEN_DOMAINS.add(domain)
                leads.append({
                    "Source": source_name,
                    "Company": title[:50],
                    "Context": body[:100],
                    "Domain": domain,
                    "Email": f"founder@{domain}",
                    "Contact_Link": href,
                    "Pitch": f"Hey team,\n\nSaw your post on {source_name}: '{title[:40]}...'. I'm a technical GTM engineer (Python/AI). I build custom outbound engines that scrape signals and write personalized emails. Happy to share a script or chat about building your GTM system.\n\nBest,\nMayank"
                })
                print(f"  ✅ Found domain: {domain}")
            else:
                # If no company domain, keep the social link (e.g., a LinkedIn post)
                if any(site in href for site in ["linkedin.com", "twitter.com", "x.com", "wellfound.com"]):
                    leads.append({
                        "Source": source_name,
                        "Company": title[:50],
                        "Context": body[:100],
                        "Domain": "N/A",
                        "Email": "Contact via link",
                        "Contact_Link": href,
                        "Pitch": f"Hey,\n\nSaw your post on {source_name}: '{title[:40]}...'. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                    })
                    print(f"  ✅ Found social lead: {title[:30]}")
        time.sleep(3) # Respect DuckDuckGo rate limits
    except Exception as e:
        print(f"  ❌ DDG Search failed: {e}")
    return leads

def fetch_yc():
    print("🚀 Fetching YC companies...")
    leads = []
    try:
        resp = requests.get("https://yc-oss.github.io/api/companies/hiring.json", timeout=15)
        if resp.status_code == 200:
            for comp in resp.json()[:10]: # Limit for this test
                name = comp.get('name')
                website = comp.get('website', '')
                domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                if name and domain and domain not in SEEN_DOMAINS:
                    SEEN_DOMAINS.add(domain)
                    leads.append({
                        "Source": "YC Directory",
                        "Company": name,
                        "Context": "Actively hiring",
                        "Domain": domain,
                        "Email": f"founder@{domain}",
                        "Contact_Link": website,
                        "Pitch": f"Hey {name} team,\n\nSaw you're hiring on YC. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                    })
    except Exception as e:
        print(f"  ❌ YC failed: {e}")
    return leads

def main():
    print(f"🌐 TRUE WHOLE WEB HARVESTER: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    all_leads = []
    
    # 1. YC Hiring
    all_leads.extend(fetch_yc())
    
    # 2. Web Search for GTM Jobs on Wellfound/AngelList
    all_leads.extend(fetch_from_duckduckgo("site:wellfound.com 'GTM Engineer' OR 'Founding Growth'", "Wellfound"))
    
    # 3. Web Search for LinkedIn Posts asking for GTM help
    all_leads.extend(fetch_from_duckduckgo("site:linkedin.com/posts 'looking for a GTM engineer' OR 'need outbound help'", "LinkedIn Posts"))
    
    # 4. Web Search for Twitter/X posts hiring GTM
    all_leads.extend(fetch_from_duckduckgo("site:twitter.com 'hiring GTM' OR site:x.com 'hiring GTM engineer'", "Twitter/X"))
    
    # 5. Web Search for Reddit posts looking for GTM
    all_leads.extend(fetch_from_duckduckgo("site:reddit.com/r/gtmengineering 'hiring' OR 'looking for'", "Reddit"))

    if all_leads:
        df = pd.DataFrame(all_leads).drop_duplicates(subset=['Contact_Link'])
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 SUCCESS! Saved {len(df)} leads across the web to {OUTPUT_FILE}")
    else:
        print("\n💤 No leads found.")

if __name__ == "__main__":
    main()
