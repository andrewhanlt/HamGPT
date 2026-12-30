import re, asyncio, json, sqlite3, time, threading, logging
from contextlib import asynccontextmanager, closing
from collections import deque
from urllib.parse import urlsplit
from datetime import datetime,timezone
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, Request
from fastapi.responses import FileResponse,Response,JSONResponse
from fastapi.staticfiles import StaticFiles
from collector import ROOT, DATA, collect_all, summary, now, safe

DB=DATA/"history.sqlite3"
latest={}
recent=deque(maxlen=3600)

def persist(row,clean):
    DATA.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB,timeout=2)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS samples(t REAL PRIMARY KEY, value TEXT)")
        db.execute("INSERT OR REPLACE INTO samples VALUES(?,?)",(datetime.fromisoformat(row["timestamp"]).timestamp(),json.dumps(row)))
        if clean: db.execute("DELETE FROM samples WHERE t<?",(time.time()-30*86400,))

def archive(seconds):
    if not DB.exists(): return []
    with closing(sqlite3.connect(DB)) as db:
        step=10 if seconds<=86400 else 120 if seconds<=604800 else 300
        return [json.loads(r[0]) for r in db.execute(
            "SELECT value, max(t) FROM samples WHERE t>=? GROUP BY CAST(t/? AS INTEGER) ORDER BY max(t)",
            (time.time()-seconds,step))]

def inference():
    p=DATA/"inference.jsonl"
    if not p.exists(): return []
    with p.open("rb") as f:
        f.seek(max(0,p.stat().st_size-65536))
        rows=[]
        for line in f.readlines()[-50:]:
            try:
                item=json.loads(line)
                rows.append([item.get(k) for k in ("time","model","input","output","tok_s","first_ms","load_ms","total_ms")])
            except (ValueError,AttributeError): pass
        return rows[::-1]

def sample(stop):
    global latest
    save=clean=0
    db_error=None
    while not stop.is_set():
        start=time.monotonic()
        try:
            d=collect_all()
            row=summary(d)
            recent.append(row)
            if start>=save:
                db_error=safe(lambda:persist(row,start>=clean))
                if not db_error: clean=start+3600
                save=start+9.8
            if db_error: d["errors"]["history"]=db_error["error"]
            d["inference"]=safe(inference)
            d["metrics"]=row
            latest=d
        except Exception as e:
            logging.exception("Sample failed")
            latest={"errors":{"sampler":str(e)},"error":str(e),"failed_at":now()}
        stop.wait(max(.05,1-(time.monotonic()-start)))

@asynccontextmanager
async def lifespan(app):
    stop=threading.Event()
    worker=threading.Thread(target=sample,args=(stop,),daemon=True)
    worker.start()
    yield
    stop.set()
    await asyncio.to_thread(worker.join,6)

app=FastAPI(title="HamGPT Telemetry",lifespan=lifespan,docs_url=None,redoc_url=None)
app.mount("/assets",StaticFiles(directory=ROOT/"dashboard"),name="assets")

def permitted(req):
    host=req.headers.get("host","").lower()
    origin=req.headers.get("origin")
    return (host in ("localhost:8081","127.0.0.1:8081","testserver") or re.fullmatch(r"[a-z0-9.-]+\.ts\.net:10001",host)) and (
        not origin or urlsplit(origin).netloc.lower()==host)

@app.middleware("http")
async def guard(req:Request,next):
    if not permitted(req): return Response(status_code=403)
    response=await next(req)
    endpoint=("wss://" if ".ts.net:" in req.headers["host"] else "ws://")+req.headers["host"]
    response.headers.update({"Cache-Control":"no-store","X-Frame-Options":"DENY","X-Content-Type-Options":"nosniff",
        "Content-Security-Policy":f"default-src 'self'; connect-src 'self' {endpoint}; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})
    return response

@app.get("/")
def home(): return FileResponse(ROOT/"dashboard"/"index.html")

@app.get("/docs")
def docs(): return FileResponse(ROOT/"dashboard"/"docs.html")

@app.get("/favicon.ico")
def favicon(): return Response(status_code=204)

@app.get("/api/history")
async def history(seconds:int=Query(3600,ge=1,le=2592000),stored:bool=False):
    if stored: return await asyncio.to_thread(archive,seconds)
    return [r for r in recent if datetime.fromisoformat(r["timestamp"]).timestamp()>=time.time()-seconds]

@app.get("/api/{source}")
async def api(source:str):
    if source=="live": return latest
    key={"gpu":"nvidia","sensors":"hardware_sensors","system":"system","ollama":"ollama","driver":"driver","processes":"processes","inference":"inference"}.get(source)
    if not key: return Response(status_code=404)
    return latest.get(key)

@app.websocket("/ws")
async def ws(w:WebSocket):
    if not permitted(w):
        await w.close()
        return
    await w.accept()
    try:
        while True:
            await w.send_json(latest)
            await asyncio.sleep(1)
    except (WebSocketDisconnect,OSError): pass
