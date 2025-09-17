# Essential Development Commands

## Setup and Environment
```bash
make setup           # One-time development environment setup
make install         # Install dependencies
make clean          # Clean temporary files
```

## Code Quality (Run before commits)
```bash
make format         # Format code with black + isort
make lint          # Code quality checks (flake8, pylint, bandit)
make type-check    # Type checking with mypy
make test          # Run full test suite with coverage
make test-unit     # Unit tests only
make commit-check  # Pre-commit validation
```

## Development Server
```bash
make start-dev     # Start development server (port 8000)
make stop          # Stop all services
make restart       # Restart services
```

## Database
```bash
make init-db       # Initialize databases
make migrate       # Run database migrations
make backup-db     # Backup databases
```

## Testing Specific
```bash
pytest tests/ --cov=. --cov-report=html -v
pytest tests/unit/ -v
pytest tests/integration/ -v
```

## System-specific (Windows)
- Use PowerShell or Git Bash for best compatibility
- Python commands via `python` (not `python3`)
- File paths with forward slashes or proper escaping