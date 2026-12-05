import pandas as pd
import urllib.parse

# We combine the YC/Funded startups I just found with your HN leads
target_companies = [
    {"company": "Nango", "role": "Founding GTM Engineer", "context": "700+ paying customers, need lead scoring/enrichment."},
    {"company": "Prox", "role": "Founding GTM Engineer", "context": "Building outbound for manufacturers, uses Claude Code."},
    {"company": "Sim", "role": "Founding GTM Engineer", "context": "Architecting entire GTM/RevOps from scratch."},
    {"company": "Lightsprint", "role": "Product Marketing / GTM Engineer", "context": "Shipping growth experiments in code."},
    {"company": "Rovi Health", "role": "Founding GTM Engineer", "context": "Building outbound sales machine from ground up."},
    {"company": "Reason Machines", "role": "GTM Engineer", "context": "Programmatic video and algorithm-driven growth on X/Reddit."},
    {"company": "Lamatic.ai", "role": "Founding GTM Engineer", "context": "Building AI agents for lead research."},
    {"company": "SalesMonk.ai", "role": "Fractional Lead GTM Engineer", "context": "Contract role building outbound into enterprise."},
    {"company": "Inferact", "role": "GTM Engineer", "context": "Building commercial operating system."},
    {"company": "Signadot", "role": "Marketing Ops / GTM Engineer", "context": "Automated systems and agent-based workflows."}
]

leads = []

for item in target_companies:
    company = item['company']
    role = item['role']
    context = item['context']
    
    # 1. Generate the 1-Click Google Dork to find the founder
    query = urllib.parse.quote(f'site:linkedin.com/in "{company}" founder OR CEO OR "Head of GTM"')
    google_url = f"https://www.google.com/search?q={query}"
    
    # 2. The short Connection Note (under 300 chars)
    conn_note = f"Hey [Name], saw {company} is hiring a {role}. I'm a technical GTM engineer (Python/AI) building outbound systems. Would love to connect."
    
    # 3. The Follow-up DM (sent after they accept)
    follow_up = f"""Hey [Name],

Thanks for connecting. I saw {company} is scaling up and looking for a {role}. 

I noticed {context} I'm a technical GTM engineer with a background in Python and local LLMs. I actually built my own autonomous outbound engine that scrapes signals and writes personalized emails. 

If you still need help building or scaling your outbound system (fractional/contract), I'd love to share my GitHub repo or chat for 5 minutes.

Best,
Mayank"""
    
    leads.append({
        "Company": company,
        "Role": role,
        "LinkedIn_Search_URL": google_url,
        "Connection_Note": conn_note,
        "Follow_Up_DM": follow_up
    })

df = pd.DataFrame(leads)
df.to_csv("linkedin_sniper_hitlist.csv", index=False)
print(f"✅ Generated {len(df)} high-intent LinkedIn targets.")
print("📁 Saved to linkedin_sniper_hitlist.csv")
