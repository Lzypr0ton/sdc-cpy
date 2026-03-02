import streamlit as st
import pandas as pd
import os

def edit_records_ui():
    """Handle the edit records functionality for both intern details and guide responses"""
    st.header('Edit Records')
    
    # Select which file to edit
    file_to_edit = st.selectbox(
        'Select File to Edit',
        ['Internship Details', 'Guide Responses'],
        key='edit_file_select'
    )
    
    if file_to_edit == 'Internship Details':
        try:
            if os.path.exists('Interns Data.csv'):
                df = pd.read_csv('Interns Data.csv')
                df.columns = [col.strip().lower() for col in df.columns]
            else:
                df = pd.DataFrame()
                
            st.subheader('Internship Details - Edit Mode')
            st.sidebar.header("🔍 Filter for Editing")
            
            if 'full name' in df.columns:
                name_filter = st.sidebar.text_input('Filter by Name (partial match)', key='name_filter_edit')
                if name_filter:
                    df = df[df['full name'].str.contains(name_filter, case=False, na=False)]
                    
            # Editable grid
            edited_df = st.data_editor(df, use_container_width=True, num_rows="dynamic", key="edit_interns_grid")
            
            # Delete row by index
            del_idx = st.text_input('Enter index to delete row (leave blank to skip)', key='del_intern_idx')
            if del_idx and del_idx.isdigit() and int(del_idx) in df.index:
                if st.button('Delete Row', key='delete_intern_row'):
                    edited_df = edited_df.drop(int(del_idx))
                    st.success(f"Deleted row {del_idx} from Internship Details.")
                    
            # Save changes
            if st.button('Save Changes', key='save_intern_edits'):
                edited_df.to_csv('Interns Data.csv', index=False)
                st.success('Changes saved to Internship Details!')
                
        except Exception as e:
            st.error(f'Error editing internship details: {e}')
            
    else:
        try:
            if os.path.exists('responses.csv'):
                df = pd.read_csv('responses.csv')
            else:
                df = pd.DataFrame()
                
            st.subheader('Guide Responses - Edit Mode')
            st.sidebar.header("🔍 Filter for Editing")
            
            if 'Guide Name' in df.columns:
                name_filter = st.sidebar.text_input('Filter by Guide Name (partial match)', key='guide_name_filter_edit')
                if name_filter:
                    df = df[df['Guide Name'].str.contains(name_filter, case=False, na=False)]
                    
            # Editable grid
            edited_df = st.data_editor(df, use_container_width=True, num_rows="dynamic", key="edit_guides_grid")
            
            # Delete row by index
            del_idx = st.text_input('Enter index to delete row (leave blank to skip)', key='del_guide_idx')
            if del_idx and del_idx.isdigit() and int(del_idx) in df.index:
                if st.button('Delete Row', key='delete_guide_row'):
                    edited_df = edited_df.drop(int(del_idx))
                    st.success(f"Deleted row {del_idx} from Guide Responses.")
                    
            # Save changes
            if st.button('Save Changes', key='save_guide_edits'):
                edited_df.to_csv('responses.csv', index=False)
                st.success('Changes saved to Guide Responses!')
                
        except Exception as e:
            st.error(f'Error editing guide responses: {e}') 