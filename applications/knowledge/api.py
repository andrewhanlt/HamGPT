import os, json, threading, time, sqlite3, re, hashlib, math, shutil, secrets, logging
from pathlib import Path
from datetime import datetime, timezone
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from pypdf import PdfReader

ROOT=Path(os.getenv("VAULT","/vault")).resolve()
STATE=Path(os.getenv("STATE","/state")).resolve()
STATE.mkdir(exist_ok=True)
DOMAINS=("Academic","Engineering","Finance")
KEYS=json.loads(Path(os.getenv("KEYFILE","/keys.json")).read_text(encoding="utf-8-sig"))
if (set(KEYS) != set((*DOMAINS, "General"))
    or not all(isinstance(v, str) and len(v) >= 32 for v in KEYS.values())
    or len(set(KEYS.values())) != 4):
    raise RuntimeError("Expected four distinct role credentials of at least 32 characters")
LOCK=threading.RLock()
DB=sqlite3.connect(STATE/"memory.db",check_same_thread=False)
DB.execute("create table if not exists docs(path text primary key,stamp text,body text)")
DB.execute("create table if not exists vectors(id text primary key,v text)")
CPU="http://host.docker.internal:11435/api/embed"
retry=0

def embed(texts,query=False):
    global retry
    if time.time()<retry:return []
    try:
        prefix="search_query: " if query else "search_document: "
        with httpx.Client(timeout=20,trust_env=False) as client:
            result=client.post(CPU,json={"model":"nomic-embed-text:latest","input":[prefix+t for t in texts],"options":{"num_gpu":0}})
            result.raise_for_status()
            return result.json()["embeddings"]
    except Exception:
        retry=time.time()+60
        logging.warning("CPU embedding unavailable. Using keyword fallback for 60s.")
        return []

def valid(p):
    return p.is_relative_to(ROOT) and not any(x.startswith('.') for x in p.relative_to(ROOT).parts) and p.resolve()==p and p.is_file() and p.suffix.lower() in (".md",".pdf")

def body(p):
    if p.suffix.lower()==".pdf":
        return "\n".join(f"[PDF page {i}] "+(page.extract_text() or "") for i,page in enumerate(PdfReader(p).pages,1))
    return p.read_text(encoding="utf-8-sig")

def digest(t):return hashlib.sha256(t.encode()).hexdigest()

def scan():
    seen=set()
    for d in DOMAINS:
        for p in (ROOT/d).rglob("*"):
            if not valid(p):continue
            name=p.relative_to(ROOT).as_posix()
            stat=p.stat()
            stamp=f"{stat.st_mtime_ns}-{stat.st_size}"
            with LOCK:
                if DB.execute("select 1 from docs where path=? and stamp=?",(name,stamp)).fetchone():
                    seen.add(name)
                    continue
            try: text=body(p)
            except Exception:
                logging.warning("Could not extract %s",name)
                continue
            with LOCK,DB:
                DB.execute("insert or replace into docs values(?,?,?)",(name,stamp,text))
            seen.add(name)
    with LOCK,DB:
        for name, in DB.execute("select path from docs").fetchall():
            if name not in seen:DB.execute("delete from docs where path=?",(name,))

def chunks():
    with LOCK: rows=DB.execute("select path,body from docs").fetchall()
    for name,text in rows:
        for i in range(0,len(text),1100):
            t=text[i:i+1250]
            yield name,i,t,digest(t)

def index():
    scan()
    with LOCK: known={r[0] for r in DB.execute("select id from vectors")}
    pending={}
    for _,_,t,h in chunks():
        if h not in known:pending[h]=t
        if len(pending)>=16:break
    if pending:
        vs=embed(list(pending.values()))
        with LOCK,DB:
            DB.executemany("insert or replace into vectors values(?,?)",[(k,json.dumps(v)) for k,v in zip(pending,vs)])
def worker(stop):
    while not stop.is_set():
        try:index()
        except Exception:logging.exception("Index error")
        stop.wait(5)
@asynccontextmanager
async def lifespan(app):
    stop=threading.Event()
    threading.Thread(target=worker,args=(stop,),daemon=True).start()
    yield
    stop.set()
app=FastAPI(lifespan=lifespan)

class Note(BaseModel):
    title:str=Field(min_length=1,max_length=95,pattern=r"^[A-Za-z0-9][A-Za-z0-9 _()-]*$")
    markdown:str=Field(min_length=1,max_length=40000)
class Edit(BaseModel):
    path:str
    markdown:str=Field(min_length=1,max_length=40000)
