import streamlit as st
from auth_utils import save_credentials

def credentials_ui():
    """Handle the credentials management functionality"""
    st.header('Change HR Credentials')
    st.info('Use the sidebar to change credentials.')
    
    # The actual credentials change functionality is handled in the sidebar
    # This module just provides the main area content 