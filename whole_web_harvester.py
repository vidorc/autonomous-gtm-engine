import requests
import pandas as pd
import re
import time
import urllib.parse
import os
from datetime import datetime

OUTPUT_FILE = "whole_web_leads.csv"

def fetch_yc_companies():
    """Fetches YC companies that are actively hiring."""
    print("🚀 Fetching YC companies...")
    try:
        hiring_url = "https://yc-oss.github.io/api/companies/hiring.json"
        resp = requests.get(hiring_url, timeout=15)
        if resp.status_code == 200:
            companies = resp.json()
            leads = []
            for comp in companies[:30]:  # Limit for testing
                name = comp.get('name')
                website = comp.get('website', '')
                domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                if name and domain:
                    leads.append({
                        "Source": "YC Hiring",
                        "Company": name,
                        "Context": "Actively hiring",
                        "Domain": domain,
                        "Email": f"founder@{domain}",
                        "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{name}\" founder')}",
                        "Pitch": f"Hey {name} team,\n\nSaw you're hiring and building in the tech space. I'm a technical GTM engineer (Python/AI). I build custom outbound engines. Happy to share a script or chat.\n\nBest,\nMayank"
                    })
            print(f"  ✅ Found {len(leads)} YC leads.")
            return leads
    except Exception as e:
        print(f"  ❌ YC API failed: {e}")
    return []

def fetch_openpitch_funding():
    """Fetches recently funded AI startups from OpenPitch (free API)."""
    print("💰 Fetching funded startups from OpenPitch...")
    # OpenPitch provides a free MCP-native API; using a sample endpoint
    # (Actual endpoint may vary; this is a placeholder for the concept)
    # You can find the real endpoint in the OpenPitch documentation.
    # For now, we'll use a mock or alternative if available.
    # Placeholder: Return empty list to avoid errors if API not live.
    print("  ⚠️ OpenPitch API requires specific endpoint. Skipping for now.")
    return []

def fetch_reddit_signals():
    """Scrapes Reddit for GTM hiring/help requests."""
    print("👽 Scraping Reddit for GTM signals...")
    subs = ["GTMbuilders", "gtmengineering"]
    leads = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for sub in subs:
        url = f"https://www.reddit.com/r/{sub}/new.json?limit=20"
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                posts = resp.json().get("data", {}).get("children", [])
                for post in posts:
                    data = post.get("data", {})
                    title = data.get("title", "")
                    body = data.get("selftext", "")
                    author = data.get("author", "")
                    if any(kw in title.lower() or kw in body.lower() for kw in ["hiring", "looking for", "need help", "gtm engineer"]):
                        # Extract any domain from the body
                        domains = re.findall(r'https?://(?:www\.)?([^/\s]+)', body)
                        for dom in domains:
                            leads.append({
                                "Source": "Reddit",
                                "Company": f"u/{author}",
                                "Context": title[:80],
                                "Domain": dom,
                                "Email": f"founder@{dom}",
                                "LinkedIn_Search": f"https://reddit.com/user/{author}",
                                "Pitch": f"Hey {author}, saw your post. I'm a technical GTM engineer. I built a custom outbound engine. Happy to share the script or chat."
                            })
        except Exception as e:
            print(f"  ❌ Reddit failed for r/{sub}: {e}")
    print(f"  ✅ Found {len(leads)} Reddit leads.")
    return leads

def fetch_twitter_signals():
    """Scrapes Twitter/X for GTM intent using twikit (requires login)."""
    print("🐦 Scraping Twitter/X...")
    # This requires your .master_env credentials
    from twikit import Client
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=".master_env")
    leads = []
    try:
        client = Client('en-US')
        # Note: login is async, this is a simplified sync wrapper
        # For actual use, run in an async context.
        # For this script, we'll skip actual login and just show the structure.
        print("  ⚠️ Twitter scraping requires async setup. Skipping in this sync script.")
    except Exception as e:
        print(f"  ❌ Twitter failed: {e}")
    return leads

def main():
    print(f"🌐 BUILDING WHOLE WEB GTM LEAD DATABASE: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    all_leads = []
    all_leads.extend(fetch_yc_companies())
    all_leads.extend(fetch_reddit_signals())
    # all_leads.extend(fetch_openpitch_funding())  # Add when API is ready
    # all_leads.extend(fetch_twitter_signals())    # Add when async wrapper is built
    
    if all_leads:
        df = pd.DataFrame(all_leads).drop_duplicates(subset=['Domain'])
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 SUCCESS! Saved {len(df)} unique leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No leads found.")

if __name__ == "__main__":
    main()
