import streamlit as st
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors
import numpy as np
import os

def update_internship_data(df, intern_name, guide_name, guide_shop, intern_data=None):
    """
    Update internship details when an intern is assigned:
    1. Change status from 'yet to join' to 'joined' (if intern exists)
    2. Add new intern record to CSV (if intern doesn't exist)
    3. Add guide name and shop to the intern's record
    4. Reduce guide's required interns count by 1
    """
    try:
        # Check if intern exists in the DataFrame
        intern_mask = df['full name'].str.lower().str.strip() == intern_name.lower().strip()
        
        if intern_mask.any():
            # Intern exists - update existing record
            df.loc[intern_mask, 'current status'] = 'joined'
            df.loc[intern_mask, 'guide name'] = guide_name
            df.loc[intern_mask, 'shop'] = guide_shop
            # Save back to CSV
            df.to_csv('Interns Data.csv', index=False)
            st.success(f"✅ Updated internship details for {intern_name}")
        else:
            # Intern doesn't exist - add new record
            if intern_data is not None:
                # Create new intern record
                new_intern_record = {
                    'full name': intern_name,
                    'current status': 'joined',
                    'guide name': guide_name,
                    'shop': guide_shop,
                    '10th percentage': intern_data.get('10th percentage', ''),
                    '12th percentage': intern_data.get('12th percentage', ''),
                    'bachelor degree type': intern_data.get('degree', ''),
                    'bachelor stream': intern_data.get('stream', ''),
                    'bachelor percentage': intern_data.get('degree percentage', ''),
                    'requested by': guide_name,  # Set requested by as the assigned guide
                    'date of joining': pd.Timestamp.now().strftime('%Y-%m-%d')  # Add current date
                }
                
                # Add the new record to the DataFrame
                df = pd.concat([df, pd.DataFrame([new_intern_record])], ignore_index=True)
                
                # Save back to CSV
                df.to_csv('Interns Data.csv', index=False)
                st.success(f"✅ Added new intern '{intern_name}' to Interns Data.csv and assigned to {guide_name}")
            else:
                st.warning(f"⚠️ Could not find intern '{intern_name}' in internship details and no new data provided")
                return
        
        # Update guide requests (reduce required interns by 1)
        csv_file = 'responses.csv'
        if os.path.exists(csv_file):
            guide_df = pd.read_csv(csv_file)
            guide_mask = (guide_df['Guide Name'].str.lower().str.strip() == guide_name.lower().strip()) & \
                        (guide_df['Shop'].str.lower().str.strip() == guide_shop.lower().strip())
            if guide_mask.any():
                current_count = guide_df.loc[guide_mask, 'Number of Interns'].iloc[0]
                if current_count > 0:
                    new_count = current_count - 1
                    guide_df.loc[guide_mask, 'Number of Interns'] = new_count
                    # Save the updated guide requests
                    guide_df.to_csv(csv_file, index=False)
                    st.success(f"✅ Reduced required interns for {guide_name} from {current_count} to {new_count}")
                    
                    # If count reaches 0, show a special message
                    if new_count == 0:
                        st.info(f"🎉 Guide {guide_name} has completed their intern requirements!")
                else:
                    st.warning(f"⚠️ Guide {guide_name} already has 0 interns required")
            else:
                st.warning(f"⚠️ Could not find guide '{guide_name}' in guide requests")
        else:
            st.error(f"❌ Guide responses file not found: {csv_file}")
    except Exception as e:
        st.error(f"❌ Error updating data: {str(e)}")
        st.error(f"❌ Please check file permissions and ensure files are not open in other applications.")

