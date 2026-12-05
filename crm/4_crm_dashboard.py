import streamlit as st
import pandas as pd
import os

st.title("📊 GTM CRM")
if not os.path.exists("master_leads.csv"): st.error("No data found."); st.stop()

df = pd.read_csv("master_leads.csv", on_bad_lines='skip')
sent = set()
if os.path.exists("sent_history.csv"):
    with open("sent_history.csv") as f: sent = set(l.strip() for l in f)

df['Status'] = df['email'].apply(lambda x: "Sent" if x in sent else "Pending")
st.dataframe(df, use_container_width=True)
