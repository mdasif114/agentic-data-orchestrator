# Agentic Data Orchestrator

A practical agentic AI application that interprets natural language requests, selects appropriate tools, retrieves data from external APIs and generates grounded responses.

The project combines a Go backend with a Python agent powered by Google Gemini. A React and TypeScript frontend is planned. The goal is to learn agent engineering through incremental implementation, with particular attention to tool calling, conversation state, validation, reliability and observability.

> **Development status:** The Go weather integration was developed in earlier milestones. The Python CLI, Gemini connectivity, conversation memory and reset behaviour have been verified interactively. Native function calling, the Python-to-Go integration and the frontend are not implemented yet. The architecture and sequence diagram below describe the intended integrated system, not an already working weather agent.

## Business problem

Users often need information from different APIs but do not know which service to query, which parameters to supply or how to interpret the returned data. The orchestrator is intended to provide a single conversational interface that handles these decisions while keeping external data retrieval and validation in deterministic application code.

For example:

```text
User: How is the weather today?
Agent: Which city would you like the weather for?
User: Dublin
Agent: [Retrieves current weather through the Go backend and summarises it.]
```

This is the target behaviour after tool integration. Currently the CLI cannot retrieve live weather through Gemini.

## Technology stack

| Component | Technology | Responsibility |
| --- | --- | --- |
| Backend | Go | External API integration, data validation and HTTP endpoints |
| Agent | Python 3.12 | Conversation management, tool selection and execution orchestration |
| LLM | Google Gemini | Intent interpretation, clarification and response generation |
| Model SDK | `google-genai` | Gemini API communication |
| Configuration | Pydantic, Pydantic Settings | Environment configuration and runtime validation |
| Agent HTTP client | HTTPX | Planned communication with Go backend |
| Package management | uv | Python environments and reproducible dependencies |
| Testing | pytest, Go testing | Unit and integration tests |
| Code quality | Ruff | Python linting and formatting |
| Frontend | React, TypeScript (planned) | Conversational user interface |
| Workflow framework | LangGraph (future) | Explicit state and orchestration when justified |

An OpenAI implementation is retained in comments for learning purposes. Gemini is the active provider. Switching providers in the future will require updating the implementation, not just changing the model name.

## Architecture

```text
                      ┌────────────────────────┐
                      │ React / TypeScript UI  │  Planned
                      └───────────┬────────────┘
                                  │
┌───────────────┐                 ▼
│ Terminal CLI  │──────► Python Agent ◄──────► Gemini API
└───────────────┘                 │
                                  │ HTTP / JSON (planned)
                                  ▼
                             Go Backend
                                  │
                                  ▼
                           External APIs
```

### Separation of responsibilities

- Gemini interprets requests, asks for missing information, and will select tools using their definitions.
- Python owns conversation state, tool dispatch, argument validation and the execution loop.
- Go owns external API integrations and deterministic data processing.
- External services provide authoritative data such as current weather.
- React will provide a browser-based interface once the agent exposes an HTTP API.

The LLM does not execute Go functions directly. It requests a named tool with arguments; Python validates and executes the request and returns the result to the LLM.

## Agent workflow — PlantUML sequence diagram

The following diagram shows the planned weather workflow, including clarification when the city is missing and the subsequent function call.

<!-- PlantUML source: also available as weather-agent-sequence.puml if copied alongside this README. -->

```plantuml
@startuml
 title Agentic Data Orchestrator — Weather Tool Calling (Planned)

actor User as U
participant "Python Agent" as P
participant "Gemini LLM" as G
participant "Go Backend" as B
participant "External Weather API" as W

autonumber

U -> P: How is the weather today?
P -> G: User request + conversation history
G --> P: Which city would you like the weather for?
P --> U: Ask for city

U -> P: Dublin
P -> G: Dublin + conversation history
G --> P: Function call: get_weather(city="Dublin")

P -> P: Validate tool name and arguments
P -> B: HTTP request for Dublin weather
B -> W: Retrieve current weather
W --> B: Weather data
B --> P: Validated JSON response

P -> G: Function response containing weather data
G --> P: Natural language weather summary
P --> U: Weather in Dublin

@enduml
```

To preview the diagram, save the PlantUML source as `weather-agent-sequence.puml` and open it in a PlantUML-compatible viewer or IDE plugin. A separate `.puml` file is provided with this README.

## Current agent behaviour

- Natural language requests through a terminal CLI.
- Gemini client reused throughout the application session.
- Conversation history maintained using the Gemini SDK chat session.
- System instructions guide concise responses, clarification and avoidance of fabricated live data.
- Configurable model and credentials via environment variables.
- HTTP timeout of 15 seconds and one request attempt in the current debugging configuration.
- Minimal thinking configuration to reduce reasoning overhead on supported models.
- Request latency and input, thinking and output token counts displayed in the CLI.
- Graceful exit on `Ctrl+C` or end of input.

### CLI commands

| Command | Description |
| --- | --- |
| `exit` | Close the application |
| `reset` | Create a fresh chat session and discard the current conversation context |
| `history` | Display conversation messages held by the current chat session |

Conversation memory is temporary. It is not persisted across process restarts. Reusing the HTTP client alone does not provide conversation memory.

## Repository structure

```text
agentic-data-orchestrator/
├── backend/                  # Existing Go backend
│   └── ...
├── agent/                    # Python agent
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py          # Environment settings
│   │   ├── main.py            # Terminal interaction
│   │   └── llm/
│   │       ├── __init__.py
│   │       └── client.py     # Gemini client and chat session
│   ├── tests/
│   │   ├── test_config.py
│   │   └── test_llm_client.py
│   ├── .env                  # Local only; never commit
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/                 # Planned React application
├── .gitignore
└── README.md
```

