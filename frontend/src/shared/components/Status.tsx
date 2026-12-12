import { CheckCircle2, CircleAlert, CircleMinus } from "lucide-react";

type State = "success" | "error" | "rejected" | "unavailable";

export function Status({ state }: { state: State }) {
  const Icon = state === "success" ? CheckCircle2 : state === "error" ? CircleAlert : CircleMinus;
  const label = { success: "Success", error: "Error", rejected: "Rejected", unavailable: "Unavailable" }[state];
  return <span className={"status status-" + state}><Icon size={14} aria-hidden="true" />{label}</span>;
}
