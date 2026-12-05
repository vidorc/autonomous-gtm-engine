import subprocess
import pandas as pd
import csv
import time
import smtplib
import random
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv(dotenv_path=".master_env")

EMAIL = os.getenv("EMAIL_ADDRESS")
PASS = os.getenv("EMAIL_APP_PASSWORD")
AFFILIATE_LINK = os.getenv("AFFILIATE_LINK", "https://gumroad.com/YOUR_LINK")

CAMPAIGN_FILE = "somosgenia_campaign.csv"
SENT_HISTORY = "somosgenia_sent.csv"
DAILY_LIMIT = 200 # Keep it safe!

def harvest_leads():
    print("🎨 [1/3] Hunting for AI Image Gen Developers (ComfyUI/SD)...")
    queries = [
        "find 20 comfyui developers",
        "find 20 stable diffusion creators"
    ]
    
    all_leads = []
    for q in queries:
        print(f"  -> Scraping: {q}")
        subprocess.run(["openleads", q, "--format", "csv", "-o", "temp_ai.csv"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        if os.path.exists("temp_ai.csv"):
            try:
                df = pd.read_csv("temp_ai.csv", header=None)
                # Keep ONLY personal emails (Gmail/Yahoo)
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
            
    if all_leads:
        pd.DataFrame(all_leads).drop_duplicates(subset=['email']).to_csv(CAMPAIGN_FILE, index=False)
        print(f"  ✅ Harvested {len(all_leads)} AI creators.")
    else:
        print("  ⚠️ No creators found.")

def send_campaign():
    print(f"\n📧 [2/3] Sending Sebastian's Campaign (Max: {DAILY_LIMIT})...")
    
    if not EMAIL or not PASS:
        print("❌ Missing email credentials in .master_env")
        return

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
        server.starttls()
        server.login(EMAIL, PASS)
    except Exception as e:
        print(f"❌ Login failed: {e}")
        return

    sent = set()
    if os.path.exists(SENT_HISTORY):
        with open(SENT_HISTORY, 'r') as f: sent = set(l.strip() for l in f)

    try:
        df = pd.read_csv(CAMPAIGN_FILE)
    except FileNotFoundError:
        return

    count = 0
    for _, row in df.iterrows():
        if count >= DAILY_LIMIT: break
        
        email = str(row['email']).strip().lower()
        name = str(row['name'])
        
        if email in sent: continue

        # THE SEBASTIAN PITCH
        draft = f"""Hey {name},

Saw your work with AI image generation on GitHub. I'm reaching out because a friend of mine just launched SGFM, a new open-source image generation framework. 

He put together a comprehensive manual for mastering it. If you're experimenting with ComfyUI or Stable Diffusion, it might be worth a look:

{AFFILIATE_LINK}

Best,
Mayank"""

        print(f"🚀 Sending to {email} ({count+1}/{DAILY_LIMIT})...")
        try:
            msg = MIMEMultipart()
            msg['From'] = EMAIL
            msg['To'] = email
            msg['Subject'] = "New open-source image gen framework (SGFM)"
            msg.attach(MIMEText(draft, 'plain'))
            
            server.send_message(msg)
            with open(SENT_HISTORY, 'a') as f: f.write(f'{email}\n')
            sent.add(email)
            count += 1
            print(f"✅ Sent!")
            
            time.sleep(random.randint(45, 90))
        except Exception as e:
            print(f"❌ Failed: {e}")
            break

    server.quit()
    print("\n✅ Campaign blast finished.")

if __name__ == "__main__":
    print("=========================================")
    print("💸 SEBASTIAN (SOMOSGENIA) CAMPAIGN")
    print("=========================================")
    harvest_leads()
    send_campaign()
