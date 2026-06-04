<div align="center">

# 🤖 JARVIS

### The Ultimate Cross-Platform Personal AI Assistant

*Hear. See. Think. Act. — powered entirely by Google Gemini.*

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://www.python.org/)
[![Gemini](https://img.shields.io/badge/Gemini%20API-Live%20Audio-orange?logo=google)](https://aistudio.google.com/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-green)](https://www.riverbankcomputing.com/software/pyqt/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)](#)

</div>

---

Jarvis is a real-time voice AI that **hears you, sees your screen, understands context, and controls your computer** — on any OS, with zero subscriptions. It runs two parallel execution paths: a blazing-fast live voice session and a planning-based autonomous agent pipeline, both powered by Google Gemini.

---

## ✨ What Makes Jarvis Unique

| Feature | Why it stands out |
|---|---|
| **Native Streaming Audio** | Uses Gemini's `gemini-2.5-flash-native-audio-preview-12-2025` — real, low-latency voice, not STT+TTS bolted together |
| **Dual-Pool Key Rotation** | 6 Gemini keys split into audio and compute pools; exhausted keys auto-rotate with reserve promotion — no downtime |
| **Autonomous Agent Pipeline** | LLM planner decomposes goals into multi-step plans, executes tools, injects results between steps, and replans on failure |
| **Full System Control** | Opens apps, controls mouse/keyboard, reads/writes files, manages system settings, automates browsers |
| **Visual Awareness** | Reads your live screen and webcam feed — Jarvis sees what you see |
| **Persistent Long-Term Memory** | Remembers your name, projects, preferences, todos, and relationships across sessions |
| **Code Generation + Execution** | For novel tasks with no built-in tool, Jarvis writes and runs Python code on-the-fly in a sandboxed subprocess |
| **Multilingual Output** | Auto-detects the language of your request and translates all output to match |
| **Hybrid Input** | Seamlessly switch between voice and keyboard — same session, same memory |

---

## 🚀 Feature List

### Voice & Communication
- 🎙️ Real-time bidirectional voice streaming (ultra-low latency)
- 🌍 Multi-language support — speaks and responds in your language
- ⌨️ Hybrid input: voice or keyboard, in the same conversation
- 📎 File upload: drop PDFs, images, or source code for instant analysis

### System Automation
- 🖥️ Open any application by name
- 🖱️ Full mouse and keyboard control (`pyautogui`)
- 📂 File operations: read, write, copy, move, delete, find, disk usage
- 🖥️ System settings: volume, brightness, Wi-Fi, Bluetooth, power
- 🖼️ Desktop management: organize, wallpaper, clean-up

### Intelligence & Research
- 🔍 Web search with DuckDuckGo + Playwright scraping
- ✈️ Live flight search
- 🌤️ Weather reports
- 📺 YouTube: play, summarize, or find trending videos
- 💻 Code helper: write, edit, run, or explain code

### Automation
- 🎮 Steam & Epic Games: update, install, download status, schedule
- 🌐 Browser automation (Playwright): navigate, click, type, scrape
- 📱 Send messages (WhatsApp, etc.)
- ⏰ Reminders with persistent storage
- 📸 Screen and camera visual analysis

### Memory & Adaptation
- 🧠 Persistent long-term memory: identity, preferences, projects, relationships, notes, todos, events, reminders, wishes
- 🔄 Automatic context injection between agent pipeline steps
- 📝 Memory-aware system prompts — Jarvis always "knows you"

### UI & Experience
- 🎨 Adaptive, resizable PyQt6 interface
- 🪟 Transparency controls and customizable layout
- 📋 Live conversation log
- 🔑 First-run setup wizard (enter your API keys via the UI — no config editing required)
- 📊 Pool key status display

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **AI Model** | `gemini-2.5-flash-native-audio-preview-12-2025` (live voice), `gemini-3.5-flash` (compute), `gemini-3.1-flash-lite` (planning/lite tasks) |
| **AI SDK** | `google-genai` (new streaming SDK), `google-generativeai` (legacy SDK) |
| **UI** | PyQt6 |
| **Audio I/O** | `sounddevice` |
| **Browser Automation** | Playwright (Chromium) |
| **Computer Control** | PyAutoGUI, pywinauto |
| **Screen Capture** | mss, PIL/Pillow, OpenCV |
| **Web Scraping** | BeautifulSoup4, DuckDuckGo Search |
| **System Integration** | psutil, pycaw (Windows audio), comtypes, win10toast |
| **Document Handling** | python-pptx |
| **Language** | Python 3.11+ |

---

## 🏗️ Architecture

Jarvis runs **two parallel execution paths** that share the same memory, tools, and key pool:

```
┌─────────────────────────────────────────────────────────────┐
│                         JARVIS                              │
│                                                             │
│   ┌─────────────────────┐   ┌─────────────────────────┐     │
│   │   LIVE VOICE PATH   │   │   AGENT PIPELINE PATH   │     │
│   │     (main.py)       │   │     (agent/)            │     │
│   │                     │   │                         │     │
│   │  User Voice Input   │   │  User Text Goal         │     │
│   │       ↓             │   │       ↓                 │     │
│   │  sounddevice PCM    │   │  TaskQueue              │     │
│   │       ↓             │   │       ↓                 │     │
│   │  Gemini Live API    │   │  Planner (LLM)          │     │
│   │  (WebSocket stream) │   │  → JSON Step Plan       │     │
│   │       ↓             │   │       ↓                 │     │
│   │  Tool Call?         │   │  AgentExecutor          │     │
│   │    → action/        │   │  → _call_tool()         │     │
│   │       ↓             │   │  → _inject_context()    │     │
│   │  Audio Response     │   │       ↓                 │     │
│   │  + Text Log         │   │  Error? → ErrorHandler  │     │
│   └─────────────────────┘   │  → Replan (max 2x)      │     │
│                             └─────────────────────────┘     │
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │                  SHARED LAYER                       │   |
│   │                                                     │   │
│   │  actions/          memory/              config/     │   │
│   │  ├ browser_control ├ memory_manager.py  └ api_keys  │   │
│   │  ├ computer_control ├ key_manager.py                │   │
│   │  ├ file_controller ├ config_manager.py              │   │
│   │  ├ web_search      └ long_term.json                 │   │
│   │  ├ screen_processor                                 │   │
│   │  └ ... (17 tools)                                   │   │
│   └─────────────────────────────────────────────────────┘   │
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │               KEY MANAGER                           │   │
│   │                                                     │   │
│   │   Audio Pool          Compute Pool                  │   │
│   │   [key1] ← active     [key3, key4] ← active         │   │
│   │   [key2] ← reserve    [key5, key6] ← reserve        │   │
│   │   (voice + vision)    (agent + tools)               │   │
│   └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Key Components

| Component | File | Role |
|---|---|---|
| `main.py` | Root | Entry point; live audio session; tool dispatch for voice path |
| `ui.py` | Root | PyQt6 interface: `MainWindow`, `JarvisUI`, `SetupOverlay` |
| `agent/planner.py` | agent/ | LLM-based task decomposition → JSON step plan |
| `agent/executor.py` | agent/ | Step-by-step tool execution, result injection, code generation |
| `agent/error_handler.py` | agent/ | Analyzes failures, decides whether to replan or abort |
| `agent/task_queue.py` | agent/ | Thread-safe queue for agent goals |
| `memory/key_manager.py` | memory/ | Dual-pool key rotation with 429 auto-recovery |
| `memory/memory_manager.py` | memory/ | Read/write long-term memory (`long_term.json`) |
| `memory/config_manager.py` | memory/ | Load/save `config/api_keys.json` |
| `config/__init__.py` | config/ | OS detection, base path resolution |
| `core/prompt.txt` | core/ | System prompt injected into every Gemini session |

---

## 🔄 How a Voice Call is Processed

```
1. User speaks into microphone
        ↓
2. sounddevice captures PCM audio at 16 kHz / mono
        ↓
3. Audio chunks are queued and streamed to Gemini Live WebSocket
        ↓
4. Gemini Live processes the audio stream with:
   - The system prompt (core/prompt.txt)
   - Long-term memory context (formatted by memory_manager)
   - The full tool declaration list (TOOL_DECLARATIONS in main.py)
        ↓
5. Gemini returns one of:
   A) Audio response chunk → played via sounddevice at 24 kHz
   B) Text transcript chunk → logged to UI
   C) Tool call request → dispatched to action module
        ↓
