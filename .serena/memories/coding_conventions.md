# Coding Conventions and Style

## Code Style
- **Formatter**: Black (line length 88)
- **Import sorting**: isort with black profile
- **Type hints**: Required for all functions (mypy enforced)
- **Docstrings**: Comprehensive module and function documentation in Chinese
- **Naming**: snake_case for variables/functions, PascalCase for classes

## File Structure Patterns
- Comprehensive Chinese docstrings at file header with purpose, features, usage
- Clear module exports via __all__
- Proper import organization (standard, third-party, local)
- Type hints mandatory for function parameters and returns

## Architecture Patterns
- Five-layer architecture (L_UI, L_ADAPTER, L_SERVICE, L_STORAGE, L_GATEWAY)
- Strategy pattern for different extraction methods
- Async/await for all I/O operations
- Pydantic models for data validation
- Dependency injection via config objects

## Quality Standards
- No partial implementations - complete features only
- No TODO comments for core functionality  
- No code duplication - reuse existing functions
- No resource leaks - proper cleanup
- Test coverage >85% required