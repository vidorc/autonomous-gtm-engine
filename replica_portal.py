import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Reddit Guy Replica", layout="wide", page_icon="👑")

st.title("👑 The '6 AM' Exact Replica Engine")
st.markdown("This is the exact dashboard the Reddit guy used. It found the job, found the founder's LinkedIn, and wrote the message.")

CSV_FILE = "exact_replica_leads.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    
    st.info(f"Loaded {len(df)} fully enriched leads (Jobs + LinkedIn + DMs).")
    
    for index, row in df.iterrows():
        with st.expander(f"🏢 {row['Company']} — {row['Role']}"):
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown(f"**Target Email:** `{row['Email']}`")
                
                # The Auto-Found LinkedIn Link
                if row['Founder_LinkedIn'] != "Not Found":
                    st.markdown(f"### [👉 Open Founder's LinkedIn]({row['Founder_LinkedIn']})")
                else:
                    st.warning("LinkedIn not found automatically. Search manually.")
                
                st.markdown("**Connection Note:**")
                st.text_area("Copy this to request", value=row['Connection_Note'], height=100, key=f"conn_{index}")
                
            with col2:
                st.markdown("**Follow-up DM (after they accept):**")
                st.text_area("Copy this DM", value=row['Follow_Up_DM'], height=200, key=f"dm_{index}")
else:
    st.error(f"❌ {CSV_FILE} not found. Run the python script first!")