6. If tool call:
   - Routed to the matching action in actions/
   - Action executes (file I/O, web call, system command, etc.)
   - Result returned to Gemini as a tool response
   - Gemini generates final audio reply
        ↓
7. Memory updated if Gemini emits a memory tool call
```

---

## 🤖 How an Agent Task is Processed

```
1. User types a goal in the UI text box
        ↓
2. TaskQueue.add(goal) → background thread picks it up
        ↓
3. AgentExecutor.run(goal):
        ↓
4. Planner.create_plan(goal):
   - Sends goal + tool list to Gemini
   - Gemini returns a JSON array of steps:
     [{"tool": "web_search", "parameters": {"query": "..."}}, ...]
        ↓
5. For each step in the plan:
   a. _inject_context(params, step_results) — fills in content from prior steps
   b. _call_tool(tool, params) — dispatches to actions/ module
   c. result stored in step_results dict
        ↓
6. If a step raises an exception:
   a. ErrorHandler.analyze_error(error, step) → ErrorDecision
   b. If REPLAN → Planner.replan(goal, failed_step, error) → new plan
   c. MAX_REPLAN_ATTEMPTS = 2; after that, abort with error message
        ↓
7. If a tool is missing / goal requires custom logic:
   - executor._run_generated_code(description) is called
   - Gemini writes Python code → saved to a temp file
   - Subprocess runs it with a 120 s timeout
   - Output captured and returned
        ↓
