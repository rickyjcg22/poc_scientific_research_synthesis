import streamlit as st
import pandas as pd
import time
from parser import parse_scientific_paper        # The Text Engine (Docker)
from table_extractor import extract_data_from_tables  # The Data Engine (Claude)

# 1. Page Config
st.set_page_config(page_title="Research Synthesis AI", layout="wide")

# 2. Sidebar: Credentials & Config
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # The Toggle Switch
    mode = st.radio("Processing Engine", ["Local (Llama 3)", "Cloud (Claude 3.5)"])
    
    api_key = ""
    if mode == "Cloud (Claude 3.5)":
        api_key = st.text_input("Anthropic API Key", type="password")
    else:
        st.info("🟢 Using Local Resources (Free)")
        st.caption("Ensure Ollama is running: `ollama serve`")

    st.divider()
    st.code("curl http://localhost:8070/api/isalive")

# 3. Main Layout
st.title("🧬 Scientific Paper Synthesis Engine")
st.markdown("""
**Objective:** Transform unstructured PDF research papers into a structured database.
1.  **Text Analysis:** Extracts Abstract & Metadata (via GROBID).
2.  **Data Mining:** Extracts Experimental Parameters from Tables (via Claude).
""")

uploaded_files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)

# 4. The Processing Trigger
if uploaded_files and st.button("Start Synthesis"):
    
    # Validation: Only block if Cloud mode is selected BUT no key provided
    if mode == "Cloud (Claude 3.5)" and not api_key:
        st.error("⚠️ You selected Cloud Mode but didn't provide an API Key.")
        st.stop()
        
    # Pass the flag to the extractor
    use_local_flag = (mode == "Local (Llama 3)")
        
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Master list for the final Excel file
    master_dataset = []
    
    for i, pdf_file in enumerate(uploaded_files):
        status_text.write(f"Processing: **{pdf_file.name}**...")
        
        # Save temp file to disk (Required for local scripts)
        temp_path = f"temp_{pdf_file.name}"
        with open(temp_path, "wb") as f:
            f.write(pdf_file.getbuffer())
            
        try:
            # --- STEP A: Text Structure (Free/Local) ---
            status_text.write(f"📑 Reading Text Structure: {pdf_file.name}...")
            text_data = parse_scientific_paper(temp_path)
            
            # --- STEP B: Data Extraction (Paid/Cloud) ---
            status_text.write(f"💎 Extracting Data Points ({mode})...")
    
            table_data = extract_data_from_tables(
                temp_path, 
                api_key=api_key, 
                use_local=use_local_flag  # <--- PASS THE FLAG
            )
            
            # --- STEP C: The Merge Logic ---
            # If tables were found, attach the Abstract to every row
            if table_data:
                for row in table_data:
                    # Enrich the row with document-level metadata
                    row["Source_Filename"] = pdf_file.name
                    row["Abstract_Summary"] = text_data["abstract"][:300] + "..." # Truncate for Excel readability
                    master_dataset.append(row)
            else:
                # Fallback: If no tables found, still save the text data
                master_dataset.append({
                    "Source_Filename": pdf_file.name,
                    "Abstract_Summary": text_data["abstract"],
                    "Data_Extraction_Note": "No tabular data detected"
                })
                
        except Exception as e:
            st.error(f"Failed on {pdf_file.name}: {e}")
            
        # Update Progress
        progress_bar.progress((i + 1) / len(uploaded_files))

    # 5. Value Delivery (The Excel Download)
    status_text.success("✅ Processing Complete!")
    
    if master_dataset:
        df = pd.DataFrame(master_dataset)
        
        # Reorder columns to put Filename first (UX best practice)
        cols = ["Source_Filename"] + [c for c in df.columns if c != "Source_Filename"]
        df = df[cols]
        
        # Preview
        st.subheader("📊 Extracted Database")
        st.dataframe(df, use_container_width=True)
        
        # Download
        st.download_button(
            label="📥 Download Final Report (.csv)",
            data=df.to_csv(index=False).encode('utf-8'),
            file_name="research_synthesis_v1.csv",
            mime="text/csv"
        )
    else:
        st.warning("No data extracted. Check if the PDFs contain readable tables.")
