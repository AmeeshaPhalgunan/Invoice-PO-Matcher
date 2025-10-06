# backend/matcher.py

import re
from typing import List
from pydantic import BaseModel, Field

# --- LLM and Pydantic Setup ---
from google import genai
from google.genai import types

# --- Pydantic Schema ---

class LineItem(BaseModel):
    """Schema for a single line item."""
    description: str = Field(description="The full product/service description.")
    quantity: float = Field(description="The quantity of the item.")
    unit_price: float = Field(description="The price per unit.")

class DocumentData(BaseModel):
    """Schema for the full extracted document data."""
    vendor_name: str = Field(description="The name of the vendor/supplier.")
    total_amount: float = Field(description="The grand total amount including VAT/Tax.")
    line_items: List[LineItem] = Field(description="A list of all line items extracted from the document.")


# Initialize the Gemini client
try:
    client = genai.Client()
except Exception as e:
    print(f"Warning: Gemini Client failed to initialize. Error: {e}")
    client = None


# --- Core Extraction Function (OCR/Vision Enabled) ---

def process_document_llm(file_content: bytes, mime_type: str, doc_type: str) -> dict:
    """
    Extracts data using the Gemini LLM by treating the file bytes as a multi-modal object, 
    allowing Gemini's built-in Vision (OCR) to handle the data extraction.
    """
    if client is None:
        return {'error': "Gemini client not initialized. Cannot run LLM extraction."}
    
    # 1. Prepare the Multi-Modal Input
    # This sends the visual data (the PDF itself) to Gemini for OCR analysis.
    pdf_part = types.Part.from_bytes(
        data=file_content,
        mime_type=mime_type 
    )

    # 2. Define the Prompt (Remains highly directive)
    prompt = f"""
    You are an expert procurement data extraction system. Analyze the following document, which is a {doc_type.upper()}. 
    You MUST extract the data strictly into the requested JSON schema. Use your Vision and OCR capabilities to read all fields, 
    especially the tables, which may be split across pages.

    **CRITICAL INSTRUCTIONS:**
    1. **Vendor Name:** Extract the name of the vendor or supplier.
    2. **Total Amount:** Be extremely careful: the document may list 'Subtotal' and 'Total.' You MUST extract the final TOTAL AMOUNT (which includes tax/VAT).
    3. **Line Items:** Extract ALL line items, ensuring the Description, Quantity, and Unit Price are correctly parsed as valid floating-point numbers.
    """
    
    try:
        # 3. Generate Content
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            # Pass the visual PDF object AND the prompt text
            contents=[pdf_part, prompt], 
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=DocumentData,
            ),
        )

        # 4. Validate and return
        extracted_data = DocumentData.model_validate_json(response.text)
        return extracted_data.model_dump() 

    except Exception as e:
        # Catch LLM Vision/OCR or JSON validation failures
        return {'error': f"LLM Vision/OCR Extraction Failed. Error: {e}"}


# --- Comparison Functions (Remain the same) ---

def normalize_text_for_comparison(text):
    """Clean text by aggressively removing all non-alphanumeric chars and spaces."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'(model|hs code)[:\s]*', '', text)
    return re.sub(r'[^a-z0-9]', '', text)


def compare_items(inv_items: List[dict], po_items: List[dict]):
    """Compares two lists of structured items for exact match (desc, qty, price)."""
    
    inv_set = set((normalize_text_for_comparison(item['description']), item['quantity'], item['unit_price']) for item in inv_items)
    po_set = set((normalize_text_for_comparison(item['description']), item['quantity'], item['unit_price']) for item in po_items)

    is_match = inv_set == po_set
    
    if is_match:
        return (True, "All items match ✔️")
    else:
        po_only = po_set - inv_set
        inv_only = inv_set - po_set
        
        detail_msg = []
        if po_only:
            detail_msg.append(f"{len(po_only)} item(s) found in PO but not fully matched in Invoice.")
        if inv_only:
            detail_msg.append(f"{len(inv_only)} item(s) found in Invoice but not fully matched in PO.")
            
        return (False, f"Item/Quantity/Price Mismatch Found ❌. {' '.join(detail_msg)}")


# --- Update run_match signature ---
def run_match(invoice_content: bytes, po_content: bytes, invoice_mime_type: str, po_mime_type: str):
    """Runs the full matching process using LLM-extracted data."""
    
    # CALLS ARE UPDATED TO INCLUDE MIME TYPE
    inv_data = process_document_llm(invoice_content, invoice_mime_type, 'invoice')
    po_data = process_document_llm(po_content, po_mime_type, 'po')

    if 'error' in inv_data or 'error' in po_data:
        return {"match": False, "status": "EXTRACTION_ERROR", "details": inv_data.get('error') or po_data.get('error')}

    results = {}
    is_match = True

    # 1. Vendor Match (Case-insensitive check)
    vendor_match = normalize_text_for_comparison(inv_data['vendor_name']) == normalize_text_for_comparison(po_data['vendor_name'])
    results['vendor_check'] = f"Vendor matches: {inv_data['vendor_name']} ✔️" if vendor_match else f"Vendor Mismatch: {inv_data['vendor_name']} vs {po_data['vendor_name']} ❌"
    if not vendor_match: is_match = False

    # 2. Total Amount Match (Tolerance: $0.01)
    total_match = abs(inv_data['total_amount'] - po_data['total_amount']) < 0.01
    results['total_check'] = f"Total amount matches: ${inv_data['total_amount']:,.2f} SAR ✔️" if total_match else f"Total Mismatch: ${inv_data['total_amount']:,.2f} SAR vs ${po_data['total_amount']:,.2f} SAR ❌"
    if not total_match: is_match = False

    # 3. Item Match
    items_match, item_message = compare_items(inv_data['line_items'], po_data['line_items'])
    results['items_check'] = item_message
    if not items_match: is_match = False

    # Final Status
    final_status = "APPROVED - No issues found! 🥳" if is_match else "MISMATCH - Review required! 🛑"
    
    return {
        "match": is_match,
        "status": final_status,
        "details": results,
        "extracted_invoice": inv_data,
        "extracted_po": po_data
    }