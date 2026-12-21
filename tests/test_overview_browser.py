"""Contrôles facultatifs de la page locale avec Playwright et Chromium."""

import csv
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


URL = (Path(__file__).resolve().parents[1] / "web/toutes_hypotheses.html").as_uri()


@unittest.skipIf(sync_playwright is None, "Playwright non installé")
class Filters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(headless=True)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page(offline=True, locale="fr-FR")
        self.addCleanup(self.page.close)
        self.page.set_default_timeout(5000)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(URL)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def choose(self, level, count):
        self.page.select_option("#validation", level)
        self.assertEqual(self.page.locator(".catalogItem").count(), count)

    def keys(self):
        return self.page.locator(".entry:not(.off)").evaluate_all(
            "rows => rows.map(row => row.dataset.key).sort()"
        )

    def test_only_successful_portfolios(self):
        p = self.page
        self.choose("historique", 2)
        self.assertEqual(self.keys(), ["international", "international-16"])
        self.assertTrue(p.is_hidden("#rotation"))
        self.assertTrue(p.is_disabled("[data-filter=usa]"))
        self.assertEqual(p.locator("#lines .line").count(), 2)
        self.assertEqual(p.locator("#beat").inner_text(), "0 / 2")
        with p.expect_download() as save:
            p.click("#export")
        with Path(save.value.path()).open(encoding="utf-8-sig") as file:
            csv_rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(len(set(map(len, csv_rows))), 1)
        self.assertEqual([r[0] for r in csv_rows[1:]], ["SP500TR", "H43", "H42"])
        self.assertIn("Réussite historique", csv_rows[2][9])
        p.click("[data-filter=wins]")
        self.assertEqual(self.keys(), [])
        p.click("#restore")
        self.assertEqual(len(self.keys()), 2)
        p.select_option("#period", "1991-01/2024-12")
        self.assertEqual(self.keys(), ["international"])
        p.click("#openRegistry")
        p.click("[data-show=H43]")
        self.assertEqual(self.keys(), ["international-16"])
        self.assertEqual(p.input_value("#start"), "2005-01")

    def test_strict_filter_and_other_categories(self):
        p = self.page
        self.choose("confirmee", 0)
        self.assertTrue(p.is_visible("#emptyText"))
        self.assertIn("indépendante", p.inner_text("#emptyText"))
        self.assertTrue(p.is_disabled("#export"))
        self.assertEqual(self.keys(), [])
        p.click("#restore")
        self.assertEqual(p.input_value("#validation"), "historique")
        self.assertEqual(len(self.keys()), 2)
        self.choose("lancee", 4)
        self.assertEqual(self.keys(), [])
        p.click("#restore")
        self.assertTrue(self.keys())
        self.assertEqual(p.input_value("#validation"), "lancee")
        self.choose("autres", 42)
        self.assertNotIn("international", self.keys())
        self.choose("echec", 26)
        self.assertIn("mega", self.keys())
        self.choose("nulle", 12)
        self.assertNotIn("mega", self.keys())
        self.assertIn("cap_rolling", self.keys())
        p.click("#reset")
        self.assertEqual(p.input_value("#validation"), "toutes")
        self.assertEqual(len(self.keys()), 511)

    def test_dated_lists_and_small_screen(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 780})
        p.click("[data-filter=rotation]")
        original = set(self.keys())
        self.assertEqual(len(original), 14)
        p.check("#datedOnly")
        self.assertEqual(original - set(self.keys()), {"mega", "original_hold"})
        self.assertEqual(
            p.locator(".entry strong").first.inner_text().split(" · ")[0],
            p.evaluate("selected[0].name.split(' · ')[0]"),
        )
        self.assertEqual(p.evaluate("Math.round(selected[0].amount)"), 81251)
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 320)
        p.goto(URL + "?validation=historique&debut=1991")
        self.assertEqual(self.keys(), ["international"])
        p.goto(URL + "?vue=rotation&datees=1")
        self.assertEqual(len(self.keys()), 12)
        p.click("#reset")
        self.assertFalse(p.is_checked("#datedOnly"))


if __name__ == "__main__":
    unittest.main()
