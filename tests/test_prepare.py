import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kit import prepare  # noqa: E402


class Prepare(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for f in ("data.csv", "content.json", "theme.json"):
            shutil.copy(ROOT / "examples/rain" / f, self.tmp / f)

    def write_year(self, year, value=lambda d: 1, skip=()):
        d, rows = dt.date(year, 1, 1), ["date,value"]
        while d.year == year:
            if d not in skip:
                rows.append(f"{d},{value(d)}")
            d += dt.timedelta(1)
        (self.tmp / "data.csv").write_text("\n".join(rows))

    def change(self, name, **k):
        p = self.tmp / name
        p.write_text(json.dumps(json.loads(p.read_text()) | k))

    def fails(self, words):
        with self.assertRaisesRegex(prepare.BookError, words):
            prepare.load(self.tmp)

    def test_rain_facts(self):
        book, _, words, _ = prepare.load(self.tmp)
        self.assertEqual((words["total"], words["gap"], words["top6"], words["top_month_total"]), ("3.090", "35", "89", "677"))
        self.assertEqual(int(words["low_days"]) + int(words["mid_days"]) + int(words["high_days"]), int(words["active_days"]))
        self.assertNotRegex(json.dumps(book["content"]), r"\{\w+\}")

    def test_leap_year(self):
        self.write_year(2028)
        self.assertEqual(prepare.load(self.tmp)[2]["days_in_year"], "366")

    def test_gap_at_year_end(self):
        self.write_year(2025, lambda d: 0 if d >= dt.date(2025, 12, 1) else 2)
        book, _, words, _ = prepare.load(self.tmp)
        self.assertEqual((words["gap"], book["gap_start"]), ("31", 334))

    def test_missing_day(self):
        self.write_year(2025, skip=[dt.date(2025, 3, 4)])
        self.fails("misses 1 day.*2025-03-04")

    def test_bad_values(self):
        for bad in ("-1", "abc", "", "nan", "inf"):
            self.write_year(2025, lambda d: bad if d.month == 2 else 1)
            self.fails("line 33")

    def test_all_zero(self):
        self.write_year(2025, lambda d: 0)
        self.fails("no value above 0")

    def test_unknown_word(self):
        self.change("content.json", title="{totl}")
        self.fails("unknown word {totl}")

    def test_missing_text_and_bad_colour(self):
        self.change("theme.json", accent="red")
        self.fails("accent must be a colour")
        self.change("content.json", title=None)
        self.fails("title is missing")

    def test_light_accent_warns(self):
        self.change("theme.json", accent="#ffd500")
        self.assertIn("accent", prepare.load(self.tmp)[3][0])


if __name__ == "__main__":
    unittest.main()
