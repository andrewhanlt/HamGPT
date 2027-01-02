"""One-way HamGPT public documentation import. Python 3.11+, Git for Windows."""
import hashlib,json,os,re,subprocess,tempfile,datetime
from pathlib import Path,PurePosixPath
URL="https://github.com/andrewhanlt/HamGPT.git"
def git(repo,*args):
    return subprocess.run(["git","-c","credential.helper=","-C",str(repo),*args],stdout=subprocess.PIPE,check=True,timeout=90,env=dict(os.environ,GIT_TERMINAL_PROMPT="0")).stdout
def sha(b):return hashlib.sha256(b).hexdigest()
def sync(vault,state,url=URL):
    eng=vault/"Engineering"
    if not eng.is_dir():raise SystemExit("Missing "+str(eng))
    base=eng/"GitHub"/"HamGPT"
    repo=state/"repo.git"
    repo.mkdir(parents=True,exist_ok=True)
    if not (repo/"HEAD").exists():git(repo,"init","--bare","-q")
    git(repo,"fetch","-q","--no-tags","--depth=1",url,"refs/heads/main")
    rev=git(repo,"rev-parse","FETCH_HEAD").decode().strip()
    manifest=state/"manifest.json"
    known=json.loads(manifest.read_text()) if manifest.exists() else {}
    def save(path,b):
        if path.resolve()!=path or not path.is_relative_to(base):raise ValueError(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:f.write(b)
        os.replace(f.name,path)
    entries={}
    for item in git(repo,"ls-tree","-rz",rev).split(b"\0"):
        if not item:continue
        head,raw=item.split(b"\t",1)
        mode,kind,oid=head.decode().split()
        name=raw.decode()
        p=PurePosixPath(name)
        if not mode.startswith("100") or any(not re.fullmatch(r"[a-zA-Z0-9_()][a-zA-Z0-9_ .()-]*",part) or part.endswith((" ",".")) or Path(part).is_reserved() for part in p.parts):continue
        ext=p.suffix.lower()
        if ext!=".md" and not (ext==".pdf" and p.parts[0]=="docs") and not (ext==".csv" and p.parts[0]=="benchmarks"):continue
        dest=name if ext!=".csv" else name+".md"
        if dest.casefold() in entries:raise ValueError("Duplicate destination")
        b=git(repo,"cat-file","blob",oid)
        if ext==".csv":b=("# "+name+"\n\n```csv\n"+b.decode("utf-8-sig")+"\n```\n").encode()
        entries[dest.casefold()]=(dest,b)
    if "readme.md" not in entries:raise ValueError("Unexpected repository layout")
    updated=0
    for name,b in entries.values():
        target=base/name
        if target.resolve()!=target:raise ValueError(target)
        if target.exists():
            old=sha(target.read_bytes())
            if old==sha(b):
                known[name]=old
                continue
            if known.get(name)!=old:
                print("Preserved local edit:",name)
                continue
        save(target,b)
        known[name]=sha(b)
        print("Imported",name)
        updated+=1
    for name in known:
        if name.casefold() not in entries:print("No longer upstream, kept local copy:",name)
    temp=manifest.with_suffix(".tmp")
    temp.write_text(json.dumps(known,indent=2))
    temp.replace(manifest)
    print("HamGPT",rev[:10],len(entries),"eligible files,",updated,"updated")
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Import public HamGPT documents into a private vault")
    parser.add_argument("--vault",required=True,type=Path)
    parser.add_argument("--state",required=True,type=Path)
    args=parser.parse_args()
    vault,state=args.vault.resolve(),args.state.resolve()
    if state == vault or state.is_relative_to(vault) or vault.is_relative_to(state):
        parser.error("Use a separate state directory outside the vault")
    state.mkdir(parents=True,exist_ok=True)
    sync(vault,state)
