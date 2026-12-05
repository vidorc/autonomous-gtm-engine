import requests, json
from bs4 import BeautifulSoup
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_ollama import OllamaLLM

class State(TypedDict):
    company: str; website: str; text: str; founder: str; draft: str

llm = OllamaLLM(model="llama3.2:1b", temperature=0.7)

def scrape(state: State):
    try:
        r = requests.get(state['website'], headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
        soup = BeautifulSoup(r.text, 'html.parser')
        return {"text": " ".join([p.text for p in soup.find_all('p')])[:2000]}
    except: return {"text": "Failed to scrape."}

def find_founder(state: State):
    from ddgs import DDGS
    try:
        res = DDGS().text(f'site:linkedin.com/in "{state["company"]}" founder', max_results=1)
        for r in res:
            name = r.get("title", "").split("-")[0].strip()
            if len(name.split()) >= 2: return {"founder": name.split()[0]}
    except: pass
    return {"founder": "there"}

def write_email(state: State):
    prompt = f"Write a 3-sentence cold email to {state['founder']} at {state['company']}. Context: {state['text']}. Value prop: I build custom Python/AI outbound engines. Keep it under 60 words."
    return {"draft": llm.invoke(prompt)}

workflow = StateGraph(State)
workflow.add_node("scrape", scrape); workflow.add_node("find", find_founder); workflow.add_node("write", write_email)
workflow.set_entry_point("scrape"); workflow.add_edge("scrape", "find"); workflow.add_edge("find", "write"); workflow.add_edge("write", END)
app = workflow.compile()

if __name__ == "__main__":
    res = app.invoke({"company": "Microcom", "website": "https://www.microcom.ca"})
    print(f"\n📧 Draft for {res['founder']}:\n{res['draft']}")
