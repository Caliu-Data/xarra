# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package installer)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.cargo/bin:$PATH"

# Copy project files
COPY pyproject.toml ./
COPY src/ ./src/
COPY dbt_project/ ./dbt_project/
COPY docs/ ./docs/
COPY README.md ./

# Install dependencies with uv
RUN uv pip install --system -e .

# Create data and ontology directories
RUN mkdir -p data ontology

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Expose port for potential web interface (future)
EXPOSE 8000

# Default command shows help
CMD ["xarra", "--help"]
