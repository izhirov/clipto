FROM python:3.13-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry==1.8.2

# Copy dependency files
COPY pyproject.toml poetry.lock ./

RUN poetry config virtualenvs.create false

# Install dependencies
RUN poetry install --no-dev --no-interaction --no-ansi --no-root

# Copy application code
COPY src ./src

# todo: run as non-root user

# Create data directory for SQLite database
RUN mkdir -p data

# Run the application
CMD ["python", "-m", "src.main"]