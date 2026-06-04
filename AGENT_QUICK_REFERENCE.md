# Agent Customization Quick Reference

## 🎯 Agent Selection Guide

```
USER REQUEST
    ↓
├─ "Fix bug" / "Implement feature" / "Optimize code"?
│  └─→ Use: SENIOR DEVELOPER AGENT
│      └─ Full development cycle with testing
│
├─ "Design architecture" / "Review design" / "Plan scalability"?
│  └─→ Use: ARCHITECT AGENT
│      └─ Design patterns & trade-offs
│
├─ "Create tests" / "Improve coverage" / "Quality metrics"?
│  └─→ Use: QA SPECIALIST AGENT
│      └─ Comprehensive testing strategy
│
├─ "Need development help" / "How do I...?"?
│  └─→ Use: Follow WORKFLOW.md
│      └─ Step-by-step guidance
│
└─ "Something wrong with environment"?
   └─→ Use: ENVIRONMENT.md or run setup
       └─ Environment troubleshooting
```

## 🚀 Typical Development Flow

### 1. Start New Feature
```
User: "/senior-developer - Implement user authentication"
    ↓
Agent: Analyzes codebase, creates plan
    ↓
User: Approves plan
    ↓
Agent: Implements, tests, reports progress
    ↓
Agent: "Would you like to see it running? (Yes/No)"
```

### 2. Get Progress Report
After each iteration, agent provides:
```
✅ MAIN TASKS
  • Task 1
  • Task 2

🧪 TESTS
  • Edge case 1
  • Edge case 2

📊 PROGRESS
  • Files: [list]
  • Coverage: 85%
  • Tests: 42 passed

🎯 NEXT STEPS
  1. [Priority 1]
  2. [Priority 2]
```

### 3. See Running Project
```
User: "Yes, show me the project running"
    ↓
Agent:
  ✓ Sets up Python venv
  ✓ Installs dependencies
  ✓ Installs npm packages
  ✓ Starts backend server
  ✓ Starts frontend dev server
  ✓ Explains what you're seeing
  ✓ Shows how to interact
  ✓ Provides example commands
```

## 📚 Documentation Map

```
Start Here
    ↓
    ├─ CUSTOMIZATION_SUMMARY.md ← Overview of everything
    │
    ├─ For Development:
    │  ├─ WORKFLOW.md ← Step-by-step workflow
    │  ├─ STANDARDS.md ← Code standards
    │  └─ DEVELOPMENT.md ← Setup & conventions
    │
    ├─ For Testing:
    │  └─ TESTING.md ← Test strategies & examples
    │
    ├─ For Setup:
    │  └─ ENVIRONMENT.md ← Environment setup
    │
    └─ For Design:
       └─ Ask ARCHITECT agent
```

## 🎓 Agent Expertise Overview

### Senior Developer Agent
**20+ years experience in:**
- Software development & architecture
- AI/ML & agentic systems
- Cloud computing & DevOps
- Data science & analytics
- Full-stack web development
- Comprehensive testing
- Production deployment

**Capabilities:**
- Write production-grade code
- Comprehensive testing (80%+ coverage)
- Automatic bug fixing
- Progress reporting
- Multi-language support
- Environment management
- Performance optimization

### Architect Agent
**Specialized in:**
- System design & scalability
- Architecture review
- Technology evaluation
- Design patterns
- Trade-off analysis
- Risk assessment
- Documentation & ADRs

### QA Specialist Agent
**Specialized in:**
- Test strategy design
- Comprehensive test coverage
- Performance benchmarking
- Quality metrics
- Defect prevention
- Test automation
- Continuous quality

## 💡 Common Workflows

### Add New Feature
```
1. Type: /senior-developer
2. Request: "Add [feature]"
3. Agent: Reviews code, creates plan
4. Approve: "Looks good, proceed"
5. Agent: Implements, tests, reports
6. Result: Feature complete + tests passing
```

