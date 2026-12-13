"""JARVIS CORE dashboard, chat API, Live voice bridge and safe cloud browser."""
from __future__ import annotations

import asyncio
import base64

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from config import settings
from core.agent import JarvisAgent
from core.cloud_browser import cloud_browser
from core.workspace_files import workspace_files

app = FastAPI(
    title="JARVIS CORE",
    version="0.4.0",
    description="Free-first personal AI assistant with voice and isolated browser prototype",
)
agent = JarvisAgent()


@app.middleware("http")
async def protect_state_changing_requests(request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        host = request.headers.get("host")
        if origin and host:
            from urllib.parse import urlparse
            if urlparse(origin).netloc.lower() != host.lower():
                return JSONResponse({"detail": "Cross-origin state changes are blocked."}, status_code=403)
    return await call_next(request)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class PlanRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=4000)


class RememberRequest(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=2000)


class BrowserOpenRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2000)

class BrowserClickRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200)


class BrowserFillRequest(BaseModel):
    label: str = Field(min_length=1, max_length=100)
    value: str = Field(max_length=1000)

class WorkspaceWriteRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(max_length=1000000)
    overwrite: bool = False

class ToolRunRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    arguments: dict = Field(default_factory=dict)


class ToolApprovalRequest(BaseModel):
    approval_id: str = Field(min_length=1, max_length=80)


@app.get("/", response_class=HTMLResponse)
def home():
    return DASHBOARD_HTML


@app.get("/api/status")
def status():
    data = agent.status()
    data.update({
        "dashboard": "online",
        "live_voice": bool(settings.GEMINI_API_KEY),
        "live_voice_model": settings.GEMINI_LIVE_MODEL if settings.GEMINI_API_KEY else None,
        "cloud_browser": "playwright optional; install browser to enable",
        "execution_mode": "approval-first prototype",
    })
    return data


@app.post("/api/chat")
async def chat(request: ChatRequest):
    try:
        browser_result = await agent.browser_command(request.message, cloud_browser)
        if browser_result is not None:
            return browser_result
        answer = await asyncio.to_thread(agent.respond, request.message)
        return {"answer": answer}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Assistant unavailable: {exc}") from exc


@app.post("/api/plan")
def plan(request: PlanRequest):
    return agent.create_plan(request.goal)


@app.get("/api/memory")
def get_memory():
    return {"facts": agent.memory.all_facts()}


@app.post("/api/memory")
def save_memory(request: RememberRequest):
    try:
        agent.memory.remember(request.key, request.value)
        return {"ok": True, "message": f"Saved fact: {request.key}"}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/memory/{key}")
def forget_memory(key: str):
    return {"deleted": agent.memory.forget(key)}


@app.get("/api/tools")
def list_tools():
    return {"tools": agent.tools.descriptions()}


@app.post("/api/tools/run")
def run_tool(request: ToolRunRequest):
    try:
        return agent.tools.run(request.name, request.arguments)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/tools/pending")
def pending_tool_approvals():
    return {"pending": agent.tools.pending_approvals()}


