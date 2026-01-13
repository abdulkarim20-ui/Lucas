# Contributing to Lucas

Thank you for your interest in contributing! This document provides guidelines for contributing to the Lucas project.

## Development Principles

- **Privacy First**: Never introduce features that send data externally
- **Offline Capable**: All core features must work without internet
- **Clean Architecture**: Maintain separation between UI and business logic
- **Production Quality**: Code should be maintainable, not just working

## Code Standards

### Python Style
- Follow **PEP 8** style guidelines
- Use **type hints** for public API methods
- Maximum line length: 120 characters (be reasonable)
- Use **descriptive variable names** over comments when possible

### Architecture
- **Backend logic** in `backend/` directory
- **UI components** in `frontend/` directory
- **No business logic in UI files** - use callbacks and events
- **Config-driven** - avoid hardcoding values

### State Management
- Use the `ScanState` enum for face matching states
- Don't add boolean state flags - extend the enum if needed
- Document state transitions clearly

### Error Handling
- Use appropriate log levels: `DEBUG` < `INFO` < `WARNING` < `ERROR`
- Every exception should be logged with context
- User-facing errors should be clear and actionable
- System errors should include technical details in logs

## Testing

### Writing Tests
- Write tests for **new features** and **bug fixes**
- Focus on **edge cases** (empty inputs, missing files, invalid data)
- Use **descriptive test names**: `test_empty_source_folder_returns_zero_matches`
- Keep tests **fast** - mock slow operations when possible

### Running Tests
```bash
pytest tests/ -v
```

## Logging

- **Replace all `print()` with `logger` calls**
- Use appropriate log levels:
  - `logger.debug()` - Development/troubleshooting details
  - `logger.info()` - Normal operational events
  - `logger.warning()` - Unexpected but recoverable events
  - `logger.error()` - Errors that need attention

## Documentation

### Code Documentation
- Public methods require docstrings
- Document **why**, not just **what**
- Update `docs/design-decisions.md` for significant choices

### User Documentation
- Update `README.md` for new features
- Update `CHANGELOG.md` following [Keep a Changelog](https://keepachangelog.com/) format
- Include usage examples where helpful

## Pull Request Process

1. **Create a feature branch** from `main`
2. **Write tests** for your changes
3. **Update documentation** as needed
4. **Ensure tests pass**: `pytest tests/ -v`
5. **Update CHANGELOG.md** with your changes
6. **Submit pull request** with clear description

## Project Structure

```
lucas/
├── backend/          # Business logic (face matching, file sharing)
├── frontend/         # UI components and views
├── docs/            # Architecture and design docs
├── tests/           # Unit and integration tests
├── logs/            # Runtime logs (not committed)
├── config.yaml      # Configuration file
└── main.py          # Application entry point
```

## Questions or Issues?

- Open an issue for bugs or feature requests
- Include clear reproduction steps for bugs
- Provide context for feature requests (problem being solved)

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
