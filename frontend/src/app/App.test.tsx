import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import { App } from "./App";

function mount(path = "/") {
  return render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
}

describe("developer console", () => {
  it("opens the weather sample and navigates to its own flow and back", async () => {
    const user = userEvent.setup();
    mount();
    await screen.findByRole("heading", { name: "Weather in Dublin" });
    const main = screen.getByRole("main");
    expect(within(main).getByText("Demo workspace.")).toBeTruthy();
    await user.click(within(main).getByRole("link", { name: "Flow" }));
    expect(await screen.findByRole("heading", { name: "Execution Explorer" })).toBeTruthy();
    expect(screen.getByText("get_current_weather")).toBeTruthy();
    await user.click(screen.getByRole("link", { name: "Back to chat" }));
    expect(await screen.findByRole("heading", { name: "Weather in Dublin" })).toBeTruthy();
  });

  it("creates an isolated demo conversation and refuses unsupported prompts", async () => {
    const user = userEvent.setup();
    mount("/chat");
    await user.type(screen.getByRole("textbox", { name: "Message" }), "Unknown question");
    await user.click(screen.getByRole("button", { name: "Replay" }));
    expect(screen.getByRole("status").textContent).toContain("Live chat is not connected");
    expect(screen.queryAllByRole("article", { name: "Conversation turn" })).toHaveLength(0);
    await user.click(screen.getByRole("button", { name: "Missing location" }));
    await user.click(screen.getByRole("button", { name: "Replay" }));
    expect(await screen.findByText("Which city would you like the weather for?")).toBeTruthy();
    expect(screen.getAllByRole("article", { name: "Conversation turn" })).toHaveLength(1);
    await user.click(screen.getByRole("link", { name: "New chat" }));
    expect(await screen.findByRole("heading", { name: "New conversation" })).toBeTruthy();
    expect(screen.queryAllByRole("article", { name: "Conversation turn" })).toHaveLength(0);
  });

  it("filters turn outcomes and opens the corresponding failed turn logs", async () => {
    const user = userEvent.setup();
    mount("/logs");
    await user.selectOptions(screen.getByRole("combobox", { name: "Outcome" }), "error");
    expect(screen.getAllByRole("row")).toHaveLength(2);
    await user.click(screen.getByRole("link", { name: "Inspect" }));
    expect(await screen.findByRole("heading", { name: "Turn outcome" })).toBeTruthy();
    expect(screen.getByText(/UPSTREAM_TIMEOUT: The model request timed out/)).toBeTruthy();
  });

  it("renders architecture and dashboard as separate feature routes", async () => {
    const user = userEvent.setup();
    mount("/architecture");
    expect(screen.getByRole("heading", { name: "System design" })).toBeTruthy();
    await user.click(screen.getByRole("link", { name: "Dashboard" }));
    expect(await screen.findByRole("heading", { name: "Dashboard" })).toBeTruthy();
    expect(screen.getByText("75%")).toBeTruthy();
    expect(screen.getAllByText("Not connected")).toHaveLength(3);
  });

  it("handles unknown trace links without inventing a record", () => {
    mount("/explorer/unknown?tab=logs");
    expect(screen.getByRole("heading", { name: "Turn not found" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Turn outcome" })).toBeNull();
  });
});
