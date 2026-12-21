"""Contrôles du décalage sur le marché fictif du test central."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import extend_h51_delay as delayed
from test_h51_extension import specimen


class DelayTest(unittest.TestCase):
    def setUp(self):
        self.t, docs, self.sp = specimen()
        self.days = sorted(docs)

    def test_change_and_final_date(self):
        first, second, third = self.days[:3]
        log, book, events = delayed.account(
            self.t, [first, second, third], [0, 0, 1], self.sp
        )
        self.assertEqual(
            events.date.tolist(),
            [self.t.date(i) for i in (first + 2, third + 2, third + 5, -1)],
        )
        self.assertEqual(
            events.prepared.tolist(),
            [self.t.date(i) for i in (first + 1, third + 1, third + 4, -2)],
        )
        self.assertEqual(int(log.failures[0]), 0)
        self.assertEqual(book.shares.iloc[-1], 0)

    def test_limit_calculated_the_previous_day(self):
        k = self.days[-1]
        self.t.marks[k + 1, 0] = 2_000_000
        self.t.auction[k + 2, 0] = 2_100_000
        log, book, events = delayed.account(self.t, [k], [0], self.sp)
        self.assertEqual(events.limit.to_list(), [21_000])
        self.assertEqual(events.outcome.to_list(), ["limit"])
        self.assertEqual(int(log.failures[0]), 1)
        self.assertTrue(book.net.eq(1_000_000).all())
        self.assertEqual(len(book), 21)

    def test_no_late_substitution(self):
        k = self.days[-1]
        self.t.auction[k + 2, 1] = 0
        _, book, events = delayed.account(self.t, [k], [1], self.sp)
        self.assertEqual(events.outcome.tolist(), ["missing"])
        self.assertTrue(book.shares.eq(0).all())

    def test_archive_guard(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(delayed, "OUT", Path(tmp)),
            self.assertRaisesRegex(ValueError, "existent déjà"),
        ):
            delayed.run()


if __name__ == "__main__":
    unittest.main()
