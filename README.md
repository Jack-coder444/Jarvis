# JARVIS CORE

A free-first personal AI assistant with Gemini/Groq provider fallback, SQLite memory, planning, guarded tools, a futuristic dashboard, Gemini Live voice bridge and an isolated browser prototype.

## Current capabilities

- Gemini primary with Groq fallback (configure either or both).
- Multi-turn conversation history persisted locally in SQLite.
- Explicit long-term memory commands in chat:
  - `Remember that my favourite colour is blue.`
  - `What is my favourite colour?`
  - `Forget my favourite colour.`
- Dashboard controls to save and inspect named facts.
- JARVIS desktop shell with a Start menu, application launcher, movable/minimisable windows, taskbar dock, settings, four themes and reduced-motion mode.
- Installable Progressive Web App shell with a standalone home-screen experience, app icon and offline-cached dashboard shell. API responses are deliberately never cached.
- Gemini Live real-time voice bridge. The API key stays on the server; browser microphone audio is proxied over a WebSocket. Free-tier availability and quotas depend on Google.
- Browser speech-recognition and speech-synthesis fallback when Gemini Live/WebSocket is unavailable (browser support varies).
- Playwright browser controller with public-page navigation, screenshots, safe link navigation and labelled text/search/URL field filling. It blocks common consequential link labels and sensitive field types; it never submits forms.
- Task planner app with AI-generated ordered steps when a provider is configured, and a deterministic starter-plan fallback when offline.
- Safe built-in tools: UTC time and arithmetic-only calculator.
- Tool registry supports explicit approval/rejection gates for consequential actions.
- FastAPI APIs for chat, status, plans, health, memory, live voice, tools, workspace files and browser control.
- Automated unit and API integration tests, including workspace path safety, desktop UI contracts, PWA routes and browser restrictions.
- GitHub Actions workflow runs the unit tests on pushes and pull requests.

## Requirements

Python 3.11+ recommended. Use a virtual environment.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Add your API keys to `.env`. Never commit this file. For Gemini Live, the same `GEMINI_API_KEY` is used. The optional `GEMINI_LIVE_MODEL` defaults to `gemini-3.8-live`.

## Install the optional cloud browser

```bash
bash scripts/install_browser.sh
```

This installs Playwright and Chromium for the browser controller. For a visual Linux desktop, use the Docker Compose setup below. See [cloud/README.md](cloud/README.md) for the persistent VM/Kasm option and free-tier caveats.

## Run

Terminal:

```bash
python main.py
```

Start the dashboard and optional Linux desktop together:

```bash
bash scripts/start_jarvis.sh
```

The launcher starts the Docker desktop when Docker Compose is available, then starts the dashboard and checks its health endpoint. Open the forwarded port 8000 in Codespaces. Keep ports 8000 and 6080 private. The dashboard is responsive and can be opened on a phone. The Codespace still needs to be running.

## Voice

Press **Start live voice** and allow microphone access. The browser streams microphone audio to the FastAPI backend, which connects to Gemini Live. Audio is returned to the browser for playback. The API key is never placed in frontend JavaScript.

