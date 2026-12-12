import { Link, Navigate, Route, Routes, useNavigate, useParams } from "react-router";
import type { Conversation, TurnRecord } from "../shared/contracts/agent";
import type { DemoPreset } from "../shared/contracts/demo";
import { EmptyState } from "../shared/components/EmptyState";
import { ChatPage } from "../features/chat";
import { ExplorerPage } from "../features/execution-explorer";
import { ArchitecturePage } from "../features/architecture";
import { SystemLogsPage } from "../features/system-logs";
import { DashboardPage } from "../features/dashboard";
import { AppShell } from "./layout/AppShell";
import { presets } from "./data/demoRepository";
import { useDemoWorkspace } from "./useDemoWorkspace";

function ChatRoute({ conversations, replay }: {
  conversations: Conversation[]; replay: (preset: DemoPreset, sessionId?: string) => string;
}) {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const conversation = conversations.find((item) => item.session_id === sessionId);
  if (sessionId && !conversation) return <div className="page"><EmptyState title="Conversation not found" description="Demo replays exist only in the current browser session."><Link className="primary-button" to="/chat">New chat</Link></EmptyState></div>;
  return <ChatPage key={sessionId ?? "new"} conversation={conversation} presets={presets}
    onReplay={(preset) => { const id = replay(preset, sessionId); navigate("/chat/" + id); }} />;
}

function ExplorerRoute({ turns }: { turns: TurnRecord[] }) {
  const { messageId } = useParams();
  return <ExplorerPage turns={turns} messageId={messageId} />;
}

export function App() {
  const { conversations, turns, replay } = useDemoWorkspace();
  return <AppShell conversations={conversations}><Routes>
    <Route path="/" element={<Navigate to={"/chat/" + conversations[0].session_id} replace />} />
    <Route path="/chat" element={<ChatRoute conversations={conversations} replay={replay} />} />
    <Route path="/chat/:sessionId" element={<ChatRoute conversations={conversations} replay={replay} />} />
    <Route path="/explorer" element={<ExplorerRoute turns={turns} />} />
    <Route path="/explorer/:messageId" element={<ExplorerRoute turns={turns} />} />
    <Route path="/architecture" element={<ArchitecturePage />} />
    <Route path="/logs" element={<SystemLogsPage turns={turns} />} />
    <Route path="/dashboard" element={<DashboardPage turns={turns} />} />
    <Route path="*" element={<div className="page"><EmptyState title="Page not found" description="Return to the chat workspace."><Link className="primary-button" to="/chat">Open chat</Link></EmptyState></div>} />
  </Routes></AppShell>;
}
