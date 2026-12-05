# 🚀 Autonomous GTM Engine

A fully self-hosted, zero-cost technical Go-To-Market (GTM) pipeline. 

This project replaces expensive SaaS tools (Clay, Apollo, Instantly) with custom Python infrastructure. It handles the entire outbound lifecycle: **Intent Scraping → AI Agent Enrichment → Multi-channel Outreach → CRM Tracking.**

## 🧠 System Architecture

1. **`scrapers/` (The Data Engine):** Pulls high-intent leads from HackerNews, YC, RemoteOK, and TechCrunch funding RSS feeds. Includes DNS/MX record verification to eliminate bounces.
2. **`ai_copilot/` (The Brain):** A multi-agent LangGraph workflow. It scrapes the prospect's website, finds the founder's name, and drafts a highly personalized 3-sentence cold email using a local Llama 3.2 model (via Ollama).
3. **`outreach/` (The Execution Layer):** Pure Python SMTP blasters with randomized delays and deduplication logic to protect domain reputation. Includes CLI integration for LinkedIn connection requests.
4. **`crm/` (The Command Center):** A Streamlit dashboard to review leads, read AI drafts, track pipeline status (Sent, Replied, Dead), and 1-click search for founders on LinkedIn.

## 🛠️ Tech Stack
- **Languages:** Python 3.14
- **AI / Orchestration:** LangGraph, LangChain, Ollama (Llama 3.2)
- **Data Scraping:** BeautifulSoup4, DuckDuckGo Search (DDGS), Algolia API
- **UI:** Streamlit
- **Infrastructure:** Arch Linux, pure Python SMTP. 

## ⚡ The Moats
- **$0 Operating Cost:** Replaces a $500/mo SaaS stack.
- **Zero Data Lock-in:** Everything runs on local hardware.
- **Bypass API Limits:** Uses DuckDuckGo and free RSS/JSON endpoints instead of expensive enrichment APIs.

## 🚀 Quick Start
1. Clone the repo.
2. `python -m venv .venv && source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. Create a `.env` file with your `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD`.
5. Run the harvester: `python scrapers/peak_harvester.py`
6. Launch the CRM: `streamlit run crm/fixed_portal.py`
