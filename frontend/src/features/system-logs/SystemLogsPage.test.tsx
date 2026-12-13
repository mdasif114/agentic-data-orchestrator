import { render,screen,waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach,expect,it,vi } from "vitest";
import * as api from "../../shared/telemetry/api";
import { SystemLogsPage } from "./SystemLogsPage";
afterEach(()=>vi.restoreAllMocks());
it("filters retained server records, pages bounded results and exports only the page",async()=>{
 const loader=vi.spyOn(api,"loadLogs").mockResolvedValue({total:101,items:[{service:"backend",operation:"http.server",trace_id:"t",level:"ERROR",started_at:"2026-12-13T00:00:00Z",duration_ms:4}]});
 const user=userEvent.setup();render(<SystemLogsPage turns={[]}/>);
 await screen.findByText("http.server");await user.selectOptions(screen.getByLabelText("Service"),"backend");
 await waitFor(()=>expect(loader.mock.calls.at(-1)?.[0].get("service")).toBe("backend"));
 await user.click(screen.getByRole("button",{name:"Next"}));
 await waitFor(()=>expect(loader.mock.calls.at(-1)?.[0].get("offset")).toBe("100"));
 expect(screen.getByRole("link",{name:"Export redacted page"}).getAttribute("href")).toContain("http.server");
});
it("shows a log service error without inventing entries",async()=>{
 vi.spyOn(api,"loadLogs").mockRejectedValue(new Error("offline"));render(<SystemLogsPage turns={[]}/>);
 expect((await screen.findByRole("alert")).textContent).toContain("unavailable");expect(screen.queryByRole("table")).toBeNull();
});
