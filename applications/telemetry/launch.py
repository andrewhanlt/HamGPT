import sys,webbrowser,threading,time,logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import uvicorn,httpx,os

def check():
    with httpx.Client(timeout=2,trust_env=False) as c:
        for _ in range(45):
            time.sleep(1)
            try:
                d=c.get("http://127.0.0.1:8081/api/live").json()
                if d.get("metrics"):
                    print("Live sample received.",d["timestamp"],flush=True)
                    for source,error in d.get("errors",{}).items(): print(source,error)
                    webbrowser.open("http://127.0.0.1:8081/")
                    return
            except Exception: pass
    print("No sample after 45 seconds. Inspect the server log and /api/live.")

if __name__=="__main__":
    os.chdir(Path(__file__).resolve().parent)
    Path("data").mkdir(exist_ok=True)
    if "--open" in sys.argv: threading.Thread(target=check,daemon=True).start()
    if "--background" in sys.argv:
        handler=RotatingFileHandler("data/service.log",maxBytes=1000000,backupCount=2)
        logging.basicConfig(level=logging.INFO,handlers=[handler])
    else: logging.basicConfig(level=logging.INFO)
    uvicorn.run("server:app",host="127.0.0.1",port=8081,access_log=False,log_config=None)
