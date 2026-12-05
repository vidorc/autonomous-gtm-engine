import requests
import pandas as pd
import re
import time
import urllib.parse
import subprocess
import json
from datetime import datetime

OUTPUT_FILE = "command_center_leads.csv"

def fetch_startups():
    print("🚀 [1/4] Fetching recently funded startups from YC OSS...")
    leads = []
    # YC OSS API (community maintained, no auth needed)
    url = "https://yc-oss.github.io/api/companies/all.json"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code == 200:
            companies = resp.json()
            # Get the 30 most recent companies (based on batch)
            recent = sorted(companies, key=lambda x: x.get('batch', ''), reverse=True)[:30]
            for comp in recent:
                name = comp.get('name')
                website = comp.get('website', '')
                batch = comp.get('batch', '')
                domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                
                if name and domain:
                    leads.append({
                        "Source": "YC Startup",
                        "Company": name,
                        "Context": f"Batch {batch}",
                        "Domain": domain,
                        "Email": f"founder@{domain}",
                        "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{name}\" founder')}",
                        "Pitch": f"Hey {name} team,\n\nSaw you're building in the {comp.get('industry', 'tech')} space. I'm a technical GTM engineer (Python/AI). I build custom outbound engines that scrape signals and write personalized emails. Happy to share a script or chat about building your GTM system.\n\nBest,\nMayank"
                    })
            print(f"  ✅ Found {len(leads)} startups.")
    except Exception as e:
        print(f"  ❌ YC API failed: {e}")
    return leads

def fetch_agencies():
    print("🏢 [2/4] Fetching marketing agencies from Pick an Agency...")
    leads = []
    # Pick an Agency MCP JSON-RPC endpoint
    url = "https://www.pickanagency.com/api/mcp/mcp"
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "search_agencies",
            "arguments": {"query": "B2B SaaS marketing", "limit": 20}
        },
        "id": 1
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            # Parse MCP response (usually in result.content[0].text)
            content = data.get("result", {}).get("content", [])
            for item in content:
                if item.get("type") == "text":
                    agencies = json.loads(item.get("text", "[]"))
                    for ag in agencies:
                        name = ag.get("name")
                        website = ag.get("website", "")
                        domain = re.sub(r'https?://(?:www\.)?', '', website).split('/')[0] if website else None
                        
                        if name and domain:
                            leads.append({
                                "Source": "Agency",
                                "Company": name,
                                "Context": ag.get("services", "Marketing")[:50],
                                "Domain": domain,
                                "Email": f"hello@{domain}",
                                "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{name}\" founder OR CEO')}",
                                "Pitch": f"Hey {name} team,\n\nI saw your agency works with B2B SaaS clients. I'm a technical GTM engineer (Python/AI). I build custom outbound systems (scrapers, enrichment, AI personalization) that agencies can white-label for their clients. If you ever need overflow delivery capacity, let's chat.\n\nBest,\nMayank"
                            })
            print(f"  ✅ Found {len(leads)} agencies.")
    except Exception as e:
        print(f"  ❌ Agency API failed: {e}")
    return leads

def fetch_hiring_signals():
    print("📥 [3/4] Fetching hiring signals from HackerNews...")
    leads = []
    # Using OpenLeads CLI for HN (free, local)
    try:
        # Run OpenLeads and capture output to a temp file
        subprocess.run(["openleads", "find 20 founders of B2B SaaS startups", "--format", "csv", "-o", "temp_hn.csv"], 
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        if os.path.exists("temp_hn.csv"):
            df = pd.read_csv("temp_hn.csv", header=None)
            # OpenLeads format: 0=Name, 2=Email, 4=Company
            for _, row in df.iterrows():
                email = str(row[2]).strip().lower()
                company = str(row[4]).strip()
                if "@" in email and "gmail.com" not in email:
                    domain = email.split("@")[-1]
                    leads.append({
                        "Source": "OpenLeads (HN/GitHub)",
                        "Company": company,
                        "Context": "Hiring / Active Builder",
                        "Domain": domain,
                        "Email": email,
                        "LinkedIn_Search": f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{company}\" founder')}",
                        "Pitch": f"Hey {company} team,\n\nI saw you're actively hiring. I'm a technical GTM engineer (Python/AI). I built a custom outbound engine that scrapes HN and finds signals. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"
                    })
            os.remove("temp_hn.csv")
            print(f"  ✅ Found {len(leads)} hiring signals.")
    except Exception as e:
        print(f"  ❌ OpenLeads failed: {e}")
    return leads

def main():
    print(f"🌐 BUILDING WHOLE WEB GTM COMMAND CENTER: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    all_leads = []
    all_leads.extend(fetch_startups())
    all_leads.extend(fetch_agencies())
    all_leads.extend(fetch_hiring_signals())
    
    if all_leads:
        df = pd.DataFrame(all_leads).drop_duplicates(subset=['Domain'])
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 SUCCESS! Saved {len(df)} unified leads to {OUTPUT_FILE}")
    else:
        print("\n💤 No leads found. Check API availability.")

if __name__ == "__main__":
    main()
