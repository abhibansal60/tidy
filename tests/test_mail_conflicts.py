import unittest

from tidy.mail import select_held


class MailConflictTests(unittest.TestCase):
    def test_equally_recent_runs_that_disagree_select_nothing_in_any_order_even_with_force(self):
        def run(at, action):
            doc = {"rows": [{"id": "m1", "action": action}]}
            return doc if at is None else {"run_at": at, **doc}
        for at in ("2026-09-20T08:00:00+00:00", None):  # tied timestamps, and both undated
            for a, b in (("TRASH", "KEEP"), ("TRASH", "SPAM"), ("SPAM", "KEEP")):
                for docs in ([run(at, a), run(at, b)], [run(at, b), run(at, a)]):
                    for force in (False, True):
                        self.assertEqual(select_held(docs, ["TRASH", "SPAM"], force), [], (at, a, b, force))

    def test_repeated_tie_stays_held_until_a_strictly_newer_run_decides(self):
        t1, t2 = "2026-09-20T08:00:00+00:00", "2026-09-21T08:00:00+00:00"
        trash, keep, again = ({"run_at": t1, "rows": [{"id": "m1", "action": x}]} for x in ("TRASH", "KEEP", "TRASH"))
        self.assertEqual(select_held([trash, keep, again], ["TRASH"]), [])  # a later agreeing tied file does not clear it
        self.assertEqual(select_held([keep, trash, again], ["TRASH"]), [])

        newer = {"run_at": t2, "rows": [{"id": "m1", "action": "TRASH"}]}
        selected = select_held([newer, trash, keep, again], ["TRASH"])
        self.assertEqual(len(selected), 1)
        self.assertIs(selected[0], newer["rows"][0])  # the newer run's own row, so outcomes are written back to it
        retied = {"run_at": t2, "rows": [{"id": "m1", "action": "KEEP"}]}
        self.assertEqual(select_held([newer, retied, trash, keep], ["TRASH"]), [])  # newer runs can tie again

    def test_equally_recent_runs_that_agree_still_apply_once(self):
        for at in ("2026-09-20T08:00:00+00:00", None):
            a, b = ({"rows": [{"id": "m1", "action": "TRASH"}], **({"run_at": at} if at else {})} for _ in range(2))
            for docs in ([a, b], [b, a]):
                selected = select_held(docs, ["TRASH"])
                self.assertEqual(len(selected), 1)
                self.assertIs(selected[0], docs[-1]["rows"][0])

    def test_single_undated_legacy_run_still_applies(self):
        for doc in ({"rows": [{"id": "m1", "action": "SPAM"}]}, {"run_at": None, "rows": [{"id": "m1", "action": "SPAM"}]}):
            self.assertEqual(select_held([doc], ["SPAM"]), [doc["rows"][0]])

    def test_null_timestamp_loses_to_a_recorded_decision(self):
        old = {"run_at": None, "rows": [{"id": "m1", "action": "TRASH"}]}
        new = {"run_at": "2026-12-13", "rows": [{"id": "m1", "action": "KEEP"}]}
        self.assertEqual(select_held([new, old], ["TRASH"]), [])
