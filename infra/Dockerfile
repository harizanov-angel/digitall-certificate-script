# Multi-stage build for optimized image size
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY ../requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final stage - minimal runtime image
FROM python:3.11-slim

WORKDIR /app

# Install only runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy Python packages from builder
COPY --from=builder /root/.local /root/.local

# Copy application files from parent directory
COPY ../cert_checker.py .
COPY ../cert_checker_cli.py .
COPY ../web_server.py .
COPY ../config.yaml .
COPY ../templates ./templates

# Make scripts executable
RUN chmod +x cert_checker.py cert_checker_cli.py web_server.py

# Ensure local packages are in PATH
ENV PATH=/root/.local/bin:$PATH

# Optimize Python runtime
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONOPTIMIZE=1

# Expose web server port
EXPOSE 8080

# Run Flask web server
CMD ["python", "-O", "web_server.py", "--host", "0.0.0.0", "--port", "8080", "-c", "config.yaml"]