8. Final result displayed in UI log
```

---

## 📁 File Structure

```
Jarvis/
├── main.py                      # Entry point — live voice session
├── ui.py                        # PyQt6 UI (MainWindow, JarvisUI, SetupOverlay)
├── setup.py                     # One-command dependency installer
├── requirements.txt             # Python dependencies
│
├── agent/                       # Autonomous agent pipeline
│   ├── planner.py               # LLM task decomposition
│   ├── executor.py              # Tool execution + code generation
│   ├── error_handler.py         # Error analysis and replan logic
│   └── task_queue.py            # Thread-safe task queue
│
├── actions/                     # Tool implementations (17 tools)
│   ├── open_app.py              # Open any app by name
│   ├── web_search.py            # Web search (DuckDuckGo + scraping)
│   ├── browser_control.py       # Playwright browser automation
│   ├── file_controller.py       # File CRUD + disk utilities
│   ├── file_processor.py        # Upload and analyze files (PDF, images, code)
│   ├── computer_control.py      # Mouse, keyboard, screenshot
│   ├── computer_settings.py     # Volume, brightness, Wi-Fi, Bluetooth
│   ├── screen_processor.py      # Screen + camera visual analysis
│   ├── desktop.py               # Desktop organization
│   ├── send_message.py          # WhatsApp / messaging
│   ├── reminder.py              # Persistent reminders
│   ├── weather_report.py        # Weather via API
│   ├── flight_finder.py         # Live flight search
│   ├── youtube_video.py         # YouTube play / summarize / trending
│   ├── code_helper.py           # Write, edit, run, explain code
│   ├── dev_agent.py             # Developer sub-agent
│   └── game_updater.py          # Steam/Epic game management
│
├── memory/                      # Persistence layer
│   ├── memory_manager.py        # Long-term memory read/write
│   ├── config_manager.py        # API key config read/write
│   ├── key_manager.py           # Dual-pool key rotation
│   └── long_term.json           # ← GITIGNORED (personal memory data)
│
├── config/                      # Configuration
│   ├── __init__.py              # OS detection, BASE_DIR resolution
│   ├── api_keys.json            # ← GITIGNORED (your API keys go here)
│   └── api_keys.example.json    # Template — copy and fill in your keys
│
├── core/
│   └── prompt.txt               # Jarvis system prompt
│
├── tests/                       # pytest test suite
│   └── test_action_modules.py
│
├── keys_to_validate.txt         # ← GITIGNORED (your raw keys for step1)
├── keys_to_validate.txt.example # Template — copy and add your keys
├── step1_validate_keys.py       # Test all 6 keys before writing config
├── step2_write_config.py        # Write validated keys into config/api_keys.json
├── validation_results.json      # ← GITIGNORED (output of step1)
└── .gitignore
```

---

## ⚙️ Setup Guide

### Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.11 or 3.12 |
| pip | Latest |
| A microphone | Required for voice mode |
| Google Gemini API keys | 6 keys recommended (free tier works) |

> **Note:** Jarvis is primarily built for Windows. macOS and Linux are supported for most features, but some system-control tools (volume, Bluetooth, notifications) use Windows-specific libraries.

---

### Step 1 — Get your Gemini API keys

Jarvis uses **6 Gemini API keys** split across two pools for maximum uptime:

| Key slot | Pool | Purpose |
|---|---|---|
| Key 1 | `audio_keys[0]` | **Primary** voice/audio session + screen vision |
| Key 2 | `audio_keys_reserve[0]` | **Reserve** audio — auto-promoted when Key 1 hits quota |
| Key 3 | `compute_keys[0]` | **Primary** agent pipeline + tool calls (round-robin with Key 4) |
| Key 4 | `compute_keys[1]` | **Primary** compute #2 — load-shared with Key 3 |
| Key 5 | `compute_keys_reserve[0]` | **Reserve** compute — auto-promoted when Keys 3/4 hit quota |
| Key 6 | `compute_keys_reserve[1]` | **Reserve** compute #2 |

> You can start with 1 key — Jarvis falls back to it for all pools. More keys = more free quota and zero interruptions.

**How to get free Gemini API keys:**
1. Go to [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Create a project
4. Click **"Create API key"**
5. Copy the key — repeat up to 6 times (use different Google projects for separate quotas)

---

### Step 2 — Clone and install

```bash
git clone https://github.com/Abdul-Basit1212/jarvis.git
cd jarvis

# Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Install all dependencies + Playwright browser
python setup.py
```

---

### Step 3 — Configure your API keys

#### Option A — Setup wizard (recommended)

Run Jarvis and it will prompt you for your Gemini key on first launch:

```bash
python main.py
```

The UI will show a setup screen. Enter your primary Gemini key and click Save. You can add pool keys later via the Settings panel.

---

#### Option B — Manual config (for all 6 keys at once)

**1.** Copy the example file:

```bash
# Windows
copy config\api_keys.example.json config\api_keys.json

# macOS / Linux
cp config/api_keys.example.json config/api_keys.json
```

**2.** Open `config/api_keys.json` and replace the placeholders:

```json
{
  "gemini_api_key": "YOUR_FALLBACK_GEMINI_KEY",

  "audio_keys":         ["YOUR_AUDIO_KEY_1"],
  "audio_keys_reserve": ["YOUR_AUDIO_KEY_2"],

  "compute_keys":         ["YOUR_COMPUTE_KEY_1", "YOUR_COMPUTE_KEY_2"],
  "compute_keys_reserve": ["YOUR_COMPUTE_KEY_3", "YOUR_COMPUTE_KEY_4"],

  "os_system":    "windows",
  "camera_index": 0
}
```

---

#### Option C — Validate keys first (recommended when using 6 keys)

Use the built-in validation scripts to test all keys before writing config:

**1.** Copy the template and add your keys:

```bash
# Windows
copy keys_to_validate.txt.example keys_to_validate.txt

# macOS / Linux
cp keys_to_validate.txt.example keys_to_validate.txt
```

Open `keys_to_validate.txt` and paste your 6 keys — one per line.

**2.** Run validation:

```bash
python step1_validate_keys.py
```

Output example:
```
🔑 Found 6 key(s) to validate.

  Key 1 [...VzA]: ✅ PASS — OK
  Key 2 [...kwA]: ✅ PASS — OK
  Key 3 [...cZQ]: ✅ PASS — OK
  Key 4 [...zkA]: ✅ PASS — OK
  Key 5 [...bwA]: ✅ PASS — OK
  Key 6 [...wsQ]: ✅ PASS — OK

Passing: 6/6
Failing: 0/6
```

**3.** Write passing keys to config:

```bash
python step2_write_config.py
```

This automatically distributes passing keys into the correct pool slots.

---

### Step 4 — Launch

```bash
python main.py
```

Jarvis will open the UI. Click the microphone button to start a voice session, or type a goal into the agent text box.

---

## 🔑 API Key Configuration Reference

All keys live in `config/api_keys.json` (gitignored). The full schema:

```json
{
  "gemini_api_key":        "string — fallback key used if pools are empty",
  "audio_keys":            ["array — active audio keys (voice + vision), round-robin"],
  "audio_keys_reserve":    ["array — promoted automatically when audio pool hits 429"],
  "compute_keys":          ["array — active compute keys (agent pipeline), round-robin"],
  "compute_keys_reserve":  ["array — promoted automatically when compute pool hits 429"],
  "os_system":             "windows | mac | linux",
  "camera_index":          0
}
```

**How key rotation works:**
- Active keys are used round-robin
- When a key hits a `ResourceExhausted` (429) error, it is automatically removed from the active pool
- The first reserve key is promoted to active
- This continues until all keys are exhausted, at which point Jarvis falls back to `gemini_api_key`
- No manual intervention required — Jarvis handles quota limits transparently

---

## 🧪 Running Tests

```bash
pytest tests/ -v
pytest tests/ --cov=. --cov-report=html
```

---

## 📋 Requirements

See [`requirements.txt`](requirements.txt) for the full list. Key dependencies:

```
google-genai          # Gemini Live audio streaming
google-generativeai   # Gemini text generation
pyqt6                 # UI framework
sounddevice           # Audio I/O
playwright            # Browser automation
pyautogui             # Computer control
opencv-python         # Computer vision
mss                   # Screen capture
beautifulsoup4        # Web scraping
duckduckgo-search     # Search backend
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

Please ensure:
- No API keys or secrets are committed (all key files are gitignored)
- New tools follow the action module signature: `def my_tool(parameters: dict, player, speak=None) -> str | None`
- Path resolution uses `get_base_dir()` and `BASE_DIR` — never hardcoded paths

---

## 📄 License

This project is provided as-is for personal use. See [LICENSE](LICENSE) if present.

---

<div align="center">
Built with ❤️ and powered by Google Gemini
</div>
