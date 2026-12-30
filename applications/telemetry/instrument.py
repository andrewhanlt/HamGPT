"""Optional helper for a local Ollama client. Call once after the final stream event."""
import json,time
from datetime import datetime,timezone
from pathlib import Path

def record(final,started,first=None):
    if not final.get("done"): return
    n=final.get("eval_count")
    duration=final.get("eval_duration")
    def ms(key):
        v=final.get(key)
        return None if v is None else round(v/1e6,2)
    entry=dict(time=datetime.now(timezone.utc).isoformat(),model=final.get("model"),
        input=final.get("prompt_eval_count"),output=n,
        tok_s=round(n*1e9/duration,2) if n is not None and duration else None,
        first_ms=round((first-started)*1000,2) if first is not None else None,
        load_ms=ms("load_duration"),total_ms=ms("total_duration"))
    dest=Path(__file__).resolve().parent/"data"
    dest.mkdir(exist_ok=True)
    with (dest/"inference.jsonl").open("a",encoding="utf8") as f:
        f.write(json.dumps(entry)+"\n")

if __name__=="__main__":
    import sys,httpx
    with httpx.Client(timeout=300,trust_env=False) as client:
        model=sys.argv[1]
        start=time.perf_counter()
        first=None
        with client.stream("POST","http://127.0.0.1:11434/api/generate",
            json={"model":model,"prompt":"Explain a GPU in one sentence.","stream":True,"options":{"num_predict":96}}) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line: continue
                event=json.loads(line)
                if "error" in event: raise RuntimeError(event["error"])
                if first is None and event.get("response"): first=time.perf_counter()
                if event.get("done"):
                    record(event,start,first)
                    print("Saved timing metrics.")
