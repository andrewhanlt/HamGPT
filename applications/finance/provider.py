import json,sys
import yfinance as yf

ticker=yf.Ticker(sys.argv[1])
if len(sys.argv)==2:
    print(json.dumps(ticker.get_info(),default=str))
else:
    import exchange_calendars as xc
    import pandas as pd
    frame=ticker.history(period="2y",interval="1d",auto_adjust=False,prepost=False,timeout=10)
    meta=ticker.history_metadata
    if (meta.get('currency')!='USD' or meta.get('exchangeTimezoneName')!='America/New_York'
        or meta.get('symbol')!=sys.argv[1] or meta.get('instrumentType') not in ('EQUITY','ETF')):
        raise ValueError('Expected US equity or ETF')
    now=pd.Timestamp.now(tz='UTC')
    cal=xc.get_calendar("XNYS")
    schedule=cal.schedule
    completed=schedule.index[schedule['close']<=now][-254:]
    days=completed.strftime('%Y-%m-%d').tolist()
    frame.index=frame.index.tz_convert("America/New_York").strftime('%Y-%m-%d')
    frame=frame.reindex(days)
    stamp=meta.get('regularMarketTime')
    if isinstance(stamp,pd.Timestamp):
        stamp=stamp.timestamp()
    print(json.dumps(dict(days=days,adjusted=frame["Adj Close"].tolist(),
        closes=frame["Close"].tolist(),market_price=meta.get("regularMarketPrice"),
        market_time=stamp,session_end=schedule.loc[completed[-1],"close"].timestamp())))
