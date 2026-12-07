"""Sonde des ordres aux enchères sur le compte Alpaca Paper (argent fictif).

But : vérifier que les ordres à l'enchère de clôture (`cls`) et d'ouverture (`opg`) sont acceptés, et à quel prix
le simulateur les exécute par rapport aux prix officiels. Aucun rendement de stratégie n'est calculé ici.

    venv/bin/python reports/paper_auction_probe.py status
    venv/bin/python reports/paper_auction_probe.py buy-close TSLA QQQ   # avant 15 h 50 à New York
    venv/bin/python reports/paper_auction_probe.py sell-open            # après 19 h ou avant 9 h 28 à New York
    venv/bin/python reports/paper_auction_probe.py report

L'adresse du compte fictif est écrite en dur : une clé de compte réel y est refusée.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

PAPER_URL = "https://paper-api.alpaca.markets"
DATA_URL = "https://data.alpaca.markets"
PREFIX = "nightprobe"
LOG = ROOT / "reports" / "lab_2026-11" / "night" / "paper_probe_log.jsonl"
ORDER_FIELDS = ("id", "client_order_id", "symbol", "side", "qty", "type", "time_in_force", "status", "submitted_at",
                "filled_at", "filled_qty", "filled_avg_price", "canceled_at", "expired_at", "failed_at")


def _headers():
    return {"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}


def _call(method, url, **kwargs):
    resp = requests.request(method, url, headers=_headers(), timeout=60, **kwargs)
    try:
        body = resp.json()
    except ValueError:
        body = {"text": resp.text[:300]}
    return resp.status_code, body


def _log(event, payload):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as handle:
        handle.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "event": event, **payload}) + "\n")


def _short(order):
    return {k: order.get(k) for k in ORDER_FIELDS}


def status():
    code, account = _call("GET", f"{PAPER_URL}/v2/account")
    if code != 200:
        print("compte inaccessible :", code, account.get("message"))
        return 1
    keep = ("status", "currency", "equity", "cash", "buying_power", "multiplier", "pattern_day_trader",
            "daytrade_count", "trading_blocked", "account_blocked")
    print("compte :", {k: account.get(k) for k in keep})
    _, clock = _call("GET", f"{PAPER_URL}/v2/clock")
    print("horloge :", {k: clock.get(k) for k in ("timestamp", "is_open", "next_open", "next_close")})
    _, positions = _call("GET", f"{PAPER_URL}/v2/positions")
    print("positions :", [(p["symbol"], p["qty"], p["avg_entry_price"]) for p in positions])
    _, orders = _call("GET", f"{PAPER_URL}/v2/orders", params={"status": "open", "limit": 100})
    print("ordres ouverts :", [(o["symbol"], o["side"], o["qty"], o["time_in_force"], o["status"]) for o in orders])
    return 0


def submit(symbol, side, time_in_force):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    order = {"symbol": symbol, "qty": "1", "side": side, "type": "market", "time_in_force": time_in_force,
             "client_order_id": f"{PREFIX}-{time_in_force}-{symbol}-{stamp}"}
    code, body = _call("POST", f"{PAPER_URL}/v2/orders", json=order)
    result = _short(body) if code in (200, 201) else {"message": body.get("message"), "code": body.get("code")}
    _log(f"submit_{side}_{time_in_force}", {"symbol": symbol, "http": code, "response": result})
    print(symbol, side, time_in_force, "->", code, result)
    return code in (200, 201)


def probe_orders():
    _, orders = _call("GET", f"{PAPER_URL}/v2/orders", params={"status": "all", "limit": 500, "direction": "asc"})
    return [o for o in orders if str(o.get("client_order_id", "")).startswith(PREFIX)]


def sell_open():
    """Revend à l'enchère d'ouverture chaque action achetée par la sonde et encore détenue."""
    _, positions = _call("GET", f"{PAPER_URL}/v2/positions")
    held = {p["symbol"]: float(p["qty"]) for p in positions}
    bought = sorted({o["symbol"] for o in probe_orders() if o["side"] == "buy" and o["status"] == "filled"})
    pending = {o["symbol"] for o in probe_orders() if o["side"] == "sell" and o["status"] in ("new", "accepted")}
    for symbol in bought:
        if held.get(symbol, 0) >= 1 and symbol not in pending:
            submit(symbol, "sell", "opg")
        else:
            print(symbol, ": rien à revendre ou vente déjà en attente")


def official_prices(symbol, day):
    """Ouverture et clôture officielles de la barre quotidienne brute, pour comparer aux exécutions."""
    code, body = _call("GET", f"{DATA_URL}/v2/stocks/{symbol}/bars",
                       params={"timeframe": "1Day", "start": day, "end": day, "adjustment": "raw", "feed": "sip"})
    bars = body.get("bars") or []
    return (bars[0]["o"], bars[0]["c"]) if code == 200 and bars else (None, None)


def report():
    for order in probe_orders():
        row = _short(order)
        line = {k: row[k] for k in ("symbol", "side", "time_in_force", "status", "filled_avg_price", "filled_at")}
        if row["filled_at"]:
            day_open, day_close = official_prices(row["symbol"], row["filled_at"][:10])
            line["officiel_ouverture"], line["officiel_cloture"] = day_open, day_close
        _log("report", line)
        print(line)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command == "status":
        sys.exit(status())
    elif command == "buy-close":
        for name in sys.argv[2:]:
            submit(name.upper(), "buy", "cls")
    elif command == "sell-open":
        sell_open()
    elif command == "report":
        report()
    else:
        sys.exit(f"commande inconnue : {command}")
