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
it("parses SSE heartbeats and JSON frames without replay",async()=>{
 const {parseEventFrame}=await import("./client");
 expect(parseEventFrame(": heartbeat")).toBeUndefined();
 expect(parseEventFrame('data: {"type":"identity","trace_id":"t"}')).toEqual({type:"identity",trace_id:"t"});
 expect(()=>parseEventFrame('data: broken')).toThrow();
});
it("handles split streamed frames and validates the final result",async()=>{
 const data={session_id:"s",message_id:"m",trace_id:"t",message:"hello",metadata:{model:"test",duration_ms:1,input_tokens:null,thinking_tokens:null,output_tokens:null,model_calls:1,tool_calls:0,tool_budget:3,tools:[]}};
 const source='data: {"type":"identity","trace_id":"t"}\n\ndata: '+JSON.stringify({type:"result",result:data})+'\n\n';
 const encoder=new TextEncoder();const stream=new ReadableStream({start(controller){controller.enqueue(encoder.encode(source.slice(0,13)));controller.enqueue(encoder.encode(source.slice(13)));controller.close()}});
 const fetcher=vi.fn().mockResolvedValue(new Response(stream,{headers:{"Content-Type":"text/event-stream"}}));vi.stubGlobal("fetch",fetcher);const observer=vi.fn();
 expect((await api.chat("hello",undefined,observer)).message).toBe("hello");expect(observer).toHaveBeenCalledOnce();expect(fetcher).toHaveBeenCalledOnce();
});
