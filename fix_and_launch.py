import pandas as pd
import os

# 1. Fix the CSV by adding the missing column
CSV_FILE = "peak_leads.csv"
if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    if 'Direct_LinkedIn' not in df.columns:
        df['Direct_LinkedIn'] = ""
        df.to_csv(CSV_FILE, index=False)
        print("✅ Fixed missing column in CSV.")
        
    # 2. Filter out the massive enterprise companies (Gusto, Amplitude, etc.)
    junk_companies = ["Gusto", "Amplitude", "Y Combinator", "Apollo", "HackerRank", "OneSignal", "Quartzy", "Rescale", "CircuitHub", "Stripe", "Google", "Meta", "Oracle"]
    df = df[~df['Company'].isin(junk_companies)]
    df.to_csv(CSV_FILE, index=False)
    print(f"✅ Cleaned junk companies. Remaining: {len(df)} leads.")
