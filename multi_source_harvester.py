import requests
import json
import time
import re
import pandas as pd
import dns.resolver
import os
from twikit import Client
from dotenv import load_dotenv

# --- CONFIG ---
load_dotenv(dotenv_path=".master_env")
OUTPUT_FILE = "web_leads.csv"
SEEN_DOMAINS = set()

def verify_domain(domain):
    try:
        dns.resolver.resolve(domain, "MX", lifetime=3)
        return True
    except:
        return False

def extract_domain(url):
    match = re.search(r'https?://(?:www\.)?([^/\s]+)', url)
    return match.group(1).lower() if match else None

def harvest_github():
    print("🐙 [1/3] Harvesting GitHub for startup founders...")
    headers = {"Accept": "application/vnd.github.v3+json"}
    # Search for repos related to AI/startups with recent activity
    url = "https://api.github.com/search/repositories?q=startup+ai+language:python&sort=updated&order=desc&per_page=30"
    resp = requests.get(url, headers=headers, timeout=15)
    leads = []
    
    if resp.status_code == 200:
        for repo in resp.json().get("items", []):
            owner = repo.get("owner", {})
            company = owner.get("login", "")
            user_url = owner.get("html_url", "")
            
            # Try to find a domain from the user's bio or blog
            blog = owner.get("blog", "")
            domain = extract_domain(blog) if blog else None
            
            if domain and verify_domain(domain) and domain not in SEEN_DOMAINS:
                SEEN_DOMAINS.add(domain)
                leads.append({
                    "Source": "GitHub",
                    "Company": company,
                    "Domain": domain,
                    "Email": f"founder@{domain}",
                    "URL": user_url
                })
                print(f"  ✅ Found: {company} ({domain})")
    return leads

def harvest_reddit():
    print("👽 [2/3] Harvesting Reddit for GTM/Sales hiring posts...")
    # Use Reddit's free JSON API (no auth needed for public posts)
    url = "https://www.reddit.com/r/GTMbuilders/new.json?limit=50"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    resp = requests.get(url, headers=headers, timeout=15)
    leads = []
    
    if resp.status_code == 200:
        posts = resp.json().get("data", {}).get("children", [])
        for post in posts:
            data = post.get("data", {})
            title = data.get("title", "")
            body = data.get("selftext", "")
            
            # Look for hiring/intent signals
            if any(kw in title.lower() or kw in body.lower() for kw in ["hiring", "looking for", "need help", "gtm engineer"]):
                # Try to extract a domain from the body
                domains = re.findall(r'https?://(?:www\.)?([^/\s]+)', body)
                for dom in domains:
                    dom = dom.lower()
                    if dom not in SEEN_DOMAINS and verify_domain(dom):
                        SEEN_DOMAINS.add(dom)
                        leads.append({
                            "Source": "Reddit",
                            "Company": data.get("author", "Unknown"),
                            "Domain": dom,
                            "Email": f"founder@{dom}",
                            "URL": f"https://reddit.com{data.get('permalink', '')}"
                        })
                        print(f"  ✅ Found: {data.get('author')} ({dom})")
    return leads

async def harvest_twitter():
    print("🐦 [3/3] Harvesting Twitter/X for GTM intent...")
    client = Client('en-US')
    try:
        await client.login(
            auth_info_1=os.getenv("X_USERNAME"),
            auth_info_2=os.getenv("X_EMAIL"),
            password=os.getenv("X_PASSWORD")
        )
        # Search for recent tweets mentioning "hiring GTM engineer"
        tweets = await client.search_tweet("hiring GTM engineer", "Latest", count=20)
        leads = []
        for tweet in tweets:
            text = tweet.text
            # Extract any domain from the tweet
            domains = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
            for dom in domains:
                dom = dom.lower()
                if dom not in SEEN_DOMAINS and verify_domain(dom):
                    SEEN_DOMAINS.add(dom)
                    leads.append({
                        "Source": "Twitter",
                        "Company": tweet.user.screen_name,
                        "Domain": dom,
                        "Email": f"founder@{dom}",
                        "URL": f"https://twitter.com/{tweet.user.screen_name}"
                    })
                    print(f"  ✅ Found: @{tweet.user.screen_name} ({dom})")
        return leads
    except Exception as e:
        print(f"  ❌ Twitter login failed: {e}")
        return []

def main():
    print("🌐 MULTI-SOURCE WEB HARVESTER STARTING...")
    all_leads = []
    
    # Run harvesters
    all_leads.extend(harvest_github())
    all_leads.extend(harvest_reddit())
    
    # Twitter requires async
    import asyncio
    twitter_leads = asyncio.run(harvest_twitter())
    all_leads.extend(twitter_leads)
    
    if all_leads:
        df = pd.DataFrame(all_leads)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 Saved {len(df)} leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No valid leads found. Try adding more sources.")

if __name__ == "__main__":
    main()
