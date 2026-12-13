# Modular React Developer Console

Status: demo UI foundation verified locally on 2026-12-13; dependency lockfile generated. No live REST requests, React Flow instrumentation, Docker, persistent state or central log collection exist in this milestone.

## Quick start

Use Node.js 22.12+ (a current supported LTS release recommended) and npm. The existing root .gitignore already excludes node_modules, dist and coverage.

```bash
cd frontend
npm ci
npm run dev
```

Open <http://127.0.0.1:3000>. Neither the Python nor Go server nor any API key is required. The dependency lock is committed; use npm ci for reproducible installs.

```bash
npm run check:boundaries
npm run typecheck
npm test
npm run build
```

Use npm run check to run those commands together. The test runner is Vitest with jsdom and React Testing Library. Local verification passed: 12 tests, TypeScript, module boundaries and production build. Headless Chromium checked all five pages, Flow/Logs/back links, 390px mobile navigation, page overflow and keyboard skip navigation with no browser errors or API/provider requests. Desktop and mobile screenshots were visually inspected. This is a smoke check, not a complete accessibility audit.

## Modules

| Directory | Ownership |
| --- | --- |
| src/app/ | Routing, shell, workspace composition and local demo adapter |
| src/features/chat/ | Conversation page, composer, message cards and prompt matching |
| src/features/execution-explorer/ | Per-turn overview, grouped flow summary, outcome and JSON |
| src/features/architecture/ | Static intended system topology |
| src/features/system-logs/ | Search and outcome filtering of available turn records |
| src/features/dashboard/ | Workspace aggregates and explicit unavailable service health |
| src/shared/ | API contracts, generic UI, theme and formatting utilities |

Each feature has a public index.ts and owns its private components, styles, models and colocated tests where needed. Features can import their own files and shared code, not another feature or app internals. App imports only feature entry points. The direct relative import guard is intentionally small; it is not a full dependency analyser and should be extended if aliases, dynamic imports or additional tooling are added.

See [module boundaries](../docs/diagrams/frontend-modules.mmd). The UI uses one Vite build, not independently deployed microfrontends.

## Route contracts

| Route | Feature |
| --- | --- |
| /chat | Empty local conversation |
| /chat/:sessionId | Demo conversation |
| /explorer | Choose a turn |
| /explorer/:messageId?tab=overview | Per-turn inspection (overview, flow, logs, json) |
| /architecture | Static architecture |
| /logs | Demo turn record filters |
| /dashboard | Demo workspace aggregates |

Root redirects to an initial sample. Invalid routes and unknown conversation or turn IDs have explicit empty states. Browser history and deep links work for initial sample IDs; replay-generated IDs expire on refresh. The production static server will eventually need a SPA route fallback.

## Demo behaviour

Four labelled fixtures demonstrate weather, missing-city clarification, currency conversion and upstream timeout. The composer replays only the four exact prompts (case and whitespace insensitive). Unsupported input displays a demo-only notice and does not manufacture an answer, tool operation or trace. New chat starts empty; replaying creates a new local conversation ID. Subsequent replays append to that conversation, without calling a model or simulating memory.

Each demo record uses the same structural fields as agent/app/contracts.py and agent/app/turn.py. TypeScript contracts provide compile-time shape checking; actual REST response validation will be introduced in the interactive chat milestone. Flow and Logs links point to the same message record. Flow groups known counters and tool outcomes, not a chronological reconstruction. Logs shows the recorded turn outcome, not application logs. Dashboard counts demo records and does not treat unknown counters as zero. Health, provider spans, actual HTTP routes and costs are unavailable.

## Acceptance checklist

* Install without peer dependency overrides; commit package-lock.json.
* Run npm run check and record actual results.
* Open the application on port 3000 and inspect every page.
* Verify new conversation, preset replay, unknown prompt rejection and separation from existing conversations.
* Verify Flow and Logs open the same message ID, including failed turns, and Back to chat restores the conversation.
* Verify filter search, error status, nullable metrics, invalid routes, keyboard navigation and a narrow mobile viewport.
* Check theme and contrast visually in a browser.
* Confirm the browser makes no API or provider calls, and no credentials appear in frontend files.
* Complete the pending backend dependency lock refresh and acceptance checks before integrating real chat.

The next milestone replaces the demo adapter with real REST operations. React Flow, live metrics, redacted real payload inspection and system logs remain unimplemented; labelled fixtures are only UI examples. Do not treat this foundation as the completed developer console.
