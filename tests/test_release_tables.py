"""Cross-table release checks independent of the build functions."""
import csv
import unittest
from datetime import date
from pathlib import Path

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


def indexed(filename):
    with (PROCESSED / filename).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {row["match_id"]: row for row in rows}
    if "" in result or len(result) != len(rows):
        raise ValueError(f"Missing or duplicate fixture ID in {filename}")
    return result


class ReleasedTables(unittest.TestCase):
    def test_primary_and_membership_exports(self):
        master = indexed("bbl_economics_master_v2.csv")
        primary = indexed("bbl_primary_analysis_sample.csv")
        self.assertEqual(primary.keys(), {key for key, row in master.items() if row["S1"] == "1"})
        membership = indexed("sample_membership.csv")
        self.assertEqual(membership.keys(), master.keys())
        for key, row in master.items():
            with self.subTest(match_id=key):
                if key in primary:
                    self.assertEqual(primary[key], row)
                self.assertEqual(membership[key], {k: row[k] for k in membership[key]})
                day = date.fromisoformat(row["date"])
                start = day.year if day.month >= 7 else day.year - 1
                self.assertEqual(row["season"], f"{start}-{(start + 1) % 100:02d}")
                self.assertEqual(row["attendance"] == "0", row["closed_event"] == "1")
                for field, value in row.items():
                    if "win_probability" in field and value and "change" not in field and "centered" not in field:
                        self.assertTrue(0 <= float(value) <= 1, field)

    def test_previous_exposures_from_prior_fixture(self):
        master = indexed("bbl_economics_master_v2.csv")
        previous = {}
        for row in sorted(master.values(), key=lambda r: (r["date"], r["match_id"])):
            for side in ("home", "away"):
                club = row[side + "_team"]
                key = (row["season"], club)
                prior = previous.get(key)
                prefix = side + "_previous_"
                self.assertEqual(row[prefix + "match_id"], prior["match_id"] if prior else "")
                previous[key] = row
                for model in ("legacy", "candidate"):
                    suffix = "_" + model
                    p = None
                    y = None
                    if prior:
                        prior_side = "home" if prior["home_team"] == club else "away"
                        p = float(prior[prior_side + "_win_probability" + suffix])
                        self.assertEqual(row[prefix + "match_team_id"], club)
                        if prior["winner"] and row[prefix + "regulation_tie"] != "1":
                            y = int(prior["winner"] == club)
                    error = y - p if y is not None else None
                    expected = {
                        "win_probability": p,
                        "probability_centered": p - 0.5 if p is not None else None,
                        "signed_surprise": error,
                        "positive_surprise": max(error, 0) if error is not None else None,
                        "negative_surprise": max(-error, 0) if error is not None else None,
                        "absolute_surprise": abs(error) if error is not None else None,
                        "result_probability_interaction": y * (p - 0.5) if y is not None else None,
                    }
                    for name, value in expected.items():
                        field = prefix + name + suffix
                        if value is None:
                            self.assertEqual(row[field], "", (row["match_id"], field))
                        else:
                            self.assertAlmostEqual(float(row[field]), value, msg=(row["match_id"], field))
