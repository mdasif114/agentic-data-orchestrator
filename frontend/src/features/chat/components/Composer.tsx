import { ArrowUp, Sparkles } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import type { DemoPreset } from "../../../shared/contracts/demo";
import { matchPreset } from "../model/matchPreset";

export function Composer({ presets, onReplay }: {
  presets: readonly DemoPreset[]; onReplay: (preset: DemoPreset) => void;
}) {
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const preset = matchPreset(message, presets);
    if (!preset) {
      setNotice("Live chat is not connected. Choose a sample prompt to replay a demo turn.");
      return;
    }
    onReplay(preset);
    setMessage("");
    setNotice("");
  }
  return <section className="composer-section" aria-label="Demo chat composer">
    <div className="sample-label"><Sparkles size={15} aria-hidden="true" /> Try a sample prompt</div>
    <div className="sample-chips">{presets.map((preset) => (
      <button key={preset.id} type="button" className="sample-chip" onClick={() => { setMessage(preset.prompt); setNotice(""); }}>{preset.label}</button>
    ))}</div>
    <form className="composer" onSubmit={submit}>
      <label className="sr-only" htmlFor="chat-message">Message</label>
      <textarea id="chat-message" rows={2} maxLength={4000} value={message}
        onChange={(event) => { setMessage(event.target.value); setNotice(""); }} placeholder="Choose a sample or enter a prompt..." />
      <div className="composer-footer"><span>{message.length} / 4000 · Demo replay</span>
        <button type="submit" className="primary-button" disabled={!message.trim()}><ArrowUp size={17} aria-hidden="true" /> Replay</button></div>
    </form>
    {notice && <p className="composer-notice" role="status">{notice}</p>}
    <p className="composer-hint">No request is sent to FastAPI or Gemini in this milestone.</p>
  </section>;
}
