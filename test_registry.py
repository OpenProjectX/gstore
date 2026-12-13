import unittest
from unittest.mock import patch
import registry as r


def request(key, kind, parent=""):
    return {"title": "[register] " + key,
            "body": f"### Kind\n\n{kind}\n\n### Parent\n\n{parent}\n\n### Reference\n\nhttps://example.org"}


class RegistryTests(unittest.TestCase):
    def test_subjects(self):
        for args in [("imdb:tt0137523", "movie"), ("imdb:tt0903747", "series"),
                     ("imdb:tt0959621", "episode", "imdb:tt0903747"),
                     ("bili:BV17x411w7KC", "upload", "_No response_"),
                     ("bili:BV17x411w7KC:cid:279786", "part", "bili:BV17x411w7KC"),
                     ("dmm:cid:demo00123", "release")]:
            self.assertEqual(r.parse(request(*args))["key"], args[0])

    def test_reject(self):
        for args in [("imdb:tt0000000", "movie"), ("imdb:tt0137523", "episode"),
                     ("imdb:tt0137523", "episode", "imdb:tt0137523"),
                     ("bili:BV17x411w7KC:cid:1", "part", "bili:BV17x411w7KX"),
                     ("dmm:cid:../a", "release"), ("imdb:tt0137523", "upload")]:
            with self.assertRaises(ValueError):
                r.parse(request(*args))

    def test_index(self):
        self.assertEqual(str(r.shard("imdb:tt0137523")), "index/v1/7d/83.json")
        self.assertEqual(str(r.shard("bili:BV17x411w7KC")), "index/v1/b2/d9.json")
        with self.assertRaises(ValueError):
            r.unique([("a", 1), ("a", 2)])
        for path in r.Path("index/v1").glob("*/*.json"):
            r.load(path)

    @patch("registry.api")
    def test_recovery(self, api):
        record = r.parse(request("imdb:tt0137523", "movie"))
        issue = dict(number=31, user={"login": r.BOT}, title=record["key"],
                     body=r.body(record), labels=[{"name": "canonical"}])
        api.return_value = [issue]
        self.assertEqual(r.pending(record), 31)
        api.assert_called_once()
        with patch("registry.load", return_value={record["key"]: 31}):
            api.return_value = issue
            self.assertEqual(r.publish(record, False), 31)
            issue["user"]["login"] = "someone"
            with self.assertRaises(RuntimeError):
                r.publish(record, True)
        with patch("registry.load", return_value={}):
            self.assertIsNone(r.publish(record, False))
