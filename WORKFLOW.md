---
name: development-workflow
description: "Comprehensive development workflow for Project JARVIS. Use when implementing features, fixing bugs, or optimizing performance. Covers environment setup, testing strategy, code review, and deployment."
argument-hint: "Feature description or bug details"
---

# Development Workflow

## When to Use
- Implementing new features
- Fixing bugs or performance issues
- Refactoring existing code
- Integrating new dependencies
- Preparing for release

## Prerequisites
- Environment setup: Python venv and Node modules installed
- Dependencies: All requirements pinned in lock files
- Tests: Baseline tests passing

## Workflow Steps

### 1. **Environment Setup**
Set up isolated development environment:

```bash
# Activate Python environment
.venv\Scripts\activate

# Verify Node.js version
node --version  # Should be 18+

# Install dependencies
npm install
pip install -r requirements.txt
```

### 2. **Requirements & Design**
Before coding:
- Read existing tests to understand expected behavior
- Review related code modules
- Document assumptions about external dependencies
- Plan error handling for edge cases

### 3. **Implementation**
Follow the code standards in [DEVELOPMENT.md](../DEVELOPMENT.md):
- Write tests first (TDD approach)
- Implement feature
- Refactor for clarity
- Document non-obvious logic

### 4. **Testing Strategy**
Comprehensive test coverage:

```bash
# Unit tests
pytest tests/unit/ -v --cov=src

# Integration tests
pytest tests/integration/ -v

# End-to-end tests
npm run test:e2e

# All tests with coverage report
npm run test:coverage
pytest --cov=src tests/ --cov-report=html
```

**Target**: 80%+ code coverage

### 5. **Code Quality**
Static analysis and formatting:

```bash
# Lint Python code
pylint src/
black --check src/

# Lint JavaScript
eslint src/ --fix
prettier --write src/

# Security scan
bandit -r src/
```

### 6. **Manual Testing**
Before merge:
1. Start development servers: `npm run dev`
2. Test main user flows manually
3. Try edge cases: empty input, large payloads, network errors
4. Verify gesture tracking response times
5. Check memory usage under load

### 7. **Documentation**
Update docs if adding/changing:
- **New feature**: Add to README and update DEVELOPMENT.md
- **API changes**: Update docstrings with examples
- **Configuration**: Document all env vars and settings
- **Deployment**: Update ops runbooks if needed

### 8. **Commit & Review**
Prepare for code review:

```bash
# Verify no secrets
detect-secrets scan

# Review your changes
git diff

# Create clear commit message
git commit -m "feat: add gesture recognition

- Integrate MediaPipe for hand tracking
- Add tests for gesture classification
- Performance: <50ms gesture-to-feedback latency
- Closes #123"
```

### 9. **Integration Testing**
Run full stack test:

```bash
# Backend
python brain/main.py

# Frontend (in another terminal)
npm run dev

# Verify communication
# - Check WebSocket connection
# - Send test gesture via API
# - Verify UI response
```

### 10. **Performance Validation**
Benchmark critical paths:

```bash
# Profile gesture tracking
python -m cProfile brain/gesture_tracker.py

# Monitor memory during test
npm run dev -- --profile

# Check response times
curl -w "@perf.txt" http://localhost:3000/api/health
```

## Reference Files

- **Setup**: [SETUP.md](../SETUP.md)
- **Standards**: [DEVELOPMENT.md](../DEVELOPMENT.md)
- **API**: `./docs/api.md` (if exists)
- **Architecture**: `./docs/architecture.md` (if exists)

## Common Issues & Solutions

### Issue: Tests fail after environment change
**Solution**: Clear caches and reinstall
```bash
rm -rf .pytest_cache node_modules
pip install -r requirements.txt --force-reinstall
npm install
```

### Issue: WebSocket connection fails
**Solution**: Check backend is running and listening
```bash
# Verify backend port
netstat -an | findstr 8000

# Check logs
tail -f ./logs/backend.log
```

### Issue: Memory usage grows unbounded
**Solution**: Profile and identify leaks
```bash
pip install memory-profiler
python -m memory_profiler brain/main.py
```

## Next Steps After Workflow

1. **Code Review**: Peer review before merge
2. **CI/CD**: Automated tests on pull request
3. **Deployment**: Stage, then production
4. **Monitoring**: Track metrics in production
5. **Iterate**: Gather feedback and improve

## Tips for Success

- **Frequent commits**: Small, logical changes easier to review
- **Test early**: Don't wait until end to test
- **Document decisions**: Future you will thank you
- **Ask for help**: Don't get stuck, reach out
- **Keep it simple**: Refactor only what's needed

---

**Learn more**: See [DEVELOPMENT.md](../DEVELOPMENT.md) for detailed code standards and conventions.
