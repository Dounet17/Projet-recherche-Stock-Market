"""Parcours hors ligne, filtres, export CSV et navigation entre les deux pages."""

import csv
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

URL = (Path(__file__).resolve().parents[1] / "web/catalogue.html").as_uri()


def digits(value):
    return "".join(value.split())


@unittest.skipIf(sync_playwright is None, "Playwright non installé")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(headless=True)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.p = self.browser.new_page(offline=True, locale="fr-FR")
        self.addCleanup(self.p.close)
        self.p.set_default_timeout(5000)
        self.errors = []
        self.p.on("pageerror", lambda e: self.errors.append(str(e)))
        self.p.goto(URL)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def test_search_and_types(self):
        p = self.p
        self.assertEqual(p.locator("#list .item").count(), 53)
        self.assertIn("H51", p.inner_text("#badges"))
        p.fill("#find", "H3")
        self.assertEqual(p.locator("#list .item").count(), 1)
        self.assertIn("H03", p.inner_text("#badges"))
        p.fill("#find", "retard seance")
        self.assertGreaterEqual(p.locator("#list .item").count(), 1)
        p.click("#clear")
        p.select_option("#kind", "autre")
        self.assertEqual(p.locator("#list .item").count(), 5)
        p.click('#list [data-code="H26"]')
        self.assertIn("0,249717", p.inner_text("#nonFinance"))
        self.assertTrue(p.is_hidden("#finance"))
        p.click('[data-tab="method"]')
        self.assertIn("Données", p.inner_text("#method"))
        p.click('[data-tab="sources"]')
        self.assertTrue(
            p.locator("#sources a")
            .first.get_attribute("href")
            .endswith("PROTOCOLE_IA_COMMUNIQUES.md")
        )
        p.select_option("#kind", "solde")
        self.assertIn("H10", p.inner_text("#badges"))
        self.assertTrue(p.is_visible("#balanceOnly"))
        self.assertTrue(p.is_hidden("#years"))
        self.assertTrue(p.is_hidden("#annual"))
        p.select_option("#kind", "courbes")
        self.assertEqual(p.locator("#list .item").count(), 47)
        p.select_option("#status", "historique")
        self.assertEqual(p.locator("#list .item").count(), 3)
        p.select_option("#status", "confirmee")
        self.assertTrue(p.is_hidden("#sheet"))
        self.assertIn("indépendante", p.inner_text("#zero"))
        p.click("#undo")
        self.assertEqual(p.locator("#list .item").count(), 53)

    def test_delay_and_details(self):
        p = self.p
        p.select_option("#series", "h51-delay")
        self.assertIn("#H51/h51-delay", p.url)
        p.reload()
        self.assertEqual(p.input_value("#series"), "h51-delay")
        numbers = digits(p.inner_text("#metrics"))
        for expected in ["46409$", "36408,91$", "21639,27$"]:
            self.assertIn(expected, numbers)
        self.assertIn("inédites", p.inner_text("#why"))
        self.assertEqual(p.locator("#yearsTable tbody tr").count(), 7)
        self.assertEqual(p.locator("#plot g[data-year]").count(), 7)
        p.locator('#plot g[data-year="0"]').focus()
        self.assertTrue(p.is_visible("#barTip"))
        self.assertIn("2018", p.inner_text("#barTip"))
        with p.expect_download() as save:
            p.click("#yearExport")
        with Path(save.value.path()).open(encoding="utf-8-sig") as file:
            rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[1][0], "H51")
        self.assertEqual(rows[-1][8], "46408,91000")
        p.click("#detailLink")
        p.wait_for_selector("#journalPick")
        self.assertEqual(p.input_value("#journalCase"), "delay")
        self.assertIn("04/01/2018", p.inner_text("#timeline"))
        self.assertIn("87,11", p.inner_text("#journalOrders"))
        with p.expect_download() as save:
            p.click("#ordersCsv")
        with Path(save.value.path()).open(encoding="utf-8-sig") as file:
            rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(len(rows), 55)
        self.assertEqual(rows[1][2], "2018-01-04")
        p.click("#journalLink")
        p.wait_for_selector("#metrics")
        self.assertEqual(p.input_value("#series"), "h51-delay")

    def test_replay_links(self):
        p = self.p
        self.assertIn("lecture=1", p.get_attribute("#replayLink", "href"))
        p.goto(URL + "#H51/h51-delay/verifications")
        p.wait_for_selector("#auditReplay")
        p.select_option("#series", "h51-spy")
        self.assertEqual(p.locator("#auditReplay").count(), 0)
        p.select_option("#series", "h51-delay")
        p.click("#auditReplay")
        p.wait_for_selector("#replay[open]")
        self.assertEqual(p.input_value("#journalCase"), "delay")
        self.assertIn("02/01/2018", p.inner_text("#stepContent"))
        self.assertNotIn("87,11", p.inner_text("#stepContent"))

    def test_archived_period(self):
        p = self.p
        p.click("#list [data-code=H55]")
        self.assertEqual(p.locator("#yearsTable tbody tr").count(), 53)
        self.assertEqual(p.locator("#window option").count(), 4)
        p.select_option("#window", label="2018–2024")
        self.assertEqual(p.locator("#yearsTable tbody tr").count(), 7)
        self.assertIn("20321$", digits(p.inner_text("#metrics")))
        p.click("#compare")
        p.wait_for_selector("#beat")
        self.assertEqual(p.input_value("#start"), "2018-01")
        self.assertEqual(p.input_value("#end"), "2024-12")
        self.assertEqual(p.evaluate("selected.map(s=>s.key)"), ["h55-base"])
        self.assertAlmostEqual(p.evaluate("selected[0].amount"), 20320.77, places=2)
        p.click("#coverage a")
        p.wait_for_selector("#metrics")
        self.assertEqual(p.locator("#yearsTable tbody tr").count(), 7)
        self.assertEqual(p.input_value("#series"), "h55-base")

    def test_account_checks_and_ranges(self):
        p = self.p
        p.goto(URL + "#H51/h51-delay/verifications")
        p.wait_for_selector("#parts")
        self.assertIn("46408,91$", digits(p.inner_text("#auditSelection")))
        self.assertIn("NVDA", p.inner_text(".partRow:first-child"))
        self.assertIn("16454,93$", digits(p.inner_text("#parts")))
        self.assertIn("0,18672", p.inner_text("#auditCompare"))
        self.assertIn("0,99984", p.inner_text("#auditCompare"))
        p.click("#auditParts [data-choice=an]")
        self.assertEqual(p.locator(".partRow").count(), 7)
        self.assertIn("14382,12$", digits(p.inner_text(".partRow:last-child")))
        p.click("#switchRef")
        self.assertIn("0,19582", p.inner_text("#auditCompare"))
        self.assertIn("Hors série", p.inner_text("#auditCompare"))
        p.click('#auditCompare [data-choice="12"]')
        self.assertIn("0,21552", p.inner_text("#auditCompare"))
        p.select_option("#series", "h51-spy")
        self.assertTrue(p.is_hidden("#switchRef"))
        self.assertIn("0,99910", p.inner_text("#auditCompare"))
        self.assertIn("verifications", p.url)
        p.reload()
        self.assertTrue(p.is_visible("#auditSummary"))
        self.assertEqual(p.input_value("#series"), "h51-spy")
        p.click('[data-tab="results"]')
        self.assertTrue(p.is_visible("#finance #series"))
        self.assertEqual(p.locator("#plot g[data-year]").count(), 7)
        p.select_option("#series", "h51-delay")
        p.click("[data-review]")
        self.assertIn("0,18672", p.inner_text("#auditCompare"))

    def test_cash_and_filing_history(self):
        p = self.p
        p.goto(URL + "#H51/h51-delay/verifications")
        p.click("#auditHistory summary")
        self.assertIn("209b4d3", p.inner_text("#auditHistory"))
        self.assertIn("db40e58", p.inner_text("#auditHistory"))
        self.assertIn("42720,85$", digits(p.inner_text("#auditCash")))
        self.assertIn("3688,06$", digits(p.inner_text("#auditCash")))
        p.click("#cashRights summary")
        self.assertEqual(p.locator("#cashRights tbody tr").count(), 10)
        p.select_option("#series", "h51-spy")
        self.assertIn("68,79$", digits(p.inner_text("#auditCash")))
        p.click("#cashRights summary")
        self.assertEqual(p.locator("#cashRights tbody tr").count(), 28)
        self.assertIn("31/01/2025", p.inner_text("#cashRights"))
        p.select_option("#series", "h51-no_income")
        self.assertEqual(p.locator("#cashRights").count(), 0)
        p.click('[data-tab="results"]')
        self.assertIn("24563$", digits(p.inner_text("#etf")))

    def test_sources_and_total_loss(self):
        p = self.p
        p.goto(URL + "#H53/verifications")
        p.wait_for_selector("#switchLoss")
        self.assertIn("190414,03$", digits(p.inner_text("#auditHistorical")))
        self.assertIn("Nareit", p.inner_text("#auditHistorical"))
        p.click("#switchLoss")
        self.assertEqual(p.input_value("#series"), "h53-early-total_loss")
        self.assertIn("h53-early-total_loss", p.url)
        self.assertEqual(p.locator("#archiveSources tbody tr").count(), 9)
        self.assertIn("−1731,26$", digits(p.inner_text("#archiveSources")))
        self.assertTrue(p.is_hidden("#auditBlocks"))
        p.click("#switchLoss")
        p.select_option("#window", label="1992–1996")
        self.assertEqual(p.locator("#switchLoss").count(), 0)
        self.assertIn("20160,82$", digits(p.inner_text("#auditHistorical")))
        self.assertNotIn("Nareit", p.inner_text("#auditHistorical"))
        self.assertEqual(p.locator("#archiveSources tbody tr").count(), 6)
        p.goto(URL + "#H55/h55-base/1997-01/2024-12/verifications")
        p.wait_for_selector("#auditBlocks")
        self.assertIn("0,408", p.inner_text("#auditHistorical"))
        self.assertEqual(p.locator("#archiveSources").count(), 0)

    def test_no_propagation_between_windows(self):
        p = self.p
        p.goto(URL + "#H53/verifications")
        p.wait_for_selector("#auditBlocks")
        self.assertTrue(p.is_hidden("#auditCompare"))
        self.assertIn("0,02123", p.inner_text("#auditBlocks"))
        self.assertEqual(p.locator("#auditBlocks tbody tr").count(), 3)
        p.select_option("#window", label="1972–1983")
        self.assertTrue(p.is_hidden("#auditBlocks"))
        p.click("#auditSelection button")
        self.assertTrue(p.is_visible("#auditBlocks"))
        p.click("#list [data-code=H55]")
        self.assertIn("53 ans", p.inner_text("#auditBlocks"))
        p.select_option("#window", label="1997–2024")
        self.assertIn("0,41", p.inner_text("#auditBlocks"))
        p.select_option("#window", label="2018–2024")
        self.assertTrue(p.is_hidden("#auditBlocks"))
        self.assertTrue(p.is_visible("#auditCompare"))
        self.assertIn("258 sur 846", p.inner_text("#auditFinancing"))
        p.click("#fractionDetails summary")
        self.assertEqual(p.locator("#fractionDetails tbody tr").count(), 5)
        p.select_option("#series", "h55-half")
        self.assertTrue(p.is_hidden("#auditFinancing"))
        p.goto(URL + "#H55/h55-base/2001-01/2012-12/verifications")
        p.wait_for_selector("#fallback")
        self.assertIn("archivée", p.inner_text("#fallback"))

    def test_kinds_of_verification(self):
        p = self.p
        p.select_option("#evidence", "tresorerie")
        self.assertEqual(p.locator("#list .item").count(), 8)
        p.select_option("#evidence", "protocole_seul")
        self.assertEqual(p.locator("#list .item").count(), 4)
        p.select_option("#evidence", "comptes")
        self.assertEqual(p.locator("#list .item").count(), 33)
        p.select_option("#evidence", "meme_revision")
        self.assertEqual(p.locator("#list .item").count(), 9)
        self.assertTrue(p.is_visible("#list [data-code=H03]"))
        p.click("#clear")
        p.select_option("#evidence", "registre_et_protocole")
        self.assertTrue(p.is_visible("#list [data-code=H51]"))
        p.select_option("#status", "confirmee")
        self.assertTrue(p.is_visible("#zero"))
        p.click("#undo")
        p.click("#list [data-code=H09]")
        self.assertEqual(p.locator("#measureGroups h3").count(), 2)
        self.assertIn("57620", digits(p.inner_text("#nonFinance")))
        p.click('[data-tab="verifications"]')
        self.assertTrue(p.is_hidden("#auditSwitch"))
        self.assertIn("H09", p.inner_text("#auditSummary"))
        p.set_viewport_size({"width": 320, "height": 700})
        for path in (
            "#H51/h51-delay/verifications",
            "#H53/verifications",
            "#H55/verifications",
            "#H10/verifications",
        ):
            p.goto(URL + path)
            p.wait_for_function("key=>current.id===key", arg=path[1:4])
            self.assertLessEqual(
                p.evaluate("document.documentElement.scrollWidth"), 320
            )

    def test_annual_attribution_and_price_warnings(self):
        p = self.p
        p.goto(URL + "#H55/verifications")
        p.wait_for_selector("#parts")
        self.assertIn("86,24%", digits(p.inner_text("#auditParts")))
        self.assertEqual(p.locator(".partRow").count(), 3)
        p.click("#auditParts [data-choice=an]")
        self.assertEqual(p.locator(".partRow").count(), 53)
        p.select_option("#window", label="1997–2024")
        self.assertIn("63,19%", digits(p.inner_text("#auditParts")))
        self.assertIn("14,81$", digits(p.inner_text("#auditQuotes")))
        p.click("#priceDetails summary")
        self.assertEqual(p.locator("#priceDetails tbody tr").count(), 67)
        p.select_option("#window", label="2018–2024")
        self.assertNotIn("Ford", p.inner_text("#auditQuotes"))
        self.assertEqual(p.locator(".partRow").count(), 7)
        p.click("#list [data-code=H53]")
        self.assertEqual(p.locator(".partRow").count(), 25)
        self.assertNotIn("Ford", p.inner_text("#auditQuotes"))
        p.select_option("#window", label="1972–1983")
        self.assertTrue(p.is_hidden("#auditParts"))
        self.assertTrue(p.is_hidden("#auditQuotes"))

    def test_h03_model_without_forecasts(self):
        p = self.p
        p.goto(URL + "#H03/r84/verifications")
        p.wait_for_selector("#auditBook")
        self.assertIn("ont été déduites", p.inner_text("#auditBook"))
        self.assertIn("Séries", p.inner_text(".auditLabel"))
        p.select_option("#series", "r77")
        self.assertIn("mouvements", p.inner_text("#auditBook"))
        self.assertNotIn("déduites", p.inner_text("#auditBook"))
        p.click("#list [data-code=H51]")
        self.assertEqual(p.locator("#auditBook").count(), 0)
        self.assertIn("Alpaca", p.inner_text("#auditCash"))

    def test_filtered_download(self):
        p = self.p
        for status, expected in [("", 53), ("historique", 3)]:
            p.select_option("#status", status)
            with p.expect_download() as save:
                p.click("#sheetExport")
            with Path(save.value.path()).open(encoding="utf-8-sig") as file:
                rows = list(csv.DictReader(file, delimiter=";"))
            self.assertEqual(len(rows), expected)
            self.assertTrue(
                all(
                    r["Contrôle"]
                    and r["Limite"]
                    and "undefined" not in list(r.values())
                    for r in rows
                )
            )
            if status:
                self.assertEqual({r["Étude"] for r in rows}, {"H42", "H43", "H53"})
        p.select_option("#status", "confirmee")
        self.assertTrue(p.is_disabled("#sheetExport"))

    def test_references_and_random_controls(self):
        p = self.p
        p.goto(URL + "#H51/h51-delay/verifications")
        p.wait_for_selector("#auditPassive")
        self.assertIn("324 séances", p.inner_text("#auditPassive"))
        self.assertIn("4 sur 7", p.inner_text("#auditPassive"))
        p.click("#auditPassive [data-choice=spy]")
        self.assertIn("270 séances", p.inner_text("#auditPassive"))
        self.assertIn("5 sur 7", p.inner_text("#auditPassive"))
        self.assertIn("0,154", p.inner_text("#passiveBlocks"))
        p.click("#passiveYears summary")
        self.assertEqual(p.locator("#passiveYears tbody tr").count(), 7)
        self.assertIn("28,71", p.inner_text("#passiveYears tbody tr:nth-child(2)"))
        self.assertEqual(p.locator("#drawGroups").count(), 0)
        p.select_option("#series", "h51-base")
        p.click("#drawGroups summary")
        self.assertIn("1980", digits(p.inner_text("#drawGroups")))
        p.select_option("#series", "h51-spy")
        self.assertTrue(p.is_hidden("#auditPassive"))
        self.assertEqual(p.locator("#drawGroups").count(), 0)

    def test_width_and_links(self):
        p = self.p
        p.set_viewport_size({"width": 320, "height": 780})
        p.click("#railButton")
        p.fill("#find", "H53")
        p.click("#list [data-code=H53]")
        self.assertTrue(p.is_hidden("#rail"))
        self.assertIn("Compte de la réussite historique", p.inner_text("#accountHint"))
        p.select_option("#window", label="1972–1983")
        self.assertIn("Autre période", p.inner_text("#accountHint"))
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 320)
        p.click("#related [data-code=H55]")
        self.assertIn("H55", p.inner_text("#badges"))
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 320)

    def test_all_archived_accounts_match_comparator(self):
        p = self.p
        data = p.evaluate(
            "db.studies.flatMap(h=>h.comptes.flatMap(s=>s.cases.map(c=>[s.key,c.debut,c.fin,c.final,c.sp500,c.source,c.note])))"
        )
        self.assertEqual(len(data), 2118)
        p.goto(URL.replace("catalogue.html", "toutes_hypotheses.html"))
        result = p.evaluate(
            """cases=>{
          const failed=[];
          let count=0,last=null,map=null;
          for(const [key,first,finish,total,benchmark,source,note] of cases.sort((x,y)=>(x[1]+x[2]).localeCompare(y[1]+y[2]))){
            const pair=first+'/'+finish;
            if(last!==pair){setDates(first,finish);map=new Map(available.map(r=>[r.key,r]));last=pair;count++}
            const r=map.get(key);
            if(!r||Math.abs(r.amount-total)>.00001||Math.abs(sp.amount-benchmark)>.00001||r.kind==='Base ajustée'||(r.source||"")!==(source||"")||(r.note||"")!==(note||""))failed.push([key,first,finish,r?.amount,total,sp.amount,benchmark,r?.kind,r?.source,source,r?.note,note]);
          }
          return [count,failed.length,failed.slice(0,4)];
        }""",
            data,
        )
        self.assertEqual(result, [52, 0, []])


if __name__ == "__main__":
    unittest.main()
