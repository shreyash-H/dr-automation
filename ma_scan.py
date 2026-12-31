#!/usr/bin/env python3
"""MA Crossover (20/50 DMA) paper-trading scan for Dr's midcap basket.
Paper trading / education only. No real orders, not financial advice.
Data: Yahoo Finance chart API (daily closes, .NS symbols). Stdlib only.
"""
import json, sys, urllib.request
from datetime import datetime, timezone, timedelta

BASKET = [
    ("Aurobindo Pharma", "AUROPHARMA.NS"), ("Lupin", "LUPIN.NS"),
    ("Biocon", "BIOCON.NS"), ("Mphasis", "MPHASIS.NS"),
    ("Coforge", "COFORGE.NS"), ("IRCTC", "IRCTC.NS"),
    ("Indian Hotels", "INDHOTEL.NS"), ("SRF", "SRF.NS"),
    ("PI Industries", "PIIND.NS"), ("MRF", "MRF.NS"),
]
IST = timezone(timedelta(hours=5, minutes=30))

def fetch(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1y&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    res = data["chart"]["result"][0]
    ts, closes = res["timestamp"], res["indicators"]["quote"][0]["close"]
    rows = [(datetime.fromtimestamp(t, IST).date(), c) for t, c in zip(ts, closes) if c]
    return rows

def sma(vals, n, i):
    return sum(vals[i - n + 1:i + 1]) / n if i >= n - 1 else None

def analyse(rows):
    dates = [d for d, _ in rows]; closes = [c for _, c in rows]
    i = len(closes) - 1
    ma20, ma50 = sma(closes, 20, i), sma(closes, 50, i)
    p20, p50 = sma(closes, 20, i - 1), sma(closes, 50, i - 1)
    fresh_up = p20 <= p50 and ma20 > ma50
    fresh_down = p20 >= p50 and ma20 < ma50
    last_up = None
    for j in range(50, len(closes)):
        if sma(closes, 20, j - 1) <= sma(closes, 50, j - 1) and sma(closes, 20, j) > sma(closes, 50, j):
            last_up = dates[j]
    return dict(date=dates[i], close=closes[i], ma20=ma20, ma50=ma50,
                above=ma20 > ma50, fresh_up=fresh_up, fresh_down=fresh_down, last_up=last_up)

def main():
    lines, signals, errors = [], [], []
    scan_date = None
    for name, sym in BASKET:
        try:
            a = analyse(fetch(sym)); scan_date = a["date"]
            flag = " **FRESH CROSS-UP**" if a["fresh_up"] else (" **FRESH CROSS-DOWN**" if a["fresh_down"] else "")
            if flag: signals.append(f"{name}:{flag} close {a['close']:.2f}")
            lines.append(f"| {name} | {a['close']:.2f} | {'Above' if a['above'] else 'Below'} | {a['last_up'] or '-'} |{flag}")
        except Exception as e:
            errors.append(f"{name}: {e}")
    out = [f"# MA Crossover scan — {scan_date} close", "",
           "| Stock | Close | MA20 vs MA50 | Last cross-up |", "|---|---|---|---|",
           *lines, "",
           ("SIGNALS: " + "; ".join(signals)) if signals else "No fresh crossover — no paper position.",
           "", "Paper trading only. Education only, not financial advice."]
    if errors: out += ["", "Errors: " + "; ".join(errors)]
    text = "\n".join(out)
    print(text)
    with open("reports/latest_scan.md", "w") as f: f.write(text + "\n")
    return 0 if not errors else 1

if __name__ == "__main__":
    sys.exit(main())
