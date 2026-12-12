import "./styles.css";
import { Bot, MessagesSquare } from "lucide-react";
import type { Conversation } from "../../shared/contracts/agent";
import type { DemoPreset } from "../../shared/contracts/demo";
import { PageHeader } from "../../shared/components/PageHeader";
import { TurnCard } from "./components/TurnCard";
import { Composer } from "./components/Composer";

export function ChatPage({ conversation, presets, onReplay }: {
  conversation?: Conversation; presets: readonly DemoPreset[];
  onReplay: (preset: DemoPreset) => void;
}) {
  return <section className="page chat-page">
    <PageHeader title={conversation?.title ?? "New conversation"}
      description="Explore how agent responses, execution metrics and trace links fit together."
      actions={<span className="pill"><MessagesSquare size={15} aria-hidden="true" /> {conversation?.turns.length ?? 0} turns</span>} />
    <div className="chat-layout">
      <div className="chat-thread">
        {conversation?.turns.length
          ? conversation.turns.map((turn) => <TurnCard key={turn.message_id} turn={turn} />)
          : <div className="chat-welcome"><div className="welcome-icon"><Bot size={32} aria-hidden="true" /></div>
              <h2>What would you like to explore?</h2>
              <p>Start with a weather, currency or failure sample. Each demo turn has its own inspectable execution summary.</p></div>}
      </div>
      <Composer presets={presets} onReplay={onReplay} />
    </div>
  </section>;
}
