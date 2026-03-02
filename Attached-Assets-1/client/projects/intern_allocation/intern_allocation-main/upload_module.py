import streamlit as st
import pandas as pd
import os

def upload_ui():
    """Handle the bulk upload functionality for guide requests"""
    st.header('Upload Guide Requests File')
    uploaded_file = st.file_uploader('Upload CSV or Excel file with guide requests', type=['csv', 'xlsx'])
    
    if uploaded_file is not None:
        if uploaded_file.name.endswith('.csv'):
            upload_df = pd.read_csv(uploaded_file)
        else:
            upload_df = pd.read_excel(uploaded_file)
            
        required_cols = ['Guide Name', 'Personal No.', 'Shop', 'Number of Interns', 'Skills Required']
        matched_cols = {col: col for col in required_cols if col in upload_df.columns}
        
        for req in required_cols:
            if req not in matched_cols:
                for col in upload_df.columns:
                    if col.strip().lower() == req.strip().lower():
                        matched_cols[req] = col
                        break
                        
        if matched_cols:
            new_requests = upload_df[[matched_cols[c] for c in matched_cols]].copy()
            new_requests.columns = list(matched_cols.keys())
            
            if os.path.exists('responses.csv'):
                existing = pd.read_csv('responses.csv')
                combined = pd.concat([existing, new_requests], ignore_index=True)
            else:
                combined = new_requests
                
            combined.to_csv('responses.csv', index=False)
            st.success(f"Uploaded and added {len(new_requests)} guide requests!")
        else:
            st.error('No matching columns found in uploaded file.') 