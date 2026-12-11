from time import perf_counter

from app.config import settings
from app.llm.client import create_client, generate_response


def main() -> None:
    print("Agentic Data Orchestrator")
    print(f"Gemini model: {settings.gemini_model}")
    print("Type 'exit' to quit.")

    try:
        with create_client() as client:
            while True:
                prompt = input("\nYou: ").strip()

                if prompt.lower() == "exit":
                    break

                if not prompt:
                    continue

                start = perf_counter()

                try:
                    print("Processing...", flush=True)

                    response = generate_response(client, prompt)

                    print(f"\nAgent: {response}")

                except Exception as error:
                    print(f"\n{type(error).__name__}: {error}")

                finally:
                    elapsed = perf_counter() - start
                    print(f"Response time: {elapsed:.2f}s")

    except (KeyboardInterrupt, EOFError):
        pass

    except Exception as error:
        print(f"Application error: {error}")

    print("\nAgent stopped.")


if __name__ == "__main__":
    main()
