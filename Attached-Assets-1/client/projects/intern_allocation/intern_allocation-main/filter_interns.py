import streamlit as st
import pandas as pd

def filter_interns_ui(historical_df):
    st.sidebar.header("🔍 Filter Criteria")
    filter_conditions = {}

    for col in historical_df.columns:
        try:
            unique_values = historical_df[col].dropna().unique()
            selected = st.sidebar.multiselect(f"{col.title()}", sorted(unique_values))
            if selected:
                filter_conditions[col] = selected
        except Exception as e:
            st.warning(f"Skipping column '{col}' due to error: {e}")

    filtered_df = historical_df.copy()
    for col, values in filter_conditions.items():
        filtered_df = filtered_df[filtered_df[col].isin(values)]

    st.subheader(f"🌟 Filtered Interns: {len(filtered_df)} records :")
    st.dataframe(filtered_df, use_container_width=True)
    st.download_button("Download Filtered Data", filtered_df.to_csv(index=False), file_name="filtered_interns.csv") 