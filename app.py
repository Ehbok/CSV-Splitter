import streamlit as st
import pandas as pd
import math
import os
from io import BytesIO
import zipfile

# Utility functions
def split_by_rows(df, rows_per_file):
    return [df.iloc[i:i+rows_per_file] for i in range(0, len(df), rows_per_file)]

def split_by_file_count(df, num_files):
    rows_per_file = math.ceil(len(df) / num_files)
    return split_by_rows(df, rows_per_file)

def save_splits_to_memory(splits, header_df, include_header, base_name):
    file_buffers = []
    for idx, chunk in enumerate(splits):
        file_name = f"{base_name}_part_{idx+1}.csv"
        full_chunk = pd.concat([header_df, chunk], ignore_index=True) if include_header else chunk
        buffer = BytesIO()
        full_chunk.to_csv(buffer, index=False, header=False)
        buffer.seek(0)
        file_buffers.append((file_name, buffer.read()))
    return file_buffers

def create_zip(file_buffers):
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zipf:
        for name, content in file_buffers:
            zipf.writestr(name, content)
    zip_buffer.seek(0)
    return zip_buffer

# --- Streamlit UI ---
st.set_page_config(page_title="CSV Splitter", layout="centered")
st.title("📄 CSV File Splitter")

uploaded_file = st.file_uploader("Upload your CSV file", type=["csv"])

if uploaded_file:
    df_raw = pd.read_csv(uploaded_file, header=None)
    total_rows = df_raw.shape[0]

    st.subheader("🔧 Header Configuration")
    header_rows = st.number_input("Number of header rows to preserve", min_value=0, max_value=total_rows, value=1)
    include_header = st.checkbox("Include header rows in each split file", value=True)

    header_df = df_raw.iloc[:header_rows]
    df = df_raw.iloc[header_rows:].reset_index(drop=True)

    st.subheader("📤 Splitting Options")
    mode = st.radio("Choose split method", ["Split by rows", "Split by number of files"])

    base_name = uploaded_file.name.replace(".csv", "")

    if mode == "Split by rows":
        rows_per_file = st.number_input("Rows per file", min_value=1, max_value=len(df), value=1000)
        if st.button("Split and Generate ZIP"):
            chunks = split_by_rows(df, rows_per_file)
            files = save_splits_to_memory(chunks, header_df, include_header, base_name)
            zip_file = create_zip(files)
            st.success(f"✅ {len(chunks)} files ready for download!")
            st.download_button("📥 Download ZIP", zip_file, file_name=f"{base_name}_splits.zip")
    else:
        num_files = st.number_input("Number of files", min_value=1, max_value=len(df), value=5)
        if st.button("Split and Generate ZIP"):
            chunks = split_by_file_count(df, num_files)
            files = save_splits_to_memory(chunks, header_df, include_header, base_name)
            zip_file = create_zip(files)
            st.success(f"✅ {len(chunks)} files ready for download!")
            st.download_button("📥 Download ZIP", zip_file, file_name=f"{base_name}_splits.zip")
