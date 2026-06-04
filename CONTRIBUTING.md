# Contributing to QuantDig

Thank you for your interest in contributing to QuantDig! 🎉

## How to Contribute

### 🐛 Bug Reports
- Check [existing issues](https://github.com/quantdig/quantdig/issues) first
- Include: OS, Python version, error message, steps to reproduce

### 💡 Feature Requests
- Open a discussion first to validate the idea
- Describe the problem, not just the solution

### 📝 Pull Requests
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Install dev dependencies: `pip install -e ".[dev]"`
4. Make your changes
5. Run tests: `pytest`
6. Run linting: `ruff check .`
7. Commit: `git commit -m 'Add amazing feature'`
8. Push: `git push origin feature/amazing-feature`
9. Open a Pull Request

### 🔌 Adding New Paper Sources
1. Create a new file in `quantdig/backend/scrapers/`
2. Implement `search_<source>(query, max_results) -> List[Paper]`
3. Register the source in `VALID_SOURCES` in `quantdig/backend/models/paper.py`
4. Add tests for the new scraper

### 🎓 Adding New Skills (Prompt Templates)
1. Create a new YAML file in `quantdig/backend/llm/prompts/`
2. Follow the existing template structure
3. Add the capability name to `VALID_CAPABILITIES` in `quantdig/backend/models/paper.py`
4. Share your template in [Discussions](https://github.com/quantdig/quantdig/discussions)

## Development Setup

```bash
git clone https://github.com/quantdig/quantdig.git
cd quantdig
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
cp .env.example .env
# Edit .env with your API keys
```

## Project Structure
```
quantdig/
├── quantdig/           # Python package
│   ├── backend/        # FastAPI server
│   └── cli/            # Typer CLI
├── frontend/           # Next.js web UI
├── skills.md           # Prompt templates
└── tests/              # Test files
```

## Code Style
- Python: Follow PEP 8, use type hints
- TypeScript: Follow project conventions
- Commit messages: Conventional Commits (`feat:`, `fix:`, `docs:`, etc.)

## License
By contributing, you agree that your contributions will be licensed under the MIT License.