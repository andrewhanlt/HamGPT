"""One owner thread drives sampling. Slow independent probes run concurrently."""
import csv, json, time, subprocess, socket, os, re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import httpx, psutil

FIELDS = "name driver_version pstate temperature.gpu fan.speed utilization.gpu utilization.memory memory.total memory.used memory.free power.draw power.limit clocks.current.graphics clocks.current.sm clocks.current.memory pcie.link.gen.current pcie.link.width.current".split()
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LHM = "http://127.0.0.1:8085/data.json"
OLLAMA = "http://127.0.0.1:11434/api/ps"
http = httpx.Client(timeout=1.6, trust_env=False)
pool = ThreadPoolExecutor(6)
previous = {}
slow = {}
due = 0

def now():
    return datetime.now(timezone.utc).isoformat()

def run(*args):
    return subprocess.run(args, capture_output=True, timeout=4, check=True,
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)).stdout.decode("utf8","replace")

def number(v):
    try:
        return float(v.strip())
    except ValueError:
        return None

def gpu():
    raw=run("nvidia-smi","--query-gpu="+",".join(FIELDS),"--format=csv,noheader,nounits")
    return [{k:v.strip() if i<3 else number(v) for i,(k,v) in enumerate(zip(FIELDS,row))}
            for row in csv.reader(raw.splitlines()) if len(row)==len(FIELDS)]

def details():
    # Discover optional fields from the driver without risking the core CSV probe.
    root=ET.fromstring(run("nvidia-smi","-q","-x"))
    out=[]
    def walk(node,path):
        for child in node:
            if child.tag in ("serial","uuid","gpu_part_number","board_part_number","processes",
                             "gpu_fabric_info","gpu_recovery_action_unused"): continue
            key=path+child.tag
            if len(child):
                walk(child,key+" / ")
            elif child.text and child.text.strip() not in ("N/A","[N/A]","Not Supported"):
                rows.append([key,child.text.strip()])
    for device in root.findall("gpu"):
        rows=[]
        walk(device,"")
        procs=[]
        for p in device.findall("./processes/process_info"):
            procs.append([p.findtext("pid"),re.split(r"[\\/]",p.findtext("process_name") or "")[-1],
                          p.findtext("type"),p.findtext("used_memory")])
        out.append(dict(name=device.findtext("product_name"),fields=rows,processes=procs))
    return out

def get(url):
    r=http.get(url)
    r.raise_for_status()
    return r.json()

def webui():
    r=http.get("http://127.0.0.1:3000/health")
    return "HTTP "+str(r.status_code)

def tailscale():
    return json.loads(run("tailscale","status","--json")).get("BackendState")

def drives():
    out=[]
    for p in psutil.disk_partitions():
        if "cdrom" in p.opts or "remote" in p.opts or "removable" in p.opts: continue
        try:
            u=psutil.disk_usage(p.mountpoint)
            out.append([p.mountpoint,u.percent,round(u.used/2**30,2),round(u.free/2**30,2)])
        except OSError: pass
    return out

def rate(key,x,t):
    old=previous.get(key)
    previous[key]=(t,x)
    if old and 0<t-old[0]<15 and x>=old[1]:
        return round((x-old[1])/(t-old[0]),2)

