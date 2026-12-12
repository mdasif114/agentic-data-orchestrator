export type InspectorTab = "overview" | "flow" | "logs" | "json";

export function traceLink(messageId: string, tab: InspectorTab = "overview"): string {
  return "/explorer/" + encodeURIComponent(messageId) + "?tab=" + tab;
}

export function inspectorTab(value: string | null): InspectorTab {
  if (value === "flow" || value === "logs" || value === "json") return value;
  return "overview";
}
