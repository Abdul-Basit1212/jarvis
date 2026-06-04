# Jarvis — Copilot Instructions

Use these instructions to steer Copilot on this project.

## Knowledge graph (graphify) — use this first

A pre-built knowledge graph of this codebase lives in `graphify-out/graph.json`.
**Always query the graph before reading source files.** Only open a source file when the graph cannot answer the question (e.g. you need exact line numbers, a full function body, or runtime values).

### Decision rules

| Question type | Use graph | Read files |
|---|---|---|
| What does module X do? | ✅ | ❌ |
| How are X and Y connected? | ✅ | ❌ |
| Which community does X belong to? | ✅ | ❌ |
| What calls / imports X? | ✅ | ❌ |
| Exact implementation of a function | ❌ | ✅ |
| Line-level diff or patch | ❌ | ✅ |
| Runtime config values | ❌ | ✅ |

### How to query

Run any of the following instead of opening files:

```powershell
# Broad traversal — best for "how does X work" questions
graphify query "<question>"

# Trace shortest path between two concepts
graphify path "<NodeA>" "<NodeB>"

# Plain-language explanation of a node
graphify explain "<NodeName>"
```

If the `graphify` CLI is unavailable, load `graphify-out/graph.json` with NetworkX and traverse it directly — never scan source files as a substitute.

### Graph facts (snapshot)
- **664 nodes · 1,781 edges · 31 communities**
- God nodes (highest connectivity): `browser_control()`, `_BrowserSession`, `computer_control()`, `_resolve_path()`, `MainWindow`
- Key communities: Memory Management, Browser Control, Agent Pipeline, Game Automation, Configuration, System Controls, UI Layer, Agent Core, Core Runtime
- Known import cycle: `actions/reminder.py → actions/reminder.py`
- Graph built: 2026-06-03 | Rebuild with `/graphify --update` after significant code changes



## Project context

- Jarvis is a cross-platform personal AI assistant with two execution paths:
  - **Live voice session** in `main.py`
  - **Agent pipeline** in `agent/`
- Core modules:
  - `actions/` for tool actions
  - `agent/` for planning, execution, and error handling
  - `memory/memory_manager.py` for persistent memory
  - `ui.py` for the PyQt6 interface
- Always resolve paths with `get_base_dir()` and `BASE_DIR`; never hardcode workspace paths.
- File path shortcuts recognized by the planner and file controller: `desktop`, `downloads`, `documents`, `home`.

## When to use which guide

- Use **WORKFLOW.md** for feature work, bug fixes, and implementation order.
- Use **TESTING.md** when writing, running, or debugging tests.
- Use **ENVIRONMENT.md** when setup or environment issues block progress.
- Use **DEVELOPMENT.md** for code standards, structure, and project conventions.
- Use **AGENT_QUICK_REFERENCE.md** to choose the right Copilot agent or workflow style.

## Agent selection

- Use the **Senior Developer agent** for bugs, features, refactors, and performance work.
- Use the **Architect agent** for design, scalability, and trade-off decisions.
- Use the **QA Specialist agent** for test strategy, coverage, and quality improvements.
- Follow the workflow docs when the task is ambiguous or spans multiple phases.

## Running the project

```bash
# First-time setup
python setup.py

# Start the assistant
python main.py
```

- `config/api_keys.json` must contain a valid Gemini API key before launch.
- The UI prompts for the key on first run and saves it via `memory/config_manager.py`.

## Architecture rules

- Live voice session uses Gemini Live audio in `main.py`.
- Agent pipeline flow:

```text
TaskQueue -> AgentExecutor -> Planner -> _call_tool() -> ErrorHandler
```

- `AgentExecutor.MAX_REPLAN_ATTEMPTS = 2`.
- Action modules export one primary function with this signature:

```python
def my_action(parameters: dict, player, speak=None) -> str | None:
```

- `player` may be `None` in agent context; `speak` is for TTS.
- `_inject_context()` is the only supported way to pass results between steps.

## Code standards

- Use type hints for all function signatures.
- Follow PEP 8; keep line length to 100 characters max.
- Use f-strings.
- Keep code DRY and avoid circular dependencies.
- Prefer early returns; keep nesting shallow.
- Add comments only for non-obvious reasoning, not obvious mechanics.
- For new JavaScript/TypeScript code, prefer TypeScript.
- Use ESLint and Prettier for JS formatting; Jest for JS tests.

## Development workflow

- Read existing tests and related modules before coding.
- Write tests first when practical.
- Implement the feature or fix.
- Refactor for clarity and document non-obvious logic.
- Run manual checks for main user flows and edge cases.
- Update docs when behavior, configuration, or setup changes.
- Review diffs before finishing.

## Setup and environment

- Use a Python virtual environment in `.venv`.
- Node.js should be 18+.
- Common setup commands:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
npm install
python brain/setup_db.py
```

- Environment config belongs in `.env` / `.env.*` files, not hardcoded values.
- Key env values commonly used:
  - `PYTHON_ENV`
  - `WORKSPACE_ROOT`
  - `LOG_LEVEL`
  - `TELEMETRY_ENABLED`
  - `REACT_APP_API_URL`
  - `REACT_APP_WS_URL`
  - `CHROMA_DB_PATH`
  - `VECTOR_DIMENSION`

## Testing guidance

- Use `pytest` for Python tests and `npm run test` / Jest for JS tests.
- Prefer AAA style: Arrange, Act, Assert.
- Test:
  - null / empty input
  - boundary conditions
  - invalid paths and error cases
  - concurrency
  - large payloads and performance-sensitive paths
- Aim for 80%+ coverage overall, with critical paths near 100%.
- Useful commands:

```bash
pytest tests/ -v
pytest tests/ --cov=src --cov-report=html
npm run test
npm run test:coverage
npm run test:watch
```

## Troubleshooting priorities

- If setup fails, check the environment guide first.
- If tests fail after environment changes, clear caches and reinstall dependencies.
- If a feature touches the agent pipeline, verify planner output, tool dispatch, and replan behavior.
- If a change affects file handling, confirm workspace boundaries and path resolution.

## Quality gates before finishing

1. Code matches existing conventions.
2. Tests are added or updated where behavior changed.
3. Docs are updated where needed.
4. No secrets are introduced.
5. Changes are small, focused, and complete.