def system():
    t=time.monotonic()
    m=psutil.virtual_memory()
    disk=psutil.disk_io_counters(nowrap=False)
    net=psutil.net_io_counters(nowrap=False)
    interfaces=[]
    stats=psutil.net_if_stats()
    for name,x in psutil.net_io_counters(pernic=True,nowrap=False).items():
        info=stats.get(name)
        interfaces.append([name,("Up" if info.isup else "Down") if info else None,
            rate((name,0),x.bytes_recv,t),rate((name,1),x.bytes_sent,t),
            x.bytes_recv,x.bytes_sent,x.packets_recv,x.packets_sent,x.errin,x.errout,x.dropin,x.dropout])
    return dict(cpu_percent=psutil.cpu_percent(),cpu_per_thread=psutil.cpu_percent(percpu=True),
        physical_cores=psutil.cpu_count(False),logical_processors=psutil.cpu_count(),
        ram_total_gb=round(m.total/2**30,2),ram_used_gb=round(m.used/2**30,2),
        ram_available_gb=round(m.available/2**30,2),ram_percent=m.percent,
        swap_percent=psutil.swap_memory().percent,uptime_seconds=int(time.time()-psutil.boot_time()),
        disk_io=disk._asdict() if disk else None,network_io=net._asdict() if net else None,
        read=rate("read",disk.read_bytes,t) if disk else None,write=rate("write",disk.write_bytes,t) if disk else None,
        down=rate("down",net.bytes_recv,t) if net else None,up=rate("up",net.bytes_sent,t) if net else None,
        interfaces=interfaces)

def processes():
    rows=[]
    for p in psutil.process_iter(["name","memory_info"]):
        try:
            if p.pid and p.info["memory_info"]:
                rows.append([p.pid,p.info["name"],round(p.cpu_percent()/max(1,psutil.cpu_count() or 1),2),
                    round(p.info["memory_info"].rss/2**20,1)])
        except (psutil.Error,OSError): pass
    return rows

def safe(fn):
    try: return fn()
    except Exception as exc: return {"error":type(exc).__name__+" "+str(exc)[:140]}

def collect_all():
    global due
    start=time.monotonic()
    jobs=dict(nvidia=gpu,hardware_sensors=lambda:get(LHM),ollama=lambda:get(OLLAMA))
    extra={}
    if start>=due:
        extra=dict(driver=details,tailscale=tailscale,webui=webui,drives=drives)
        due=start+10
        slow["checked"]=now()
    futures={k:pool.submit(safe,f) for k,f in {**jobs,**extra}.items()}
    d=dict(system=safe(system),processes=safe(processes),host=socket.gethostname())
    for k,f in futures.items():
        (slow if k in extra else d)[k]=f.result()
    d.update(slow)
    d["errors"]={k:v["error"] for k,v in d.items() if isinstance(v,dict) and "error" in v}
    if not d["nvidia"]: d["errors"]["nvidia"]="No GPU rows"
    d["ollama"]={"online":"models" in d["ollama"],"models":d["ollama"].get("models",[])}
    d["timestamp"]=now()
    d["collection_time_ms"]=round(1000*(time.monotonic()-start),1)
    return d

def sensors(node,path=()):
    children=node.get("Children") or []
    if children:
        for child in children: yield from sensors(child,path+(node.get("Text",""),))
    elif "Value" in node and (node.get("SensorId") or node.get("Value") or node.get("Min")):
        yield [" / ".join(path[2:-1]),path[-1] if path else "",node.get("Text"),
               node.get("Value"),node.get("Min"),node.get("Max"),node.get("SensorId") or node.get("id")]

def summary(d):
    g=(d["nvidia"] or [{}])[0] if isinstance(d["nvidia"],list) else {}
    s=d["system"]
    cpu=None
    for hw,cat,name,value,*_ in sensors(d["hardware_sensors"]):
        if name=="CPU Package" and ("Temp" in cat or "°C" in str(value)):
            match=re.search(r"-?[\d.,]+",str(value))
            if match: cpu=number(match[0].replace(",","."))
    return dict(timestamp=d["timestamp"],gpu_utilization=g.get("utilization.gpu"),
        gpu_temperature=g.get("temperature.gpu"),gpu_power=g.get("power.draw"),gpu_fan=g.get("fan.speed"),
        vram_used=g.get("memory.used"),cpu_utilization=s.get("cpu_percent"),cpu_temperature=cpu,
        ram_percent=s.get("ram_percent"),**{k:s.get(k) for k in ("read","write","down","up")})
