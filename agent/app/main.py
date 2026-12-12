import logging
from time import perf_counter

from app.config import settings
from app.llm.client import create_chat, create_client, generate_response

logger = logging.getLogger(__name__)


def main() -> None:
    print("Agentic Data Orchestrator")
    print(f"Gemini model: {settings.gemini_model}")
    print("Commands: exit, reset, history")

    try:
        with create_client() as client:
            chat = create_chat(client)

            while True:
                prompt = input("\nYou: ").strip()

                if not prompt:
                    continue

                if prompt.lower() == "exit":
                    break

                if prompt.lower() == "reset":
                    chat = create_chat(client)
                    print("Conversation reset.")
                    continue

                if prompt.lower() == "history":
                    for message in chat.get_history():
                        for part in message.parts or []:
                            if part.text and not part.thought:
                                print(f"{message.role}: {part.text}")

                    continue

                # Save the conversation before starting a new turn.
                previous_history = list(chat.get_history(curated=True))

                start = perf_counter()

                try:
                    print("Processing...", flush=True)

                    response = generate_response(chat, prompt)

                    print(f"\nAgent: {response}")

                except Exception:
                    logger.exception("Agent request failed")

                    # Restore the conversation after an incomplete turn.
                    chat = create_chat(
                        client,
                        history=previous_history,
                    )

                    print("Agent: Request failed. Please try again.")

                finally:
                    print(f"Response time: {perf_counter() - start:.2f}s")

    except (KeyboardInterrupt, EOFError):
        pass

    print("\nAgent stopped.")


if __name__ == "__main__":
    main()
