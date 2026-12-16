import unittest
from services.supabase_client import SupabaseClient

class Response:
    def __init__(self, status, data):
        self.status_code = status
        self.data = data
    def json(self):
        return self.data

class Client:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.calls = []
    def get(self, url, **kwargs):
        self.calls.append((url, kwargs['params']))
        return next(self.replies)

class FixtureChartHistoryTest(unittest.TestCase):
    def make_client(self, replies):
        client = object.__new__(SupabaseClient)
        client.url = 'https://example.supabase.co'
        client.key = 'test-only'
        http = Client(replies)
        client._get_http_client = lambda: http
        return client, http

    def test_exact_fixture_and_kickoff_filter(self):
        uid = 'b901c139-6260-4c00-9dbd-03a33acf9f8c'
        kickoff = '2026-12-16T20:00:00Z'
        client, http = self.make_client([
            Response(200,[{'fixture_uid':uid,'kickoff_utc':kickoff}]),
            Response(200,[{'date':'2026-12-16T23:00:00+03:00','odds1':'1.2'},
                          {'date':'2026-12-15T20:00:00Z','odds1':'9.9'}])
        ])
        rows = client.get_fixture_chart_history('6690e1de661d',kickoff,'moneyway_1x2')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['Odds1'],'1.2')
        self.assertIn(uid,http.calls[1][1]['or'])
        self.assertIn('2026-12-16T20:00:00+00:00',http.calls[1][1]['date'])

    def test_timeout_is_not_empty_history(self):
        client,_ = self.make_client([Response(200,[]),Response(500,{'code':'57014'})])
        with self.assertRaises(RuntimeError):
            client.get_fixture_chart_history('6690e1de661d','2026-12-16T20:00:00Z','moneyway_1x2')

    def test_ambiguous_fixture_fails_closed(self):
        client,http = self.make_client([Response(200,[
            {'fixture_uid':'one','kickoff_utc':'2026-12-16T20:00:00Z'},
            {'fixture_uid':'two','kickoff_utc':'2026-12-16T20:00:00Z'}])])
        with self.assertRaises(RuntimeError):
            client.get_fixture_chart_history('6690e1de661d','2026-12-16T20:00:00Z','moneyway_1x2')
        self.assertEqual(len(http.calls),1)

if __name__ == '__main__':
    unittest.main()
