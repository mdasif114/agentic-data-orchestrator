import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "../shared/api/client";
import { App } from "./App";

afterEach(() => vi.restoreAllMocks());
it("loads real empty sessions without demo metrics and shows service failures", async () => {
  vi.spyOn(api,"sessions").mockResolvedValue([]);
  vi.spyOn(api,"chat").mockRejectedValue(new Error("Service unavailable"));
  render(<MemoryRouter><App /></MemoryRouter>);
  await screen.findByRole("heading",{name:"New conversation"});
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox",{name:"Message"}),"Hello");
  await user.click(screen.getByRole("button",{name:"Send"}));
  expect((await screen.findByRole("alert")).textContent).toContain("Service unavailable");
  expect(api.chat).toHaveBeenCalledOnce();
  expect(screen.queryByText("gemini-demo")).toBeNull();
});
it("collapses desktop navigation without losing the chat",async()=>{
  vi.spyOn(api,"sessions").mockResolvedValue([]);
  render(<MemoryRouter initialEntries={["/chat"]}><App /></MemoryRouter>);
  await screen.findByRole("heading",{name:"New conversation"});
  await userEvent.click(screen.getByRole("button",{name:"Toggle navigation"}));
  expect(document.querySelector(".workspace-collapsed")).toBeTruthy();
});
it("submits once, restores server history, and deletes the selected session",async()=>{
 const detail={session_id:"s1",created_at:"2026-12-13T00:00:00Z",updated_at:"2026-12-13T00:00:00Z",turns:[]};
 vi.spyOn(api,"sessions").mockResolvedValueOnce([]).mockResolvedValueOnce([detail]).mockResolvedValue([]);
 vi.spyOn(api,"detail").mockResolvedValue(detail);
 vi.spyOn(api,"chat").mockResolvedValue({session_id:"s1",message_id:"m1",trace_id:"t1",message:"Hello",metadata:{model:"test",duration_ms:1,input_tokens:null,thinking_tokens:null,output_tokens:null,model_calls:1,tool_calls:0,tool_budget:3,tools:[]}});
 vi.spyOn(api,"delete").mockResolvedValue();
 render(<MemoryRouter initialEntries={["/chat"]}><App /></MemoryRouter>);
 await screen.findByRole("heading",{name:"New conversation"});
 const user=userEvent.setup();await user.type(screen.getByRole("textbox",{name:"Message"}),"Hello");await user.click(screen.getByRole("button",{name:"Send"}));
 await user.click(await screen.findByRole("button",{name:"Delete conversation"}));
 expect(api.delete).toHaveBeenCalledWith("s1");
 await screen.findByRole("heading",{name:"New conversation"});
});
