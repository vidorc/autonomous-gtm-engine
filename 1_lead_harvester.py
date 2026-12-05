import csv, html, json, re, time, urllib.request
API = "https://hn.algolia.com/api/v1"
def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gtm-scraper/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res: return json.load(res)
    except: return None
def main():
    data = get_json(f"{API}/search_by_date?tags=story,author_whoishiring&hitsPerPage=5")
    for hit in data.get("hits", []):
        if hit.get("title", "").startswith("Ask HN: Who is hiring?"):
            thread = hit; break
    posts = get_json(f"{API}/items/{thread['objectID']}").get("children", [])
    leads = []
    for p in posts:
        text = html.unescape(re.sub(r"<p>", "\n", p.get("text", "")))
        text = re.sub(r"<[^>]+>", "", text).strip()
        emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
        if emails:
            lines = text.split("\n")
            parts = [x.strip() for x in lines[0].split("|")]
            leads.append({"company": parts[0] if parts else "Unknown", "role": parts[1] if len(parts)>1 else "Unknown", "email": emails[0]})
    with open("master_leads.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["company", "role", "email"]); w.writeheader(); w.writerows(leads)
    print(f"✅ Scraped {len(leads)} leads to master_leads.csv")
if __name__ == "__main__": main()
