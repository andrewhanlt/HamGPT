import unittest
from unittest.mock import patch
import router


class Policy(unittest.TestCase):
    def test_map(self):
        for label, model in router.TARGET.items():
            self.assertEqual(router.select(dict(label=label, confidence=.65)), model)

    def test_fallback(self):
        for value in [None, [], {}, {"label": "unknown", "confidence": 1},
                      *[dict(label="code", confidence=v) for v in
                        (.649, 1.1, True, "1", None, float("nan"))]]:
            self.assertEqual(router.select(value), router.FALLBACK)

    @patch("router.chat", return_value="malformed")
    def test_invalid_json(self, chat):
        self.assertEqual(router.route("test"), router.FALLBACK)

    @patch("router.chat", return_value='{"label":"writing","confidence":0.9}')
    def test_dispatch(self, chat):
        self.assertEqual(router.route("write a memo"), "gemma4:12b")
        self.assertEqual(chat.call_args.args[0], router.FALLBACK)
