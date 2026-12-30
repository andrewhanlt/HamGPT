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
        self.assertEqual({p['get']['operationId'] for p in app.openapi()['paths'].values()},{'get_stock_quote','run_monte_carlo'})
if __name__=='__main__': unittest.main()
