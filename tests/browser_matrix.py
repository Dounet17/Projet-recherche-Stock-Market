"""Lancer hors ligne les parcours Playwright dans les moteurs installés.

Les variables PLAYWRIGHT_WEBKIT_EXECUTABLE et analogues permettent d'indiquer
un binaire spécifique. À défaut, Playwright utilise ses versions installées.
"""

import argparse
import csv
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_catalogue_browser import Browser
from test_overview_browser import Filters, sync_playwright


class LocalBrowser:
    def __init__(self, browser, name):
        self.browser = browser
        self.name = name

    def new_page(self, **kw):
        # Sur WebKit, le mode hors connexion bloque aussi les pages file://.
        # Interdire HTTP et HTTPS explicitement dans les trois moteurs.
        if self.name == "webkit":
            kw["offline"] = False
        page = self.browser.new_page(**kw)
        for prefix in ("http", "https"):
            page.route(prefix + "://**/*", lambda route: route.abort())
        return page


def test_engine(engine):
    exe = os.environ.get(f"PLAYWRIGHT_{engine.name.upper()}_EXECUTABLE")
    with engine.launch(headless=True, executable_path=exe) as browser:
        local = LocalBrowser(browser, engine.name)
        setup = classmethod(lambda cls: setattr(cls, "browser", local))
        with (
            patch.object(Filters, "setUpClass", setup),
            patch.object(Browser, "setUpClass", setup),
        ):
            suite = unittest.TestSuite()
            for cls in (Filters, Browser):
                suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            return browser.version, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    engines = ["chromium", "firefox", "webkit"]
    parser.add_argument("--moteur", action="append", choices=engines)
    args = parser.parse_args()
    if sync_playwright is None:
        parser.error("Le module Playwright est requis")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["moteur", "version", "tests", "echecs", "erreurs", "ignores"])
    ok = True
    with sync_playwright() as pw:
        for name in args.moteur or engines:
            print(name, file=sys.stderr, flush=True)
            version, result = test_engine(getattr(pw, name))
            writer.writerow(
                [
                    name,
                    version,
                    result.testsRun,
                    len(result.failures),
                    len(result.errors),
                    len(result.skipped),
                ]
            )
            sys.stdout.flush()
            if not result.wasSuccessful() or result.skipped or not result.testsRun:
                ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
