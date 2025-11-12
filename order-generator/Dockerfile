FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir requests==2.31.0

# Copy application code
COPY generator.py .

# Run the application
CMD ["python", "generator.py"]