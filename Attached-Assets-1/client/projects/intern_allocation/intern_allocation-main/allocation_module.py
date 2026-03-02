import streamlit as st
import pandas as pd
import os
from allocate_interns import allocate_interns_ui

def allocation_ui():
    """Handle the intern allocation functionality"""
    st.header('Intern Allocation')
    try:
        if os.path.exists('Interns Data.csv'):
            historical_df = pd.read_csv('Interns Data.csv')
            historical_df.columns = [col.strip().lower() for col in historical_df.columns]
        else:
            historical_df = pd.DataFrame()
            
        if os.path.exists('responses.csv'):
            guide_requests_df = pd.read_csv('responses.csv')
        else:
            guide_requests_df = pd.DataFrame()
            
        allocate_interns_ui(historical_df, guide_requests_df)
    except Exception as e:
        st.error(f'Error in allocation: {e}') 