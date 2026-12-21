"""Comparer le décompte aux tirages énumérés de petits cas de référence."""

import itertools
import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_index_probabilities as audit


def enumerated(x, b):
    n = len(x)
    sizes = [min(b, n - j) for j in range(0, n, b)]
    outcomes = [
        sum(sum((x * 2)[i : i + s]) for i, s in zip(start, sizes, strict=True))
        >= 2 * sum(x)
        for start in itertools.product(range(n), repeat=len(sizes))
    ]
    return Decimal(sum(outcomes)) / len(outcomes)


class Bornes(unittest.TestCase):
    def test_bounds_cover_every_rounding_and_partial_block(self):
        for b in (1, 2, 3, 4):
            center = [Decimal(v) / 1000 for v in (31, -24, 24, -17, -3)]
            delta = Decimal("0.0016")
            intervals = [(x - delta, x, x + delta) for x in center]
            lo, a, c, hi = audit.bounds(intervals, b)
            self.assertTrue(a <= enumerated(center, b) <= c)
            for x in itertools.product(*[t[::2] for t in intervals]):
                self.assertTrue(lo <= enumerated(x, b) <= hi)

    def test_equal_and_constant(self):
        for v in (0, -1, 1):
            values = [(Decimal(v) / 100,) * 3] * 5
            low, _, _, high = audit.bounds(values, 2)
            self.assertTrue(low <= int(v <= 0) <= high)

    def test_splice_uses_only_selected_entry_in_1972(self):
        press = {
            1972: {"berkshire_pct": "18.9", "sp_dji_pct": ""},
            1973: {"berkshire_pct": "-14.8", "sp_dji_pct": "-14.80"},
        }
        self.assertEqual(
            audit.rates("BRK1972_SD", 1972, press, {}),
            tuple(map(Decimal, ["1.1885", "1.189", "1.1895"])),
        )
        self.assertEqual(
            audit.rates("BRK1972_SD", 1973, press, {})[0], Decimal("0.85195")
        )
        self.assertEqual(audit.rates("BRK", 1973, press, {})[0], Decimal("0.8515"))
        with self.assertRaises(ValueError):
            audit.rates("niveaux", 1972, press, {})

    def test_later_levels_instead_of_rates(self):
        levels = {1996: {"tr_level": "100"}, 1997: {"tr_level": "125"}}
        low, center, high = audit.rates("BRK", 1997, {}, levels)
        self.assertEqual(center, Decimal("1.25"))
        self.assertTrue(low < center < high)
        values = audit.growth(
            [{"year": 1996, "net": 100}, {"year": 1997, "net": 125}],
            [(low, center, high)],
        )
        self.assertEqual(values[0][1], 0)
        self.assertTrue(values[0][0] < 0 < values[0][2])

    def test_invalid_series(self):
        for indices in [[], [(1, 0, 2)]]:
            with self.assertRaises(ValueError):
                audit.growth(
                    [{"year": 1996, "net": 100}, {"year": 1997, "net": 125}], indices
                )
        with self.assertRaises(ValueError):
            audit.bounds([(1, 0, 2)], 1)
        with self.assertRaises(ValueError):
            audit.holm(
                [{"id": "H53", "periode": "historical", "indice": "BRK", "bloc": 3}], {}
            )


if __name__ == "__main__":
    unittest.main()
