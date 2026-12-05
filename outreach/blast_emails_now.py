import csv, time, smtplib, random, os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Load credentials
load_dotenv(dotenv_path=".master_env")

EMAIL = os.getenv("EMAIL_ADDRESS")
PASS = os.getenv("EMAIL_APP_PASSWORD")
CSV_FILE = "peak_leads.csv"
SENT_HISTORY = "sent_history.csv"
DAILY_LIMIT = 100 # Sends up to 100 emails in this session

def main():
    if not EMAIL or not PASS:
        print("❌ Missing credentials in .master_env")
        return

    print(f"🔐 Logging into Gmail as {EMAIL}...")
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
        server.starttls()
        server.login(EMAIL, PASS)
        print("✅ Login successful!\n")
    except Exception as e:
        print(f"❌ Login failed: {e}")
        return

    # Load sent history so we don't spam the same people
    sent_emails = set()
    if os.path.exists(SENT_HISTORY):
        with open(SENT_HISTORY, 'r') as f:
            for line in f:
                sent_emails.add(line.strip().lower())
                
    print(f"🧠 Loaded {len(sent_emails)} previously emailed contacts. Skipping them.")

    # Read leads safely as text
    with open(CSV_FILE, 'r', encoding='utf-8', errors='ignore') as f:
        reader = list(csv.DictReader(f))

    random.shuffle(reader)
    sent_count = 0

    for row in reader:
        if sent_count >= DAILY_LIMIT:
            print(f"\n🛑 Reached limit of {DAILY_LIMIT} for this session. Stopping.")
            break
            
        email = row.get('Email', '').strip().lower()
        company = row.get('Company', 'your company')
        context = row.get('Context', 'tech')
        status = row.get('Status', '')

        # Skip if already sent, no email, or generic Gmail
        if not email or '@' not in email or email in sent_emails or status == 'Sent' or 'gmail.com' in email:
            continue

        # The Pitch
        draft = f"Hey {company} team,\n\nSaw you're building {context[:50]}... I'm a technical GTM engineer (Python/AI).\n\nI built a custom outbound engine that scrapes intent signals and writes personalized emails. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"

        print(f"🚀 Sending to {email} ({sent_count+1}/{DAILY_LIMIT})...")
        try:
            msg = MIMEMultipart()
            msg['From'] = EMAIL
            msg['To'] = email
            msg['Subject'] = f"Quick question for {company}"
            msg.attach(MIMEText(draft, 'plain'))
            
            server.send_message(msg)
            sent_count += 1
            
            # Log it so we NEVER email them again
            with open(SENT_HISTORY, 'a') as f:
                f.write(f"{email}\n")
            sent_emails.add(email)
            
            print(f"✅ Sent! ({sent_count}/{DAILY_LIMIT})")
            
            # 30 to 60 second delay to protect your account
            sleep_time = random.randint(30, 60)
            print(f"😴 Sleeping for {sleep_time} seconds...\n")
            time.sleep(sleep_time)
        except Exception as e:
            print(f"❌ Failed: {e}")
            print("🛑 Stopping to prevent account lock.")
            break

    server.quit()
    print("\n✅ Finished sending for today.")

if __name__ == "__main__":
    main()
