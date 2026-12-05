import streamlit as st
import pandas as pd
import os
import subprocess
import time

st.set_page_config(page_title="LinkedIn Safety Portal", layout="wide", page_icon="🛡️")
st.title("🛡️ LinkedIn Outreach Safety Portal")
st.markdown("Review every connection request before it is sent.")

CSV_FILE = "peak_leads.csv"
DAILY_LIMIT = 10

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    
    # Filter for leads where we successfully found the direct link
    df = df[(df['Direct_LinkedIn'] != "Not Found") & (df['Direct_LinkedIn'].str.contains('linkedin.com/in/', na=False))]
    
    st.info(f"Loaded {len(df)} leads with verified LinkedIn profiles. Daily limit: {DAILY_LIMIT}")
    
    if 'approved_count' not in st.session_state:
        st.session_state.approved_count = 0
        
    if 'sent' not in st.session_state:
        st.session_state.sent = set()
        
    for index, row in df.iterrows():
        if st.session_state.approved_count >= DAILY_LIMIT:
            st.warning("🛑 Daily limit reached. Come back tomorrow.")
            break
            
        with st.expander(f"🎯 {row['Company']} — {row['Context']}"):
            col1, col2 = st.columns([1, 1])
            with col1:
                st.markdown(f"**Domain:** `{row['Domain']}`")
                
                # Extract the profile slug
                if "linkedin.com/in/" in row['Direct_LinkedIn']:
                    slug = row['Direct_LinkedIn'].split("linkedin.com/in/")[1].strip("/")
                    st.markdown(f"**Profile Slug:** `{slug}`")
                    st.markdown(f"[Open Profile]({row['Direct_LinkedIn']})")
                else:
                    slug = "N/A"
                    
            with col2:
                if slug != "N/A" and slug not in st.session_state.sent:
                    if st.button(f"✅ Approve & Connect", key=f"btn_{index}"):
                        # Run the linkedin-cli command
                        cmd = f"linkedin-cli connect {slug}"
                        try:
                            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                            if "success" in result.stdout.lower() or "request sent" in result.stdout.lower():
                                st.success(f"Connection request sent!")
                                st.session_state.sent.add(slug)
                                st.session_state.approved_count += 1
                                time.sleep(2)
                                st.rerun()
                            else:
                                st.error(f"Failed: {result.stderr or result.stdout}")
                        except Exception as e:
                            st.error(f"Error: {e}")
                elif slug in st.session_state.sent:
                    st.success("✅ Already sent today.")
else:
    st.error("peak_leads.csv not found. Run your harvester first.")
