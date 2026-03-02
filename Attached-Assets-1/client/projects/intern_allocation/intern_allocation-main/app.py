import streamlit as st
import pandas as pd
import os
import json
# from preproccesed import preprocess_data
from filter_interns import filter_interns_ui
from allocate_interns import allocate_interns_ui
from auth_utils import verify_credentials, save_credentials, get_username
import base64
import streamlit.components.v1 as components

# Import the new modular components
from filtering_module import filtering_ui
from allocation_module import allocation_ui
from upload_module import upload_ui
from edit_records_module import edit_records_ui
from credentials_module import credentials_ui

RESPONSES_CSV = 'responses.csv'
CREDENTIALS_FILE = 'hr_credentials.json'
INTERN_CSV = 'Interns Data.csv'

# Load responses from CSV if exists
if os.path.exists(RESPONSES_CSV):
    responses_df = pd.read_csv(RESPONSES_CSV)
    responses = responses_df.to_dict('records')
else:
    responses = []

# Initialize session state for login, responses, and HR credentials
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'responses' not in st.session_state:
    st.session_state['responses'] = responses
if 'hr_menu' not in st.session_state:
    st.session_state['hr_menu'] = 'Filtering'
if 'view_option' not in st.session_state:
    st.session_state['view_option'] = 'Internship Details'
if 'assigning' not in st.session_state:
    st.session_state['assigning'] = False
if 'intern_assigned' not in st.session_state:
    st.session_state['intern_assigned'] = None
if 'intern_data' not in st.session_state:
    st.session_state['intern_data'] = None
if 'top_matches' not in st.session_state:
    st.session_state['top_matches'] = None

# Sidebar: HR Login
if not st.session_state['logged_in']:
    # Show logo above HR login
    logo_b64 = base64.b64encode(open("Tata_logo.png", "rb").read()).decode()
    st.sidebar.markdown(f'<div style="text-align:center; margin-bottom: 1.5rem;"><img src="data:image/png;base64,{logo_b64}" alt="Tata Logo" style="max-width: 120px; height: auto;"></div>', unsafe_allow_html=True)
    st.sidebar.title('HR Login')
    hr_username = st.sidebar.text_input('Username', key='login_username', autocomplete='off')
    hr_password = st.sidebar.text_input('Password', type='password', key='login_password', autocomplete='off')
    login_btn = st.sidebar.button('Login')
    if login_btn:
        if verify_credentials(hr_username, hr_password, CREDENTIALS_FILE):
            st.session_state['logged_in'] = True
            st.sidebar.success('Logged in as HR')
            st.rerun()
        else:
            st.sidebar.error('Invalid credentials')
else:
    st.sidebar.title('HR Menu')
    menu_options = ['🔍Filtering','✏️Edit Records','☑️Allocating','⬆️Upload Requests File','🔄Change Credentials','🔒Logout']
    st.session_state['hr_menu'] = st.sidebar.selectbox('Choose Option', menu_options, index=0)

    if st.session_state['hr_menu'] == '🔒Logout':
        st.session_state['logged_in'] = False
        st.session_state['hr_menu'] = '🔍Filtering'
        st.sidebar.info('Logged out')
        st.rerun()

    elif st.session_state['hr_menu'] == '✏️Edit Records':
        st.sidebar.info('Use the main area to edit records.')

    elif st.session_state['hr_menu'] == '🔄Change Credentials':
        st.sidebar.subheader('Change HR Credentials')
        new_user = st.sidebar.text_input('New Username', key='new_user', autocomplete='off')
        new_pass = st.sidebar.text_input('New Password', type='password', key='new_pass', autocomplete='off')
        change_btn = st.sidebar.button('Change Credentials')
        if change_btn:
            if new_user and new_pass:
                # Save credentials with hashed password
                save_credentials(CREDENTIALS_FILE, new_user, new_pass)
                st.sidebar.success('Credentials updated and saved!')
            else:
                st.sidebar.error('Please enter both username and password.')

    elif st.session_state['hr_menu'] == '🔍Filtering':
        view_option = st.sidebar.selectbox('Filtering Data', ['Internship Details', 'Guide Responses'], key='select_view')
        st.session_state['view_option'] = view_option

    elif st.session_state['hr_menu'] == '☑️Allocating':
        st.sidebar.info('Proceed with intern allocation in the main area.')

    elif st.session_state['hr_menu'] == '⬆️Upload Requests File':
        st.sidebar.info('Proceed with uploading in the main area.')

# Main Page
if not st.session_state['logged_in']:
    st.markdown('''
        <style>
        div[data-testid="stForm"] input[type="text"],
        div[data-testid="stForm"] textarea,
        div[data-testid="stForm"] input[type="number"] {
            background: transparent !important;
            border: 2px solid #90caf9 !important;
            border-radius: 8px !important;
            color: #fff !important;
        }
        </style>
    ''', unsafe_allow_html=True)
    st.title('Intern Request Form for Guides')
    with st.form('guide_request_form'):
        guide_name = st.text_input('Guide Name')
        personal_no = st.text_input('Personal No.')
        shop = st.text_input('Shop')
        num_interns = st.number_input('Number of Interns Required', min_value=1, step=1)
        skills = st.text_input('Skills Required')
        submit = st.form_submit_button('Submit Request')

        if submit:
            response = {
                'Guide Name': guide_name,
                'Personal No.': personal_no,
                'Shop': shop,
                'Number of Interns': num_interns,
                'Skills Required': skills
            }
            st.session_state['responses'].append(response)
            pd.DataFrame(st.session_state['responses']).to_csv(RESPONSES_CSV, index=False)
            st.success('Request submitted!')

else:
    st.title('Interns Allocation & Filtering System')
    menu = st.session_state['hr_menu']
    
    # All HR dashboard tasks below are NOT in a form
    with st.container():
        if menu == '🔍Filtering':
            filtering_ui()
        elif menu == '☑️Allocating':
            allocation_ui()
        elif menu == "⬆️Upload Requests File":
            upload_ui()
        elif menu == '🔄Change Credentials':
            credentials_ui()
        elif menu == '✏️Edit Records':
            edit_records_ui()

# Set dashboard background and sidebar color for all dashboards (guides and HR)
with open("dashboard.jpg", "rb") as img_file:
    img_base64 = base64.b64encode(img_file.read()).decode()
with open("dashboard_styles.css", "r") as css_file:
    css = css_file.read().replace("REPLACE_IMAGE_BASE64", img_base64)
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)