FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir \
    fastapi==0.104.1 \
    uvicorn[standard]==0.24.0 \
    kafka-python==2.0.2 \
    pydantic==2.5.0

# Copy application code
COPY server.py .

# Expose port
EXPOSE 8000

# Run the application
CMD ["python", "server.py"]
