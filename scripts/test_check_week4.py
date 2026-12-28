"""Exercise the Week 4 checks offline, using historical files only as fixtures."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from check_week4 import check_pair, check_run

FIXTURES = Path(__file__).resolve().parents[1] / "evidence/week-03/24110176-nong-van-cuong"


class WindowTests(unittest.TestCase):
    def test_historical_overlap(self):
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            check_pair(FIXTURES)

    def test_recompute(self):
        first, _ = check_run(FIXTURES, 1)
        self.assertEqual(first["p95Ms"], 1999)
        self.assertEqual(first["successfulWithin60s"], 1100)
        self.assertEqual(first["writerThrottles"], 217)

    def test_cleanup_boundary(self):
        pairs = [check_run(FIXTURES, n) for n in (1, 2)]
        for run, load in pairs:
            load["week"] = 4
        pairs[1][0]["start"] = pairs[0][0]["endExclusive"]
        cleanup = dict(startedAtUtc=pairs[1][0]["endExclusive"], remaining=0,
                       runIds=[run["runId"] for run, _ in pairs])
        with patch("check_week4.check_run", side_effect=pairs * 2), patch.object(Path, "read_text") as read:
            read.return_value = json.dumps(cleanup)
            self.assertTrue(all(r["targetMet"] for r in check_pair(FIXTURES)))
            cleanup["startedAtUtc"] = pairs[1][0]["start"]
            read.return_value = json.dumps(cleanup)
            with self.assertRaisesRegex(ValueError, "Cleanup"):
                check_pair(FIXTURES)


if __name__ == "__main__":
    unittest.main()
