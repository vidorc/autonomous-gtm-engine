import streamlit as st
import pandas as pd
import os
import subprocess
import time

st.set_page_config(page_title="Ultimate Outreach Hub", layout="wide", page_icon="🚀")
st.title("🚀 Ultimate Outreach Hub")
st.markdown("Find the founder on Google, paste their LinkedIn URL, and approve the connection.")

CSV_FILE = "peak_leads.csv"
DAILY_LIMIT = 20

if os.path.exists(CSV_FILE):
    # THE FIX: Read everything as a string, and don't convert empty spaces to NaN
    df = pd.read_csv(CSV_FILE, dtype=str, keep_default_na=False)
    
    st.info(f"Loaded {len(df)} high-intent leads. Daily limit: {DAILY_LIMIT}")
    
    if 'approved_count' not in st.session_state:
        st.session_state.approved_count = 0
        
    for index, row in df.iterrows():
        if st.session_state.approved_count >= DAILY_LIMIT:
            st.warning("🛑 Daily limit reached. Come back tomorrow.")
            break
            
        if row.get('Status') == "Sent":
            continue
            
        with st.expander(f"🎯 {row['Company']} — {row['Context'][:50]}"):
            col1, col2 = st.columns([1, 1.5])
            
            with col1:
                st.markdown(f"**Domain:** `{row['Domain']}`")
                
                # 1-Click Google Search
                st.markdown(
                    f'''
                    <a href="{row['LinkedIn_Search']}" target="_blank">
                        <button style="background-color:#4285F4; color:white; padding:10px 20px; border:none; border-radius:5px; cursor:pointer; font-weight:bold; width:100%;">
                            🔍 1. Search Founder on Google
                        </button>
                    </a>
                    ''', 
                    unsafe_allow_html=True
                )
                
                # Input to paste the URL
                pasted_url = st.text_input("2. Paste LinkedIn URL here:", value=row.get('Direct_LinkedIn', ""), key=f"url_{index}")
                
                # Save the URL to CSV ONLY if it changed
                if pasted_url != row.get('Direct_LinkedIn', ""):
                    df.at[index, 'Direct_LinkedIn'] = str(pasted_url)
                    df.to_csv(CSV_FILE, index=False)
                
            with col2:
                st.markdown("**Copy this Pitch (for after they accept):**")
                st.text_area("Pitch", value=row['Pitch'], height=150, key=f"pitch_{index}", disabled=True)
                
                # Approve Button
                if pasted_url and "linkedin.com/in/" in pasted_url:
                    slug = pasted_url.split("linkedin.com/in/")[1].split("?")[0].strip("/")
                    
                    if st.button(f"✅ 3. Send Connection Request to {slug}", key=f"btn_{index}", type="primary"):
                        cmd = f"linkedin-cli connect {slug}"
                        try:
                            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                            if "success" in result.stdout.lower() or "request sent" in result.stdout.lower() or "sent" in result.stdout.lower():
                                st.success(f"Request sent to {slug}!")
                                df.at[index, 'Status'] = "Sent"
                                df.to_csv(CSV_FILE, index=False)
                                st.session_state.approved_count += 1
                                time.sleep(2)
                                st.rerun()
                            else:
                                st.error(f"Failed: {result.stderr or result.stdout}")
                        except Exception as e:
                            st.error(f"Error: {e}")
else:
    st.error("peak_leads.csv not found.")
