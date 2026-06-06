FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir fastapi uvicorn python-multipart requests

COPY . .

# Default command if not specified
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
