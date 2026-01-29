import streamlit as st
import requests
import time

# Connect to backend
API_URL = "http://api:8000"

st.set_page_config(page_title="Document QA Bot", layout="wide")
st.title("🤖 Document QA System")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "document_id" not in st.session_state:
    st.session_state.document_id = None
if "session_id" not in st.session_state:
    st.session_state.session_id = "user_session_v1"

# --- Sidebar ---
with st.sidebar:
    st.header("1. Upload Document")
    uploaded_file = st.file_uploader("Upload PDF, DOCX, or TXT", type=["pdf", "docx", "txt"])
    
    if uploaded_file and st.session_state.document_id is None:
        with st.spinner("Uploading..."):
            files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
            try:
                response = requests.post(f"{API_URL}/upload", files=files)
                if response.status_code == 202:
                    data = response.json()
                    st.session_state.document_id = data["document_id"]
                    st.success("Uploaded!")
                    
                    # Poll for completion
                    progress_bar = st.progress(0)
                    for i in range(10):
                        time.sleep(1)
                        status = requests.get(f"{API_URL}/documents/{data['document_id']}/status")
                        if status.status_code == 200 and status.json()["status"] == "completed":
                            progress_bar.progress(100)
                            st.success("Processing Complete!")
                            break
            except Exception as e:
                st.error(f"Error: {e}")

    # --- NEW: EXPORT BUTTON ---
    st.divider()
    st.header("3. Export Chat")
    if st.button("Download Conversation (PDF)"):
        try:
            res = requests.get(f"{API_URL}/session/{st.session_state.session_id}/export")
            if res.status_code == 200:
                st.download_button(
                    label="📄 Click to Save PDF",
                    data=res.content,
                    file_name="conversation_history.pdf",
                    mime="application/pdf"
                )
            else:
                st.warning("No history to export yet.")
        except Exception as e:
            st.error(f"Export Error: {e}")

# --- Chat Area ---
st.header("2. Chat with your Document")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        # Show tokens if saved in history
        if "tokens" in msg:
            st.caption(f"🪙 Tokens used: {msg['tokens'].get('total_tokens', 0)}")

if prompt := st.chat_input("Ask a question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"): st.markdown(prompt)

    with st.chat_message("assistant"):
        if not st.session_state.document_id:
            st.warning("Please upload a document first!")
        else:
            with st.spinner("Thinking..."):
                payload = {
                    "session_id": st.session_state.session_id,
                    "document_ids": [st.session_state.document_id],
                    "question": prompt
                }
                try:
                    res = requests.post(f"{API_URL}/ask", json=payload)
                    if res.status_code == 200:
                        data = res.json()
                        ans = data["answer"]
                        tokens = data.get("tokens_used", {})
                        
                        st.markdown(ans)
                        st.caption(f"🪙 Tokens used: {tokens.get('total_tokens', 0)}")
                        
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": ans,
                            "tokens": tokens
                        })
                        
                        with st.expander("View Source Chunks"):
                            for chunk in data.get("source_chunks", []):
                                st.text(f"Chunk {chunk.get('chunk_id')}: {chunk.get('text')[:200]}...")
                    else:
                        st.error("Error from API")
                except Exception as e:
                    st.error(f"Connection Error: {e}")