# Project JARVIS Development Guidelines

## Code Standards

### Python
- Use type hints for all function signatures
- Follow PEP 8 with line length max 100 characters
- Use f-strings for formatting
- Virtual environment: `.venv` in project root
- Testing: pytest with 80%+ coverage

### JavaScript/TypeScript
- Use TypeScript for all new code
- ESLint + Prettier for formatting
- React best practices: functional components, hooks
- Testing: Jest with coverage reports
- Node version: 18+ (check .nvmrc)

### Code Structure
- Separate concerns: models, views, controllers/services
- DRY principle: extract reusable utilities
- No circular dependencies
- Max nesting: 3 levels (use early returns)
- Comments only for "why", not "what"

## Architecture

### Multi-Agent System
- **Coder Agent**: Implementation, debugging, testing
- **Security Agent**: Path isolation, access control, validation
- **Sentinel Agent**: Web automation, tool execution, monitoring
- **Orchestrator**: Workflow coordination, resource management

### Data Layers
- **ChromaDB**: Vector storage with namespace isolation
- **Local Storage**: Config, caches, session state
- **WebSocket**: Real-time telemetry and gesture events

### Workspace Boundaries
- Primary workspace: `C:\Jarvis_Workspace` (locked)
- Project root: `c:\Users\dondo\Documents\Project Jarvis`
- Session state: `.copilot/session-state/`
- Logs: `./logs/` (rotate daily)

## Build and Test

### Setup
```bash
# Python environment
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Node.js environment
npm install
npm run build
```

### Testing
```bash
# Run all tests
npm run test
pytest tests/ -v --cov

# Watch mode for development
npm run test:watch
pytest-watch tests/
```

### Starting Services
```bash
# Backend: Python multi-agent system
python brain/main.py

# Frontend: React UI with WebGL canvas
npm run dev

# Full stack
npm run start:dev
```

## Conventions

### Project-Specific Patterns

1. **Error Messages**: Always include error code + human-readable message
   ```python
   raise ValueError("ERR_INVALID_PATH: Path must be within workspace boundary")
   ```

2. **Async Operations**: Use async/await, never mix callbacks with promises
   ```python
   async def fetch_data():
       result = await websocket.receive()
       return result
   ```

3. **Logging**: Structured logging with context
   ```python
   logger.info("user_action", extra={"user": user_id, "action": "gesture_detected"})
   ```

4. **Testing**: Follow AAA pattern (Arrange, Act, Assert)
   ```python
   def test_sandbox_enforcement():
       # Arrange
       agent = CoderAgent()
       dangerous_path = "C:\\System32\\malware.exe"
       
       # Act & Assert
       with pytest.raises(PermissionError):
           agent.write_file(dangerous_path, "content")
   ```

## Documentation

- **Inline**: Only for non-obvious logic (why, not what)
- **Module-level**: Docstrings with examples
- **README**: Setup, architecture, quick-start
- **API docs**: Docstrings for all public functions

## Quality Checkpoints

Before committing:
1. ✅ Code passes linter (ESLint, pylint)
2. ✅ All tests pass locally
3. ✅ Coverage maintained or improved
4. ✅ No secrets in diffs (scan with `detect-secrets`)
5. ✅ Commit message is clear and references issue if applicable

## Performance Targets

- **Frontend**: 60 FPS for gesture tracking
- **Backend**: <100ms response time for API calls
- **Memory**: Gesture tracking <50MB, total agent <500MB
- **Latency**: Gesture to visual feedback <50ms

## Deployment

- Staging tests all changes
- Production deploys only after smoke tests pass
- Rollback procedure documented and tested
- Monitoring: CPU, memory, response times, error rates

---

**Last updated**: 2025
**Maintained by**: Development team
