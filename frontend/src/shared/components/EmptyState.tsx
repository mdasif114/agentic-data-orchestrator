import { CircleHelp } from "lucide-react";
import type { ReactNode } from "react";

export function EmptyState({ title, description, children }: {
  title: string; description: string; children?: ReactNode;
}) {
  return <div className="empty-state"><CircleHelp size={25} aria-hidden="true" />
    <h2>{title}</h2><p>{description}</p>{children}</div>;
}
