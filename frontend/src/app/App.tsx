import {
  Link,
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router";
import { Suspense, lazy, useEffect, useRef } from "react";
import type { TurnRecord } from "../shared/contracts/agent";
import { useConversations } from "../features/conversations";
import { EmptyState } from "../shared/components/EmptyState";
import { ChatPage } from "../features/chat";
const ExplorerPage = lazy(() => import("../features/execution-explorer").then(m=>({default:m.ExplorerPage})));
const ArchitecturePage = lazy(() => import("../features/architecture").then(m=>({default:m.ArchitecturePage})));
const SystemLogsPage = lazy(() => import("../features/system-logs").then(m=>({default:m.SystemLogsPage})));
const DashboardPage = lazy(() => import("../features/dashboard").then(m=>({default:m.DashboardPage})));
const LiveExecution = lazy(() => import("./LiveExecution").then(m=>({default:m.LiveExecution})));
import { AppShell } from "./layout/AppShell";

type Workspace = ReturnType<typeof useConversations>;
function ChatRoute({ workspace }: { workspace: Workspace }) {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const generation = useRef(0);
  useEffect(
    () => () => {
      generation.current++;
    },
    [sessionId],
  );
  const conversation = workspace.conversations.find(
    (c) => c.session_id === sessionId,
  );
  if (workspace.loading) return <p role="status">Loading conversations…</p>;
  if (sessionId && !conversation)
    return (
      <EmptyState
        title="Conversation not found"
        description="The session may have expired or been deleted."
      >
        <Link to="/chat">New chat</Link>
      </EmptyState>
    );
  return (
    <>
      <ChatPage
        key={sessionId ?? "new"}
        conversation={conversation}
        busy={workspace.busy}
        onSend={async (message) => {
          const current = generation.current;
          const result = await workspace.submit(message, sessionId);
          if (result?.id && generation.current === current) navigate("/chat/" + result.id);
          return result?.completed ?? false;
        }}
      />
      {conversation && (
        <button
          className="secondary-button"
          disabled={workspace.busy}
          onClick={async () => {
            if (await workspace.remove(conversation.session_id))
              navigate("/chat");
          }}
        >
          Delete conversation
        </button>
      )}
    </>
  );
}

function ExplorerRoute({ turns }: { turns: TurnRecord[] }) {
  const { messageId } = useParams();
  return <ExplorerPage turns={turns} messageId={messageId} />;
}

export function App() {
  const workspace = useConversations();
  const { conversations, turns } = workspace;
  return (
    <AppShell conversations={conversations}>
      {workspace.error && (
        <div role="alert" className="error-panel">
          {workspace.error}{" "}
          <button onClick={() => void workspace.refresh()}>
            Refresh history
          </button>
        </div>
      )}
      {workspace.busy && (
        <Suspense fallback={<p role="status">Loading live execution view…</p>}><LiveExecution spans={workspace.live.spans} gap={workspace.live.gap} /></Suspense>
      )}
      <Suspense fallback={<p role="status">Loading view…</p>}><Routes>
        <Route path="/" element={<Navigate to="/chat" replace />} />
        <Route path="/chat" element={<ChatRoute workspace={workspace} />} />
        <Route
          path="/chat/:sessionId"
          element={<ChatRoute workspace={workspace} />}
        />
        <Route path="/explorer" element={<ExplorerRoute turns={turns} />} />
        <Route
          path="/explorer/:messageId"
          element={<ExplorerRoute turns={turns} />}
        />
        <Route
          path="/architecture"
          element={<ArchitecturePage turns={turns} />}
        />
        <Route path="/logs" element={<SystemLogsPage turns={turns} />} />
        <Route path="/dashboard" element={<DashboardPage turns={turns} />} />
        <Route
          path="*"
          element={
            <div className="page">
              <EmptyState
                title="Page not found"
                description="Return to the chat workspace."
              >
                <Link className="primary-button" to="/chat">
                  Open chat
                </Link>
              </EmptyState>
            </div>
          }
        />
      </Routes></Suspense>
    </AppShell>
  );
}
