from api import quote, risk, app
import unittest
class TestFinance(unittest.TestCase):
    def setUp(self):
        self.data=dict(symbol='LMT',currency='USD',exchangeTimezoneName='America/New_York',
            regularMarketPrice=627.32,regularMarketTime=1735506002,postMarketPrice=628.50,
            postMarketTime=1735510598,preMarketPrice=625.82)
    def test_sessions(self):
        q=quote(self.data,'LMT')
        self.assertEqual(q['regular']['usd'],627.32)
        self.assertEqual(q['after_hours']['usd'],628.5)
        self.assertIn('17:16:38',q['after_hours']['time_et'])
        self.assertIsNone(q['overnight'])
        self.assertIsNone(q['pre_market'])
    def test_unavailable(self):
        self.data.pop('regularMarketTime')
        with self.assertRaises(ValueError): quote(self.data,'LMT')
    def test_mismatch(self):
        with self.assertRaises(ValueError): quote(self.data,'RTX')
    def test_prices(self):
        rows=risk(627.32,10000,25)['scenarios']
        self.assertEqual([x['mean_price'] for x in rows],[626.82,679.02,728.26])
        self.assertEqual(rows[1]['loss_pct'],42.486)
        self.assertEqual(rows[1]['var95_usd'],3063.84)
        self.assertEqual(rows[1]['cvar95_usd'],3721.06)
    def test_openapi(self):
        self.assertEqual({p['get']['operationId'] for p in app.openapi()['paths'].values()},{'get_stock_quote','run_monte_carlo','analyze_stock_risk'})
    def test_vol(self):
        import api, numpy as np, statistics
        r=np.tile([0.01,-0.01],126)
        d=dict(days=list(range(253)),adjusted=np.exp(np.r_[0,r.cumsum()]),close=100)
        self.assertAlmostEqual(api.estimate(d)[1]['252'],statistics.stdev(r)*252**.5*100)
        d['adjusted'][1]=np.nan
        with self.assertRaises(ValueError): api.estimate(d)
    def test_auto(self):
        import api
        from unittest.mock import patch
        with patch.object(api,'history',return_value=(634.31,{'252':25,'63':20,'21':19},'a','b','b',0,'daily close')):
            r=api.auto('lmt',10000)
            self.assertEqual(r['scenarios'][1]['mean_portfolio_usd'],10824.16)
            self.assertEqual(r['scenarios'][1]['loss_pct'],42.486)
            self.assertEqual(r['symbol'],'LMT')
    def test_no_guess(self):
        import api
        from unittest.mock import patch
        with patch.object(api,'history',side_effect=ValueError):
            with self.assertRaises(api.HTTPException) as e: api.auto('MSFT',1000)
            self.assertEqual(e.exception.status_code,503)
    def fixture(self):
        return dict(days=list(range(254)),adjusted=[100+i%2 for i in range(253)]+[None],
                    closes=[285.55]*253+[None],market_price=282.05,market_time=1700000001,session_end=1700000000)
    def test_lag(self):
        import api
        p,v,s,e,w,lag,origin=api.select_window(self.fixture())
        self.assertEqual((p,s,e,w,lag),(282.05,0,253,252,1))
    def test_bad_quote(self):
        import api
        d=self.fixture()
        d['market_time']-=600
        self.assertEqual(api.select_window(d)[0],285.55)
    def test_double_gap_and_interior(self):
        import api
        for j in (10,252):
            d=self.fixture()
            d['adjusted'][j]=None
            with self.assertRaises(ValueError): api.select_window(d)
    def test_complete(self):
        import api
        d=self.fixture()
        d['adjusted'][-1]=99
        d['closes'][-1]=99
        self.assertEqual(api.select_window(d)[2:6],(1,253,253,0))
if __name__=='__main__': unittest.main()
