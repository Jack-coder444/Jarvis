"""Provider adapter with Gemini-first and Groq fallback."""
from google import genai
from google.genai import types
from openai import OpenAI

from config import settings


class JarvisBrain:
    def __init__(self):
        self.gemini = genai.Client(api_key=settings.GEMINI_API_KEY) if settings.GEMINI_API_KEY else None
        self.groq = OpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1"
        ) if settings.GROQ_API_KEY else None
        if not self.gemini and not self.groq:
            raise ValueError("No AI providers configured. Add GEMINI_API_KEY and/or GROQ_API_KEY to .env")
        self.active_provider = None
        self.active_model = None

    def respond(self, conversation):
        gemini_history = []
        for message in conversation:
            role = message.get("role")
            content = message.get("content", "")
            if role == "user":
                gemini_history.append(types.Content(role="user", parts=[types.Part.from_text(text=content)]))
            elif role == "assistant":
                gemini_history.append(types.Content(role="model", parts=[types.Part.from_text(text=content)]))

        if self.gemini:
            try:
                response = self.gemini.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=gemini_history,
                    config=types.GenerateContentConfig(
                        system_instruction=settings.SYSTEM_PROMPT,
                        max_output_tokens=1500
                    )
                )
                if response.text and response.text.strip():
                    self.active_provider, self.active_model = "gemini", settings.GEMINI_MODEL
                    return response.text.strip()
                raise RuntimeError("Gemini returned an empty response")
            except Exception as error:
                print(f"[JARVIS] Gemini unavailable: {error}")
                if self.groq:
                    print("[JARVIS] Switching to Groq…")

        if self.groq:
            messages = [{"role": "system", "content": settings.SYSTEM_PROMPT}]
            messages.extend(
                {"role": m["role"], "content": m["content"]}
                for m in conversation if m.get("role") in {"user", "assistant"}
            )
            try:
                response = self.groq.chat.completions.create(
                    model=settings.GROQ_MODEL, messages=messages, max_tokens=1500
                )
                answer = response.choices[0].message.content
                if answer and answer.strip():
                    self.active_provider, self.active_model = "groq", settings.GROQ_MODEL
                    return answer.strip()
                raise RuntimeError("Groq returned an empty response")
            except Exception as error:
                print(f"[JARVIS] Groq unavailable: {error}")

        raise RuntimeError("All configured AI providers are currently unavailable.")
