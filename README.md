# 🚀 Autonomous GTM Engineering Engine

A fully self-hosted, zero-cost alternative to Clay + Apollo + Instantly. 
Built with Python, LangGraph, Local LLMs (Llama 3.2), and Streamlit.

## What it does:
1. **Lead Harvesting:** Scrapes HackerNews "Who is Hiring?" threads for high-intent leads.
2. **AI Copilot:** Uses a LangGraph agent to scrape prospect websites, identify founders via DuckDuckGo, and write highly personalized cold emails using a local Llama 3.2 model.
3. **SMTP Blaster:** Sends emails safely with randomized delays, deduplicating against a sent history.
4. **CRM Dashboard:** A Streamlit UI to track pipeline status, sent emails, and AI drafts.

## Tech Stack:
*   **Language:** Python 3.14
*   **AI / Orchestration:** LangGraph, LangChain, Ollama
*   **Data / Scraping:** BeautifulSoup4, DuckDuckGo Search (DDGS), Algolia API
*   **UI:** Streamlit
*   **Infrastructure:** Self-hosted, pure Python SMTP (no paid APIs)

## Setup:
1. Clone the repo.
2. Create a virtual environment: `python -m venv .venv && source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Add your SMTP credentials to `.env`.
5. Run the engine: `./5_master_engine.sh`
6. View the CRM: `streamlit run 4_crm_dashboard.py`

## Cost: $0/mo (vs $500/mo for traditional SaaS stacks)
