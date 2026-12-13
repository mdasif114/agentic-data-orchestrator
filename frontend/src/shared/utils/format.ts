export function formatDuration(ms: number | null | undefined): string {
  if (ms == null) return "Unavailable";
  return ms < 1000 ? ms + " ms" : (ms / 1000).toFixed(2) + " s";
}

export function formatCount(value: number | null | undefined): string {
  return value == null ? "Unavailable" : value.toLocaleString("en-IE");
}

export function formatTime(value: string): string {
  return new Intl.DateTimeFormat("en-IE", {
    hour: "2-digit", minute: "2-digit", second: "2-digit",
    timeZone: "UTC", hour12: false,
  }).format(new Date(value)) + " UTC";
}

export function shortId(value: string): string {
  return value.slice(0, 8);
}
