# 📄 AI-Powered Document Q&A System

A full-stack Retrieval-Augmented Generation (RAG) application that allows users to upload documents (PDF, DOCX, TXT) and ask questions about them. The system uses Google's Gemini API to generate accurate, context-aware answers based on the document content.

## 🚀 Features

* **Document Ingestion**: Supports uploading multiple file formats (.pdf, .docx, .txt).
* **Smart Chunking**: Automatically splits large documents into manageable text chunks for efficient processing.
* **AI-Powered Retrieval**: Uses keyword-based retrieval to find relevant sections of the document.
* **Generative Answers**: Integrates with Google's **Gemini 1.5 Flash** model to synthesize answers.
* **Dockerized Architecture**: Fully containerized Backend (FastAPI) and Frontend (Streamlit) for easy deployment.
* **Interactive UI**: A clean, chat-based interface built with Streamlit.

## 🛠️ Tech Stack

* **Backend**: Python, FastAPI
* **Frontend**: Streamlit
* **AI Model**: Google Gemini Pro / 1.5 Flash
* **Containerization**: Docker & Docker Compose
* **Libraries**: `google-generativeai`, `pypdf`, `python-docx`

## 📂 Project Structure

```bash
doc-qa-system/
├── backend/
│   ├── main.py          # FastAPI application & logic
│   └── Dockerfile       # Backend container setup
├── frontend/
│   ├── app.py           # Streamlit UI application
│   └── Dockerfile       # Frontend container setup
├── docker-compose.yml   # Orchestration for both services
├── .env                 # API Keys (Not included in repo)
├── .env.example         # Template for environment variables
└── README.md            # Project documentation

```

## ⚙️ Setup & Installation

1. Clone the Repository
```bash
git clone <your-repo-url>
cd doc-qa-system
```

2. Configure Environment Variables
Create a .env file in the root directory and add your Google Gemini API key. You can use .env.example as a reference.

File: .env
```bash
GEMINI_API_KEY="your_actual_api_key_here"
API_PORT=8000
UI_PORT=8501
```
3. Run with Docker
Build and start the application using Docker Compose.

```bash
docker-compose up --build
```

Once the application is running, access the services at:

- Frontend (UI): http://localhost:8501

- Backend (API Docs): http://localhost:8000/docs

## 📡 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Check if the API is running |
| `POST` | `/upload` | Upload a document for processing |
| `GET` | `/documents/{id}/status` | Check processing status |
| `GET` | `/documents/{id}/chunks` | Retrieve processed text chunks |
| `POST` | `/ask` | Ask a question (Returns answer + token usage) |
| `GET` | `/session/{id}` | Get conversation history |
| `GET` | `/session/{id}/export` | Export conversation as PDF |

## 🧪 Usage Guide
1. Open the Frontend at http://localhost:8501.

2. Expand the sidebar and upload a PDF, DOCX, or TXT file.

3. Wait for the "Processing Complete" notification.

4. Type your question in the chat box (e.g., "Summarize this document").

5. View the AI-generated answer and the source chunks used for the response.