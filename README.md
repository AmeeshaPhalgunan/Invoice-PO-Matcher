Invoice & PO Matching Tool (Gemini Vision/OCR)
This project is an automated, full-stack solution for matching data between an Invoice PDF and a Purchase Order (PO) PDF. It uses the robust Gemini 2.5 Flash model with Vision/OCR capabilities for highly reliable data extraction from unstructured documents.
The backend is built with FastAPI (Python), and the frontend is a lightweight HTML/JavaScript application for easy deployment and testing.

Running the Application
The application requires two components to run concurrently.

1. Start the FastAPI Backend (API & Matching Logic)
Open your terminal in the project root and run the API server. This server will handle the file processing and LLM calls.

python backend/api.py

Verification: The output should show the server running on http://0.0.0.0:8000 (or http://127.0.0.1:8000). Keep this terminal open and running.

2. Open the Frontend (User Interface)
The frontend is a static file that sends requests to the running backend.

Navigate to the frontend directory in your file explorer.

Right-click on index.html and select "Open with" → "Your Web Browser" (e.g., Chrome).

If you are using VS Code, right-click and choose "Open with Live Server" for the best experience.

3. Test
Upload an Invoice and a Purchase Order, and click "Run Matching" to see the final approval status and the side-by-side data comparison.