@app.post("/api/tools/approve")
def approve_tool(request: ToolApprovalRequest):
    try:
        return agent.tools.approve(request.approval_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/tools/reject")
def reject_tool(request: ToolApprovalRequest):
    return {"rejected": agent.tools.reject(request.approval_id)}


@app.get("/api/files")
def list_workspace_files(path: str = ""):
    try:
        return workspace_files.list(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/files/read")
def read_workspace_file(path: str):
    try:
        return workspace_files.read(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/files/write")
def write_workspace_file(request: WorkspaceWriteRequest):
    try:
        return workspace_files.write(request.path, request.content, overwrite=request.overwrite)
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/browser/status")
async def browser_status():
    return await cloud_browser.status()


@app.post("/api/browser/open")
async def browser_open(request: BrowserOpenRequest):
    try:
        return await cloud_browser.open(request.url)
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Playwright is not installed. Run: pip install -r requirements.txt && playwright install chromium",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Browser navigation failed: {exc}") from exc


@app.post("/api/browser/click-link")
async def browser_click_link(request: BrowserClickRequest):
    try:
        return await cloud_browser.click_link(request.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Browser link navigation failed: {exc}") from exc


@app.post("/api/browser/fill-field")
async def browser_fill_field(request: BrowserFillRequest):
    try:
        return await cloud_browser.fill_field(request.label, request.value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Browser field fill failed: {exc}") from exc


@app.post("/api/browser/close")
async def browser_close():
    await cloud_browser.close()
    return {"closed": True}


@app.get("/api/voice/status")
def voice_status():
    return {
        "websocket_route": "/api/voice/live",
        "configured": bool(settings.GEMINI_API_KEY),
        "model": settings.GEMINI_LIVE_MODEL if settings.GEMINI_API_KEY else None,
        "fallback": "browser speech recognition and speech synthesis",
    }


@app.get("/api/voice/live")
def live_voice_http_help():
    return {"detail": "This endpoint requires a WebSocket connection.", "websocket": "/api/voice/live", "status": "/api/voice/status"}


@app.websocket("/api/voice/live/")
@app.websocket("/api/voice/live")
async def live_voice(websocket: WebSocket):
    """Proxy PCM audio to Gemini Live without exposing the API key to the browser."""
    origin = websocket.headers.get("origin")
    host = websocket.headers.get("host")
    if origin and host:
        from urllib.parse import urlparse
        if urlparse(origin).netloc.lower() != host.lower():
            await websocket.close(code=1008)
            return
    await websocket.accept()
    if not settings.GEMINI_API_KEY:
        await websocket.send_json({"type": "error", "message": "Add GEMINI_API_KEY to your private .env file."})
        await websocket.close(code=1011)
        return

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options={"api_version": "v1beta"},
        )
        saved_facts = agent.memory.all_facts()
        voice_instructions = settings.SYSTEM_PROMPT
        if saved_facts:
            voice_instructions += "\n\nRelevant saved user facts: " + str(saved_facts)
        live_config = {
            "response_modalities": ["AUDIO"],
            "system_instruction": voice_instructions,
            "input_audio_transcription": {},
            "output_audio_transcription": {},
        }
        async with client.aio.live.connect(
            model=settings.GEMINI_LIVE_MODEL,
            config=live_config,
        ) as session:
            await websocket.send_json({"type": "ready", "model": settings.GEMINI_LIVE_MODEL})

            async def send_audio():
                while True:
                    payload = await websocket.receive_json()
                    if payload.get("type") == "audio" and payload.get("data"):
                        encoded = payload["data"]
                        if not isinstance(encoded, str) or len(encoded) > 180000:
                            await websocket.send_json({"type": "error", "message": "Audio frame exceeds the allowed size."})
                            continue
                        try:
                            audio = base64.b64decode(encoded, validate=True)
                        except (ValueError, TypeError):
                            await websocket.send_json({"type": "error", "message": "Invalid audio frame."})
                            continue
                        if len(audio) > 128000:
                            await websocket.send_json({"type": "error", "message": "Audio frame exceeds the allowed size."})
                            continue
                        await session.send_realtime_input(
                            audio=types.Blob(data=audio, mime_type="audio/pcm;rate=16000")
                        )

            async def receive_audio():
                while True:
                    async for message in session.receive():
                        server_content = getattr(message, "server_content", None)
                        if not server_content:
                            continue
                        input_transcription = getattr(server_content, "input_transcription", None)
                        if input_transcription and getattr(input_transcription, "text", None):
                            heard = input_transcription.text.strip()
                            if heard:
                                agent.memory.add_message("user", heard)
                                await websocket.send_json({
                                    "type": "transcript", "role": "user", "text": heard,
                                })
                        output_transcription = getattr(server_content, "output_transcription", None)
                        if output_transcription and getattr(output_transcription, "text", None):
                            spoken = output_transcription.text.strip()
                            if spoken:
                                agent.memory.add_message("assistant", spoken)
                                await websocket.send_json({
                                    "type": "transcript", "role": "assistant", "text": spoken,
                                })
                        model_turn = getattr(server_content, "model_turn", None)
                        if model_turn:
                            for part in model_turn.parts or []:
                                inline = getattr(part, "inline_data", None)
                                if inline and inline.data:
                                    await websocket.send_json({
                                        "type": "audio",
                                        "data": base64.b64encode(inline.data).decode("ascii"),
                                    })
                        if getattr(server_content, "interrupted", False):
                            await websocket.send_json({"type": "interrupted"})

            await asyncio.gather(send_audio(), receive_audio())
    except WebSocketDisconnect:
        return
    except Exception as exc:
        try:
            await websocket.send_json({"type": "error", "message": str(exc)[:500]})
            await websocket.close(code=1011)
        except Exception:
            pass


@app.get("/health")
def health():
    return {"ok": True, "service": "JARVIS CORE"}


DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#050b16"><title>JARVIS CORE</title>
<style>
:root{color-scheme:dark;--bg:#050b16;--panel:rgba(11,24,43,.78);--line:rgba(75,157,220,.22);--cyan:#54d9ff;--blue:#438dff;--muted:#829bb8;--text:#e8f5ff;--green:#65e6b0;--amber:#ffc66d}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% 38%,#102746 0%,#081526 36%,#050b16 78%);color:var(--text);font:14px/1.5 Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;min-height:100vh}
body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.12;background-image:linear-gradient(rgba(87,171,226,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(87,171,226,.16) 1px,transparent 1px);background-size:42px 42px;mask-image:linear-gradient(to bottom,black,transparent 90%)}
header{height:68px;padding:0 26px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;background:rgba(4,11,21,.72);backdrop-filter:blur(18px);position:sticky;top:0;z-index:5}
.brand{display:flex;align-items:center;gap:12px;letter-spacing:.2em;font-weight:800}.brand-mark{width:31px;height:31px;border:1px solid var(--cyan);border-radius:50%;display:grid;place-items:center;color:var(--cyan);box-shadow:0 0 20px #35bff455;font-size:18px}
.header-right{display:flex;gap:18px;align-items:center;color:var(--muted);font-size:12px}.status-dot{display:inline-block;width:7px;height:7px;background:var(--green);border-radius:50%;margin-right:7px;box-shadow:0 0 12px var(--green)}
main{max-width:1440px;margin:auto;padding:24px 24px 100px;display:grid;grid-template-columns:minmax(220px,270px) minmax(340px,1fr) minmax(230px,290px);gap:18px}
.panel{background:linear-gradient(150deg,rgba(15,34,57,.86),rgba(7,17,32,.84));border:1px solid var(--line);border-radius:16px;box-shadow:0 14px 50px #0003;backdrop-filter:blur(16px);overflow:hidden}
.panel-head{padding:15px 17px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;color:#b7d6f2;font-size:11px;letter-spacing:.16em;text-transform:uppercase}
.panel-body{padding:16px}.eyebrow{font-size:10px;letter-spacing:.2em;color:var(--cyan);text-transform:uppercase}
.left,.right{display:flex;flex-direction:column;gap:18px}.stat{display:flex;justify-content:space-between;gap:8px;padding:10px 0;border-bottom:1px solid #ffffff0d}.stat:last-child{border:0}.stat span:first-child{color:var(--muted)}.stat strong{font-size:12px;font-weight:600;text-align:right}
.pill{border:1px solid var(--line);border-radius:999px;padding:4px 9px;color:var(--green);font-size:10px;letter-spacing:.08em}
.core-panel{min-height:540px;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;padding:28px 20px 20px;position:relative}
.core-panel:before,.core-panel:after{content:"";position:absolute;width:78%;height:1px;left:11%;background:linear-gradient(90deg,transparent,var(--cyan),transparent);opacity:.35}
.core-panel:before{top:18px}.core-panel:after{bottom:18px}
.core-wrap{height:280px;width:280px;position:relative;display:grid;place-items:center;margin:16px auto 10px}
.orbit{position:absolute;border:1px solid #59caff45;border-radius:50%;inset:9px;animation:spin 24s linear infinite}
.orbit.o2{inset:27px;border-style:dashed;border-color:#59caff55;animation-direction:reverse;animation-duration:36s}
.orbit.o3{inset:49px;border-color:#438dff65;animation-duration:16s}
.orbit:before,.orbit:after{content:"";position:absolute;width:6px;height:6px;border-radius:50%;background:var(--cyan);box-shadow:0 0 14px var(--cyan);top:14%;left:16%}
.orbit:after{top:auto;left:auto;right:12%;bottom:18%;width:4px;height:4px}
.core-glow{position:absolute;inset:65px;border-radius:50%;background:radial-gradient(circle,#1a8dca55 0%,#1166a833 42%,transparent 72%);filter:blur(7px)}
.core-ring{width:150px;height:150px;border-radius:50%;border:2px solid #69dcffb0;display:grid;place-items:center;position:relative;box-shadow:0 0 25px #39c9ff55,inset 0 0 28px #39c9ff22;background:radial-gradient(circle,#16466b99,#07172b 70%);transition:.3s}
.core-ring:before{content:"";position:absolute;inset:9px;border:1px solid #7be4ff55;border-radius:50%}
.core-ring:after{content:"";position:absolute;inset:-8px;border:1px dashed #5bbfff55;border-radius:50%;animation:spin 14s linear infinite}
.core-symbol{font-size:47px;color:#a9efff;text-shadow:0 0 22px var(--cyan);font-weight:200}
body.listening .core-ring{box-shadow:0 0 55px #42dcff99,inset 0 0 38px #42dcff55;transform:scale(1.035)}
body.speaking .core-ring{box-shadow:0 0 60px #438dffbb,inset 0 0 42px #438dff66}
@keyframes spin{to{transform:rotate(360deg)}}
.wave{display:flex;align-items:center;justify-content:center;gap:4px;height:32px;margin:6px auto 12px}.wave i{width:3px;height:7px;border-radius:4px;background:var(--cyan);opacity:.65}
body.listening .wave i,body.speaking .wave i{animation:wave .7s ease-in-out infinite alternate}
.wave i:nth-child(3n){animation-delay:.15s}.wave i:nth-child(2n){animation-delay:.3s}
@keyframes wave{to{height:27px;opacity:1;box-shadow:0 0 9px var(--cyan)}}
.core-state{letter-spacing:.25em;font-size:11px;color:var(--cyan);text-transform:uppercase}.core-caption{color:var(--muted);font-size:12px;margin-top:5px;text-align:center}
.actions{display:flex;flex-wrap:wrap;justify-content:center;gap:9px;margin:18px 0 6px}
button{border:1px solid #4c9bcf66;background:linear-gradient(145deg,#153b5b,#10243b);color:#dff7ff;border-radius:9px;padding:10px 15px;font-weight:650;cursor:pointer;transition:.18s}
button:hover{border-color:var(--cyan);box-shadow:0 0 18px #3ccaff25;transform:translateY(-1px)}button.primary{background:linear-gradient(120deg,#176a9c,#2454a0);border-color:#5bd8ff88}button.danger{border-color:#f17e7e55;background:#401f2a}button:disabled{opacity:.45;cursor:not-allowed;transform:none}
textarea,input{width:100%;background:#071322;border:1px solid #31506e;border-radius:9px;color:var(--text);padding:12px;font:inherit;outline:none}textarea:focus,input:focus{border-color:var(--cyan);box-shadow:0 0 0 3px #54d9ff12}
textarea{resize:vertical;min-height:78px}.chat-answer{white-space:pre-wrap;overflow-wrap:anywhere;color:#d9eaff;max-height:260px;overflow:auto;font-size:13px;margin-top:12px}
.chat-meta{display:flex;justify-content:space-between;color:var(--muted);font-size:10px;margin-top:8px}
.memory-list{max-height:150px;overflow:auto;color:#bfd5eb;font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere}
.browser-shot{width:100%;aspect-ratio:16/10;object-fit:contain;background:#02070e;border:1px solid var(--line);border-radius:8px;margin-top:10px;display:none}
.browser-text{max-height:130px;overflow:auto;white-space:pre-wrap;color:#a9bfd5;font-size:11px;margin-top:8px}
.note{color:var(--muted);font-size:11px;line-height:1.5}.task-item{padding:10px 0;border-bottom:1px solid #ffffff0d}.task-item:last-child{border:0}
#desktopDock{position:fixed;z-index:20;left:50%;bottom:14px;transform:translateX(-50%);display:flex;gap:7px;align-items:center;padding:9px 12px;border:1px solid #57cfff55;border-radius:18px;background:rgba(5,16,30,.88);box-shadow:0 12px 40px #0009,0 0 24px #1b9bc522;backdrop-filter:blur(20px);max-width:calc(100vw - 20px)}
#desktopDock button{min-width:78px;padding:9px 12px;font-size:11px;background:linear-gradient(145deg,#102d48,#0a1b30)}
#desktopDock button.active{border-color:var(--cyan);color:#fff;box-shadow:0 0 16px #54d9ff44}
.window-focus{outline:1px solid #54d9ff66;box-shadow:0 0 30px #1a9ed522,0 14px 50px #0005}
footer{max-width:1440px;margin:0 auto;padding:0 24px 25px;color:#627b96;font-size:10px;display:flex;justify-content:space-between;gap:12px}
@media(max-width:1050px){main{grid-template-columns:220px minmax(300px,1fr)}.right{grid-column:1/-1;display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:700px){main{padding-bottom:112px}#desktopDock{bottom:8px;gap:3px;padding:6px}#desktopDock button{min-width:0;padding:9px 10px;font-size:10px}header{height:58px;padding:0 14px}.header-right{gap:8px;font-size:10px}main{padding:12px;display:flex;flex-direction:column;gap:12px}.core-panel{order:0;min-height:450px;padding:22px 12px}.left{order:1;display:grid;grid-template-columns:1fr 1fr;gap:10px}.right{order:2;display:flex}.core-wrap{width:238px;height:238px}.core-ring{width:132px;height:132px}.core-symbol{font-size:40px}.panel-body{padding:13px}.panel-head{padding:12px 14px}footer{padding:0 14px 18px;flex-direction:column}.left .panel{min-width:0}.stat{font-size:11px}.stat strong{font-size:10px}}
 
#desktopDock{left:50%;right:auto;bottom:12px;transform:translateX(-50%);z-index:120}
#startMenu{position:fixed;z-index:150;left:16px;bottom:76px;width:min(340px,calc(100vw - 32px));padding:14px;border:1px solid #54d9ff66;border-radius:18px;background:rgba(5,16,30,.97);box-shadow:0 18px 60px #000b,0 0 32px #1b9bc533;backdrop-filter:blur(24px);display:none}
#startMenu.open{display:block;animation:menuIn .16s ease-out}
@keyframes menuIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
.start-title{display:flex;justify-content:space-between;align-items:center;padding:7px 8px 13px;border-bottom:1px solid var(--line);letter-spacing:.14em;font-size:11px;color:var(--cyan)}
.start-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding-top:12px}
.start-grid button{min-height:62px;text-align:left;display:flex;align-items:center;gap:10px;padding:10px;background:#0b2037}
.start-grid button span:first-child{font-size:20px;color:var(--cyan)}
.panel.is-windowed{position:fixed!important;z-index:80!important;margin:0!important;display:flex!important;flex-direction:column;max-height:min(78vh,760px);overflow:hidden;resize:both;min-width:260px;min-height:170px;width:min(440px,calc(100vw - 24px));box-shadow:0 24px 80px #000b,0 0 28px #39c9ff20}
.panel.is-windowed .panel-body{overflow:auto}
.panel.is-windowed.window-front{z-index:100!important;outline:1px solid #54d9ff88}
.panel.is-minimized{display:none!important}
.panel-head{cursor:grab;user-select:none;touch-action:none}
.window-controls{display:flex;gap:5px;align-items:center;margin-left:auto}
.window-controls button{width:23px;height:23px;padding:0;border-radius:50%;font-size:12px;line-height:1;display:grid;place-items:center;background:#10243b}
.window-controls button.close-window{color:#ff9c9c;border-color:#ff9c9c55}
.window-controls button:hover{transform:none}
#desktopDock button[data-start]{border-color:#54d9ff88;background:linear-gradient(145deg,#14547a,#10243b);font-weight:800}
@media(max-width:700px){#desktopDock{left:8px;right:8px;bottom:8px;transform:none;justify-content:space-around}#desktopDock button{flex:1;min-width:0;padding:9px 5px;font-size:9px}#startMenu{left:8px;bottom:66px;width:min(340px,calc(100vw - 16px))}.panel.is-windowed{left:8px!important;top:70px!important;width:calc(100vw - 16px)!important;max-height:calc(100dvh - 150px);resize:none}}

body[data-theme="violet"]{--cyan:#c6a0ff;--blue:#8c72ff;--line:rgba(160,120,255,.25);--green:#8ee6c1}
body[data-theme="amber"]{--cyan:#ffc66d;--blue:#e79a37;--line:rgba(255,190,95,.24);--green:#a7e6a2}
body[data-theme="ice"]{--cyan:#a8e7ff;--blue:#75c8e8;--line:rgba(168,231,255,.25);--green:#8ee6c1}
body[data-motion="reduced"] *,body[data-motion="reduced"] *:before,body[data-motion="reduced"] *:after{animation-duration:.01ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important;transition-duration:.01ms!important}

</style><link rel="manifest" href="/manifest.webmanifest">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="JARVIS CORE">
<link rel="apple-touch-icon" href="/icon.svg">
</head>
<body>
<header><div class="brand"><div class="brand-mark">✧</div><span>JARVIS <span style="color:var(--cyan)">CORE</span></span></div>
<div class="header-right"><span><i class="status-dot"></i><span id="connection">CONNECTING</span></span><span id="clock">--:--:--</span></div></header>
<main>
<aside class="left">
<section class="panel" id="systemWindow"><div class="panel-head">System telemetry <span class="pill">LIVE</span></div><div class="panel-body">
<div class="stat"><span>AI provider</span><strong id="provider">Checking</strong></div><div class="stat"><span>Model</span><strong id="model">—</strong></div><div class="stat"><span>Memory facts</span><strong id="factCount">—</strong></div><div class="stat"><span>Voice engine</span><strong id="voiceEngine">Browser fallback</strong></div><div class="stat"><span>Cloud browser</span><strong id="browserStatus">Standby</strong></div></div></section>
<section class="panel" id="memoryWindow"><div class="panel-head">Long-term memory</div><div class="panel-body">
<input id="memoryKey" placeholder="Fact name" aria-label="Fact name"><input id="memoryValue" placeholder="Fact value" aria-label="Fact value" style="margin-top:7px">
<div class="actions" style="justify-content:flex-start;margin:9px 0"><button onclick="saveMemory()">Save</button><button onclick="loadMemory()">Refresh</button></div><div class="memory-list" id="memoryList">No facts loaded.</div></div></section>
</aside>
<section class="panel core-panel" id="assistantWindow">
<div class="eyebrow">Personal intelligence system</div>
<div class="core-wrap"><div class="orbit"></div><div class="orbit o2"></div><div class="orbit o3"></div><div class="core-glow"></div><div class="core-ring"><div class="core-symbol">J</div></div></div>
<div class="wave" id="wave"></div><div class="core-state" id="coreState">Systems ready</div><div class="core-caption" id="coreCaption">Awaiting your instruction</div>
<div class="actions"><button class="primary" id="voiceButton" onclick="toggleVoice()">◉ Start live voice</button><button onclick="stopVoice()">■ End session</button></div>
<div class="note" id="voiceNote">Live voice uses the Gemini API when configured. Your microphone audio is sent to Google for processing. Browser speech fallback is not enabled in this live session.</div>
<div class="panel" style="width:100%;margin-top:20px;background:#071526aa"><div class="panel-head">Direct communication <span class="pill">TEXT</span></div><div class="panel-body">
<textarea id="message" placeholder="Give JARVIS an instruction…" maxlength="12000"></textarea><div class="actions" style="justify-content:flex-start;margin:9px 0"><button class="primary" onclick="sendChat()">Send instruction</button><button onclick="speakLast()">Read response aloud</button><button class="danger" onclick="stopSpeech()">Stop audio</button></div><div class="chat-answer" id="answer" aria-live="polite"></div><div class="chat-meta"><span id="chatStatus">Conversation ready</span><span>JARVIS CORE</span></div></div></div>
</section>
<aside class="right">
<section class="panel" id="filesWindow"><div class="panel-head">Workspace files <span class="pill">SANDBOXED</span></div><div class="panel-body">
<div class="note">Text files in JARVIS's dedicated workspace folder. Files outside this folder and hidden files are blocked.</div>
<div id="fileList" class="memory-list" style="max-height:150px;margin:10px 0">Loading workspace…</div>
<input id="filePath" placeholder="notes/ideas.md" aria-label="Workspace file path">
<textarea id="fileContent" placeholder="Open a file or write new content…" style="margin-top:8px;min-height:150px"></textarea>
<div class="actions" style="justify-content:flex-start;margin:9px 0">
<button onclick="loadWorkspaceFiles()">Refresh</button><button onclick="readWorkspaceFile()">Open</button><button class="primary" onclick="saveWorkspaceFile()">Save file</button>
</div><div id="fileStatus" class="note" aria-live="polite">Workspace ready.</div></div></section>
<section class="panel" id="settingsWindow"><div class="panel-head">Desktop settings <span class="pill">LOCAL</span></div><div class="panel-body">
<div class="note">Personalise the JARVIS desktop. Preferences are saved in this browser on this device.</div>
<label for="themeSelect" class="eyebrow" style="display:block;margin:14px 0 6px">Interface theme</label>
<select id="themeSelect" onchange="setDesktopTheme(this.value)" style="width:100%;background:#071322;border:1px solid #31506e;border-radius:9px;color:var(--text);padding:12px;font:inherit">
<option value="default">Stark blue</option><option value="violet">Violet</option><option value="amber">Amber</option><option value="ice">Ice</option></select>
<label for="motionSelect" class="eyebrow" style="display:block;margin:14px 0 6px">Motion effects</label>
<select id="motionSelect" onchange="setDesktopMotion(this.value)" style="width:100%;background:#071322;border:1px solid #31506e;border-radius:9px;color:var(--text);padding:12px;font:inherit"><option value="full">Full effects</option><option value="reduced">Reduced motion</option></select>
<div class="note" id="settingsStatus" style="margin-top:12px">Preferences stored locally.</div>
</div></section>
<section class="panel" id="approvalsWindow"><div class="panel-head">Action approvals <span class="pill">REVIEW REQUIRED</span></div><div class="panel-body">
<div class="note">Consequential tools wait here for your explicit approval. Review the tool and arguments before approving.</div>
<div id="approvalList" class="memory-list" style="max-height:260px;margin-top:10px">No pending approvals.</div>
<div class="actions" style="justify-content:flex-start;margin:9px 0"><button onclick="loadApprovals()">Refresh approvals</button></div>
</div></section>
<section class="panel" id="planWindow"><div class="panel-head">Task planner <span class="pill">PROPOSED</span></div><div class="panel-body">
<div class="note">Turn a goal into a transparent plan. Creating a plan does not execute external actions.</div>
<textarea id="planGoal" placeholder="What would you like JARVIS to plan?" style="margin-top:9px;min-height:90px"></textarea>
<div class="actions" style="justify-content:flex-start;margin:9px 0"><button class="primary" onclick="createPlan()">Create plan</button></div>
<div id="planResult" class="memory-list" style="max-height:260px">No plan created yet.</div>
</div></section>
<section class="panel" id="browserWindow"><div class="panel-head">Cloud browser <span class="pill" id="browserPill">ISOLATED</span></div><div class="panel-body">
<div class="note">A sandboxed Chromium browser. When the optional Linux desktop is running, JARVIS can inspect the same visible browser session; otherwise it uses a headless browser. This prototype is read-only and does not submit forms or make purchases.</div>
<input id="browserUrl" type="url" placeholder="https://example.com" style="margin-top:10px">
<div class="actions" style="justify-content:flex-start;margin:9px 0"><button class="primary" onclick="openBrowser()">Open website</button><button onclick="closeBrowser()">Close</button></div>
<input id="browserLinkText" placeholder="Exact link text to open" aria-label="Exact link text" style="margin-top:8px">
<button onclick="clickBrowserLink()" style="margin-top:7px">Open safe link</button>
<input id="browserFieldLabel" placeholder="Label of text field" aria-label="Field label" style="margin-top:8px">
<input id="browserFieldValue" placeholder="Text to enter (not passwords)" aria-label="Text to enter" style="margin-top:7px">
<button onclick="fillBrowserField()" style="margin-top:7px">Fill field (no submit)</button>
<img id="browserShot" class="browser-shot" alt="Cloud browser screenshot"><div id="browserTitle" class="note"></div><div id="browserText" class="browser-text"></div></div></section>
<section class="panel"><div class="panel-head">Task operations</div><div class="panel-body">
<div class="task-item"><div class="eyebrow">Execution policy</div><strong>Approval first</strong><div class="note">Consequential actions remain disabled until explicit safeguards are added.</div></div>
<div class="task-item"><div class="eyebrow">Current capability</div><strong>Chat · Memory · Plans · Browser preview</strong></div>
<div class="task-item"><div class="eyebrow">Next infrastructure</div><strong>Persistent cloud desktop</strong><div class="note">Requires a separately provisioned VM. This Codespace browser is temporary.</div></div>
</div></section>
</aside>
</main>
<nav id="desktopDock" aria-label="JARVIS desktop workspaces">
<button data-start onclick="toggleStartMenu()">⊞ Start</button>
<button class="active" onclick="launchWindow('assistantWindow',this)">✧ Assistant</button>
<button onclick="launchWindow('filesWindow',this)">▧ Files</button>
<button onclick="launchWindow('approvalsWindow',this)">✓ Approvals</button>
<button onclick="launchWindow('planWindow',this)">☷ Plans</button>
<button onclick="launchWindow('settingsWindow',this)">⚙ Settings</button>
<button onclick="launchWindow('browserWindow',this)">⌘ Browser</button>
<button onclick="launchWindow('memoryWindow',this)">▤ Memory</button>
<button onclick="launchWindow('systemWindow',this)">◈ System</button>
</nav>
<section id="startMenu" aria-label="JARVIS application launcher"><div class="start-title"><span>JARVIS APPLICATIONS</span><button onclick="toggleStartMenu()" aria-label="Close menu">×</button></div><div class="start-grid">
<button onclick="launchWindow('assistantWindow')"><span>✧</span><span>Assistant</span></button><button onclick="launchWindow('filesWindow')"><span>▧</span><span>Workspace files</span></button><button onclick="launchWindow('approvalsWindow')"><span>✓</span><span>Action approvals</span></button>
 <button onclick="launchWindow('planWindow')"><span>☷</span><span>Task planner</span></button><button onclick="launchWindow('settingsWindow')"><span>⚙</span><span>Settings</span></button>
 <button onclick="launchWindow('browserWindow')"><span>⌘</span><span>Cloud browser</span></button><button onclick="launchWindow('memoryWindow')"><span>▤</span><span>Memory</span></button><button onclick="launchWindow('systemWindow')"><span>◈</span><span>System monitor</span></button></div><div class="note" style="padding:12px 7px 3px">JARVIS CORE · Workspace environment</div></section>
<footer><span>JARVIS CORE · FREE-FIRST DEVELOPMENT BUILD</span><span>Private workspace · Credentials remain server-side</span></footer>
<script>
const $=id=>document.getElementById(id);let browserRecognition=null;let lastAnswer='',voiceSocket=null,micStream=null,audioContext=null,processor=null,voiceActive=false,nextPlayTime=0;
$('wave').innerHTML=Array.from({length:35},()=>'<i></i>').join('');
let windowZ=100;
function toggleStartMenu(){$('startMenu').classList.toggle('open');}
function focusWindow(panel){document.querySelectorAll('.panel.is-windowed').forEach(p=>p.classList.remove('window-front'));panel.classList.add('window-front');panel.style.zIndex=String(++windowZ);}
function launchWindow(id,button){const panel=$(id);if(!panel)return;$('startMenu').classList.remove('open');panel.classList.remove('is-minimized');if(!panel.classList.contains('is-windowed')){panel.classList.add('is-windowed');const presets={assistantWindow:[Math.max(18,innerWidth*.29),78,Math.min(620,innerWidth*.58)],systemWindow:[18,78,Math.min(370,innerWidth*.34)],memoryWindow:[18,300,Math.min(370,innerWidth*.34)],browserWindow:[Math.max(18,innerWidth*.58),110,Math.min(430,innerWidth*.38)],planWindow:[Math.max(18,innerWidth*.2),160,Math.min(460,innerWidth*.5)],settingsWindow:[Math.max(18,innerWidth*.25),130,Math.min(390,innerWidth*.42)],approvalsWindow:[Math.max(18,innerWidth*.22),180,Math.min(420,innerWidth*.46)]};const p=presets[id]||[24,90,420];panel.style.left=Math.min(p[0],Math.max(8,innerWidth-280))+'px';panel.style.top=Math.min(p[1],Math.max(65,innerHeight-220))+'px';panel.style.width=Math.min(p[2],innerWidth-16)+'px';}focusWindow(panel);if(button){document.querySelectorAll('#desktopDock button').forEach(b=>b.classList.remove('active'));button.classList.add('active');}}
function installWindowControls(){document.querySelectorAll('#assistantWindow,#systemWindow,#memoryWindow,#browserWindow,#filesWindow,#planWindow,#settingsWindow,#approvalsWindow').forEach(panel=>{const head=panel.querySelector(':scope > .panel-head');if(!head||head.querySelector('.window-controls'))return;const controls=document.createElement('span');controls.className='window-controls';const min=document.createElement('button');min.type='button';min.textContent='−';min.title='Minimise window';min.setAttribute('aria-label','Minimise window');min.addEventListener('click',e=>{e.stopPropagation();panel.classList.add('is-minimized');});const close=document.createElement('button');close.type='button';close.textContent='×';close.title='Close window';close.className='close-window';close.setAttribute('aria-label','Close window');close.addEventListener('click',e=>{e.stopPropagation();panel.classList.remove('is-windowed','window-front','is-minimized');panel.style.left='';panel.style.top='';panel.style.width='';});controls.append(min,close);head.append(controls);head.addEventListener('pointerdown',e=>{if(!panel.classList.contains('is-windowed')||e.target.closest('button'))return;focusWindow(panel);const x=e.clientX,y=e.clientY,r=panel.getBoundingClientRect(),left=r.left,top=r.top;const move=ev=>{panel.style.left=Math.max(0,Math.min(innerWidth-panel.offsetWidth,left+ev.clientX-x))+'px';panel.style.top=Math.max(48,Math.min(innerHeight-90,top+ev.clientY-y))+'px';};const up=()=>{window.removeEventListener('pointermove',move);window.removeEventListener('pointerup',up);};window.addEventListener('pointermove',move);window.addEventListener('pointerup',up,{once:true});});panel.addEventListener('pointerdown',()=>{if(panel.classList.contains('is-windowed'))focusWindow(panel);});});}
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('startMenu').classList.remove('open');if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();toggleStartMenu();}});
function openWorkspace(id,button){const target=$(id);if(!target)return;target.scrollIntoView({behavior:'smooth',block:'center'});document.querySelectorAll('#desktopDock button').forEach(b=>b.classList.remove('active'));if(button)button.classList.add('active');target.classList.add('window-focus');setTimeout(()=>target.classList.remove('window-focus'),1100);}
function setState(state,caption){$('coreState').textContent=state;$('coreCaption').textContent=caption;document.body.classList.toggle('listening',state==='Listening');document.body.classList.toggle('speaking',state==='JARVIS speaking');}
function clock(){ $('clock').textContent=new Date().toLocaleTimeString([], {hour12:false});}clock();setInterval(clock,1000);installWindowControls();loadWorkspaceFiles();loadDesktopPreferences();loadApprovals();
async function refreshStatus(){try{const r=await fetch('/api/status'),d=await r.json();$('connection').textContent='CONNECTED';$('provider').textContent=d.provider||(d.ai_configured?'Ready on first request':'Not configured');$('model').textContent=d.model||(d.ai_configured?'Configured':'—');$('factCount').textContent=d.saved_facts??0;$('voiceEngine').textContent=d.live_voice?'Gemini Live + fallback':'Browser fallback';$('voiceNote').textContent=d.live_voice?'Live voice enabled. Microphone audio is sent to Google Gemini for processing.':'Add GEMINI_API_KEY to the private .env file to enable Gemini Live.';const b=await fetch('/api/browser/status').then(x=>x.json());$('browserStatus').textContent=b.running?(b.mode==='visible-cloud-desktop'?'Visible desktop':'Headless browser'):'Standby';}catch(e){$('connection').textContent='OFFLINE';}}
async function setDesktopTheme(theme){const allowed=['default','violet','amber','ice'];if(!allowed.includes(theme))theme='default';document.body.dataset.theme=theme;if(theme==='default')delete document.body.dataset.theme;try{localStorage.setItem('jarvis-theme',theme);}catch(e){}$('settingsStatus').textContent='Theme set to '+theme+'.';}
function setDesktopMotion(mode){document.body.dataset.motion=mode==='reduced'?'reduced':'full';try{localStorage.setItem('jarvis-motion',document.body.dataset.motion);}catch(e){}$('settingsStatus').textContent='Motion preference saved.';}
function loadDesktopPreferences(){try{const theme=localStorage.getItem('jarvis-theme')||'default',motion=localStorage.getItem('jarvis-motion')||'full';$('themeSelect').value=theme;setDesktopTheme(theme);$('motionSelect').value=motion;setDesktopMotion(motion);}catch(e){}}
async function loadApprovals(){try{const d=await fetch('/api/tools/pending').then(r=>r.json());const list=$('approvalList');list.textContent='';if(!d.pending?.length){list.textContent='No pending approvals.';return;}d.pending.forEach(item=>{const card=document.createElement('div');card.style.padding='9px 0';card.style.borderBottom='1px solid #ffffff18';const detail=document.createElement('div');detail.textContent=item.tool+' · '+JSON.stringify(item.arguments);detail.style.marginBottom='7px';const approve=document.createElement('button');approve.textContent='Approve';approve.addEventListener('click',()=>decideApproval(item.approval_id,'approve'));const reject=document.createElement('button');reject.textContent='Reject';reject.className='danger';reject.style.marginLeft='7px';reject.addEventListener('click',()=>decideApproval(item.approval_id,'reject'));card.append(detail,approve,reject);list.append(card);});}catch(e){$('approvalList').textContent=e.message;}}
async function decideApproval(id,action){try{const r=await fetch('/api/tools/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({approval_id:id})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Approval action failed');$('chatStatus').textContent=action==='approve'?'Action approved':'Action rejected';$('answer').textContent=JSON.stringify(d);loadApprovals();}catch(e){$('approvalList').textContent=e.message;}}
async function createPlan(){const goal=$('planGoal').value.trim();if(!goal)return;$('planResult').textContent='Preparing plan…';try{const r=await fetch('/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({goal})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Planning failed');const lines=[d.goal||goal,'Status: '+(d.status||'proposed'),'',...(d.steps||[]).map((step,i)=>(i+1)+'. '+step)];$('planResult').textContent=lines.join('\n');}catch(e){$('planResult').textContent=e.message;}}
async function loadWorkspaceFiles(path=''){try{const d=await fetch('/api/files?path='+encodeURIComponent(path)).then(r=>r.json());if(!d.items)throw Error(d.detail||'Could not list workspace');const list=$('fileList');list.textContent='';if(path){const up=document.createElement('button');up.textContent='↑ Parent folder';up.addEventListener('click',()=>loadWorkspaceFiles(path.split('/').slice(0,-1).join('/')));list.append(up);}d.items.forEach(item=>{const row=document.createElement('div');row.style.padding='5px 0';const btn=document.createElement('button');btn.textContent=(item.type==='directory'?'▸ ':'▤ ')+item.name;btn.style.width='100%';btn.style.textAlign='left';btn.addEventListener('click',()=>{if(item.type==='directory')loadWorkspaceFiles(item.path);else{$('filePath').value=item.path;readWorkspaceFile();}});row.append(btn);list.append(row);});if(!d.items.length)list.textContent='This folder is empty.';$('fileStatus').textContent='Folder: workspace/'+(path||'');}catch(e){$('fileStatus').textContent=e.message;}}
async function readWorkspaceFile(){const path=$('filePath').value.trim();if(!path)return;$('fileStatus').textContent='Opening…';try{const r=await fetch('/api/files/read?path='+encodeURIComponent(path));const d=await r.json();if(!r.ok)throw Error(d.detail||'Could not open file');$('fileContent').value=d.content;$('fileStatus').textContent='Opened '+d.path+' · '+d.size+' bytes';}catch(e){$('fileStatus').textContent=e.message;}}
async function saveWorkspaceFile(){const path=$('filePath').value.trim();if(!path)return;$('fileStatus').textContent='Saving…';try{let r=await fetch('/api/files/write',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path,content:$('fileContent').value,overwrite:false})});let d=await r.json();if(r.status===409){if(!confirm('This file already exists. Replace it?'))throw Error('Save cancelled.');r=await fetch('/api/files/write',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path,content:$('fileContent').value,overwrite:true})});d=await r.json();}if(!r.ok)throw Error(d.detail||'Could not save file');$('fileStatus').textContent='Saved '+d.path+' · '+d.size+' bytes';loadWorkspaceFiles(path.split('/').slice(0,-1).join('/'));}catch(e){$('fileStatus').textContent=e.message;}}
async function sendChat(){const message=$('message').value.trim();if(!message)return;$('chatStatus').textContent='Processing…';$('answer').textContent='';try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Request failed');lastAnswer=d.answer;$('answer').textContent=lastAnswer;if(d.browser)showBrowserResult(d.browser);$('chatStatus').textContent='Response received';refreshStatus();}catch(e){$('answer').textContent=e.message;$('chatStatus').textContent='Request failed';}}
$('message').addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.metaKey||e.ctrlKey))sendChat();});
async function saveMemory(){const key=$('memoryKey').value.trim(),value=$('memoryValue').value.trim();if(!key||!value)return;const r=await fetch('/api/memory',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key,value})});const d=await r.json();$('memoryList').textContent=d.message||d.detail||'Saved';$('memoryValue').value='';loadMemory();}
async function loadMemory(){try{const d=await fetch('/api/memory').then(r=>r.json());$('memoryList').textContent=Object.keys(d.facts||{}).length?Object.entries(d.facts).map(([k,v])=>k+': '+v).join('\n'):'No saved facts';$('factCount').textContent=Object.keys(d.facts||{}).length;}catch(e){$('memoryList').textContent=e.message;}}
function showBrowserResult(d){$('browserShot').src='data:image/jpeg;base64,'+d.screenshot;$('browserShot').style.display='block';$('browserTitle').textContent=d.title+' · '+(d.mode||'browser')+' · HTTP '+(d.status_code??'—');$('browserText').textContent=d.text;$('browserUrl').value=d.url;$('browserStatus').textContent=d.mode==='visible-cloud-desktop'?'Visible desktop':'Active';}
async function clickBrowserLink(){const text=$('browserLinkText').value.trim();if(!text)return;try{$('browserTitle').textContent='Opening link…';const r=await fetch('/api/browser/click-link',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Link navigation failed');showBrowserResult(d);}catch(e){$('browserTitle').textContent=e.message;}}
async function fillBrowserField(){const label=$('browserFieldLabel').value.trim(),value=$('browserFieldValue').value;if(!label)return;try{$('browserTitle').textContent='Filling field…';const r=await fetch('/api/browser/fill-field',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({label,value})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Field fill failed');showBrowserResult(d);$('browserFieldValue').value='';}catch(e){$('browserTitle').textContent=e.message;}}
async function openBrowser(){const url=$('browserUrl').value.trim();if(!url)return;$('browserTitle').textContent='Opening website…';try{const r=await fetch('/api/browser/open',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Browser unavailable');showBrowserResult(d);const pageText=(d.title+' '+d.text).toLowerCase();if(/captcha|unusual traffic|verify you are human|robot check|automated quer/.test(pageText))$('browserTitle').textContent+=' · Human verification required — open this site in your normal browser to complete it.';}catch(e){$('browserTitle').textContent='Browser could not open this page: '+e.message+' Try another permitted public website or open it in your normal browser.';}}
async function closeBrowser(){await fetch('/api/browser/close',{method:'POST'});$('browserShot').style.display='none';$('browserTitle').textContent='Browser session closed.';$('browserText').textContent='';$('browserStatus').textContent='Standby';}
function bytesToBase64(bytes){let binary='';const chunk=0x8000;for(let i=0;i<bytes.length;i+=chunk)binary+=String.fromCharCode(...bytes.subarray(i,i+chunk));return btoa(binary);}
function downsampleTo16k(floatData,sourceRate){const ratio=sourceRate/16000;const length=Math.floor(floatData.length/ratio);const out=new Int16Array(length);for(let i=0;i<length;i++){let start=Math.floor(i*ratio),end=Math.floor((i+1)*ratio),sum=0;for(let j=start;j<end;j++)sum+=floatData[j];let sample=sum/Math.max(1,end-start);sample=Math.max(-1,Math.min(1,sample));out[i]=sample<0?sample*32768:sample*32767;}return new Uint8Array(out.buffer);}
async function toggleVoice(){if(voiceActive){stopVoice();return;}await startVoice();}
async function startVoice(){
 try{
  const status=await fetch('/api/voice/status').then(r=>r.json());
  if(!status.configured){startBrowserVoice('Gemini Live is not configured. Using browser voice fallback.');return;}
  if(!navigator.mediaDevices?.getUserMedia)throw Error('Microphone access requires HTTPS and browser microphone support.');
  micStream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
  audioContext=new (window.AudioContext||window.webkitAudioContext)();await audioContext.resume();
  const scheme=location.protocol==='https:'?'wss':'ws';
  voiceSocket=new WebSocket(scheme+'://'+location.host+'/api/voice/live');
  voiceActive=true;$('voiceButton').disabled=true;setState('Connecting','Connecting to Gemini Live voice');
  let ready=false;
  const timeout=setTimeout(()=>{if(!ready){startBrowserVoice('Live voice gateway did not connect. Switched to browser voice.');}},7000);
  voiceSocket.onopen=()=>{$('voiceNote').textContent='Secure voice channel opened. Waiting for Gemini Live…';};
  voiceSocket.onmessage=async event=>{
   const d=JSON.parse(event.data);
   if(d.type==='ready'){ready=true;clearTimeout(timeout);$('voiceButton').disabled=false;$('voiceButton').textContent='◉ Live voice active';$('voiceNote').textContent='Gemini Live connected. If the session drops, JARVIS will try browser voice.';setState('Listening','Speak naturally · JARVIS is listening');const source=audioContext.createMediaStreamSource(micStream);processor=audioContext.createScriptProcessor(4096,1,1);processor.onaudioprocess=e=>{if(!voiceActive||voiceSocket?.readyState!==WebSocket.OPEN)return;const pcm=downsampleTo16k(e.inputBuffer.getChannelData(0),audioContext.sampleRate);voiceSocket.send(JSON.stringify({type:'audio',data:bytesToBase64(pcm)}));};source.connect(processor);processor.connect(audioContext.destination);nextPlayTime=audioContext.currentTime+0.08;}
   else if(d.type==='audio')playAudio(d.data);
   else if(d.type==='transcript'){if(d.role==='assistant'){$('answer').textContent=d.text;lastAnswer=d.text;setState('JARVIS speaking','Live response');}else{$('chatStatus').textContent='Heard: '+d.text.slice(0,120);setState('Listening','JARVIS is listening');}}
   else if(d.type==='interrupted'){if(audioContext)nextPlayTime=audioContext.currentTime;}
   else if(d.type==='error'){clearTimeout(timeout);startBrowserVoice('Gemini Live unavailable: '+d.message+'. Switched to browser voice.');}
  };
  voiceSocket.onclose=()=>{clearTimeout(timeout);if(voiceActive&&!browserRecognition)startBrowserVoice('Live voice connection closed. Switched to browser voice.');};
  voiceSocket.onerror=()=>{$('voiceNote').textContent='Live voice gateway failed. Trying browser voice fallback…';};
 }catch(e){startBrowserVoice('Live voice could not start: '+e.message+'. Trying browser voice fallback.');}
}
function startBrowserVoice(note){
 cleanupLiveVoice();voiceActive=true;
 const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SpeechRecognition){voiceActive=false;$('voiceButton').disabled=false;$('voiceButton').textContent='◉ Start live voice';$('voiceNote').textContent=note+' This browser does not provide speech recognition. Use the text box and Read response aloud.';setState('Systems ready','Text and spoken playback available');return;}
 browserRecognition=new SpeechRecognition();browserRecognition.lang=navigator.language||'en-GB';browserRecognition.continuous=true;browserRecognition.interimResults=false;
 browserRecognition.onstart=()=>{$('voiceButton').disabled=false;$('voiceButton').textContent='◉ Browser voice active';$('voiceNote').textContent=note+' Speech recognition is handled by your browser; responses use browser speech synthesis.';setState('Listening','Speak naturally · browser voice mode');};
 browserRecognition.onresult=async event=>{const result=event.results[event.results.length-1];if(!result.isFinal)return;const message=result[0].transcript.trim();if(!message)return;$('chatStatus').textContent='Heard: '+message;setState('Processing','JARVIS is preparing a response');try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Assistant request failed');lastAnswer=d.answer;$('answer').textContent=lastAnswer;$('chatStatus').textContent='Response received';if('speechSynthesis'in window){speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(lastAnswer));}setState('Listening','Speak naturally · browser voice mode');refreshStatus();}catch(e){$('voiceNote').textContent=e.message;setState('Systems ready','Voice request failed');}};
 browserRecognition.onerror=event=>{$('voiceNote').textContent='Browser speech error: '+event.error+'. You can still type and use Read response aloud.';};
 browserRecognition.onend=()=>{if(voiceActive&&browserRecognition){try{browserRecognition.start();}catch(e){}}};
 try{browserRecognition.start();}catch(e){voiceActive=false;$('voiceNote').textContent=note+' '+e.message;}
}
function cleanupLiveVoice(){if(processor){processor.disconnect();processor=null;}if(micStream){micStream.getTracks().forEach(t=>t.stop());micStream=null;}if(voiceSocket){const s=voiceSocket;voiceSocket=null;s.onclose=null;s.close();}if(audioContext){audioContext.close();audioContext=null;}}
function playAudio(encoded){if(!audioContext)return;const raw=atob(encoded),buffer=new ArrayBuffer(raw.length),view=new Uint8Array(buffer);for(let i=0;i<raw.length;i++)view[i]=raw.charCodeAt(i);const pcm=new Int16Array(buffer);const floats=new Float32Array(pcm.length);for(let i=0;i<pcm.length;i++)floats[i]=pcm[i]/32768;const audio=audioContext.createBuffer(1,floats.length,24000);audio.copyToChannel(floats,0);const source=audioContext.createBufferSource();source.buffer=audio;source.connect(audioContext.destination);const start=Math.max(audioContext.currentTime+0.02,nextPlayTime);source.start(start);nextPlayTime=start+audio.duration;setState('JARVIS speaking','Live response');source.onended=()=>{if(voiceActive&&audioContext.currentTime>=nextPlayTime-.05)setState('Listening','Speak naturally · JARVIS is listening');};}
function stopVoice(){voiceActive=false;if('speechSynthesis'in window)speechSynthesis.cancel();if(browserRecognition){const r=browserRecognition;browserRecognition=null;r.onend=null;try{r.stop();}catch(e){}}cleanupLiveVoice();$('voiceButton').disabled=false;$('voiceButton').textContent='◉ Start live voice';setState('Systems ready','Awaiting your instruction');}
function speakLast(){if(!lastAnswer)return;if(!('speechSynthesis'in window))return;speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(lastAnswer));}
function stopSpeech(){if('speechSynthesis'in window)speechSynthesis.cancel();}
window.addEventListener('beforeunload',stopVoice);refreshStatus();loadMemory();setInterval(refreshStatus,20000);
if('serviceWorker' in navigator){window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(()=>{}));}
</script></body></html>"""


# Installable JARVIS desktop shell (Progressive Web App).
PWA_MANIFEST = {
    "id": "/",
    "name": "JARVIS CORE",
    "short_name": "JARVIS",
    "description": "Personal AI assistant desktop",
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "orientation": "any",
    "background_color": "#050b16",
    "theme_color": "#050b16",
    "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}],
}

PWA_SERVICE_WORKER = r"""
const CACHE = "jarvis-shell-v1";
const SHELL = ["/", "/manifest.webmanifest", "/icon.svg"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)));
  self.skipWaiting();
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key)))));
  self.clients.claim();
});
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/") || url.pathname.startsWith("/docs") || url.pathname.startsWith("/openapi.json")) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).then(response => {
      if (response.ok) caches.open(CACHE).then(cache => cache.put("/", response.clone()));
      return response;
    }).catch(() => caches.match("/")));
    return;
  }
  event.respondWith(caches.match(request).then(cached => cached || fetch(request)));
});
"""

PWA_ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<defs><radialGradient id="g"><stop stop-color="#16466b"/><stop offset="1" stop-color="#050b16"/></radialGradient></defs>
<rect width="512" height="512" rx="112" fill="#050b16"/>
<circle cx="256" cy="256" r="184" fill="url(#g)" stroke="#54d9ff" stroke-width="12"/>
<circle cx="256" cy="256" r="146" fill="none" stroke="#438dff" stroke-width="5" stroke-dasharray="12 15"/>
<path d="M256 112v288M112 256h288M154 154l204 204M358 154 154 358" stroke="#54d9ff" stroke-opacity=".5" stroke-width="5"/>
<circle cx="256" cy="256" r="78" fill="#0b2139" stroke="#a9efff" stroke-width="8"/>
<text x="256" y="279" text-anchor="middle" font-family="Arial,sans-serif" font-size="66" font-weight="bold" fill="#e8f5ff">J</text>
</svg>"""


@app.get("/manifest.webmanifest")
def pwa_manifest():
    import json
    return Response(
        content=json.dumps(PWA_MANIFEST),
        media_type="application/manifest+json",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/sw.js")
def pwa_service_worker():
    return Response(
        content=PWA_SERVICE_WORKER,
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"},
    )


@app.get("/icon.svg")
def pwa_icon():
    return Response(content=PWA_ICON, media_type="image/svg+xml")
