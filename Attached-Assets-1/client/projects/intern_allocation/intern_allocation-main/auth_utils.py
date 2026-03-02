import hashlib
import hmac
import json
import os
import streamlit as st

def hash_password(password):
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_credentials(username, password, credentials_file):
    """Verify user credentials"""
    try:
        if not os.path.exists(credentials_file):
            # Create default credentials if file doesn't exist
            default_credentials = {
                "hr_user": hash_password("hr_password")
            }
            with open(credentials_file, 'w') as f:
                json.dump(default_credentials, f)
            return username == "hr_user" and password == "hr_password"
        
        with open(credentials_file, 'r') as f:
            credentials = json.load(f)
        
        # Check if it's the new format with salt
        if "username" in credentials and "hashed_password" in credentials and "salt" in credentials:
            # New format with salt
            stored_username = credentials.get("username")
            stored_hash = credentials.get("hashed_password")
            salt = credentials.get("salt")
            
            if username == stored_username:
                # Hash the provided password with the stored salt
                salted_password = password + salt
                provided_hash = hashlib.sha256(salted_password.encode()).hexdigest()
                return hmac.compare_digest(provided_hash, stored_hash)
            return False
        else:
            # Old format without salt
            if username in credentials:
                return hmac.compare_digest(credentials[username], hash_password(password))
            return False
            
    except Exception as e:
        st.error(f"Error verifying credentials: {e}")
        return False

def save_credentials(credentials_file, username, password):
    """Save new credentials"""
    try:
        # Use the new format with salt for better security
        salt = os.urandom(16).hex()
        salted_password = password + salt
        hashed_password = hashlib.sha256(salted_password.encode()).hexdigest()
        
        credentials = {
            "username": username,
            "hashed_password": hashed_password,
            "salt": salt
        }
        
        with open(credentials_file, 'w') as f:
            json.dump(credentials, f, indent=2)
    except Exception as e:
        st.error(f"Error saving credentials: {e}")

def get_username():
    """Get current username from session state"""
    return st.session_state.get('current_user', 'Unknown') 