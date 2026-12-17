"""Fetches closing prices for a broad list of stocks and funds into prices.json.
Public market data only. Nothing here says which of them anyone holds.
Plain codes are Indonesian stocks, priced in rupiah. CODE=YAHOO entries are London funds, converted to pounds."""
import json, sys, time, urllib.request, datetime, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
tickers = (root / "tools" / "tickers.txt").read_text().split()
WIB = datetime.timezone(datetime.timedelta(hours=7))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept": "application/json"}

def meta(ysym):
    err = None
    for host, wait in (("query1", 0), ("query2", 2)):
        time.sleep(wait)
        try:
            url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{ysym}?range=5d&interval=1d"
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
                m = json.load(r)["chart"]["result"][0]["meta"]
            if m.get("regularMarketPrice") and m.get("regularMarketTime"):
                return m
            return None
        except Exception as e:
            err = e
    print("failed", ysym, repr(err)[:160], file=sys.stderr)
    return None

out, tried, usd = {}, 0, None
for t in tickers:
    code, _, ysym = t.partition("=")
    m = meta(ysym or code + ".JK")
    tried += 1
    if m:
        price, day = float(m["regularMarketPrice"]), datetime.datetime.fromtimestamp(m["regularMarketTime"], WIB).strftime("%Y-%m-%d")
        if ysym:
            cur = m.get("currency")
            if cur == "GBp":
                price /= 100
            elif cur == "USD":
                if usd is None:
                    fx = meta("GBPUSD=X")
                    usd = float(fx["regularMarketPrice"]) if fx else 0
                if not usd:
                    continue
                price /= usd
            elif cur != "GBP":
                continue
            out[code] = [round(price, 4), day]
        else:
            out[code] = [round(price, 2), day]
    if tried == 8 and not out:
        sys.exit("The first eight requests all failed, so the price source is not answering. Keeping the old file.")
    time.sleep(0.3)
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
