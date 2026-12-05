
from google import genai
from google.genai import types
from openai import OpenAI

from config import settings


class JarvisBrain:

    def __init__(self):
        self.gemini = None
        self.groq = None

        if settings.GEMINI_API_KEY:
            self.gemini = genai.Client(
                api_key=settings.GEMINI_API_KEY
            )

        if settings.GROQ_API_KEY:
            self.groq = OpenAI(
                api_key=settings.GROQ_API_KEY,
                base_url="https://api.groq.com/openai/v1"
            )

        if not self.gemini and not self.groq:
            raise ValueError("No AI providers configured.")

        self.active_provider = None

    def respond(self, conversation):

        # Convert conversation into Gemini's expected format.
        gemini_history = []

        for message in conversation:
            if message["role"] == "user":
                gemini_history.append(
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(
                            text=message["content"]
                        )]
                    )
                )

            elif message["role"] == "assistant":
                gemini_history.append(
                    types.Content(
                        role="model",
                        parts=[types.Part.from_text(
                            text=message["content"]
                        )]
                    )
                )

        # Try Gemini first.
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

                if response.text:
                    self.active_provider = "gemini"
                    return response.text

                raise RuntimeError("Gemini returned an empty response.")

            except Exception as error:
                print(f"[JARVIS] Gemini unavailable: {error}")
                print("[JARVIS] Switching to Groq...")

        # Try Groq as backup.
        if self.groq:
            try:
                messages = [
                    {
                        "role": "system",
                        "content": settings.SYSTEM_PROMPT
                    }
                ] + conversation

                response = self.groq.chat.completions.create(
                    model=settings.GROQ_MODEL,
                    messages=messages,
                    max_tokens=1500
                )

                self.active_provider = "groq"
                return response.choices[0].message.content

            except Exception as error:
                print(f"[JARVIS] Groq unavailable: {error}")

        raise RuntimeError(
            "All configured AI providers are currently unavailable."
        )
