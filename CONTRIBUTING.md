# Contributing to mcp-radar

Thank you for your interest in contributing to mcp-radar! This document provides guidelines for contributing.

## Development Setup

```bash
git clone https://github.com/junjunup/mcp-radar.git
cd mcp-radar
pip install -e ".[dev]"
pre-commit install
```

## Code Standards

- **Type annotations** on all function signatures
- **Google-style docstrings** on all public APIs
- **Ruff** for linting and formatting (zero errors required)
- **Test coverage** >= 85%

## Pull Request Process

1. Create a feature branch from `main`
2. Write tests for new functionality
3. Ensure all checks pass:
   ```bash
   make audit  # lint + typecheck + security + coverage
   ```
4. Use [Conventional Commits](https://www.conventionalcommits.org/) for commit messages
5. Submit a PR with a clear description

## Commit Message Format

```
feat: add new scanner diagnostic check
fix: handle timeout in SSE transport
docs: update Quick Start section
test: add edge case tests for benchmarker
chore: update CI Python matrix
```

## Reporting Issues

- Use the GitHub issue templates
- Include your Python version and OS
- Include the full error message / traceback
- If possible, include a minimal reproduction case
