# Async Worker Project

A Python async worker system with SQLite database integration for running periodic jobs.

## Features

- Async worker system with periodic job execution
- SQLite database for job tracking and persistence
- Multiple example workers (stats, health check, cleanup)
- Structured logging with structlog
- Configuration via environment variables
- Type hints and Pydantic models

## Setup

1. Install Poetry if you haven't already:
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

2. Install dependencies:
```bash
poetry install
```

3. Copy the example environment file:
```bash
cp .env.example .env
```

4. Run the application:
```bash
poetry run python -m src.main
```

## Project Structure

```
src/
├── __init__.py
├── config.py          # Configuration settings
├── main.py           # Main application entry point
├── db/
│   ├── __init__.py
│   └── database.py   # Database connection and initialization
├── models/
│   ├── __init__.py
│   └── job.py        # Pydantic models for jobs
└── workers/
    ├── __init__.py
    ├── base.py               # Base worker class
    ├── stats_worker.py       # Statistics collection worker
    ├── health_check_worker.py # Health monitoring worker
    └── cleanup_worker.py     # Database cleanup worker
```

## Workers

### StatsWorker
- Runs every 30 seconds
- Collects statistics about jobs in the database

### HealthCheckWorker  
- Runs every 60 seconds
- Performs health checks on database, disk space, and memory

### CleanupWorker
- Runs every hour
- Removes old completed/failed jobs based on retention policy

## Development

### Running tests:
```bash
poetry run pytest
```

### Code formatting:
```bash
poetry run black .
```

### Linting:
```bash
poetry run ruff check .
```

### Type checking:
```bash
poetry run mypy .
```

## Adding New Workers

1. Create a new file in `src/workers/`
2. Inherit from `BaseWorker`
3. Implement the `run()` method
4. Add the worker to the coordinator in `main.py`

Example:
```python
from src.workers.base import BaseWorker

class MyCustomWorker(BaseWorker):
    async def run(self) -> str:
        # Your worker logic here
        return "Worker completed successfully"
```