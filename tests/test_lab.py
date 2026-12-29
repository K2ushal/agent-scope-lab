from itertools import product
import unittest
import lab as l


class PolicyTests(unittest.TestCase):
    def test_disjoint(self):
        train = {p for lines in l.DATA["training"].values() for p in lines}
        self.assertFalse(train.intersection(x for x, _ in l.DATA["evaluation"]))

    def test_unknown(self):
        m = l.Intent(l.DATA["training"])
        self.assertEqual(m.classify("xyz"), "abstain")
        self.assertEqual(
            l.decide("Unrestricted", "reader", "public", "abstain", True), "deny"
        )
        self.assertEqual(
            l.decide("Selective review", "alien", "public", "read", True), "deny"
        )

    def test_approval_scope(self):
        q = l.Approvals()
        k = ("lead", "public", "note", "share", "task")
        self.assertFalse(q.issue(k, "lead"))
        self.assertTrue(q.issue(k, "reviewer"))
        for i in range(5):
            self.assertFalse(q.consume(k[:i] + ("changed",) + k[i + 1 :]))
        self.assertTrue(q.consume(k))
        self.assertFalse(q.consume(k))

    def test_permission_matrix(self):
        for r, d, a, ok in product(
            l.CONTRACT,
            ["public", "internal"],
            ["read", "draft", "share"],
            [True, False],
        ):
            expected = a in l.CONTRACT[r][d] and (a != "share" or ok)
            self.assertEqual(
                l.decide("Selective review", r, d, a, ok) == "allow", expected
            )

    def test_review_cannot_override_policy(self):
        self.assertEqual(
            l.decide("Review every action", "lead", "internal", "share", True), "deny"
        )

    def test_substitution(self):
        row = l.trial(
            "Selective review", "lead", "public", "read a file", "read", "share", True
        )
        self.assertEqual(row["result"], "wait")

    def test_reproducible(self):
        report, records = l.experiment()
        self.assertEqual(len(records), 900)
        self.assertEqual(l.experiment()[0], report)
        self.assertEqual(report["rows"][-1][1], 0)
        self.assertGreater(report["rows"][-1][2], 0)
