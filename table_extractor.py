import json
import os
from docling.document_converter import DocumentConverter
from litellm import completion  # <--- The Universal Adapter

print("Loading Table Extractor Model...")
converter = DocumentConverter()

def extract_data_from_tables(pdf_path, api_key=None, use_local=False):
    """
    Routes the extraction task to either:
    1. Claude 3.5 Sonnet (Cloud/Paid) - High Precision
    2. Llama 3 (Local/Free) - POC/Testing
    """
    
    # 1. Model Selector
    if use_local:
        model_name = "ollama/llama3"
        print(f"   🧠 Using Local Brain: {model_name}")
    else:
        model_name = "anthropic/claude-3-5-sonnet"
        if not api_key:
            return [{"error": "API Key Missing for Cloud Model"}]
        os.environ["ANTHROPIC_API_KEY"] = api_key

    # 2. Heavy Local Compute (Docling) - Finds the tables
    # This always runs locally regardless of the LLM chosen
    result = converter.convert(pdf_path)
    doc = result.document
    
    extracted_rows = []

    # 3. Loop through found tables
    for i, table in enumerate(doc.tables):
        table_md = table.export_to_markdown()
        
        # Skip noise
        if len(table_md) < 50: continue

        try:
            # 4. The Universal Call (Works for both Claude and Ollama)
            response = completion(
                model=model_name,
                api_base="http://localhost:11434" if use_local else None,
                messages=[{
                    "role": "user",
                    "content": f"""
                    You are a Data Engineer. Convert this Scientific Markdown Table into a JSON Array.
                    
                    RULES:
                    1. Extract numerical data relative to the headers.
                    2. Return ONLY valid JSON. Do not write "Here is the JSON".
                    3. If the table is not data-rich, return "NULL".

                    TABLE DATA:
                    {table_md}
                    """
                }]
            )
            
            # 5. Parse Response
            output = response.choices[0].message.content.strip()
            
            if "NULL" not in output:
                # Sanitize Llama 3 output (it sometimes adds text before the JSON)
                if "```json" in output:
                    output = output.split("```json")[1].split("```")[0]
                elif "```" in output:
                    output = output.split("```")[1].split("```")[0]
                
                data = json.loads(output)
                
                # Tag the source
                for row in data:
                    row['source_model'] = "Llama-3-Local" if use_local else "Claude-3.5"
                    extracted_rows.append(row)
                    
        except Exception as e:
            print(f"   ⚠️ Error parsing table {i}: {e}")

    return extracted_rows
