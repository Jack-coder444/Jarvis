# JARVIS CORE

A local-first personal AI assistant with Gemini/Groq provider fallback, SQLite memory, task planning, a guarded tool registry, a terminal interface and a small web dashboard.

## Current capabilities
- Gemini primary with Groq fallback (configure either or both).
- Multi-turn conversation history persisted locally in SQLite.
- Explicit key/value memory API for user-approved facts.
- Starter task plans.
- Safe built-in tools: UTC time and arithmetic-only calculator.
- Tool registry supports approval gates for future consequential actions.
- Terminal chat and FastAPI dashboard.
- Tests for memory and tool safety.

## Requirements
Python 3.11+ is recommended. Python 3.14 may work depending on provider SDK wheels. Use a virtual environment.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Add your API keys to `.env`. Never commit this file.

## Run
Terminal:
```bash
python main.py
```

Dashboard:
```bash
uvicorn dashboard.app:app --host 127.0.0.1 --port 8000
```
Then open http://127.0.0.1:8000. In Codespaces, use the forwarded port and keep it private.

API docs are available at `/docs`; health check at `/health`.

## Tests
```bash
python -m unittest discover -s tests -v
```

## Memory and privacy
The SQLite database is stored under `memory/jarvis.db` by default and is git-ignored. Conversation history is sent to whichever configured model provider is active when you chat. Do not store passwords, API keys, payment details or other secrets in assistant memory. Clear conversation history with `MemoryStore.clear_messages()`.

## Safety model
The tool registry only exposes explicitly registered tools. Tools marked `requires_approval=True` return a pending approval request rather than executing. Do not register shell execution, arbitrary code execution, purchases, messages, account changes or destructive actions without a specific permission and confirmation design.

## Roadmap
Voice input/output, richer planning and task execution, external integrations, desktop/mobile clients and fine-grained permission management require separate setup and testing. The current dashboard is a starter local control surface, not remote device control.
