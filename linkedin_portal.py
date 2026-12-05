import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="LinkedIn Sniper", layout="wide", page_icon="🎯")

st.title("🎯 LinkedIn Sniper Portal")
st.markdown("Click the search link, add the Connection Note, and paste the Follow-up DM once they accept.")

CSV_FILE = "linkedin_sniper_hitlist.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    
    st.info(f"Loaded {len(df)} high-intent targets.")
    
    for index, row in df.iterrows():
        with st.expander(f"🏢 {row['Company']} — {row['Role']}", expanded=False):
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown("### Step 1: Find Founder")
                st.markdown(
                    f'''
                    <a href="{row['LinkedIn_Search_URL']}" target="_blank">
                        <button style="background-color:#0077B5; color:white; padding:10px 20px; border:none; border-radius:5px; cursor:pointer; font-weight:bold; width:100%;">
                            🔍 Open Google Search
                        </button>
                    </a>
                    ''', 
                    unsafe_allow_html=True
                )
                
                st.markdown("### Step 2: Connection Note")
                st.text_area("Copy this to the request", value=row['Connection_Note'], height=100, key=f"conn_{index}")
                
            with col2:
                st.markdown("### Step 3: Follow-up DM")
                st.markdown("*Paste this after they accept your request.*")
                st.text_area("DM Draft", value=row['Follow_Up_DM'], height=250, key=f"dm_{index}")
else:
    st.error(f"❌ {CSV_FILE} not found. Run the python script first!")
