import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="GTM Command Center", layout="wide", page_icon="🌐")
st.title("🌐 Unified GTM Command Center")
st.markdown("Startups, Agencies, and Hiring Signals — All in one place.")

CSV_FILE = "command_center_leads.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    
    # Filters
    st.sidebar.header("Filters")
    source_filter = st.sidebar.multiselect("Source", df['Source'].unique(), default=df['Source'].unique())
    search = st.sidebar.text_input("Search Company")
    
    filtered_df = df[df['Source'].isin(source_filter)]
    if search:
        filtered_df = filtered_df[filtered_df['Company'].str.contains(search, case=False)]
    
    st.info(f"Showing {len(filtered_df)} leads out of {len(df)} total.")
    
    for index, row in filtered_df.iterrows():
        with st.expander(f"🎯 {row['Company']} ({row['Source']}) — {row['Context']}"):
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown(f"**Domain:** `{row['Domain']}`")
                st.markdown(f"**Target Email:** `{row['Email']}`")
                
                # 1-Click LinkedIn Search
                st.markdown(
                    f'''
                    <a href="{row['LinkedIn_Search']}" target="_blank">
                        <button style="background-color:#0077B5; color:white; padding:10px 20px; border:none; border-radius:5px; cursor:pointer; font-weight:bold; width:100%;">
                            🔍 Find Founder on LinkedIn
                        </button>
                    </a>
                    ''', 
                    unsafe_allow_html=True
                )
            
            with col2:
                st.markdown("**Copy this Pitch:**")
                st.text_area("Pitch", value=row['Pitch'], height=150, key=f"pitch_{index}")
else:
    st.error("No data found. Run the Python script first.")
