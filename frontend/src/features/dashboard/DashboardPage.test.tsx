import { render,screen } from "@testing-library/react";
import { afterEach,expect,it,vi } from "vitest";
import * as api from "../../shared/telemetry/api";
import { DashboardPage } from "./DashboardPage";
afterEach(()=>vi.restoreAllMocks());
it("uses measured API counts while keeping unknown usage and health unavailable",async()=>{
 vi.spyOn(api,"loadMetrics").mockResolvedValue({scope:"retained",count:0,success:0,errors:0,active:0,success_rate:null,p50_ms:null,p95_ms:null,model_calls:0,tool_calls:0,tool_errors:0,usage:{input_tokens:null,thinking_tokens:null,output_tokens:null},cost:null,models:{},samples:[]});
 vi.spyOn(api,"loadHealth").mockResolvedValue({checked_at:"2026-12-13T00:00:00Z",agent:"healthy",backend:"unavailable",gemini:"not probed",cost:null});
 render(<DashboardPage turns={[]}/>);
 await screen.findByText("No retained turn measurements available.");
 expect(screen.getAllByText("Unavailable").length).toBeGreaterThan(2);
 expect(await screen.findByText("not probed")).toBeTruthy();
});
it("shows service failure without generating sample metrics",async()=>{
 vi.spyOn(api,"loadMetrics").mockRejectedValue(new Error("offline"));vi.spyOn(api,"loadHealth").mockRejectedValue(new Error("offline"));
 render(<DashboardPage turns={[]}/>);
 expect((await screen.findByRole("alert")).textContent).toContain("unavailable");
 expect(screen.queryByRole("heading",{name:"Measured turn latency"})).toBeNull();
});
