import json,urllib.request,urllib.error
base='http://hamgpt-finance:8788'
def get(path):
    with urllib.request.urlopen(base+path,timeout=22) as r:
        return json.load(r)
ops=[v['get']['operationId'] for v in get('/openapi.json')['paths'].values()]
assert set(ops)=={'get_stock_quote','run_monte_carlo','analyze_stock_risk'}
print('OpenAPI OK:',ops)
test=get('/risk?price_usd=627.32')['scenarios'][1]
assert test['var95_usd']==3063.84 and test['mean_price']==679.02
print('Fixed-input simulation OK:', test)
try:
    q=get('/quote?symbol=LMT')
    print('Provider OK:',json.dumps(q))
except urllib.error.HTTPError as e:
    if e.code not in (503,504): raise
    print('WARNING: Yahoo data unavailable. Check provider access before using quotes. Simulation works offline.')
try:
    data=get('/auto?symbol=GOOGL&investment_usd=1000')
    assert len(data['scenarios'])==3 and data['volatility_pct']>0
    print('Automatic analysis OK:', json.dumps(data))
except urllib.error.HTTPError as e:
    if e.code not in (503,504): raise
    print('WARNING: automatic history test failed. No volatility was assumed.')