The free Gemini API tier has usage quotas and its free-tier content may be used to improve Google's products. Do not use it for confidential conversations, passwords, payment details or sensitive personal information. See Google's current [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and [Live API documentation](https://docs.cloud.google.com/gemini/platform/models/live-api) before use. If the Live API quota or Codespaces WebSocket connection is unavailable, JARVIS attempts browser speech recognition plus browser speech synthesis. If the browser does not support speech recognition, typed chat and Read response aloud remain available.

Microphone access generally requires HTTPS or localhost. Codespaces forwarded ports provide HTTPS. Browser speech recognition availability varies by browser and device; some implementations send audio to the browser vendor's speech service.

## Cloud desktop container

A lightweight XFCE/Chromium Linux desktop can run beside the dashboard in the Codespace using Docker Compose. Start it with `bash scripts/start_desktop.sh`; the script creates a private VNC password in the ignored `.env` file. Open the private forwarded port 6080 to use the desktop. JARVIS can attach its Playwright controller to the same Chromium session through a loopback-only DevTools port. See [cloud desktop setup](cloud/README.md) for resource and security limitations.

## API safety

The dashboard rejects cross-origin state-changing browser requests and checks the WebSocket origin when one is supplied. Live voice frames are size-limited and validated before decoding. Keep the forwarded Codespaces port **private**. These checks are defence-in-depth, not a substitute for authentication or a production security review; do not expose the prototype publicly or connect sensitive accounts.

## Safe built-in tools

JARVIS currently exposes a small explicit tool registry with a UTC clock and arithmetic-only calculator. The chat recognises simple time and calculation requests, while the dashboard API exposes tool discovery, execution and approval/rejection routes. The desktop's **Approvals** app lists pending actions with their arguments so you can approve or reject them. Tool handlers must be explicitly registered by the application; the model cannot run arbitrary shell commands or invent a tool. Approval requests are held in process memory and are not durable across server restarts.

## Desktop customisation

The **Settings** app provides four colour themes (Stark blue, Violet, Amber and Ice) plus a reduced-motion option. These preferences are saved locally in the browser and do not change the server-side configuration.

## Workspace file manager

The desktop's **Files** app can list, open and save UTF-8 text files under the dedicated `workspace/` directory. It supports common text formats such as Markdown, text, JSON, CSV, Python, HTML, CSS, JavaScript and YAML. Paths are confined to that directory; hidden files, symlinks, unsupported file types and files over 1 MB are blocked. Replacing an existing file requires an explicit confirmation in the UI.

This is a project workspace, not a general-purpose file manager for the host or the user's personal device. It does not expose the repository's secrets or arbitrary filesystem paths.

## JARVIS desktop shell

The dashboard now includes a desktop-style application launcher and movable windows. Use the **Start** button to launch Assistant, Cloud Browser, Memory or System Monitor. Window title bars can be dragged, and each window has minimise and close controls. On desktop, use Ctrl/Cmd + K to open the application launcher. The layout adapts to mobile screens.

This is a browser-based desktop shell running inside the JARVIS web app; it is not a replacement operating system or a persistent remote VM. Its apps use the existing JARVIS API and remain subject to the documented server, provider and browser limitations.

## Install JARVIS as an app

The dashboard includes a Progressive Web App manifest, app icon and service worker. In a supported browser, use the browser's **Install app** option. On iPhone/iPad, open the dashboard in Safari, tap **Share**, then **Add to Home Screen**.

The installed app is a shortcut and standalone web-app shell, not a separate operating system. The Codespace and dashboard server must still be running for AI, memory, browser and voice features to work. The service worker caches only the dashboard shell; it deliberately does not cache API responses or private memory.

## Browser controls

The dashboard's Cloud Browser app can open a public website, display a screenshot and extract visible page text. It can also open ordinary HTTP/HTTPS links and fill labelled text, search or URL fields. It blocks common consequential link labels and sensitive field labels, and it never submits forms. Private/local network destinations, embedded credentials, password/payment fields and unsupported input types are blocked. These guardrails reduce risk but do not guarantee every public link is harmless.

From chat, use explicit commands such as:
- `open website https://example.com`
- `click link "Documentation"`
- `fill field "Search" with "JARVIS"`

If the optional Linux desktop container is running, Playwright can attach to its visible Chromium session using a localhost-only DevTools endpoint. Otherwise it launches an isolated headless browser. It does not provide arbitrary OS control, unrestricted clicking, downloads or autonomous computer use. Do not use it for banking, primary email, password managers or other sensitive accounts.

## API endpoints

- `/health` — health check
- `/docs` — FastAPI API documentation
- `/api/status` — provider and system status
- `/api/chat` — chat
- `/api/plan` — starter plan generation
- `/api/memory` — read/write saved facts
- `/api/voice/status` — voice configuration and fallback status
- `/api/voice/live` — Gemini Live WebSocket (also accepts a trailing slash)
- `/api/browser/status` — browser status
- `/api/browser/open` — navigate and inspect a public page
- `/api/browser/click-link` — open an ordinary labelled link subject to safety checks
- `/api/browser/fill-field` — fill a labelled text/search/URL field without submitting
- `/api/browser/close` — close the browser session
- `/api/files` and `/api/files/read` — list and read workspace text files
- `/api/files/write` — create or replace a workspace text file
- `/api/tools` and `/api/tools/run` — discover and run explicitly registered tools
- `/api/tools/approve` and `/api/tools/reject` — handle pending approval requests

## Tests

```bash
python -m unittest discover -s tests -v
```

The current suite contains 72 tests. GitHub Actions runs the Python tests and validates/builds the Linux desktop container.

## Memory and privacy

The SQLite database is stored under `memory/jarvis.db` and is git-ignored. Conversation history and voice transcripts are stored locally in this database. Typed chat is sent to whichever configured model provider is active. Live voice audio is sent to Gemini when enabled. Do not store passwords, API keys, payment details or other secrets in assistant memory. Clear history with `MemoryStore.clear_messages()`; clear facts with `MemoryStore.clear_facts()`.

## Safety and limitations

Only explicitly registered tools can run. Tools marked `requires_approval=True` return a pending approval request rather than executing. No arbitrary shell execution, purchases, sending messages, account changes or destructive actions are enabled. The cloud browser currently provides user-initiated navigation and read-only inspection only; it is not yet controlled autonomously by the AI. The Codespaces Linux desktop is temporary and stops with the Codespace. A persistent cloud desktop requires a separately provisioned VM; setup notes and Kasm alternatives are in [cloud/README.md](cloud/README.md).

Free tiers are limited and can change. Never enable paid usage or expose credentials without reviewing the provider's terms and setting spending controls.