### Fix Bug
```
1. Type: /senior-developer
2. Request: "Fix bug where [problem]"
3. Agent: Locates issue, creates fix
4. Tests: Automatically runs & validates
5. Result: Bug fixed + test added
```

### Improve Code Quality
```
1. Type: /qa-specialist
2. Request: "Improve test coverage for [module]"
3. Agent: Analyzes coverage, creates tests
4. Review: Tests for edge cases & errors
5. Result: Coverage improved to 85%+
```

### Design System Component
```
1. Type: /architect
2. Request: "Design [component/system]"
3. Agent: Reviews options, shows trade-offs
4. Discussion: Trade-off analysis
5. Result: Architecture decision recorded
```

## ⚡ Quick Commands

### Setup Development Environment
```bash
# Run one-time setup
python setup.py install --dev

# Or manual:
.venv\Scripts\activate
pip install -r requirements.txt
npm install
python brain/setup_db.py
```

### Start Development
```bash
# Start both backend and frontend
npm run start:dev

# Or individually:
# Terminal 1
.venv\Scripts\activate && python brain/main.py

# Terminal 2
npm run dev
```

### Run Tests
```bash
# All tests
npm run test && pytest tests/ -v

# With coverage
pytest tests/ --cov=src
npm run test:coverage

# Watch mode
ptw tests/
npm run test:watch
```

### Check Code Quality
```bash
# Lint
eslint src/
pylint brain/

# Format
prettier --write src/
black brain/

# Security check
bandit -r brain/
```

## 📊 Quality Standards Summary

| Aspect | Standard | How to Check |
|--------|----------|-------------|
| Test Coverage | 80%+ | `pytest --cov` |
| Code Quality | A grade | `pylint` score |
| Performance | <100ms API | `wrk` benchmark |
| Security | No critical | `bandit` scan |
| Documentation | Complete | Check docstrings |
| Format | Automated | `prettier`/`black` |

## 🔍 Understanding Agent Output

### Main Tasks Section
Lists what was completed this iteration:
```
✅ MAIN TASKS COMPLETED
  • Task 1: What was done
  • Task 2: Impact created
```

### Edge Cases Section
Shows what was tested and validated:
```
🧪 EDGE CASES & TESTS ADDRESSED
  • Null input handling → Returns empty result
  • Large payload (10MB) → <100ms response
  • Concurrent requests → No race conditions
```

### Progress Section
Tangible evidence of work:
```
📊 TANGIBLE PROGRESS
  • Files modified: src/auth.py, tests/test_auth.py
  • Test results: 23 passed, 0 failed
  • Coverage: 85% (was 73%)
  • Performance: 42ms average response
```

### Next Steps Section
Priorities based on experience:
```
🎯 NEXT STEPS
  1. Add rate limiting - Essential for production
  2. Implement caching - Improves performance 3x
  3. Add monitoring - Catch issues early
```

## 🎯 Success Indicators

Your setup is successful when:

✅ Agent invocation works (`/senior-developer`)
✅ Agents understand JARVIS architecture
✅ Progress reports are detailed and structured
✅ Tests are comprehensive and passing
✅ Documentation is being generated
✅ Code is production-ready quality
✅ Performance meets targets
✅ Security boundaries are enforced

## 🚨 Troubleshooting

**Agent doesn't respond to commands?**
- Ensure agent files are in correct location
- Check `.github/agents/` folder exists
- Verify YAML frontmatter is valid

**Tests failing after changes?**
- Run `npm run test` to see failures
- Check test coverage with `--cov`
- Ask QA Specialist agent for debugging help

**Performance issues?**
- Profile with `python -m cProfile`
- Check logs for bottlenecks
- Ask Senior Developer for optimization

**Environment setup problems?**
- Follow step-by-step in ENVIRONMENT.md
- Run validation checks
- Review troubleshooting section

---

**Version**: 1.0
**Last Updated**: 2025-05-18
**Status**: Ready for production use

For more details, see CUSTOMIZATION_SUMMARY.md
