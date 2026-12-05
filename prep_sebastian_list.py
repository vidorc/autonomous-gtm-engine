import subprocess
import pandas as pd
import os
import time

CAMPAIGN_FILE = "somosgenia_campaign.csv"

def harvest_leads():
    print("🎨 Hunting for AI Image Gen Developers (ComfyUI/SD)...")
    # We add a slight wait to avoid API rate limits
    queries = [
        "find 20 comfyui developers",
        "find 20 stable diffusion creators",
        "find 20 open source AI image developers"
    ]
    
    all_leads = []
    for q in queries:
        print(f"  -> Scraping: {q}")
        subprocess.run(["openleads", q, "--format", "csv", "-o", "temp_ai.csv"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        if os.path.exists("temp_ai.csv"):
            try:
                df = pd.read_csv("temp_ai.csv", header=None)
                # Keep ONLY personal emails (Gmail/Yahoo) because creators use these
                df = df[df[2].astype(str).str.contains('@gmail.com|@yahoo.com|@hotmail.com', na=False)]
                
                for _, row in df.iterrows():
                    all_leads.append({
                        "name": row[0] if pd.notna(row[0]) else "there",
                        "email": row[2],
                        "company": row[4] if pd.notna(row[4]) else "your project"
                    })
            except Exception:
                pass
            os.remove("temp_ai.csv")
        time.sleep(5) # Wait 5 seconds between queries to avoid rate limits
            
    if all_leads:
        # Deduplicate
        final_df = pd.DataFrame(all_leads).drop_duplicates(subset=['email'])
        final_df.to_csv(CAMPAIGN_FILE, index=False)
        print(f"\n✅ SUCCESS! Built a hit list of {len(final_df)} AI creators.")
        print(f"📁 Saved to {CAMPAIGN_FILE}")
        print("⏳ WAITING for Sebastian's Gumroad link to blast them.")
    else:
        print("\n⚠️ No creators found. OpenLeads might be rate-limited right now.")

if __name__ == "__main__":
    harvest_leads()
