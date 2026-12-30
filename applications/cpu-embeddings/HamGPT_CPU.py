"""HamGPT CPU embeddings. Windows + Docker Desktop. No third-party Python packages.
Run --install to start CPU Ollama, verify from Open WebUI and start at login.
Add --memory-api to reroute the separate memory service. Always set the
embedding-only URL inside Open WebUI. Run --check to verify placement.
To undo: restore the WebUI embedding URL, then run --undo.
"""
import argparse, hashlib, json, os, pathlib, shutil, subprocess as sp, sys, time, urllib.request
P=pathlib.Path
root=P(__file__).resolve().parents[2]
src=root/'applications/server.py'
state=P(os.environ['LOCALAPPDATA'])/'HamGPT-CPU'
startup=P(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup/HamGPT-CPU.cmd'
local='http://127.0.0.1:11435'
url='http://host.docker.internal:11435'
model='nomic-embed-text:latest'
compose=['docker','compose','--env-file','private/live.env','-f','compose/compose.yaml']
def check(test,message):
    if not test:raise RuntimeError(message)
def docker(*args,stdin=None):
    sp.run(compose+list(args),cwd=root,input=stdin,text=True,check=True)
def api(path,body=None):
    data=json.dumps(body).encode() if body else None
    r=urllib.request.Request(local+'/api/'+path,data,{'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=30) as f:return json.load(f)
def verify():
    a=api('embed',dict(model=model,input='search_query: test CPU embeddings',keep_alive=-1))
    check(len(a['embeddings'][0])==768,'Unexpected embedding size')
    x=next(m for m in api('ps')['models'] if m['name']==model)
    check(x.get('size_vram')==0,'Nomic is not CPU-only')
    print('Nomic OK: 768 dimensions, 0 bytes of VRAM on port 11435')
def owned_listener(pid):
    # Refuse to reuse an unrelated listener or a stale PID file.
    cmd = ("$ErrorActionPreference='Stop'; "
           "$listeners=@(Get-NetTCPConnection -LocalPort 11435 -State Listen); "
           "if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne '127.0.0.1') { exit 1 }; "
           "$owner=Get-Process -Id $listeners[0].OwningProcess; "
           "if ($owner.ProcessName -ne 'ollama') { exit 1 }; "
           "[Console]::WriteLine($owner.Id)")
    try:
        actual=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],
            text=True,timeout=10,creationflags=sp.CREATE_NO_WINDOW).strip()
        return actual==str(pid)
    except (OSError,sp.SubprocessError):
        return False
def verify_existing():
    marker=state/'pid'
    check(marker.is_file(),'Port 11435 is not a managed listener. No changes made.')
    pid=marker.read_text().strip()
    check(pid.isdecimal() and owned_listener(int(pid)),'Port 11435 owner does not match the recorded Ollama listener.')
    verify()
def start():
    state.mkdir(parents=True,exist_ok=True)
    try:api('version')
    except OSError:pass
    else:
        verify_existing();return None
    exe=shutil.which('ollama') or str(P(os.environ['LOCALAPPDATA'])/'Programs/Ollama/ollama.exe')
    env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='1',OLLAMA_NOPRUNE='1',
        CUDA_VISIBLE_DEVICES='-1',GGML_VK_VISIBLE_DEVICES='-1',OLLAMA_VULKAN='0',
        OLLAMA_CONTEXT_LENGTH='2048',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_NUM_PARALLEL='1',OLLAMA_KEEP_ALIVE='-1')
    with (state/'cpu.log').open('ab') as log:
        p=sp.Popen([exe,'serve'],env=env,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
    try:
        for _ in range(40):
            check(p.poll() is None,'CPU Ollama stopped. Check cpu.log.')
            try:api('version');break
            except OSError:time.sleep(.5)
        check(owned_listener(p.pid),'CPU Ollama listener is not owned by the started process.')
        verify()
        (state/'pid').write_text(str(p.pid))
        return p
    except BaseException:
        if p.poll() is None:p.terminate()
        raise
def probe(service):
    docker('exec','-T',service,'python','-',stdin=f"""
import json,urllib.request
r=urllib.request.Request('{url}/api/embed',json.dumps(dict(model='{model}',input='search_query: test',keep_alive=-1)).encode(),{{'Content-Type':'application/json'}})
with urllib.request.urlopen(r,timeout=20) as f:
    if len(json.load(f)['embeddings'][0])!=768: raise RuntimeError('Unexpected embedding size')
print('{service} can reach CPU Ollama')
""")
def patch(b):
    old=b"post(host+'embed',dict(model=emb,"
    new=b"post('http://host.docker.internal:11435/api/embed',dict(model=emb,"
    check(b.count(old)==1 and b.count(b'keep_alive=0))')==1,'Unexpected memory API version. Left unchanged.')
    out=b.replace(old,new).replace(b'keep_alive=0))',b'keep_alive=-1))')
    compile(out,str(src),'exec')
    return out
def switch(undo=False):
    backup_dir=state/'projects'/hashlib.sha256(str(root).casefold().encode()).hexdigest()[:24]
    bak=backup_dir/'server.py.original'
    now=src.read_bytes()
    if undo:
        if not bak.exists():return
        target=bak.read_bytes()
        if now==target:return
        check(now==patch(target),'API has been edited since install. Review server.py.original manually.')
    else:
        if bak.exists():
            if now==patch(bak.read_bytes()):return
            check(now==bak.read_bytes(),'API changed. Review backup before continuing.')
        target=patch(now)
        if not bak.exists():
            backup_dir.mkdir(parents=True,exist_ok=True)
            bak.write_bytes(now)
    def rebuild():
        docker('up','-d','--no-deps','--build','api')
    try:
        src.write_bytes(target);rebuild()
    except BaseException:
        src.write_bytes(now);rebuild();raise
    print('Memory API restored.' if undo else 'Memory API embedding request switched to CPU.')
def configure_root(path):
    global root,src
    root=path.resolve()
    src=root/'applications/server.py'
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    g=ap.add_mutually_exclusive_group(required=True)
    for name in ('install','start','check','undo','selftest'):g.add_argument('--'+name,action='store_true')
    ap.add_argument('--memory-api',action='store_true')
    ap.add_argument('--root',type=P,default=root,help='HamGPT repository or installed stack root (default: repository-relative)')
    a=ap.parse_args()
    configure_root(a.root)
    if not a.start:
        check((root/'compose/compose.yaml').is_file(),'Choose the HamGPT stack directory using --root.')
    if a.selftest:
        patch(src.read_bytes());docker('config','--quiet')
        p=start()
        if p:
            p.terminate();p.wait();(state/'pid').unlink(missing_ok=True)
        return
    if a.start:start();return
    if a.check:verify_existing();probe('web');return
    if startup.exists():check(startup.read_text(encoding='ascii').startswith('@rem HamGPT-CPU-v2'),'Unrecognized startup file.')
    if a.undo:
        switch(True)
        startup.unlink(missing_ok=True)
        print('Startup disabled. Reboot to end the CPU process. Keep the original GPU URL in Open WebUI.')
        return
    docker('config','--quiet')
    p=start()
    try:
        probe('web')
        if a.memory_api:probe('api')
        shutil.copyfile(__file__,state/'launch.py')
        startup.parent.mkdir(parents=True,exist_ok=True)
        startup.write_text('@rem HamGPT-CPU-v2\n@start "" "'+str(P(sys.executable).with_name('pythonw.exe'))+'" "%LOCALAPPDATA%\\HamGPT-CPU\\launch.py" --start\n',encoding='ascii')
    except BaseException:
        if p:
            p.terminate();(state/'pid').unlink(missing_ok=True)
        raise
    print('CPU server started and enabled at login. Set ONLY the Open WebUI embedding URL to',url)
    if a.memory_api:switch()
if __name__=='__main__':main()
