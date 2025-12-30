# Contributing to Lambda to GCF Migrator

Thank you for your interest in contributing to Lambda to GCF Migrator! This document provides guidelines and information for contributors.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment for everyone.

## Getting Started

### Prerequisites

- Python 3.9 or higher
- Git
- An OpenAI API key (for testing AI features)

### Development Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/YOUR_USERNAME/lambda-to-gcf-migrator.git
   cd lambda-to-gcf-migrator
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install development dependencies:
   ```bash
   pip install -e ".[dev]"
   ```

4. Set up pre-commit hooks:
   ```bash
   pre-commit install
   ```

## Development Workflow

### Branching Strategy

- `main` - Stable release branch
- `develop` - Integration branch for features
- `feature/*` - Feature branches
- `fix/*` - Bug fix branches

### Making Changes

1. Create a new branch from `develop`:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/your-feature-name
   ```

2. Make your changes following our coding standards

3. Write or update tests as needed

4. Run the test suite:
   ```bash
   pytest tests/ -v
   ```

5. Run linting and formatting:
   ```bash
   black src/ tests/
   isort src/ tests/
   mypy src/
   ```

### Commit Messages

We use conventional commits. Format:

```
type(scope): description

[optional body]

[optional footer]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Examples:
```
feat(handler): add support for RequestStreamHandler
fix(sdk-analyzer): correct S3 client mapping
docs(readme): update installation instructions
```

## Pull Request Process

1. Update the README.md if needed
2. Add tests for new functionality
3. Ensure all tests pass
4. Update documentation as needed
5. Submit PR against the `develop` branch

### PR Checklist

- [ ] Tests added/updated and passing
- [ ] Documentation updated
- [ ] Code follows project style guidelines
- [ ] Commit messages follow conventional commits
- [ ] No unrelated changes included

## Testing Guidelines

### Writing Tests

- Use `pytest` for all tests
- Place tests in the `tests/` directory
- Mirror the source structure in test files
- Use descriptive test names

```python
def test_handler_detector_identifies_request_handler():
    """Test that RequestHandler interface is correctly identified."""
    detector = HandlerDetector()
    # ... test implementation
```

### Test Categories

- **Unit Tests**: Test individual functions/methods
- **Integration Tests**: Test component interactions
- **E2E Tests**: Test complete migration workflows

## Adding New Features

### Adding a New Service Mapping

1. Add the mapping in `src/lambda_to_gcf_migrator/sdk_mappings.py`
2. Create corresponding tests
3. Update documentation

### Adding a New Handler Type

1. Update `HandlerDetector` class
2. Add regex patterns for detection
3. Add transformation logic
4. Create comprehensive tests

## Questions?

Feel free to open an issue for:
- Bug reports
- Feature requests
- Questions about the codebase

Thank you for contributing!
