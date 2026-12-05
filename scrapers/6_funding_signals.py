import requests
import xml.etree.ElementTree as ET
import csv
import re
import time

# --- CONFIG ---
RSS_FEEDS = [
    "https://news.crunchbase.com/feed/",
    "https://www.eu-startups.com/feed/",
    "https://tech.eu/feed/"
]
VAULT_FILE = "master_leads.csv"

def main():
    print("💰 Scraping recent funding announcements from free RSS feeds...")
    leads = []
    # Keywords that indicate a funding event
    funding_keywords = ["raises", "raised", "funding", "seed", "series a", "series b", "million", "€", "$"]
    
    for feed_url in RSS_FEEDS:
        print(f"  -> Checking: {feed_url}")
        try:
            resp = requests.get(feed_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            resp.raise_for_status()
            
            root = ET.fromstring(resp.content)
            items = root.findall('.//item')
            
            for item in items:
                title = item.find('title').text
                
                if any(kw in title.lower() for kw in funding_keywords):
                    # Extract company name before "raises" or "raised"
                    match = re.split(r' raises | raised ', title, flags=re.IGNORECASE)
                    if match:
                        company_name = match[0].strip()
                        company_name = re.sub(r'[^a-zA-Z0-9 ]', '', company_name)
                        
                        leads.append({
                            "company": company_name,
                            "role": "Founder (Recently Funded)",
                            "email": "TBD"
                        })
                        print(f"  🎯 Found: {company_name}")
        except Exception as e:
            print(f"  ❌ Failed to fetch {feed_url}: {e}")
            
        time.sleep(2)

    if leads:
        # Deduplicate the new leads
        unique_leads = {lead['company']: lead for lead in leads}.values()
        
        # Append to vault
        with open(VAULT_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["company", "role", "email"])
            for lead in unique_leads:
                writer.writerow(lead)
        print(f"\n✅ Added {len(unique_leads)} funded companies to your vault.")
        print("⚠️ Note: Emails are 'TBD'. You need to run OpenLeads or your AI Copilot to find them.")
    else:
        print("\n💤 No funding announcements found in the latest feeds.")

if __name__ == "__main__":
    main()
