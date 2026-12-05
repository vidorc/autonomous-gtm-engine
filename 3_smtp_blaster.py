import csv, time, smtplib, random, os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()
EMAIL = os.getenv("EMAIL_ADDRESS")
PASS = os.getenv("EMAIL_APP_PASSWORD")

def main():
    if not EMAIL or not PASS: return print("❌ Missing .env credentials")
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
        server.starttls(); server.login(EMAIL, PASS)
    except Exception as e: return print(f"❌ Login failed: {e}")
    
    sent = set()
    if os.path.exists('sent_history.csv'):
        with open('sent_history.csv', 'r') as f: sent = set(l.strip() for l in f)
        
    with open('master_leads.csv', 'r', errors='ignore') as f: reader = list(csv.DictReader(f))
    random.shuffle(reader)
    count = 0
    
    for row in reader:
        if count >= 30: break
        email = row.get('email', '').strip().lower()
        if not email or email in sent: continue
        
        draft = f"Hey {row.get('company')} team,\n\nSaw you're hiring a {row.get('role')}. I'm a technical GTM engineer (Python/AI). I built a custom pipeline that scrapes open-source founders. Happy to share the script for free.\n\nBest,\nMayank"
        try:
            msg = MIMEMultipart(); msg['From'] = EMAIL; msg['To'] = email; msg['Subject'] = f"Quick question for {row.get('company')}"
            msg.attach(MIMEText(draft, 'plain')); server.send_message(msg)
            with open('sent_history.csv', 'a') as f: f.write(f'{email}\n')
            count += 1; print(f"✅ Sent to {email} ({count}/30)")
            time.sleep(random.randint(30, 60))
        except Exception as e: print(f"❌ Failed: {e}"); break
    server.quit()
if __name__ == "__main__": main()
