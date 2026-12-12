import { useState } from "react";
import type { Conversation } from "../shared/contracts/agent";
import type { DemoPreset } from "../shared/contracts/demo";
import { demoTurn, initialConversations } from "./data/demoRepository";

/** The composition layer owns cross-feature workspace state. */
export function useDemoWorkspace() {
  const [conversations, setConversations] = useState(initialConversations);

  function replay(preset: DemoPreset, sessionId?: string): string {
    const id = sessionId ?? crypto.randomUUID();
    const turn = demoTurn(preset, id);
    setConversations((previous) => {
      const current = previous.find((item) => item.session_id === id);
      const next: Conversation = current
        ? { ...current, updated_at: turn.started_at, turns: [...current.turns, turn] }
        : {
          session_id: id, title: preset.label, created_at: turn.started_at,
          updated_at: turn.started_at, turns: [turn],
        };
      return [next, ...previous.filter((item) => item.session_id !== id)];
    });
    return id;
  }

  return { conversations, replay, turns: conversations.flatMap((item) => item.turns) };
}
