import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="YC Command Center", layout="wide", page_icon="🚀")
st.title("🚀 YC Command Center")
st.markdown("High-intent YC companies that are actively hiring. Find the founder, copy the pitch, and send.")

CSV_FILE = "yc_leads.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    st.info(f"Showing {len(df)} YC companies actively hiring.")
    
    # Sidebar filters
    st.sidebar.header("Filters")
    batch_filter = st.sidebar.multiselect("Batch", df['Batch'].unique(), default=df['Batch'].unique())
    search = st.sidebar.text_input("Search Company")
    
    filtered_df = df[df['Batch'].isin(batch_filter)]
    if search:
        filtered_df = filtered_df[filtered_df['Company'].str.contains(search, case=False)]
        
    for index, row in filtered_df.iterrows():
        with st.expander(f"🏢 {row['Company']} — {row['Batch']}"):
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown(f"**Domain:** `{row['Domain']}`")
                st.markdown(f"**Likely Emails:** `{row['Emails']}`")
                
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
