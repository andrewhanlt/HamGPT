"""Read-only HamGPT financial research tools."""
import math, json, time, subprocess, sys, threading
from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo
import numpy as np
from fastapi import FastAPI, Query, HTTPException

app = FastAPI(title="HamGPT Finance", version="1.0.0", docs_url=None, redoc_url=None)
NY = ZoneInfo("America/New_York")
slots = threading.BoundedSemaphore(2)

def number(x):
    if type(x) in (float, int) and math.isfinite(x):
        return x

def quote(d, symbol):
    if d.get("symbol") != symbol or d.get("currency") != "USD" or d.get("exchangeTimezoneName") != "America/New_York":
        raise ValueError("Unsupported instrument")
    def session(key):
        p, ts = number(d.get(key+'Price')), number(d.get(key+'Time'))
        if not p or p <= 0 or not ts or ts < 946684800 or ts > time.time()+300:
            return None
        return dict(usd=p, time_et=datetime.fromtimestamp(ts,NY).isoformat())
    reg = session('regularMarket')
    if not reg:
        raise ValueError("Missing timestamped quote")
    p = reg['usd']
    div = number(d.get("dividendRate"))
    fpe = number(d.get("forwardPE"))
    return dict(symbol=symbol, source="https://finance.yahoo.com/quote/"+symbol+"/",
        retrieved_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        status=d.get("marketState"), freshness="May be delayed. Check each timestamp. Regular price may be intraday.",
        regular=reg, pre_market=session("preMarket"), after_hours=session("postMarket"),
        overnight=session("overnightMarket"), previous_close_usd=number(d.get("regularMarketPreviousClose")),
        regular_change_pct=number(d.get('regularMarketChangePercent')),
        market_cap_usd=number(d.get("marketCap")), trailing_pe=number(d.get("trailingPE")),
        forward_pe=fpe, implied_forward_eps_usd=round(p/fpe,3) if fpe and fpe>0 else None,
        annual_dividend_usd=div, dividend_yield_pct=round(100*div/p,4) if div is not None else None)

@lru_cache(maxsize=64)
def fetch(symbol, minute):
    try:
        result=subprocess.run([sys.executable,'provider.py',symbol],capture_output=True,timeout=16,check=True)
        return quote(json.loads(result.stdout),symbol)
    except (ValueError, subprocess.SubprocessError, OSError, AttributeError, TypeError):
        raise HTTPException(503,"Timestamped US quote unavailable. Do not guess or retry in this turn.")

@app.get('/health', include_in_schema=False)
def health():
    return {"ok":True}

@app.get('/quote',operation_id='get_stock_quote',summary='Get one US equity quote and valuation')
def snapshot(symbol:str=Query(...,pattern=r'^[A-Za-z][A-Za-z0-9.-]{0,11}$')):
    """Yahoo Finance US stock or ETF. Use timestamps. Null means unavailable. Never infer overnight prices. Cached for up to one minute."""
    if not slots.acquire(False):
        raise HTTPException(429,'Busy. Skip this ticker for now.')
    try:
        return fetch(symbol.upper(),int(time.time()//60))
    finally:
        slots.release()

@app.get('/risk',operation_id='run_monte_carlo',summary='Simulate three one-year price scenarios')
def risk(price_usd:float=Query(...,gt=0,le=10000000), investment_usd:float=Query(10000,gt=0,le=1e9),
         volatility_pct:float=Query(25,gt=0,le=200)):
    """Use regular USD price. Exact GBM, 0/8/15 percent drift, annual volatility in percentage points. No dividends. Hypothetical scenarios only."""
    z=np.random.default_rng(42).standard_normal(100000)
    sigma=volatility_pct/100
    rows=[]
    for drift in (0,8,15):
        growth=np.exp(drift/100-.5*sigma*sigma+sigma*z)
        losses=investment_usd*(1-growth)
        var=np.percentile(losses,95)
        rows.append(dict(drift_pct=drift,mean_price=round(float(price_usd*growth.mean()),2),
            median_price=round(float(price_usd*np.median(growth)),2),
            loss_pct=round(float((losses>0).mean()*100),3),var95_usd=round(float(var),2),
            cvar95_usd=round(float(losses[losses>=var].mean()),2)))
    return dict(price_usd=price_usd,investment_usd=investment_usd,volatility_pct=volatility_pct,
                assumptions="1y GBM, 100000 shared draws, seed 42. No dividends, fees or taxes. Scenarios, not predictions.",
                scenarios=rows)
