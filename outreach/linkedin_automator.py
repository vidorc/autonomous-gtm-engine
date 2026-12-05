import csv
import subprocess
import time
import random
import sys

CSV_FILE = "peak_leads.csv"
DAILY_LIMIT = 10  # VERY safe starting limit. Do not increase for the first week.

def run_command(cmd):
    """Runs a linkedin-cli command and returns the output."""
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True, timeout=60)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return f"ERROR: {e.stderr.strip()}"

def main():
    print("=================================================")
    print("🔗 LINKEDIN AUTOMATION ENGINE (SAFETY FIRST)")
    print("=================================================")
    
    # Check if the session is active
    print("🔐 Checking LinkedIn session...")
    session_status = run_command("linkedin-cli status")
    if "Not logged in" in session_status or "ERROR" in session_status:
        print("❌ No active session. Please run: linkedin-cli session open --session work && linkedin-cli login")
        return

    # Read leads
    try:
        with open(CSV_FILE, 'r', encoding='utf-8') as f:
            reader = list(csv.DictReader(f))
    except FileNotFoundError:
        print(f"❌ {CSV_FILE} not found. Run your harvester first.")
        return

    sent_count = 0
    
    for row in reader:
        if sent_count >= DAILY_LIMIT:
            print(f"\n🛑 Reached daily limit of {DAILY_LIMIT}. Stopping to protect your account.")
            break
            
        company = row.get('Company', 'Unknown')
        linkedin_search_url = row.get('LinkedIn_Search', '')
        
        if not linkedin_search_url or "linkedin.com/in/" not in linkedin_search_url:
            print(f"  ⚠️ Skipping {company}: No direct LinkedIn profile URL found in CSV.")
            continue

        # Extract the profile slug (e.g., 'john-doe-123') from the URL
        # Example: https://www.linkedin.com/in/john-doe-123 -> john-doe-123
        parts = linkedin_search_url.split("linkedin.com/in/")
        if len(parts) < 2:
            continue
        profile_slug = parts[1].split("?")[0].strip("/")

        print(f"\n🚀 Processing: {company} (Profile: {profile_slug})")
        
        # 1. Check if already connected
        status = run_command(f"linkedin-cli status {profile_slug}")
        if "Connected" in status or "Pending" in status:
            print(f"  ⏭️ Already connected/pending. Skipping.")
            continue

        # 2. Send connection request
        # Note: linkedin-cli connect does NOT support a custom note directly in all versions.
        # We send the request first, then message them after they accept.
        print(f"  🤝 Sending connection request to {profile_slug}...")
        connect_output = run_command(f"linkedin-cli connect {profile_slug}")
        
        if "success" in connect_output.lower() or "request sent" in connect_output.lower():
            print(f"  ✅ Request sent! ({sent_count + 1}/{DAILY_LIMIT})")
            sent_count += 1
        else:
            print(f"  ❌ Failed to send request: {connect_output}")
            continue

        # 3. Random human-like delay (2 to 5 minutes)
        sleep_time = random.randint(120, 300)
        print(f"  😴 Sleeping for {sleep_time // 60} minutes...")
        time.sleep(sleep_time)

    print(f"\n✅ Finished. Sent {sent_count} connection requests today.")

if __name__ == "__main__":
    main()
