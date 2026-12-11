from core.agent import JarvisAgent


def main():
    print("\n================================")
    print("          JARVIS CORE")
    print("================================")
    print("Gemini + Groq | Persistent memory | Planning")
    print("Type 'exit' to shut down.\n")

    agent = JarvisAgent()
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("JARVIS: Until next time.")
            break
        if not user_input:
            continue
        try:
            answer = agent.respond(user_input)
            provider = agent.brain.active_provider or "AI"
            print(f"\nJARVIS [{provider.upper()}]:\n{answer}\n")
        except Exception as error:
            print(f"\nJARVIS ERROR: {error}\n")


if __name__ == "__main__":
    main()
