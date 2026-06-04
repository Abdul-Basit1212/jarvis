---
name: environment-setup
description: "Set up development environment for Project JARVIS. Creates Python virtual environment, installs Node.js dependencies, configures database, and validates all systems. Use when onboarding or fixing environment issues."
argument-hint: "Environment type (dev/staging/prod) or specific component (python/node/database)"
---

# Environment Setup

## When to Use
- First time setting up Project JARVIS
- Fixing environment issues
- Switching between development/staging/production
- Adding new team members
- Resetting environment for debugging

## Quick Start

```bash
# One-command setup (runs all steps below)
python setup.py install --dev

# Or manual setup
cd c:\Users\dondo\Documents\Project Jarvis
./setup.bat
```

## Step-by-Step Setup

### 1. **Python Virtual Environment**

```bash
# Create virtual environment
python -m venv .venv

# Activate on Windows
.venv\Scripts\activate

# Activate on macOS/Linux
source .venv/bin/activate

# Verify activation (should show .venv prefix)
which python
```

### 2. **Install Python Dependencies**

```bash
# Upgrade pip and setuptools
pip install --upgrade pip setuptools wheel

# Install from requirements
pip install -r requirements.txt

# Verify installation
pip list

# Check specific packages
python -c "import brain; import chromadb; print('All imports OK')"
```

### 3. **Node.js Setup**

```bash
# Check Node version (must be 18+)
node --version

# If version too old, download from https://nodejs.org/

# Install npm dependencies
npm install

# Install development dependencies
npm install --save-dev

# Verify installation
npm list  # Shows dependency tree
```

### 4. **Database Setup (ChromaDB)**

```bash
# Initialize ChromaDB
python brain/setup_db.py

# Or manually
python -c "
import chromadb
client = chromadb.Client()
print('ChromaDB initialized')
"

# Verify database
ls ./data/chromadb/
```

### 5. **Environment Configuration**

Create `.env` file in project root:

```bash
# Copy template
cp .env.example .env

# Edit with your values
nano .env
```

**Required environment variables:**

```
# Python Backend
PYTHON_ENV=development
WORKSPACE_ROOT=C:\Jarvis_Workspace
LOG_LEVEL=INFO
TELEMETRY_ENABLED=true

# Frontend
REACT_APP_API_URL=http://localhost:8000
REACT_APP_WS_URL=ws://localhost:8000/ws

# Database
CHROMA_DB_PATH=./data/chromadb
VECTOR_DIMENSION=384
```

### 6. **Validate Setup**

Run validation script:

```bash
python brain/validate_setup.py
```

Or manually:

```bash
# Test Python imports
python -c "
import brain
import chromadb
import psutil
print('✓ Python imports OK')
"

# Test Node imports
npm run test:setup

# Test WebSocket connection
python brain/test_ws.py &
npm run test:ws

# Test file sandbox
python brain/test_sandbox.py
```

## Database Setup Details

### ChromaDB Initialization

```python
# brain/setup_db.py
import chromadb

def setup_chromadb():
    client = chromadb.Client()
    
    # Create collections for each domain
    dev_collection = client.create_collection(
        name="core_dev",
        metadata={"domain": "Core_Dev", "access_level": "Admin"}
    )
    
    art_collection = client.create_collection(
        name="art_shared",
        metadata={"domain": "Art_Shared", "access_level": "Guest"}
    )
    
    print("✓ ChromaDB collections created")
    return client
```

### Create Workspace Directory

```bash
# Ensure workspace exists with correct permissions
mkdir C:\Jarvis_Workspace
icacls C:\Jarvis_Workspace /grant Users:(F)
```

## Verification Checklist

Run this after setup to verify everything:

```bash
# ✓ Python environment activated
python --version    # Shows Python 3.x

# ✓ Python packages installed
pip list | grep -E "chromadb|psutil|websocket"

# ✓ Node.js ready
node --version       # Shows v18+
npm --version        # Shows npm version

# ✓ Dependencies installed
npm ls --depth=0     # Shows installed packages

# ✓ Database initialized
python -c "import chromadb; print('✓ ChromaDB OK')"

# ✓ Workspace directory exists
test -d C:\Jarvis_Workspace && echo "✓ Workspace OK"

# ✓ Build succeeds
npm run build

# ✓ Tests pass
npm run test
pytest tests/ -q
```

**All should show ✓ marks.**

## Environment-Specific Configuration

### Development
```bash
# Use .env.dev
export PYTHON_ENV=development
export LOG_LEVEL=DEBUG
export REACT_APP_DEV_TOOLS=true
```

### Staging
```bash
# Use .env.staging
export PYTHON_ENV=staging
export LOG_LEVEL=INFO
```

### Production
```bash
# Use .env.prod
export PYTHON_ENV=production
export LOG_LEVEL=WARN
# No debug tools
```

## Starting Development Servers

### Option 1: Individual Servers

```bash
# Terminal 1: Backend
.venv\Scripts\activate
python brain/main.py
# Backend running on http://localhost:8000

# Terminal 2: Frontend
npm run dev
# Frontend running on http://localhost:3000

# Terminal 3: Logs
tail -f ./logs/app.log
```

### Option 2: Combined Startup

```bash
npm run start:dev
# Starts both backend and frontend with live reload
```

### Option 3: Docker (if available)

```bash
docker-compose up -d
# All services running in containers
```

## Troubleshooting

### Issue: `venv` activation doesn't work

**Windows:**
```bash
# Use absolute path
C:\Users\dondo\Documents\Project Jarvis\.venv\Scripts\activate

# Or use python launcher
py -3.11 -m venv .venv
```

### Issue: `pip install` fails with permission error

```bash
# Use user flag
pip install --user -r requirements.txt

# Or upgrade pip first
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Issue: `npm install` slow or failing

```bash
# Clear cache
npm cache clean --force

# Install globally missing packages
npm install -g npm@latest

# Retry with verbose output
npm install --verbose
```

### Issue: ChromaDB connection fails

```bash
# Check database exists
ls -la ./data/chromadb/

# Reset database
rm -rf ./data/chromadb/
python brain/setup_db.py

# Verify with test
python -c "import chromadb; print(chromadb.Client())"
```

### Issue: WebSocket connection refused

```bash
# Check backend is running
netstat -an | grep 8000

# Check firewall isn't blocking
netsh advfirewall show allprofiles

# Check backend logs
tail -f ./logs/backend.log
```

## Performance Tuning

### Python
```bash
# Profile startup time
python -m cProfile brain/main.py

# Optimize imports
pip install import-time-tracer
```

### Node.js
```bash
# Check bundle size
npm run build -- --analyze

# Profile memory
node --inspect=0.0.0.0:9229 node_modules/next/dist/bin/next dev
```

## Cleanup

```bash
# Remove environment without deleting code
rm -rf .venv node_modules

# Clear caches
npm cache clean --force
rm -rf .pytest_cache

# Remove logs
rm -rf ./logs/*

# To truly reset (re-setup after)
rm -rf .env ./data/chromadb
```

## Next Steps

After successful setup:
1. **Run tests**: `npm run test` and `pytest tests/`
2. **Review docs**: Read [DEVELOPMENT.md](./DEVELOPMENT.md)
3. **Try workflow**: Follow [WORKFLOW.md](./WORKFLOW.md)
4. **Start coding**: Pick an issue and begin development

---

**Support**: If setup fails, check logs in `./logs/` and search [Issues](../../issues) for similar problems.
