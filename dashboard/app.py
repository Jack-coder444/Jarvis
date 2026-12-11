"""Local FastAPI dashboard/API for JARVIS CORE."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from core.agent import JarvisAgent

app = FastAPI(title="JARVIS CORE", version="0.3.0",
              description="Local-first personal AI assistant")
agent = JarvisAgent()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class PlanRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=4000)


class RememberRequest(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=2000)


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>JARVIS CORE</title><style>
    :root{color-scheme:dark}body{font:16px system-ui;background:#0b1020;color:#e8edf8;max-width:900px;margin:32px auto;padding:0 18px}
    h1{letter-spacing:.12em}.panel{background:#151e32;border:1px solid #293752;border-radius:14px;padding:18px;margin:16px 0}
    textarea,input{box-sizing:border-box;width:100%;background:#0b1020;color:white;border:1px solid #40516e;border-radius:8px;padding:12px;margin:6px 0}
    textarea{min-height:100px}button{background:#79a9ff;color:#07101f;border:0;border-radius:8px;padding:10px 16px;font-weight:700;margin:5px 5px 5px 0}
    button.secondary{background:#293752;color:#e8edf8}pre{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#9aabc7}
    .row{display:flex;gap:8px;flex-wrap:wrap}</style>
    <h1>JARVIS CORE</h1><small>Personal assistant · Private Codespace dashboard</small>
    <div class="panel"><h2>Ask JARVIS</h2><textarea id="message" placeholder="What would you like me to help with?"></textarea>
    <div class="row"><button onclick="send()">Send</button><button class="secondary" onclick="listen()">🎙 Speak</button>
    <button class="secondary" onclick="speakLast()">🔊 Read response</button><button class="secondary" onclick="stopSpeech()">Stop voice</button></div>
    <small id="voiceStatus">Voice input depends on browser speech-recognition support. Spoken replies use browser text-to-speech.</small>
    <pre id="answer" aria-live="polite"></pre></div>
    <div class="panel"><h2>Long-term memory</h2><small>Save a fact explicitly. Example: key “favourite colour”, value “blue”.</small>
    <input id="memoryKey" placeholder="Fact name"><input id="memoryValue" placeholder="Fact value">
    <button onclick="saveMemory()">Save fact</button><button class="secondary" onclick="loadMemory()">View saved facts</button><pre id="memoryList"></pre></div>
    <div class="panel"><h2>System status</h2><pre id="status">Loading…</pre></div>
    <script>
    let lastAnswer='';
    async function send(){let a=document.getElementById('answer'),m=document.getElementById('message');if(!m.value.trim())return;
      a.textContent='Thinking…';try{let r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:m.value})});
      let d=await r.json();lastAnswer=d.answer||d.detail||'No response';a.textContent=lastAnswer;}catch(e){a.textContent=String(e)}}
    async function saveMemory(){let key=document.getElementById('memoryKey').value,value=document.getElementById('memoryValue').value;
      let r=await fetch('/api/memory',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key,value})});let d=await r.json();
      document.getElementById('memoryList').textContent=d.message||d.detail||JSON.stringify(d);loadMemory();}
    async function loadMemory(){let r=await fetch('/api/memory'),d=await r.json();document.getElementById('memoryList').textContent=JSON.stringify(d.facts||d,null,2);}
    function listen(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){document.getElementById('voiceStatus').textContent='Speech recognition is not supported in this browser. Try a supported desktop browser.';return;}
      const rec=new SR();rec.lang='en-GB';rec.interimResults=false;rec.onstart=()=>document.getElementById('voiceStatus').textContent='Listening…';
      rec.onresult=e=>{document.getElementById('message').value=e.results[0][0].transcript;document.getElementById('voiceStatus').textContent='Speech captured. Press Send when ready.';};
      rec.onerror=e=>document.getElementById('voiceStatus').textContent='Voice input error: '+e.error;rec.start();}
    function speakLast(){if(!lastAnswer)return;if(!('speechSynthesis' in window)){document.getElementById('voiceStatus').textContent='Text-to-speech is unavailable in this browser.';return;}
      speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(lastAnswer));}
    function stopSpeech(){if('speechSynthesis' in window)speechSynthesis.cancel();}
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


@app.get("/health")
def health():
    return {"ok": True, "service": "JARVIS CORE"}
