# backend/api.py

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv 
import uvicorn
# Import the updated matcher with the new function signature
from matcher import run_match 
from typing import BinaryIO, Dict

# === 1. LOAD ENVIRONMENT VARIABLES ===
load_dotenv() 

# --- 2. FastAPI App Setup ---
app = FastAPI(title="Invoice Matcher API")

# Configure CORS (Allows all origins for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. API Endpoint ---
@app.post("/match")
async def process_documents(
    invoice_file: UploadFile = File(..., description="The Invoice document (PDF)"),
    po_file: UploadFile = File(..., description="The Purchase Order document (PDF)")
):
    """
    Accepts an Invoice and a Purchase Order, extracts data using the LLM with Vision (OCR).
    """
    
    # Read file contents and capture the MIME type (e.g., 'application/pdf')
    invoice_content = await invoice_file.read()
    po_content = await po_file.read()
    
    # Pass the content bytes and the MIME type to the matching function
    try:
        result = run_match(
            invoice_content, 
            po_content,
            invoice_mime_type=invoice_file.content_type, 
            po_mime_type=po_file.content_type
        )
        return result
    except Exception as e:
        # Catch internal processing errors
        print(f"Server Error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Processing Failed: {str(e)}")

# --- 4. Run Command (Optional, if running via 'python api.py') ---
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)