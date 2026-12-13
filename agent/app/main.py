from time import perf_counter
from uuid import uuid4

from app.config import settings
from app.llm.client import create_chat, create_client, generate_response
from app.observability import ExecutionStore, operation, recording
from app.trace import TraceContext, trace_scope
from app.turn import Conversation, TurnFailure, TurnMetadata


def print_metrics(metadata: TurnMetadata) -> None:
    """Present structured execution metrics to the terminal user."""

    def token_count(value: int | None) -> str:
        return str(value) if value is not None else "unavailable"

    for tool in metadata.tools:
        print(f"[Tool] {tool.name}: {tool.status}")

    print(f"Input tokens: {token_count(metadata.input_tokens)}")
    print(f"Thinking tokens: {token_count(metadata.thinking_tokens)}")
    print(f"Output tokens: {token_count(metadata.output_tokens)}")
    print(f"Model calls: {metadata.model_calls}")
    print(f"Tool calls: {metadata.tool_calls}")


def main() -> None:
    print("Agentic Data Orchestrator")
    print(f"Gemini model: {settings.gemini_model}")
    print("Commands: exit, reset, history")

    try:
        with create_client() as client:
            execution = ExecutionStore()
            session_id = uuid4()
            conversation = Conversation(
                lambda history: create_chat(client, history=history),
                generate_response,
            )

            while True:
                prompt = input("\nYou: ").strip()

                if not prompt:
                    continue

                if prompt.lower() == "exit":
                    break

                if prompt.lower() == "reset":
                    context = TraceContext(
                        session_id=session_id, message_id=uuid4(), trace_id=uuid4().hex
                    )
                    with (
                        trace_scope(context),
                        recording(execution),
                        operation("cli.reset"),
                    ):
                        conversation.reset()
                    print("Conversation reset.")
                    continue

                if prompt.lower() == "history":
                    context = TraceContext(
                        session_id=session_id, message_id=uuid4(), trace_id=uuid4().hex
                    )
                    with (
                        trace_scope(context),
                        recording(execution),
                        operation("cli.history"),
                    ):
                        history = conversation.history()
                    for message in history:
                        for part in message.parts or []:
                            if part.text and not part.thought:
                                print(f"{message.role}: {part.text}")
                    continue

                start = perf_counter()

                try:
                    print("Processing...", flush=True)
                    context = TraceContext(
                        session_id=session_id, message_id=uuid4(), trace_id=uuid4().hex
                    )
                    with (
                        trace_scope(context),
                        recording(execution),
                        operation("cli.turn"),
                    ):
                        result = conversation.run(prompt)
                    print_metrics(result.metadata)
                    print(f"\nAgent: {result.message}")
                except TurnFailure:
                    print("Agent: Request failed. Please try again.")
                finally:
                    print(f"Response time: {perf_counter() - start:.2f}s")

    except (KeyboardInterrupt, EOFError):
        pass

    print("\nAgent stopped.")


if __name__ == "__main__":
    main()
