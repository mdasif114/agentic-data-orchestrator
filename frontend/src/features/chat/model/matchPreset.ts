import type { DemoPreset } from "../../../shared/contracts/demo";

export function matchPreset(message: string, presets: readonly DemoPreset[]): DemoPreset | undefined {
  const normalize = (value: string) => value.trim().replace(/\s+/g, " ").toLowerCase();
  return presets.find((preset) => normalize(preset.prompt) === normalize(message));
}