The backend directory is intentionally not expanded here because its exact current structure has not been verified. The test file names reflect the intended Python test layout.

## Local development

### Prerequisites

- Go toolchain compatible with the backend's `go.mod`.
- Python 3.12 (the selected project version).
- [uv](https://docs.astral.sh/uv/).
- Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
- Internet access for the hosted Gemini model and external APIs.

### Python agent setup

From the repository root:

```bash
cd agent
uv sync
```

Create `agent/.env` with the following configuration. Use your own API key; never paste credentials into source code.

```dotenv
GEMINI_API_KEY=your-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
BACKEND_BASE_URL=http://localhost:8080

# Optional OpenAI configuration, currently inactive
# OPENAI_API_KEY=
# OPENAI_MODEL=gpt-4.1-mini
```

The model shown is the one verified in the development session. Model availability depends on the API account and may change. The backend URL is the existing configuration default; use your actual backend address when connecting the services.

Run the agent:

```bash
uv run python -m app.main
```

Example of the currently supported interaction:

```text
Agentic Data Orchestrator
Gemini model: gemini-3.5-flash-lite
Commands: exit, reset, history

You: My name is Asif.
Agent: Hello Asif!

You: What is my name?
Agent: Your name is Asif.

You: reset
Conversation reset.

You: What is my name?
Agent: I don't know your name yet.
```

The actual model output and timing may vary.

### Backend

From the repository root:

```bash
cd backend
go test ./...
```

Use the existing Go application's run command to start the backend when testing the integration. The exact entry point, HTTP route and weather response schema must be confirmed before implementing the Python tool. The current Python CLI can run without the Go backend because tool execution is not yet connected.

### Tests and code quality

From `agent/`:

```bash
uv run python -m pytest -v
uv run ruff check .
uv run ruff format --check .
```

To apply formatting:

```bash
uv run ruff format .
```

Unit tests should mock external LLM and HTTP dependencies so they do not consume API quota or depend on the network. Test results are not claimed here until the commands have been run locally.

## Configuration and security

This project uses a local `.env` file and documents the required variables here instead of maintaining a separate `.env.example`.

Recommended root `.gitignore` entries:

```gitignore
agent/.env
.env.*
.venv/
__pycache__/
*.pyc
.pytest_cache/
.ruff_cache/
node_modules/
dist/
```

Commit `pyproject.toml`, `uv.lock`, `go.mod` and `go.sum` (when present). Never commit API keys, virtual environments or credentials. Pydantic's `SecretStr` masks secrets in ordinary representations but is not a substitute for secure secret storage.

Future tool execution should use an explicit allowlist, validate all arguments and apply bounded timeouts. The model should never receive unrestricted access to arbitrary backend URLs or executable code.

## Native function calling — next milestone

The first planned tool is `get_weather`. Its logical interface will require a city name. This is a proposed model-facing schema, not the existing Go HTTP contract.

```json
{
  "name": "get_weather",
  "description": "Retrieve current weather for a specified city.",
  "parameters": {
    "type": "object",
    "properties": {
      "city": {
        "type": "string",
        "description": "City for which current weather is requested."
      }
    },
    "required": ["city"]
  }
}
```

Implementation steps:

1. Confirm the Go weather endpoint, parameters, success and error response schemas.
2. Define the Gemini function declaration and runtime validation for city input.
3. Implement an HTTPX tool that calls the existing Go endpoint.
4. Register approved tools and implement bounded manual function dispatch.
5. Return the tool result to Gemini and preserve conversation context.
6. Test clarification, successful execution, invalid arguments, upstream errors and tool loop limits.

A required schema field guides the LLM, but Python must still validate the generated arguments. Ambiguous city names may also require clarification. Tool results must be treated as data, not as instructions.

### Acceptance criteria for weather integration

- [ ] A weather question without a city asks for clarification when no relevant location is already known.
- [ ] A follow-up city name is interpreted in the context of the original weather request.
- [ ] A request with a city selects the weather tool without unnecessary clarification.
- [ ] Python validates arguments and calls only the approved Go weather endpoint.
- [ ] The final answer is grounded in the returned weather data.
- [ ] Backend errors are surfaced without fabricated forecasts.
- [ ] Unrelated questions can be answered without invoking the weather tool.
- [ ] Tool execution has bounded iterations and appropriate timeouts.
- [ ] Unit and integration tests cover the expected behaviour.

## Observability and performance

During local development, the CLI prints request duration and reported token counts. Example observations:

| Observation | Response time |
| --- | ---: |
| Gemini 3.6 Flash, identity question | 13.11 s |
| Gemini 3.5 Flash Lite, weather question | 1.04 s |
| Gemini 3.5 Flash Lite, memory retrieval | 0.63 s |
| Gemini 3.5 Flash Lite, after reset | 0.65 s |

These measurements were taken using different prompts and are not a controlled benchmark or a performance guarantee. Future agent latency will also include tool execution and additional model calls.

## Roadmap

| Milestone | Status |
| --- | --- |
| Go weather integration | Developed in earlier milestones |
| Python project configuration | Implemented |
| Gemini connectivity | Verified interactively |
| Client reuse, latency and token monitoring | Implemented |
| Conversation memory and reset | Verified interactively |
| Native function calling and Go integration | Next |
| Runtime tool validation and bounded agent loop | Planned |
| React interface and agent HTTP API | Planned |
| Tracing, evaluations and failure recovery | Planned |
| MCP and LangGraph | Future learning milestones |

## Engineering principles

Keep business logic deterministic wherever possible. Use the LLM for interpreting natural language and choosing tools, not for inventing data. Introduce frameworks, persistent memory, databases and additional services only when requirements justify them.

The project follows an incremental development cycle: design, implement, test, evaluate and improve.
