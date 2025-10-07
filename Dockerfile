FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy exporter script
COPY exporter.py .

# Make exporter executable
RUN chmod +x exporter.py

# Expose Prometheus metrics port
EXPOSE 9090

# Run exporter
CMD ["python", "exporter.py"]
