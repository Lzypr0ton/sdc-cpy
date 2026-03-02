import streamlit as st
import pandas as pd
import os
from filter_interns import filter_interns_ui

def filtering_ui():
    """Handle the filtering functionality for both intern details and guide responses"""
    view_option = st.session_state.get('view_option', 'Internship Details')
    
    if view_option == 'Internship Details':
        st.header('Intern Details')
        try:
            if os.path.exists('Interns Data.csv'):
                excel_df = pd.read_csv('Interns Data.csv')
                # Clean columns to match previous logic
                excel_df.columns = [col.strip().lower() for col in excel_df.columns]
                # Optionally: apply any further cleaning if needed
                filter_interns_ui(excel_df)
            else:
                st.error("Interns Data.csv not found.")
        except Exception as e:
            st.error(f'Error processing internship details: {e}')
    else:
        st.header('Guide Responses')
        # Always load latest data from CSV
        if os.path.exists('responses.csv'):
            df = pd.read_csv('responses.csv')
            if not df.empty:
                from filter_interns import filter_interns_ui as filter_guide_ui
                filter_guide_ui(df)
            else:
                st.info('No requests submitted yet.')
        else:
            st.info('No requests submitted yet.') 