import csv, html, json, re, time, urllib.request, smtplib, random, os
import dns.resolver
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

API = "https://hn.algolia.com/api/v1"
SENT_HISTORY = "sent_history.csv"
LINKEDIN_TARGETS = "linkedin_targets.csv"
load_dotenv(dotenv_path=".master_env")
EMAIL = os.getenv("EMAIL_ADDRESS")
PASS = os.getenv("EMAIL_APP_PASSWORD")
DAILY_LIMIT = 20 # Safe for Gmail

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gtm-sniper/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res: return json.load(res)
    except: return None

def verify_domain(domain):
    try:
        dns.resolver.resolve(domain, "MX", lifetime=3)
        return True
    except:
        return False

def scrape_peak_leads():
    print("🎯 [1/3] Scraping HackerNews for GTM/Sales roles...")
    data = get_json(f"{API}/search_by_date?tags=story,author_whoishiring&hitsPerPage=5")
    thread = None
    for hit in data.get("hits", []):
        if hit.get("title", "").startswith("Ask HN: Who is hiring?"):
            thread = hit
            break
    if not thread: return []

    posts = get_json(f"{API}/items/{thread['objectID']}").get("children", [])
    leads = []
    keywords = ["gtm", "sales", "growth", "founding ae", "outbound"]

    for p in posts:
        text = html.unescape(re.sub(r"<p>", "\n", p.get("text", "")))
        text = re.sub(r"<[^>]+>", "", text).strip()
        lines = text.split("\n")
        
        first_line = lines[0].lower()
        if any(kw in first_line for kw in keywords):
            parts = [x.strip() for x in lines[0].split("|")]
            company = parts[0] if parts else "Unknown"
            role = parts[1] if len(parts) > 1 else "GTM Lead"
            
            # Extract domain from the text
            urls = re.findall(r'https?://(?:www\.)?([^/\s]+)', text)
            domain = urls[0] if urls else None
            
            if domain and verify_domain(domain):
                leads.append({"company": company, "role": role, "domain": domain})
                print(f"  ✅ Valid Domain: {company} ({domain})")
            else:
                print(f"  ❌ Skipped {company}: No valid domain found.")
    return leads

def generate_linkedin_targets(leads):
    print(f"\n💼 [2/3] Generating LinkedIn Target List...")
    with open(LINKEDIN_TARGETS, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Company", "Role", "LinkedIn Search URL"])
        for lead in leads:
            # Create a Google search URL specifically for LinkedIn founders
            search_query = f'site:linkedin.com/in "{lead["company"]}" founder'
            url = f"https://www.google.com/search?q={urllib.parse.quote(search_query)}"
            writer.writerow([lead["company"], lead["role"], url])
    print(f"  ✅ Saved {len(leads)} LinkedIn targets to {LINKEDIN_TARGETS}")
    print("  👉 Open this file and click the URLs to find the founders on LinkedIn.")

def send_emails(leads):
    print(f"\n📧 [3/3] Sending peak verified emails (Max: {DAILY_LIMIT})...")
    if not EMAIL or not PASS: return print("❌ Missing credentials")

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
        server.starttls()
        server.login(EMAIL, PASS)
    except Exception as e: return print(f"❌ Login failed: {e}")

    sent_emails = set()
    if os.path.exists(SENT_HISTORY):
        with open(SENT_HISTORY, 'r') as f: sent_emails = set(l.strip() for l in f)

    random.shuffle(leads)
    count = 0

    for lead in leads:
        if count >= DAILY_LIMIT: break
        
        # The "Peak Verified" trick: founder@ or hello@
        guessed_emails = [f"founder@{lead['domain']}", f"hello@{lead['domain']}", f"careers@{lead['domain']}"]
        
        for email in guessed_emails:
            if email in sent_emails: continue
            
            draft = f"Hey {lead['company']} team,\n\nSaw you're hiring a {lead['role']}. I'm a technical GTM engineer (Python/AI).\n\nI built a custom Python outbound engine that scrapes HN and finds signals. If you need someone to build your GTM system, I'd love to share the script or chat.\n\nBest,\nMayank"
            
            try:
                msg = MIMEMultipart()
                msg['From'] = EMAIL
                msg['To'] = email
                msg['Subject'] = f"Quick question for {lead['company']}"
                msg.attach(MIMEText(draft, 'plain'))
                
                server.send_message(msg)
                with open(SENT_HISTORY, 'a') as f: f.write(f'{email}\n')
                sent_emails.add(email)
                count += 1
                print(f"✅ Sent to {email} ({count}/{DAILY_LIMIT})")
                time.sleep(random.randint(45, 90))
                break # Move to next lead
            except Exception as e:
                print(f"❌ Failed to {email}: {e}")
                break
    server.quit()
    print("\n✅ Finished sending.")

if __name__ == "__main__":
    leads = scrape_peak_leads()
    if leads:
        generate_linkedin_targets(leads)
        send_emails(leads)
