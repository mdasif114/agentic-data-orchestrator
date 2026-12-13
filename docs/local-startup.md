# Local application startup

Requirements: Docker with Compose v2, internet access for Gemini/Open-Meteo/
Frankfurter, and a Gemini key/model available to your account.

Copy the root `.env.example` to `.env` and set GEMINI_API_KEY and GEMINI_MODEL.
Alternatively export these variables in the shell. Never commit your `.env`.

```sh
docker compose up --build -d
```

Open http://localhost:3000. Use WEB_PORT to choose another host port. Only the
frontend is published, bound to loopback. Nginx serves the Vite build, handles
SPA deep links and proxies `/api/` to the single Python worker. Go and Python
communicate over the Compose network. Only Python receives the Gemini key.
Startup waits for Go and Python liveness health checks; these do not assert
provider availability. Requests to external providers remain network dependent.

```sh
docker compose ps
docker compose down
```

All service filesystems are read-only with dropped capabilities, unprivileged
application users and memory limits. Agent/frontend temporary files use tmpfs.
No database, collector, Docker socket mount or volumes are required. Sessions
are lost whenever the agent container restarts. This is a local developer
console without authentication; do not expose its port publicly.

## Without Docker

Run Go with `LISTEN_ADDR=127.0.0.1:8090 go run ./cmd/server` from backend/.
From agent/, use `BACKEND_BASE_URL=http://127.0.0.1:8090 uv run uvicorn
app.api:app --host 127.0.0.1 --port 8010 --workers 1`. From frontend/, use
`npm ci` and `npm run dev`. The Vite proxy defaults to http://127.0.0.1:8010.
Use AGENT_API_URL to override that destination. Ports avoid Cloud system ports.

Verify the running stack with `python scripts/verify-compose.py`; add `--live`
to spend one model-backed turn and verify chat/history/deletion. The check creates
and deletes only its own session. For an alternate WEB_PORT, pass `--url`.

## Recorded verification

All three latest service images were rebuilt from source on 2026-12-13. Cloud
requires temporary CA/proxy overrides outside the repository; TLS verification
remained enabled. Images were built serially with disposable-cache cleanup for
its small VFS filesystem. The final frontend build combines installation/build
in one step to avoid retaining unnecessary node_modules in intermediate layers.
This supports a complete source build within the available disk limit.

The stack passed proxy/SPA/validation, real Gemini chat/history/deletion and live
SSE/tool/Go/provider correlation checks. Frontend assets and agent source inside
the images were checked against the verified workspace build. The plain command
without Cloud-specific trust overrides remains environment-dependent and was not
verified inside this certificate-proxied Cloud environment. No private CA or
proxy credentials were committed or embedded in application images.

Nginx re-resolves the agent's Docker DNS name after container recreation. All
runtime services remain unprivileged with bounded memory and rotated Docker logs.

Use `python scripts/verify-compose.py --live --events` for full provider-backed
acceptance. This spends two user turns (each can contain multiple Gemini requests),
verifies actual SSE/model/tool/Go/provider correlation, trace/log/metric/health APIs,
and deletes its own sessions. It never substitutes fixture data for missing spans.
