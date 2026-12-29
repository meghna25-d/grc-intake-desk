"""Offline tests: a stand-in replaces Claude, so no API key is needed.
Run: python -m unittest discover tests"""
import contextlib, io, json, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import desk

MSG = "Please allow no MFA until March. Backups fail."
BASE = dict(type="exception_request", control_area="access_control", owner_team="IT", severity="medium",
            due_date="2027-03-31", approver="Priya", summary="s", source_quote="allow no MFA", missing_info="")


class Rules(unittest.TestCase):
    def flags(self, **kw):
        return desk.check({**BASE, **kw}, MSG)

    def test_rules(self):
        self.assertEqual(self.flags(), [])
        self.assertIn("exception has no approver", self.flags(approver=""))
        self.assertIn("quote not found in message", self.flags(source_quote="made up"))
        self.assertIn("invalid due_date", self.flags(due_date="next Friday"))
        self.assertIn("no due date", self.flags(due_date=""))
        self.assertIn("no owner", self.flags(owner_team="unknown"))
        self.assertIn("invalid severity", self.flags(severity="urgent"))


class SpreadsheetEdits(unittest.TestCase):
    def test_excel_saved_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            p.write_bytes("id,due_date,summary\r\nM01,1/31/2027,vendor\u2019s report\r\nM02,,b\r\n".encode("cp1252"))
            rows = desk.read_csv(p)
            self.assertEqual([r["due_date"] for r in rows], ["2027-01-31", ""])
            self.assertEqual(rows[0]["summary"], "vendor\u2019s report")


class Labels(unittest.TestCase):
    def test_practice_labels_are_valid(self):
        rows = desk.read_csv(desk.DATA / "labels.csv")
        self.assertEqual([r["id"] for r in rows], [r["id"] for r in desk.read_csv(desk.DATA / "intake.csv")])
        for r in rows:
            for f, allowed in desk.ENUMS.items():
                self.assertIn(r[f], allowed, r["id"])
            self.assertTrue(not r["due_date"] or desk.valid_date(r["due_date"]))


class Pipeline(unittest.TestCase):
    def test_end_to_end(self):
        def create(**kw):
            text = kw["messages"][0]["content"].split("<message>\n")[1].split("\n</message>")[0]
            if "salaries" in text:
                return NS(stop_reason="max_tokens", content=[])
            rec = {**BASE, "source_quote": text[:15], "approver": ""}
            return NS(stop_reason="end_turn", content=[NS(type="text", text=json.dumps(rec))])

        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out, \
             mock.patch.object(desk, "OUT", Path(d) / "out"), \
             mock.patch.dict("os.environ", ANTHROPIC_API_KEY="test"), \
             mock.patch("anthropic.Anthropic", return_value=NS(messages=NS(create=create))):
            desk.triage(NS(limit=None, force=False))
            path = desk.OUT / "review_queue.csv"
            rows = desk.read_csv(path)
            self.assertEqual(len(rows), 20)                          # failures are not dropped
            self.assertIn("NOT DRAFTED", rows[12]["flags"])
            with self.assertRaises(SystemExit):                      # decisions are not overwritten
                desk.triage(NS(limit=None, force=False))
            rows[0].update(decision="approve", reviewer="MP")        # blocked: no approver
            rows[1].update(decision="approve", reviewer="MP", type="issue", due_date="2027-01-10")
            rows[2].update(decision="approve", reviewer="")          # blocked: no reviewer
            rows[3].update(decision="reject", reviewer="MP")
            rows[4].update(decision="approve", reviewer="MP", approver="Priya", due_date="2027-01-20", severity="high")
            desk.write_csv(path, rows, rows[0].keys())
            desk.register(None)
            self.assertIn("2 registered, 1 sent back, 2 blocked, 15 awaiting", out.getvalue())
            desk.report(NS(as_of="2027-01-15"))
            self.assertIn("Overdue: 1. Due within 14 days: 1", out.getvalue())
            self.assertIn("reviewer had to correct: 2 of 3", out.getvalue())
            self.assertIn("Sent back, waiting for information: 1", out.getvalue())
            labels = Path(d) / "labels.csv"
            desk.write_csv(labels, [{**BASE, "id": "M01"}, {**BASE, "id": "M02", "severity": "high"}], ["id", *desk.SCORED])
            with mock.patch.object(desk, "DATA", Path(d)):
                desk.evaluate(None)
            self.assertIn("| severity | 1/2 |", out.getvalue())
            self.assertIn("under-rated: 1/1 M02", out.getvalue())

    def test_nothing_owed_is_hidden(self):
        base = {**BASE, "received": "2027-01-04", "from_team": "IT", "message": MSG, "type": "evidence",
                "reviewer": "MP", "note": "", "decision": "approve", "missing_info": "", "due_date": ""}
        rows = [{**base, "id": "E1"}, {**base, "id": "E2", "due_date": "2027-01-27"},
                {**base, "id": "E3", "missing_info": "the file"}, {**base, "id": "E4", "decision": "reject"}]
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()), \
             mock.patch.object(desk, "OUT", Path(d)):
            desk.write_csv(desk.OUT / "review_queue.csv", rows, rows[0].keys())
            desk.register(None)
            got = {r["id"]: r["status"] for r in desk.read_csv(desk.OUT / "register.csv")}
        self.assertEqual(got, {"E1": "closed", "E2": "open", "E3": "open", "E4": "waiting"})

    def test_review_screen(self):
        row = {**BASE, "id": "X1", "received": "2027-01-04", "from_team": "IT", "message": MSG,
               "approver": "", "flags": "", "decision": "", "reviewer": "", "note": ""}
        # approve is refused with no approver; a bad severity is refused; then fix both and approve
        answers = ["MP", "a", "4", "urgent", "4", "high", "6", "Priya", "a", "ok", "s", "ask for approver"]
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out, \
             mock.patch.object(desk, "OUT", Path(d)), mock.patch("builtins.input", side_effect=answers):
            desk.write_csv(desk.OUT / "review_queue.csv", [row, {**row, "id": "X2"}], row.keys())
            (desk.OUT / "ai_drafts.json").write_text(json.dumps({"drafts": {i: {**BASE, "approver": ""} for i in ("X1", "X2")}}))
            desk.review(None)
            a, b = desk.read_csv(desk.OUT / "review_queue.csv")
            self.assertEqual((a["decision"], a["severity"], a["approver"], a["reviewer"]), ("approve", "high", "Priya", "MP"))
            self.assertEqual((b["decision"], b["note"]), ("reject", "ask for approver"))
            desk.register(None)
        self.assertIn("Blocked: an exception needs", out.getvalue())
        self.assertIn("1 registered, 1 sent back, 0 blocked", out.getvalue())
        self.assertIn("kept 9 of 10", out.getvalue())


if __name__ == "__main__":
    unittest.main()
