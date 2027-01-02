import unittest
from unittest.mock import Mock, patch
import server

def response(**overrides):
    data = {"message":{"content":"Synthetic result"}, "done_reason":"stop",
            "eval_count":100, "eval_duration":2_000_000_000,
            "prompt_eval_count":42, "total_duration":3_000_000_000}
    data.update(overrides)
    r=Mock()
    r.json.return_value=data
    return r

class Tests(unittest.TestCase):
    @patch("server.httpx.get")
    def test_list(self, get):
        get.return_value=Mock()
        get.return_value.json.return_value={"models":[{"name":"synthetic:1"}]}
        self.assertEqual(server.list_local_models(),["synthetic:1"])
        self.assertFalse(get.call_args.kwargs["trust_env"])

    @patch("server.httpx.post")
    def test_default_and_metrics(self,post):
        post.return_value=response()
        out=server.ask_local_model("Synthetic prompt",task="classify")
        payload=post.call_args.kwargs["json"]
        self.assertEqual(payload["options"]["num_predict"],256)
        self.assertEqual(payload["options"]["num_ctx"],16384)
        self.assertFalse(payload["think"])
        self.assertFalse(post.call_args.kwargs["trust_env"])
        self.assertEqual((out["status"],out["input_tokens"],out["output_tokens"],out["decode_tokens_per_second"]),("ok",42,100,50.0))

    @patch("server.httpx.post")
    def test_empty_truncated(self,post):
        post.return_value=response(message={"content":"","thinking":"synthetic thought"},done_reason="length")
        r=server.ask_local_model("Synthetic prompt")
        self.assertEqual(r["status"],"empty_truncated")
        self.assertTrue(r["thinking_present"])
        self.assertNotIn("thinking",r)

    @patch("server.httpx.post")
    def test_uncapped_and_gpt_reasoning(self,post):
        post.return_value=response()
        server.ask_local_model("Synthetic prompt",model="gpt-oss:20b",max_tokens=-1)
        payload=post.call_args.kwargs["json"]
        self.assertEqual(payload["options"]["num_predict"],-1)
        self.assertEqual(payload["think"],"low")

    @patch("server.httpx.post")
    def test_unconfirmed(self,post):
        post.return_value=response(done_reason=None)
        self.assertEqual(server.ask_local_model("Synthetic prompt")["status"],"unconfirmed")

    @patch("server.httpx.post")
    def test_invalid(self,post):
        for kwargs in ({"model":"not-authorized"},{"max_tokens":0},{"model":"gpt-oss:20b","thinking":"off"},{"thinking":"high"}):
            with self.assertRaises(ValueError):
                server.ask_local_model("Synthetic prompt",**kwargs)
        post.assert_not_called()

if __name__=="__main__":
    unittest.main()
