# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory FIRST
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Install system dependencies (gcc/g++ for pip, curl for healthcheck)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y gcc g++ \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

# Copy application code to /app
COPY . .

# Create non-root user and fix ownership
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Health check (using simple endpoint that doesn't require DB)
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health/simple || exit 1

# Create a startup script for better debugging
RUN echo '#!/bin/bash\n\
echo "🚀 Starting UK Restaurants Data Platform..."\n\
echo "📍 Working directory: $(pwd)"\n\
echo "🔧 Python path: $PYTHONPATH"\n\
echo "🌐 Port: ${PORT:-8000}"\n\
echo "📦 Environment variables present:"\n\
echo "   SUPABASE_URL: ${SUPABASE_URL:+yes}"\n\
echo "   SUPABASE_KEY: ${SUPABASE_KEY:+yes}"\n\
echo "   SECRET_KEY: ${SECRET_KEY:+yes}"\n\
echo "   DATABASE_URL: ${DATABASE_URL:+yes}"\n\
echo "🔍 Starting uvicorn..."\n\
exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}\n\
' > /app/start.sh && chmod +x /app/start.sh

# Run the application with proper PORT environment variable expansion
CMD ["/app/start.sh"]