def allocate_interns_ui(historical_df, guide_requests_df):
    yet_to_join_df = historical_df[historical_df['current status'].str.lower() == 'yet to join']
    autofill_data = None
    selected_index = None
    autofill = False
    
    # Filter guides to only show those with interns needed > 0
    active_guide_requests = guide_requests_df[guide_requests_df['Number of Interns'] > 0].copy()
    
    # Show allocation summary
    st.subheader("📊 Allocation Summary")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Interns Yet to Join", len(yet_to_join_df))
    with col2:
        active_guides = len(active_guide_requests) if not active_guide_requests.empty else 0
        st.metric("Guides Needing Interns", active_guides)
    with col3:
        total_needed = active_guide_requests['Number of Interns'].sum() if not active_guide_requests.empty else 0
        st.metric("Total Interns Needed", total_needed)
    
    st.divider()

    if not st.session_state.assigning:
        if st.session_state.intern_assigned:
            st.success(f"🎉 Intern '{st.session_state.intern_assigned}' assigned successfully!")
            if st.button("➕ Add Another Intern"):
                for key in ["assigning", "intern_data", "top_matches", "intern_assigned", "predicted_guide", "predicted_shop"]:
                    st.session_state[key] = None if key != "assigning" else False
                st.rerun()
        else:
            left_col, right_col = st.columns([1, 2])
            with left_col:
                st.subheader("✍️ Enter New Intern Details")
                # Use session state for autofill
                if 'intern_form' not in st.session_state:
                    st.session_state['intern_form'] = {
                        'name': '', 'per12': '', 'stream': '', 'per10': '', 'degree': '', 'perdeg': ''
                    }
                form = st.session_state['intern_form']
                name = st.text_input("Intern Name", value=form['name'], key='intern_name')
                per10 = st.text_input("10th Percentage", value=form['per10'], key='intern_per10')
                per12 = st.text_input("12th Percentage", value=form['per12'], key='intern_per12')
                degree = st.text_input("Degree", value=form['degree'], key='intern_degree')
                stream = st.text_input("Stream", value=form['stream'], key='intern_stream')
                perdeg = st.text_input("Degree Percentage", value=form['perdeg'], key='intern_perdeg')
                # Update session state on change
                st.session_state['intern_form'] = {
                    'name': name, 'per12': per12, 'stream': stream, 'per10': per10, 'degree': degree, 'perdeg': perdeg
                }
                # Find Matching Past Interns & Allocate button
                if st.button("🔍 Find Matching Past Interns & Allocate"):
                    eligible_df = historical_df[historical_df['current status'].str.lower() != 'yet to join'].copy()
                    feature_cols = ['10th percentage', '12th percentage', 'bachelor degree type', 'bachelor stream', 'bachelor percentage']
                    eligible_features = eligible_df[feature_cols].fillna('')
                    eligible_features_str = eligible_features.astype(str).agg(' '.join, axis=1)
                    new_intern_features = f"{per10} {per12} {degree} {stream} {perdeg}"
                    tfidf = TfidfVectorizer()
                    tfidf_matrix = tfidf.fit_transform(eligible_features_str)
                    new_vec = tfidf.transform([new_intern_features])
                    knn = NearestNeighbors(n_neighbors=5, metric='cosine')
                    knn.fit(tfidf_matrix)
                    distances, indices = knn.kneighbors(new_vec)
                    nearest = eligible_df.iloc[indices[0]]
                    predicted_guide = nearest['requested by'].mode().iloc[0] if not nearest['requested by'].isnull().all() else 'N/A'
                    predicted_shop = nearest['shop'].mode().iloc[0] if not nearest['shop'].isnull().all() else 'N/A'
                    similarities = 1 - distances[0]
                    nearest = nearest.copy()
                    nearest['cosine_similarity'] = similarities
                    st.session_state.top_matches = nearest.assign(cosine_similarity=similarities)
                    st.session_state.intern_data = {
                        "name": name,
                        "10th percentage": per10,
                        "12th percentage": per12,
                        "degree": degree,
                        "stream": stream,
                        "degree percentage": perdeg
                    }
                    st.session_state.predicted_guide = predicted_guide
                    st.session_state.predicted_shop = predicted_shop
                    st.session_state.assigning = True
                    st.rerun()
            with right_col:
                st.subheader("Interns Yet to Join")
                if not yet_to_join_df.empty:
                    st.dataframe(yet_to_join_df, use_container_width=True)
                    index_options = list(yet_to_join_df.index)
                    selected_index = st.selectbox('Select index to autofill intern details', index_options, format_func=lambda x: f"{x}", key='autofill_select')
                    if st.button('Autofill Intern Details', key='autofill_btn'):
                        row = yet_to_join_df.loc[selected_index]
                        st.session_state['intern_form'] = {
                            'name': row.get('full name', ''),
                            'per12': str(row.get('12th percentage', '')),
                            'stream': row.get('bachelor stream', ''),
                            'per10': str(row.get('10th percentage', '')),
                            'degree': row.get('bachelor degree type', ''),
                            'perdeg': str(row.get('bachelor percentage', ''))
                        }
                        # Store the original index for later use in allocation
                        st.session_state['selected_intern_index'] = selected_index
                        st.rerun()
    else:
        st.subheader("✅ Suggested Allocation")
        st.success(f"Predicted Guide: {st.session_state.get('predicted_guide', 'N/A')}")
        st.success(f"Predicted Shop: {st.session_state.get('predicted_shop', 'N/A')}")
        st.write("### 🔁 Top Matching Past Interns")
        st.dataframe(st.session_state.top_matches[["full name", "bachelor degree type", "bachelor stream", "shop", "cosine_similarity"]], use_container_width=True)
        st.write("### 📌 Guide Requests")
        
        # Check if there are any active guide requests
        if not active_guide_requests.empty:
            st.dataframe(active_guide_requests, use_container_width=True)
            
            guide_options = list(active_guide_requests.index)
            other_guide_label = 'Other Guide (not in requests)'
            
            selected_guide_idx = st.selectbox(
                "Select Guide Request",
                guide_options + [other_guide_label],
                format_func=lambda i: i if i == other_guide_label else f"{active_guide_requests.loc[i, 'Guide Name']} ({active_guide_requests.loc[i, 'Shop']}) - {active_guide_requests.loc[i, 'Number of Interns']} interns needed"
            )
            
            if selected_guide_idx == other_guide_label:
                manual_guide_name = st.text_input('Enter Guide Name (Other)')
                manual_guide_shop = st.text_input('Enter Shop (Other)')
            else:
                manual_guide_name = None
                manual_guide_shop = None
                
            if st.button("✅ Assign Intern") and (selected_guide_idx is not None):
                if selected_guide_idx == other_guide_label:
                    guide_name = manual_guide_name.strip()
                    guide_shop = manual_guide_shop.strip()
                    if not guide_name or not guide_shop:
                        st.error('Please enter both guide name and shop for Other Guide.')
                        st.stop()
                else:
                    guide_name = active_guide_requests.loc[selected_guide_idx, 'Guide Name']
                    guide_shop = active_guide_requests.loc[selected_guide_idx, 'Shop']
                    
                intern_name = st.session_state.intern_data['name']
                is_existing_intern = 'selected_intern_index' in st.session_state
                
                # Pass intern data if it's a new intern (not from autofill)
                intern_data_to_pass = None
                if not is_existing_intern:
                    intern_data_to_pass = st.session_state.intern_data
                
                update_internship_data(historical_df, intern_name, guide_name, guide_shop, intern_data_to_pass)
                st.session_state.assigning = False
                st.session_state.intern_assigned = intern_name.title()
                if is_existing_intern:
                    del st.session_state['selected_intern_index']
                st.rerun()
        else:
            st.warning("⚠️ No guides currently need interns! All guide requirements have been fulfilled.")
            st.info("💡 You can still add new guide requests using the 'Upload Requests File' option.")
            
            # Show all guide requests (including those with 0 interns) for reference
            if not guide_requests_df.empty:
                st.subheader("📋 All Guide Requests (Reference)")
                st.dataframe(guide_requests_df, use_container_width=True)
        
        if st.button("❌ Cancel Allocation"):
            st.session_state.assigning = False
            for key in ["intern_data", "top_matches", "intern_assigned", "predicted_guide", "predicted_shop", "selected_intern_index"]:
                st.session_state[key] = None
            st.rerun() 