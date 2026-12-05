import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="True Web Command Center", layout="wide", page_icon="🌐")
st.title("🌐 True Whole-Web Command Center")
st.markdown("Leads from YC, Wellfound, LinkedIn Posts, Twitter/X, and Reddit.")

CSV_FILE = "true_web_leads.csv"

if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
    
    st.sidebar.header("Filters")
    source_filter = st.sidebar.multiselect("Source", df['Source'].unique(), default=df['Source'].unique())
    
    filtered_df = df[df['Source'].isin(source_filter)]
    st.info(f"Showing {len(filtered_df)} leads from across the web.")
    
    for index, row in filtered_df.iterrows():
        with st.expander(f"🎯 {row['Company']} ({row['Source']})"):
            col1, col2 = st.columns([1, 2])
            with col1:
                if row['Domain'] != "N/A":
                    st.markdown(f"**Domain:** `{row['Domain']}`")
                    st.markdown(f"**Target Email:** `{row['Email']}`")
                
                st.markdown(f"**Context:** {row['Context']}")
                
                # Link to the original job board/social post
                st.markdown(
                    f'''
                    <a href="{row['Contact_Link']}" target="_blank">
                        <button style="background-color:#28a745; color:white; padding:10px 20px; border:none; border-radius:5px; cursor:pointer; font-weight:bold; width:100%;">
                            🔗 Open Original Post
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
