import time
from grobid_client.grobid_client import GrobidClient
from bs4 import BeautifulSoup

# CONFIGURATION
# Connect to your local Docker instance (Port 8070)
GROBID_SERVER = "http://localhost:8070" 
CLIENT = GrobidClient(config={"grobid_server": GROBID_SERVER, "batch_size": 1000})

def parse_scientific_paper(pdf_path):
    """
    Sends a PDF to the local GROBID server and returns 
    clean, segmented text (Introduction, Body, Conclusion).
    """
    print(f"Processing: {pdf_path}...")
    
    # 1. Send to GROBID (Service: processFulltextDocument)
    # This returns a TEI-XML file (The gold standard for science)
    status, result = CLIENT.process_pdf(
        "processFulltextDocument",
        pdf_path,
        generateIDs=True,
        consolidate_header=True,
        consolidate_citations=False
    )
    
    if status != 200:
        return f"Error: Server returned {status}"

    # 2. Parse the XML to extract the "Meat" (Body Text)
    # We skip the metadata for now and grab the raw content
    soup = BeautifulSoup(result, 'xml')
    
    # Extract the Abstract
    abstract = soup.find('abstract').get_text(separator=' ', strip=True) if soup.find('abstract') else "No Abstract"
    
    # Extract Body Paragraphs (divs in TEI format)
    body_text = []
    for div in soup.find('body').find_all('div'):
        # Get the Section Title (e.g., "Methodology")
        head = div.find('head')
        title = head.get_text(strip=True) if head else "Untitled Section"
        
        # Get the Paragraphs
        paras = [p.get_text(strip=True) for p in div.find_all('p')]
        if paras:
            body_text.append(f"### {title}\n" + "\n".join(paras))

    return {
        "abstract": abstract,
        "full_text": "\n\n".join(body_text)
    }

# --- EXECUTION ---
if __name__ == "__main__":
    # Ensure your Docker container is running first!
    try:
        # Replace with a real PDF path on your machine
        paper_data = parse_scientific_paper("/pdfs/GPR Model.pdf")
        
        print("\n--- EXTRACTION SUCCESS ---")
        print(f"Abstract Preview: {paper_data['abstract'][:200]}...")
        print(f"Body Sections Found: {paper_data['full_text'].count('###')}")
        
        # NEXT STEP: Send 'paper_data' to Claude for parameter extraction
        
    except Exception as e:
        print(f"Failed to connect. Is Docker running? Error: {e}")