FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend files and static frontend
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY simulator/ ./simulator/

EXPOSE 8000

# Run FastAPI app
CMD ["python", "-m", "backend.app"]
