"""Read-only HamGPT financial research tools."""
import math, json, time, subprocess, sys, threading
from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo
import numpy as np
from fastapi import FastAPI, Query, HTTPException

app = FastAPI(title="HamGPT Finance", version="1.1.1", docs_url=None, redoc_url=None)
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
    """Manual inputs only. For tickers always prefer analyze_stock_risk. Exact GBM, 0/8/15 percent drift, annual volatility in percentage points. No dividends. Hypothetical scenarios only."""
    z=np.random.default_rng(42).standard_normal(100000)
    sigma=volatility_pct/100
    rows=[]
    for drift in (0,8,15):
        growth=np.exp(drift/100-.5*sigma*sigma+sigma*z)
        losses=investment_usd*(1-growth)
        var=np.percentile(losses,95)
        rows.append(dict(drift_pct=drift,mean_price=round(float(price_usd*growth.mean()),2),
            mean_portfolio_usd=round(float(investment_usd*growth.mean()),2),
            median_portfolio_usd=round(float(investment_usd*np.median(growth)),2),
            median_price=round(float(price_usd*np.median(growth)),2),
            loss_pct=round(float((losses>0).mean()*100),3),var95_usd=round(float(var),2),
            cvar95_usd=round(float(losses[losses>=var].mean()),2)))
    return dict(price_usd=price_usd,investment_usd=investment_usd,volatility_pct=volatility_pct,
                assumptions="1y GBM, 100000 shared draws, seed 42. No dividends, fees or taxes. Scenarios, not predictions.",
                scenarios=rows)

def estimate(data):
    a=np.asarray(data["adjusted"],dtype=float)
    days=data["days"]
    price=float(data["close"])
    if (a.shape!=(253,) or len(days)!=253 or days!=sorted(set(days))
        or not np.all(np.isfinite(a) & (a>0)) or not math.isfinite(price) or price<=0):
        raise ValueError('Incomplete price history')
    returns=np.diff(np.log(a))
    vols={str(n):float(np.std(returns[-n:],ddof=1)*np.sqrt(252)*100) for n in (21,63,252)}
    if not 0<vols['252']<=200:
        raise ValueError('Unsupported volatility')
    return price,vols

def select_window(data):
    days,adj,raw=data['days'],data['adjusted'],data['closes']
    def valid(x):
        return number(x) is not None and x>0
    if len(days)!=254 or len(adj)!=254 or len(raw)!=254 or days!=sorted(set(days)):
        raise ValueError("Bad session alignment")
    lag=int(not valid(adj[-1]))
    end=254-lag
    window=dict(days=days[end-253:end],adjusted=adj[end-253:end],close=raw[end-1])
    price,vols=estimate(window)
    date=days[end-1]
    origin="daily close"
    if lag and valid(raw[-1]):
        price,date=raw[-1],days[-1]
    elif lag:
        stamp,latest=data.get('market_time'),data.get('market_price')
        if valid(stamp) and valid(latest) and 0<=stamp-data['session_end']<=300 and stamp<=time.time()+60:
            price,date,origin=latest,days[-1],"regular quote at session close"
    return price,vols,window['days'][0],date,window['days'][-1],lag,origin

@lru_cache(maxsize=64)
def history(symbol,bucket):
    proc=subprocess.run([sys.executable,'provider.py',symbol,'history'],capture_output=True,
                        timeout=18,check=True)
    data=json.loads(proc.stdout)
    return select_window(data)

@app.get('/auto',operation_id='analyze_stock_risk',summary='Automatic Monte Carlo for a US stock or ETF')
def auto(symbol:str=Query(...,pattern=r'^[A-Za-z][A-Za-z0-9.-]{0,11}$'),
         investment_usd:float=Query(1000,ge=1,le=1e9)):
    """Default for ticker risk analysis. Fetches completed closes, estimates annual volatility and runs 3 simulations. Report loss_pct and tail losses. Never guess missing data."""
    if not slots.acquire(False):
        raise HTTPException(429,'Busy. Try later.')
    try:
        symbol=symbol.upper()
        price,vols,start,end,vol_end,lag,origin=history(symbol,int(time.time()//60))
        out=risk(price,investment_usd,vols['252'])
        out.update(symbol=symbol,source=f'https://finance.yahoo.com/quote/{symbol}/history/',
                   close_date_et=end,start_date_et=start,volatility_through_et=vol_end,
                   volatility_lag_sessions=lag,price_source=origin,price_usd=round(price,4),
                   volatility_pct=round(vols['252'],3),
                   annualized_vol_pct_by_sessions={k:round(v,3) for k,v in vols.items()},
                   method='Sample SD of 252 daily adjusted log returns x sqrt(252). Show price and volatility dates separately. Historical, not implied.')
        if lag:
            out['warning']=f'Latest adjusted close unavailable. Volatility through {vol_end} (one session behind). Price dated {end}.'
        base=out['scenarios'][1]
        out['interpretation']=(f"Recent 63-session volatility was {vols['63']:.2f}% vs {vols['252']:.2f}% used. "
            f"At an assumed 8% drift, {base['loss_pct']:.2f}% of paths lost money. "
            f"The worst 5% lost about USD {base['cvar95_usd']:,.2f} on average. Individual losses can be larger.")
        return out
    except subprocess.TimeoutExpired:
        raise HTTPException(504,'History request timed out. No simulation.')
    except subprocess.CalledProcessError:
        raise HTTPException(503,'History provider failed or unsupported instrument. No simulation.')
    except (ValueError,TypeError,KeyError,OSError):
        raise HTTPException(503,'Incomplete or invalid history beyond allowed one-session lag. No simulation. Do not substitute volatility.')
    finally:
        slots.release()
