"""Contrôle du calcul des masses par énumération complète de petits exemples."""

import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from itertools import product
from math import prod
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
from check_block_probabilities import differentials, floor_mass, holm, limits
from count_early_blocks import exact as by_products


def exact(levels, size):
    n = len(levels)
    target = 2 * sum(levels)
    r = range(0, n, size)
    hits = 0
    for starts in product(range(n), repeat=len(r)):
        total = sum(
            levels[(i + j) % n]
            for off, i in zip(r, starts, strict=True)
            for j in range(min(n - off, size))
        )
        hits += total >= target
    return Decimal(hits) / Decimal(n ** len(r))


class Bounds(unittest.TestCase):
    def test_exact_rational_product_including_repeats_and_equality(self):
        for levels in ([100, 103, 95, 105, 107, 104], [100, 100, 100, 100, 100, 100]):
            data = list(map(Fraction, levels))
            gains = [data[i + 1] / data[i] for i in range(5)]
            for block in (1, 2, 5):
                samples = list(product(range(5), repeat=(5 + block - 1) // block))
                n = sum(
                    prod(gains[(starts[i // block] + i % block) % 5] for i in range(5))
                    >= (data[-1] / data[0]) ** 2
                    for starts in samples
                )
                self.assertEqual(by_products(data, block), (n, len(samples)))

    def test_enumerated_law_is_always_inside(self):
        for values in [
            [".032", ".04", "-.028", "-.0137"],
            [".05", ".09", "-.12", "-.002", "-.07"],
            ["0", "0", "0"],
        ]:
            data = list(map(Decimal, values))
            for size in range(1, len(data) + 1):
                low, high, missing = limits(data, size)
                observed = exact(data, size)
                self.assertLessEqual(low, observed)
                self.assertGreaterEqual(high, observed)
                self.assertLessEqual(missing, Decimal("1e-10"))

    def test_rounding_cannot_cause_false_precision(self):
        v = list(map(Decimal, [".11", "-.03", ".02", "-.07", ".01"]))
        for capacity in (31, 1500, 100000):
            lo, hi, _ = limits(v, 2, Decimal(".01"), capacity)
            self.assertLessEqual(lo, exact(v, 2))
            self.assertGreaterEqual(hi, exact(v, 2))

    def test_integer_shifts_and_duplicated_values(self):
        first, density, short = floor_mass([[-1, -1, 2], [-1, 0, 1]], 90)
        self.assertEqual((first, short), (-2, 0))
        np.testing.assert_array_equal(density, [20, 20, 20, 10, 10, 10])

    def test_invalid_steps_or_arithmetic_overflow_are_rejected(self):
        with self.assertRaises(ValueError):
            floor_mass([[1, 2, 3]], 10**19)
        with self.assertRaises(ValueError):
            limits([Decimal(0)], 3)

    def test_holm_is_stepwise_even_with_reversed_order(self):
        v = {k: Decimal(n) for k, n in zip("abc", [".9", ".022", ".02"], strict=True)}
        self.assertEqual(
            holm(v), {"c": Decimal(".06"), "b": Decimal(".06"), "a": Decimal(".9")}
        )

    def test_duplicate_levels_have_no_relative_change(self):
        series = differentials(["100", "120", "80"], ["80", "96", "64"])
        self.assertEqual(series, [0, 0])


if __name__ == "__main__":
    unittest.main()
