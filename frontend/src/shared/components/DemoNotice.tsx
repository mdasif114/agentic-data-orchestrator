import { FlaskConical } from "lucide-react";

export function DemoNotice() {
  return <div className="demo-notice" role="note"><FlaskConical size={17} aria-hidden="true" />
    <span><strong>Demo workspace.</strong> Sample conversations and metrics only. No live API, model calls or distributed logs.</span>
  </div>;
}
