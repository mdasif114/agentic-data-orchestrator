import { useCallback, useEffect, useRef, useState } from "react";
import type { Conversation } from "../../shared/contracts/agent";
import { isSpan } from "../../shared/telemetry/api";
import type { Span } from "../../shared/telemetry/contracts";
import { api, ApiError } from "../../shared/api/client";

export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [live, setLive] = useState<{ spans: Span[]; gap: boolean }>({
    spans: [],
    gap: false,
  });
  const [busy, setBusy] = useState(false);
  const submitting = useRef(false);
  const version = useRef(0);
  const refresh = useCallback(async () => {
    const current = ++version.current;
    try {
      const sessions = await api.sessions();
      const details = await Promise.all(
        sessions.map((s) => api.detail(s.session_id)),
      );
      if (current === version.current) {
        setConversations(
          details
            .map((d) => ({
              ...d,
              title: d.turns[0]?.prompt.slice(0, 70) ?? "New conversation",
            }))
            .sort((a, b) => b.updated_at.localeCompare(a.updated_at)),
        );
        setError("");
      }
    } catch (e) {
      if (current === version.current)
        setError(e instanceof Error ? e.message : "Unable to load sessions.");
    } finally {
      if (current === version.current) setLoading(false);
    }
  }, []);
  useEffect(() => {
    void refresh();
    return () => {
      version.current++;
    };
  }, [refresh]);
  async function submit(message: string, sessionId?: string) {
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError("");
    setLive({ spans: [], gap: false });
    let id = sessionId;
    try {
      id = (
        await api.chat(message, sessionId, (event) => {
          if (typeof event !== "object" || event === null) return;
          const e = event as Record<string, unknown>;
          if (e.type === "gap")
            setLive((previous) => ({ ...previous, gap: true }));
          if (isSpan(e.span)) {
            const span = e.span;
            id = span.session_id;
            setLive((previous) => ({
              gap: previous.gap || previous.spans.length >= 128,
              spans: [
                ...previous.spans.filter((s) => s.span_id !== span.span_id),
                span,
              ].slice(-128),
            }));
          }
        })
      ).session_id;
      await refresh();
      return {id,completed:true};
    } catch (e) {
      if (e instanceof ApiError) id = e.detail.session_id ?? id;
      // A transport failure can leave a completed turn. Refresh rather than retry.
      await refresh();
      setError(e instanceof Error ? e.message : "Chat failed.");
      return {id,completed:false};
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }
  async function remove(id: string) {
    if (submitting.current) return false;
    try {
      await api.delete(id);
      await refresh();
      return true;
    } catch {
      setError("Unable to delete conversation.");
      return false;
    }
  }
  return {
    conversations,
    turns: conversations.flatMap((c) => c.turns),
    loading,
    busy,
    live,
    error,
    refresh,
    submit,
    remove,
  };
}
