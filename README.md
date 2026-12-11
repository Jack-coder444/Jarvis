# JARVIS CORE

A local-first personal AI assistant with Gemini/Groq provider fallback, SQLite memory, task planning, a guarded tool registry, terminal chat and a FastAPI dashboard.

## Current capabilities
- Gemini primary with Groq fallback (configure either or both).
- Multi-turn conversation history persisted locally in SQLite.
- Explicit long-term memory commands in chat:
  - `Remember that my favourite colour is blue.`
  - `What is my favourite colour?`
  - `Forget my favourite colour.`
- Dashboard controls to save and inspect named facts.
- Browser voice input where the browser supports SpeechRecognition; browser text-to-speech for spoken replies.
- Starter task plans.
- Safe built-in tools: UTC time and arithmetic-only calculator.
- Tool registry supports approval gates for future consequential actions.
- FastAPI endpoints for chat, status, plans, health and memory.
- Unit tests for memory, planning and tool safety.

## Requirements
Python 3.11+ recommended. Use a virtual environment.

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
uvicorn dashboard.app:app --host 0.0.0.0 --port 8000
```
Open the forwarded port in Codespaces. Keep the port private. The browser's speech recognition support varies; the dashboard displays a message if unavailable. Browser speech-to-text may use the browser vendor's service, so do not dictate sensitive information.

API docs: `/docs`; health check: `/health`.

## Tests
```bash
python -m unittest discover -s tests -v
```

## Memory and privacy
The SQLite database is stored under `memory/jarvis.db` and is git-ignored. Conversation history is sent to whichever configured model provider is active when you chat. Do not store passwords, API keys, payment details or other secrets in assistant memory. Clear history with `MemoryStore.clear_messages()`; clear facts with `MemoryStore.clear_facts()`.

## Safety and limitations
Only explicitly registered tools can run. Tools marked `requires_approval=True` return a pending approval request rather than executing. No arbitrary shell execution, purchases, sending messages, account changes or destructive actions are enabled. The dashboard is a control surface for this assistant, not remote control of your phone or computer. Browser voice support varies by browser/device. External integrations and fully autonomous multi-step execution are not implemented yet.
