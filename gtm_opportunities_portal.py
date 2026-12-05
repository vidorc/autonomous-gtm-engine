import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Daily GTM Opportunities", layout="wide", page_icon="🤝")

st.title("🤝 Daily GTM Opportunities Portal")
st.markdown("These are people actively looking for GTM help, hiring for GTM roles, or struggling with outbound.")

CSV_FILE = "daily_outreach_portal.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    
    st.info(f"You have {len(df)} warm opportunities to reach out to today.")
    
    for index, row in df.iterrows():
        with st.expander(f"🎯 {row['Company']} — {row['Context']}"):
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown(f"**Source:** {row['Source']}")
                st.markdown(f"**Target Email:** `{row['Email']}`")
                
                if row['LinkedIn'] != "Not Found":
                    st.markdown(f"### [👉 Open Profile]({row['LinkedIn']})")
                
            with col2:
                st.markdown("**The Pitch (Copy this):**")
                st.text_area("Pitch", value=row['Pitch'], height=150, key=f"pitch_{index}")
else:
    st.error("No leads found. Run 'python daily_gtm_hunt.py' first.")
