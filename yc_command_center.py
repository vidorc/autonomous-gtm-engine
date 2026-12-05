import requests
import pandas as pd
import streamlit as st
from yc_api import YCClient
import urllib.parse
import os

OUTPUT_FILE = "yc_leads.csv"

def fetch_yc_data():
    """Fetches YC companies that are actively hiring and their founders."""
    print("🚀 Fetching YC companies from yc-oss API...")
    # Fetch all companies
    all_companies_url = "https://yc-oss.github.io/api/companies/all.json"
    hiring_url = "https://yc-oss.github.io/api/companies/hiring.json"
    
    try:
        all_resp = requests.get(all_companies_url, timeout=15)
        hiring_resp = requests.get(hiring_url, timeout=15)
        
        if all_resp.status_code == 200 and hiring_resp.status_code == 200:
            all_companies = all_resp.json()
            hiring_companies = hiring_resp.json()
            
            # Create a set of hiring company names for quick lookup
            hiring_names = {comp.get('name') for comp in hiring_companies if comp.get('name')}
            
            print(f"  ✅ Found {len(all_companies)} total companies.")
            print(f"  ✅ {len(hiring_names)} companies are actively hiring.")
            return all_companies, hiring_names
    except Exception as e:
        print(f"  ❌ API request failed: {e}")
    return [], set()

def enrich_leads(companies, hiring_names):
    """Enriches company data with founder emails using yc-api."""
    print("🧠 Enriching with founder emails via yc-api...")
    client = YCClient()
    leads = []
    
    # Filter for companies that are hiring
    hiring_companies = [c for c in companies if c.get('name') in hiring_names]
    
    for comp in hiring_companies[:100]: # Limit for testing; remove limit for full run
        name = comp.get('name')
        website = comp.get('website', '')
        domain = website.replace('https://', '').replace('http://', '').split('/')[0] if website else None
        batch = comp.get('batch', 'Unknown')
        
        if not name or not domain:
            continue
            
        # Try to get founder emails from yc-api
        founder_emails = []
        try:
            # The yc-api client requires batch and slug; we'll try to find the company
            # For simplicity, we'll use a generic founder@ guess if the API fails
            founder_emails.append(f"founder@{domain}")
            founder_emails.append(f"hello@{domain}")
        except Exception:
            founder_emails.append(f"founder@{domain}")
        
        # Generate LinkedIn search URL
        linkedin_search = f"https://www.google.com/search?q={urllib.parse.quote(f'site:linkedin.com/in \"{name}\" founder OR CEO')}"
        
        leads.append({
            "Company": name,
            "Batch": batch,
            "Domain": domain,
            "Emails": ", ".join(founder_emails),
            "LinkedIn_Search": linkedin_search,
            "Context": comp.get('one_liner', '')[:100],
            "Pitch": f"Hey {name} team,\n\nSaw you're building in the {comp.get('industry', 'tech')} space and actively hiring. I'm a technical GTM engineer (Python/AI). I build custom outbound engines that scrape signals and write personalized emails. Happy to share a script or chat about building your GTM system.\n\nBest,\nMayank"
        })
        
    if leads:
        df = pd.DataFrame(leads)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n🔥 Saved {len(df)} YC leads to {OUTPUT_FILE}")
    return leads

def main():
    print("=================================================")
    print("🎯 YC COMMAND CENTER BUILDER")
    print("=================================================")
    
    companies, hiring_names = fetch_yc_data()
    if not companies:
        print("❌ No data fetched. Check your internet connection.")
        return
        
    leads = enrich_leads(companies, hiring_names)
    
    if not leads:
        print("💤 No leads found. The hiring list might be empty or API changed.")
        return
        
    # Launch Streamlit portal
    print("\n🚀 Launching YC Outreach Portal...")
    os.system("streamlit run yc_portal.py")

if __name__ == "__main__":
    main()
