FROM python:3.9-slim

WORKDIR /app

# Install dependencies
RUN pip install streamlit requests

# Copy code
COPY . .

# Run the app
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]