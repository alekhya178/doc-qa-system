# backend/Dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies (needed for PDF tools)
RUN apt-get update && apt-get install -y curl build-essential

# Upgrade pip and install libraries (Added 'fpdf' here)
RUN pip install --no-cache-dir --upgrade fastapi uvicorn python-multipart google-generativeai pypdf python-docx fpdf

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]