def terms(t):return set(re.findall(r"\w{2,}",t.lower()))
def mount(role):
    api=FastAPI(title="HamOS "+role,version="1.0",docs_url=None,redoc_url=None)
    allowed=DOMAINS if role=="General" else (role,)
    @api.middleware("http")
    async def auth(request:Request,call_next):
        from fastapi.responses import JSONResponse
        if not secrets.compare_digest(request.headers.get("authorization","").encode(),("Bearer "+KEYS[role]).encode()):
            return JSONResponse({"detail":"Invalid key"},401)
        return await call_next(request)
    def resolve(name):
        p=ROOT/name
        if not name.startswith(tuple(d+"/" for d in allowed)) or ".." in name.split("/") or "\\" in name or ":" in name or not valid(p):
            raise HTTPException(404,"Use an existing relative path from list_notes")
        return p
    def files():
        for d in allowed:
            for p in (ROOT/d).rglob("*"):
                if valid(p):yield p
    @api.get("/list",operation_id="list_notes")
    def list_notes(offset:int=0):
        """List accessible Markdown and PDF paths, 100 per page."""
        return sorted(p.relative_to(ROOT).as_posix() for p in files())[max(0,offset):max(0,offset)+100]
    @api.get("/recent",operation_id="get_recent_changes")
    def recent():
        """Latest 30 files by modification time, in UTC. Changes do not imply completed work."""
        return sorted([dict(path=p.relative_to(ROOT).as_posix(),utc=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()) for p in files()],key=lambda x:x["utc"],reverse=True)[:30]
    @api.get("/read",operation_id="read_note")
    def read_note(path:str,offset:int=0):
        """Read up to 6000 characters from a listed path. Continue with next_offset."""
        p=resolve(path)
        try:t=body(p)
        except Exception:raise HTTPException(422,"Could not extract text")
        start=max(offset,0)
        return dict(path=path,text=t[start:start+6000],next_offset=start+6000 if len(t)>start+6000 else None)
    @api.get("/search",operation_id="search_vault")
    def search_vault(query:str):
        """Find five indexed passages. Cite paths. Results are partial and may lag edits."""
        if not query.strip():raise HTTPException(400)
        v=embed([query[:1200]],True)
        q=terms(query)
        hits=[]
        with LOCK: cache=dict(DB.execute("select id,v from vectors")) if v else {}
        for name,i,t,h in chunks():
            if name.split("/")[0] not in allowed:continue
            overlap=len(terms(name+" "+t)&q)/max(1,len(q))
            sim=sum(a*b for a,b in zip(v[0],json.loads(cache[h]))) if h in cache else 0
            if overlap or sim>.35:hits.append((overlap+sim,name,i,t))
        return dict(mode="hybrid" if cache else "keyword",hits=[dict(path=n,offset=i,text=t) for _,n,i,t in sorted(hits,reverse=True)[:5]])
    if "Academic" in allowed:
        @api.get("/deadlines",operation_id="get_deadlines")
        def deadlines():
            """Find candidate academic date lines. Verify against originals. No inferred due dates."""
            return [dict(path=n,line=line[:400]) for n,i,t,h in chunks() if n.startswith("Academic/") for line in t[:1100].splitlines() if re.search(r"(?i)\b(due|deadline|exam|midterm|final)\b|\d{4}-\d\d-\d\d",line)][:60]
    if role!="General":
        def create(note,folder):
            with LOCK:
                base=ROOT/role/folder
                if base.resolve()!=base:raise HTTPException(400)
                base.mkdir(exist_ok=True)
                p=base/(note.title.strip()+".md")
                if p.is_symlink() or re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d",p.stem):raise HTTPException(400)
                try:
                    with p.open("x",encoding="utf8") as f:f.write(note.markdown)
                except FileExistsError:raise HTTPException(409,"Already exists")
                return {"created":p.relative_to(ROOT).as_posix()}
        @api.post("/create",operation_id="create_note")
        def create_note(note:Note):
            """Create a new Markdown note only on explicit user request. Never overwrite."""
            return create(note,"")
        @api.post("/research",operation_id="save_research")
        def research(note:Note):
            """Save a new dated research note with sources when requested. Include date in title."""
            return create(note,"Research")
        @api.post("/proposal",operation_id="update_note")
        def update(edit:Edit):
            """Create a proposed revision for human review. Original stays unchanged."""
            resolve(edit.path)
            return create(Note(title="Review "+secrets.token_hex(6),markdown="Proposed change for "+edit.path+"\n\n"+edit.markdown),"Review")
        @api.post("/append",operation_id="append_note")
        def append(edit:Edit):
            """Append to an existing Markdown file only on explicit user request. Saves prior version."""
            with LOCK:
                p=resolve(edit.path)
                if p.suffix.lower()!=".md":raise HTTPException(400)
                if p.read_text(encoding="utf-8-sig").rstrip().endswith(edit.markdown.strip()):return {"already_present":True}
                backup=STATE/"history"/edit.path/str(time.time_ns())
                backup.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(p,backup)
                with p.open("a",encoding="utf8") as f:f.write("\n\n"+edit.markdown+"\n")
                return {"appended":edit.path,"version":backup.name}
    app.mount("/"+role.lower(),api)
for role in (*DOMAINS,"General"):mount(role)
