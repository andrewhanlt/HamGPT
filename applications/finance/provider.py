import json, sys
import yfinance as yf
data = yf.Ticker(sys.argv[1]).get_info()
print(json.dumps(data, default=str, allow_nan=True))
