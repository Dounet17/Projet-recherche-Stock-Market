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
        self.choose("historique", 3)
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
        self.choose("autres", 51)
        self.assertNotIn("international", self.keys())
        self.choose("echec", 30)
        self.assertIn("mega", self.keys())
        self.choose("nulle", 17)
        self.assertNotIn("mega", self.keys())
        self.assertIn("cap_rolling", self.keys())
        p.click("#reset")
        self.assertEqual(p.input_value("#validation"), "toutes")
        self.assertEqual(len(self.keys()), 577)
        self.assertIn("h56-ridge", self.keys())
        self.assertIn("h56-inertia", self.keys())

    def test_historical_success_and_restarts(self):
        p = self.page
        self.choose("historique", 3)
        self.assertTrue(p.is_hidden("#publications"))
        p.click("#historicalLink")
        self.assertEqual(self.keys(), ["h53-early-base"])
        self.assertEqual(p.inner_text("#beat"), "1 / 1")
        self.assertEqual(p.input_value("#period"), "1972-01/1996-12")
        p.goto(URL + "?vue=public&debut=1972&fin=2024")
        self.assertEqual(self.keys(), ["h55-base"])
        self.assertAlmostEqual(p.evaluate("sp.amount"), 2509144.70, places=2)
        p.select_option("#period", "1997-01/2017-12")
        self.assertAlmostEqual(
            p.evaluate("selected.find(r=>r.id==='H55').amount"), 73392.89, places=2
        )
        p.goto(URL + "?compte=h55-base&debut=2018-01&fin=2024-12")
        self.assertEqual(self.keys(), ["h55-base"])
        self.assertAlmostEqual(p.evaluate("selected[0].amount"), 20320.77, places=2)

    def test_public_journal(self):
        p = self.page
        p.goto(URL + "?journal=H51#publications")
        self.assertEqual(p.input_value("#journalDate"), "2018-01")
        self.assertEqual(p.inner_text("#journalPick"), "MSFT")
        self.assertEqual(p.locator("#journalRanks tr").count(), 7)
        self.assertIn("29/11/2017", p.inner_text("#timeline"))
        self.assertIn("110 MSFT", p.inner_text("#journalOrders"))
        self.assertIn("90,24", p.inner_text("#journalOrders"))
        p.click("#journalNext")
        self.assertEqual(p.locator("#journalOrders article").count(), 2)
        self.assertIn("07/02/2018", p.inner_text("#journalOrders"))
        self.assertIn("06/02/2018", p.inner_text("#journalOrders"))
        self.assertIn("Marge au plafond", p.inner_text("#journalOrders"))
        p.click("#journalNext")
        self.assertIn("Aucun nouvel ordre", p.inner_text("#journalOrders"))
        p.select_option("#journalDate", "2024-12")
        self.assertTrue(p.is_disabled("#journalNext"))
        self.assertIn("31/12/2024", p.inner_text("#journalOrders"))
        with p.expect_download() as save:
            p.click("#ordersCsv")
        with Path(save.value.path()).open(encoding="utf-8-sig") as file:
            rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(len(rows), 55)
        self.assertEqual(rows[1][4:6], ["MSFT", "110"])
        self.assertEqual(rows[1][-4], "2018-01-05")
        self.assertEqual(rows[-1][-4], "Après période")
        self.assertEqual(rows[1][-1], "2619645")
        self.assertIn("vente à régler", p.inner_text("#reconciliation"))
        p.select_option("#journalStudy", "H48")
        p.select_option("#journalDate", "2001-04")
        self.assertEqual(p.inner_text("#journalPick"), "Espèces")
        self.assertTrue(p.is_hidden("#ordersCsv"))
        self.assertEqual(p.locator("#journalRanks tr").count(), 10)
        self.choose("nulle", 17)
        self.assertEqual(p.input_value("#journalStudy"), "H51")
        self.choose("echec", 30)
        self.assertEqual(p.locator("#journalStudy option").count(), 2)
        self.choose("confirmee", 0)
        self.assertTrue(p.is_hidden("#publications"))

    def test_h51_replay(self):
        p = self.page
        p.goto(URL + "?journal=H51&scenario=delay&lecture=1#publications")
        p.wait_for_selector("#replay[open]")

        def shown():
            return "".join(p.inner_text("#replay").split())

        def advance():
            p.click("#stepNext")
            return shown()

        self.assertIn("29/11/2017", shown())
        self.assertEqual(p.locator(".stepRanks tbody tr").count(), 7)
        self.assertEqual(p.locator(".stepRanks tbody td").nth(1).inner_text(), "AAPL")
        self.assertTrue(p.is_disabled("#stepBack"))
        for secret in ("04/01/2018", "87,11", "90,66", "110MSFT", "Cibledumois"):
            self.assertNotIn(secret, shown())
        self.assertIn("Cibledumois·MSFT", advance())
        self.assertNotIn("90,66", shown())
        self.assertIn("03/01/2018", advance())
        self.assertIn("110MSFT", shown())
        self.assertIn("90,66", shown())
        self.assertNotIn("87,11", shown())
        self.assertNotIn("04/01/2018", shown())
        self.assertIn("87,11", advance())
        self.assertIn("413,10", shown())
        self.assertIn("04/01/2018", shown())
        self.assertIn("10781,70", advance())
        self.assertIn("110MSFT", shown())
        self.assertIn("Cibledumois·AMZN", advance())
        self.assertNotIn("6AMZN", shown())
        self.assertIn("Ventede110MSFT", advance())
        self.assertNotIn("88,00", shown())
        self.assertIn("88,00", advance())
        self.assertNotIn("6AMZN", shown())
        self.assertIn("Achatde6AMZN", advance())
        self.assertIn("07/02/2018", shown())
        self.assertNotIn("1350,50", shown())
        self.assertIn("1350,50", advance())
        self.assertIn("01/03/2018", advance())
        self.assertIn("Aucunordre", advance())
        p.click("#stepBack")
        p.click("#stepBack")
        self.assertIn("08/02/2018", shown())
        p.keyboard.press("Escape")
        p.wait_for_selector("#replay", state="hidden")
        p.wait_for_function("document.getElementById('journalDate').value==='2018-02'")
        p.select_option("#journalCase", "expensive")
        self.assertTrue(p.is_hidden("#replayStart"))
        p.select_option("#journalStudy", "H47")
        self.assertTrue(p.is_hidden("#replayStart"))

    def test_h51_replay_full_chronology(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 700})
        for case in ("base", "delay"):
            p.goto(URL + "?journal=H51&scenario=" + case + "&lecture=1#publications")
            p.wait_for_selector("#replay[open]")
            result = p.evaluate("""()=>{
              const dialog=document.querySelector('#replay'),content=document.querySelector('#stepContent');
              const steps=[],widths=[];
              while(dialog.open && steps.length<300){
                steps.push(content.innerText.replace(/\\s/g,""));
                widths.push(Math.max(dialog.scrollWidth-dialog.clientWidth,content.scrollWidth-content.clientWidth));
                document.querySelector('#stepNext').click();
              }
              return [steps,Math.max(...widths)];
            }""")
            steps, overflow = result
            self.assertEqual(len(steps), 276)
            self.assertLessEqual(overflow, 1)
            for label, n in [
                ("informationsdisponibles", 84),
                ("Cibledumois", 84),
                ("Ordrepréparé", 54),
                ("Enchèredeclôture", 54),
                ("Ventefinale", 1),
            ]:
                self.assertEqual(sum(label in step for step in steps), n)
            may = next(s for s in steps if "02/05/2022" in s and "Cibledumois" in s)
            self.assertIn("Espèces", may)
            self.assertIn("AAPL", may)
            self.assertNotIn("585,51", steps[-2])
            self.assertIn("585,51", steps[-1])
            self.assertIn("46408,91" if case == "delay" else "41172,18", steps[-1])
            p.wait_for_function(
                "document.getElementById('journalDate').value==='2024-12'"
            )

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
