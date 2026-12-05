import pandas as pd
from ddgs import DDGS
import time

CSV_FILE = "peak_leads.csv"

def resolve_urls():
    print("🔍 Resolving actual LinkedIn profile URLs via DuckDuckGo...")
    try:
        df = pd.read_csv(CSV_FILE)
    except FileNotFoundError:
        return print("❌ peak_leads.csv not found.")

    # Add a new column for the direct URL
    if 'Direct_LinkedIn' not in df.columns:
        df['Direct_LinkedIn'] = "Not Found"

    for index, row in df.iterrows():
        company = row['Company']
        # If we already found it, skip
        if row['Direct_LinkedIn'] != "Not Found":
            continue
            
        print(f"  Hunting: {company}...", end="", flush=True)
        query = f'site:linkedin.com/in "{company}" founder OR CEO'
        
        try:
            results = DDGS().text(query, max_results=1)
            found = False
            for res in results:
                url = res.get("href", "")
                if "linkedin.com/in/" in url:
                    clean_url = url.split("?")[0]
                    df.at[index, 'Direct_LinkedIn'] = clean_url
                    print(f" ✅ {clean_url}")
                    found = True
                    break
            if not found:
                print(" ❌ Not found")
        except Exception as e:
            print(f" ❌ Error")
            
        time.sleep(2) # Be polite to DuckDuckGo

    df.to_csv(CSV_FILE, index=False)
    print(f"\n✅ Finished resolving URLs. Updated {CSV_FILE}")

if __name__ == "__main__":
    resolve_urls()
