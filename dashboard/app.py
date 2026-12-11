"""Minimal local FastAPI dashboard/API for JARVIS CORE."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from core.agent import JarvisAgent

app = FastAPI(title="JARVIS CORE", version="0.2.0",
              description="Local-first personal AI assistant API")
agent = JarvisAgent()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class PlanRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=4000)


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>JARVIS CORE</title><style>
    body{font:16px system-ui;background:#0b1020;color:#e8edf8;max-width:850px;margin:40px auto;padding:0 18px}
    h1{letter-spacing:.12em} .panel{background:#151e32;border:1px solid #293752;border-radius:14px;padding:18px;margin:16px 0}
    textarea{width:100%;min-height:90px;background:#0b1020;color:white;border:1px solid #40516e;border-radius:8px;padding:10px}
    button{background:#79a9ff;border:0;border-radius:8px;padding:10px 18px;font-weight:700;margin-top:10px}
    pre{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#9aabc7}</style>
    <h1>JARVIS CORE</h1><small>Personal assistant · Local dashboard</small>
    <div class="panel"><h2>Ask JARVIS</h2><textarea id="message" placeholder="What would you like me to help with?"></textarea>
    <button onclick="send()">Send</button><pre id="answer"></pre></div>
    <div class="panel"><h2>System status</h2><pre id="status">Loading…</pre></div>
    <script>
    async function send(){let a=document.getElementById('answer');a.textContent='Thinking…';
    try{let r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:document.getElementById('message').value})});
    let d=await r.json();a.textContent=d.answer||d.detail||'No response';}catch(e){a.textContent=String(e)}}
    fetch('/api/status').then(r=>r.json()).then(d=>document.getElementById('status').textContent=JSON.stringify(d,null,2));
    </script></html>"""


@app.get("/api/status")
def status():
    return agent.status()


@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        return {"answer": agent.respond(request.message)}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Assistant unavailable: {exc}") from exc


@app.post("/api/plan")
def plan(request: PlanRequest):
    return agent.create_plan(request.goal)


@app.get("/health")
def health():
    return {"ok": True, "service": "JARVIS CORE"}
