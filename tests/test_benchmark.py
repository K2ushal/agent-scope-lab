import unittest, json
from benchmark import compare, MODEL


class Benchmark(unittest.TestCase):
    def setUp(self):
        self.run_data = json.loads((MODEL / "predictions.json").read_text())

    def test_outputs(self):
        for r in compare(self.run_data).values():
            self.assertEqual(len(r["errors"]) + r["correct"], 30)
            self.assertEqual(r["policies"]["Selective review"]["violation"], 0)
            self.assertEqual(len({v["eligible"] for v in r["policies"].values()}), 1)

    def test_missing(self):
        self.run_data["results"].pop()
        with self.assertRaises(ValueError):
            compare(self.run_data)

    def test_unknown(self):
        self.run_data["results"][1][1] = "other"
        with self.assertRaises(ValueError):
            compare(self.run_data)
