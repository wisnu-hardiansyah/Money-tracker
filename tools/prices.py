"""Fetches closing prices for a broad list of Indonesian stocks into prices.json.
Public market data only. Nothing here says which stocks anyone holds."""
import json, sys, time, urllib.request, datetime, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
tickers = (root / "tools" / "tickers.txt").read_text().split()
WIB = datetime.timezone(datetime.timedelta(hours=7))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept": "application/json"}

def quote(sym):
    for host in ("query1", "query2"):
        url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}.JK?range=5d&interval=1d"
        for wait in (0, 3, 8):
            time.sleep(wait)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                    meta = json.load(r)["chart"]["result"][0]["meta"]
                price, ts = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
                if price and price > 0 and ts:
                    return [round(float(price), 2), datetime.datetime.fromtimestamp(ts, WIB).strftime("%Y-%m-%d")]
                return None
            except Exception as e:
                err = e
    print("failed", sym, repr(err)[:120], file=sys.stderr)
    return None

out = {}
for t in tickers:
    q = quote(t)
    if q:
        out[t] = q
    time.sleep(0.4)
print(f"{len(out)} of {len(tickers)} prices fetched")
if len(out) < 10:
    sys.exit("Too few prices came back, keeping the old file.")
dest = root / "prices.json"
old = {}
try:
    old = json.loads(dest.read_text()).get("p", {})
except Exception:
    pass
old.update(out)
dest.write_text(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "src": "Yahoo Finance", "p": dict(sorted(old.items()))}, separators=(",", ":")) + "\n")
