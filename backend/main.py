import uuid
import io
import os
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from pypdf import PdfReader
from docx import Document
import google.generativeai as genai
from fpdf import FPDF

app = FastAPI()

# --- 1. CONFIGURATION ---
api_key = os.getenv("GEMINI_API_KEY")
selected_model = "gemini-pro" 

if api_key:
    genai.configure(api_key=api_key)
    try:
        # Smart Model Selection
        available_models = []
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                available_models.append(m.name)
        
        # Prefer Flash, then Pro, then whatever is available
        flash = next((m for m in available_models if 'flash' in m), None)
        pro = next((m for m in available_models if 'pro' in m), None)
        
        selected_model = flash or pro or available_models[0] or "gemini-pro"
        # Clean model name if needed
        if selected_model.startswith("models/"):
            selected_model = selected_model.replace("models/", "")
            
        print(f"--- SELECTED MODEL: {selected_model} ---")
    except Exception as e:
        print(f"Model selection error: {e}")

# --- 2. STORAGE ---
document_store: Dict[str, Any] = {}
session_store: Dict[str, List[Dict[str, str]]] = {}

# --- 3. DATA MODELS ---
class QuestionRequest(BaseModel):
    session_id: str
    document_ids: List[str]
    question: str

# --- 4. HELPER FUNCTIONS ---
def parse_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        text += (page.extract_text() or "") + "\n"
    return text

def parse_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join([para.text for para in doc.paragraphs])

def chunk_text(text: str, chunk_size: int = 1000) -> List[Dict[str, Any]]:
    chunks = []
    start = 0
    chunk_id = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append({"chunk_id": chunk_id, "text": text[start:end]})
        chunk_id += 1
        start = end
    return chunks

async def process_document(doc_id: str, file_content: bytes, filename: str):
    try:
        text = ""
        if filename.lower().endswith(".pdf"): text = parse_pdf(file_content)
        elif filename.lower().endswith(".docx"): text = parse_docx(file_content)
        elif filename.lower().endswith(".txt"): text = file_content.decode("utf-8")
        
        chunks = chunk_text(text)
        document_store[doc_id]["status"] = "completed"
        document_store[doc_id]["chunks"] = chunks
        print(f"Doc {doc_id} processed. {len(chunks)} chunks.")
    except Exception as e:
        print(f"Error: {e}")
        document_store[doc_id]["status"] = "failed"

# --- 5. ENDPOINTS ---

@app.get("/health")
def health_check(): return {"status": "ok"}

@app.post("/upload", status_code=202)
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    doc_id = str(uuid.uuid4())
    content = await file.read()
    document_store[doc_id] = {"filename": file.filename, "status": "processing", "chunks": []}
    background_tasks.add_task(process_document, doc_id, content, file.filename)
    return {"document_id": doc_id, "filename": file.filename, "message": "Document accepted for processing."}

@app.get("/documents/{document_id}/status")
def get_status(document_id: str):
    doc = document_store.get(document_id)
    if not doc: raise HTTPException(404, "Document not found")
    return {"document_id": document_id, "status": doc["status"]}

@app.get("/documents/{document_id}/chunks")
def get_chunks(document_id: str):
    doc = document_store.get(document_id)
    if not doc: raise HTTPException(404, "Document not found")
    return {"document_id": document_id, "chunks": doc["chunks"]}

# --- CORE Q&A LOGIC ---
@app.post("/ask")
def ask_question(request: QuestionRequest):
    # 1. Retrieve Chunks
    all_chunks = []
    for doc_id in request.document_ids:
        if doc_id in document_store and document_store[doc_id]["status"] == "completed":
            for chunk in document_store[doc_id]["chunks"]:
                c = chunk.copy()
                c["doc_id"] = doc_id
                all_chunks.append(c)
    
    if not all_chunks:
        return {"answer": "No processed documents found.", "source_chunks": [], "batch_size": 0}

    # 2. Keyword Search
    q_words = request.question.lower().split()
    relevant = []
    for chunk in all_chunks:
        score = sum(1 for w in q_words if w in chunk["text"].lower() and len(w)>3)
        if score > 0: relevant.append((score, chunk))
    relevant.sort(key=lambda x: x[0], reverse=True)
    top_chunks = [x[1] for x in relevant[:5]] or all_chunks[:3]

    # 3. Prompt Construction
    context = "\n".join([f"CHUNK {i}: {c['text']}" for i, c in enumerate(top_chunks)])
    prompt = f"Context:\n{context}\n\nQuestion: {request.question}\nAnswer based only on context."

    # 4. Call AI & Track Tokens (Requirement 9)
    answer_text = "Error generating answer"
    tokens_used = {"prompt_tokens": 0, "candidates_tokens": 0, "total_tokens": 0}
    
    try:
        model = genai.GenerativeModel(selected_model)
        response = model.generate_content(prompt)
        answer_text = response.text
        
        # Attempt to get token usage (if supported by library version)
        if hasattr(response, "usage_metadata"):
            tokens_used = {
                "prompt_tokens": response.usage_metadata.prompt_token_count,
                "candidates_tokens": response.usage_metadata.candidates_token_count,
                "total_tokens": response.usage_metadata.total_token_count
            }
        else:
             # Fallback estimation if metadata is missing
            tokens_used = {
                "prompt_tokens": len(prompt) // 4,
                "candidates_tokens": len(answer_text) // 4,
                "total_tokens": (len(prompt) + len(answer_text)) // 4
            }
            
    except Exception as e:
        answer_text = f"AI Error: {str(e)}"

    # 5. Save History
    if request.session_id not in session_store: session_store[request.session_id] = []
    session_store[request.session_id].append({"role": "user", "content": request.question})
    session_store[request.session_id].append({"role": "assistant", "content": answer_text})

    return {
        "answer": answer_text,
        "session_id": request.session_id,
        "source_chunks": top_chunks,
        "batch_size": 1,
        "tokens_used": tokens_used # Added for Req 9
    }

# --- NEW: HISTORY ENDPOINT (Requirement 8) ---
@app.get("/session/{session_id}")
def get_session_history(session_id: str):
    history = session_store.get(session_id, [])
    return {"session_id": session_id, "history": history}

# --- NEW: EXPORT PDF ENDPOINT (Requirement 10) ---
@app.get("/session/{session_id}/export")
def export_session_pdf(session_id: str):
    history = session_store.get(session_id, [])
    if not history:
        raise HTTPException(404, "Session not found or empty")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    pdf.cell(200, 10, txt=f"Conversation History: {session_id}", ln=True, align='C')
    pdf.ln(10)

    for msg in history:
        role = "User" if msg["role"] == "user" else "AI"
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(200, 10, txt=f"{role}:", ln=True)
        pdf.set_font("Arial", size=12)
        # Multi_cell handles text wrapping
        # encoding latin-1 replaces unsupported chars with '?' to prevent crashes
        safe_text = msg["content"].encode('latin-1', 'replace').decode('latin-1')
        pdf.multi_cell(0, 10, txt=safe_text)
        pdf.ln(5)

    # Return as a downloadable file
    pdf_bytes = pdf.output(dest='S').encode('latin-1')
    return StreamingResponse(
        io.BytesIO(pdf_bytes), 
        media_type="application/pdf", 
        headers={"Content-Disposition": f"attachment; filename=session_{session_id}.pdf"}
    )