import { ArrowUp } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";

export function Composer({ onSend, busy }: { onSend: (message: string) => Promise<boolean>; busy: boolean }) {
  const [message, setMessage] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!message.trim() || busy) return;
    const text = message.trim();
    if (await onSend(text)) setMessage("");
    // Preserve the prompt for correction when the turn fails.
  }
  return <section className="composer-section" aria-label="Chat composer">
    <form className="composer" onSubmit={submit}>
      <label className="sr-only" htmlFor="chat-message">Message</label>
      <textarea id="chat-message" rows={2} maxLength={4000} value={message} disabled={busy}
        onChange={event => setMessage(event.target.value)} placeholder="Ask about weather, currency, or a general question…" />
      <div className="composer-footer"><span>{message.length} / 4000</span>
        <button type="submit" className="primary-button" disabled={busy || !message.trim()}><ArrowUp size={17} aria-hidden="true" />{busy ? "Working…" : "Send"}</button></div>
    </form>
    {busy && <p role="status">Agent is working. You can inspect this conversation when it completes.</p>}
  </section>;
}
