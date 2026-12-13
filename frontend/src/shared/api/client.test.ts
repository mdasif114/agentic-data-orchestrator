import { afterEach, expect, it, vi } from "vitest";
import { api } from "./client";
afterEach(()=>vi.unstubAllGlobals());
it("rejects malformed responses",async()=>{
 vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify([{session_id:3}]))));
 await expect(api.sessions()).rejects.toThrow("Invalid session response");
});
it("never retries submissions on transport failure",async()=>{
 const fetcher=vi.fn().mockRejectedValue(new TypeError("offline"));vi.stubGlobal("fetch",fetcher);
 await expect(api.chat("hello")).rejects.toThrow("may have completed");expect(fetcher).toHaveBeenCalledTimes(1);
});
it("bounds idempotent read retries",async()=>{
 const fetcher=vi.fn().mockRejectedValue(new TypeError("offline"));vi.stubGlobal("fetch",fetcher);
 await expect(api.sessions()).rejects.toThrow();expect(fetcher).toHaveBeenCalledTimes(2);
});
it("does not reveal arbitrary server exception messages",async()=>{
 vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({message:"private-key",code:"UPSTREAM_FAILURE"}),{status:502})));
 await expect(api.chat("hello")).rejects.not.toThrow("private-key");
});
