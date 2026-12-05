from core.brain import JarvisBrain


def main():

    print("\n================================")
    print("          JARVIS CORE")
    print("================================")
    print("Multi-provider AI assistant")
    print("Gemini + Groq")
    print("Type 'exit' to shut down.\n")

    brain = JarvisBrain()
    conversation = []

    while True:

        user_input = input("You: ").strip()

        if user_input.lower() in {"exit", "quit"}:
            print("JARVIS: Until next time.")
            break

        if not user_input:
            continue

        conversation.append({
            "role": "user",
            "content": user_input
        })

        try:
            answer = brain.respond(conversation)

            print(f"\nJARVIS [{brain.active_provider.upper()}]:")
            print(answer)
            print()

            conversation.append({
                "role": "assistant",
                "content": answer
            })

        except Exception as error:
            print(f"\nJARVIS ERROR: {error}\n")


if __name__ == "__main__":
    main()