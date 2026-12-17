"""Fetches closing prices for a broad list of stocks and funds into prices.json.
Public market data only. Nothing here says which of them anyone holds.
Plain codes are Indonesian stocks, priced in rupiah. CODE=LON entries are London funds, converted to pounds."""
import json, re, sys, time, urllib.request, datetime, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
items = [t.partition("=")[::2] for t in (root / "tools" / "tickers.txt").read_text().split()]
WIB = datetime.timezone(datetime.timedelta(hours=7))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept-Language": "en-GB,en;q=0.9"}
out, src = {}, {}

def to_gbp(price, cur, usd):
    if cur in ("GBp", "GBX"):
        return price / 100
    if cur == "GBP":
        return price
    if cur == "USD" and usd:
        return price / usd
    return None

def from_yahoo():
    try:
        import yfinance as yf
    except Exception as e:
        print("yfinance not available", repr(e)[:100]); return
    syms = {(c + ".L" if x else c + ".JK"): (c, x) for c, x in items}
    try:
        df = yf.download(list(syms) + ["GBPUSD=X"], period="5d", interval="1d", auto_adjust=False, progress=False, threads=False, group_by="ticker")
    except Exception as e:
        print("yahoo batch failed", repr(e)[:200]); return
    def last(s):
        try:
            col = df[s]["Close"].dropna()
            return (float(col.iloc[-1]), col.index[-1].strftime("%Y-%m-%d")) if len(col) else None
        except Exception:
            return None
    fx = last("GBPUSD=X"); usd = fx[0] if fx else 0
    for s, (c, x) in syms.items():
        q = last(s)
        if not q or not q[0] > 0:
            continue
        if x:
            try:
                cur = yf.Ticker(s).fast_info["currency"]
            except Exception:
                continue
            p = to_gbp(q[0], cur, usd)
            if p:
                out[c] = [round(p, 4), q[1]]; src[c] = "yahoo"
        else:
            out[c] = [round(q[0], 2), q[1]]; src[c] = "yahoo"

def google(path):
    with urllib.request.urlopen(urllib.request.Request("https://www.google.com/finance/quote/" + path + "?hl=en", headers=UA), timeout=15) as r:
        html = r.read().decode("utf-8", "replace")
    p = re.search(r'data-last-price="([0-9.]+)"', html); c = re.search(r'data-currency-code="([A-Za-z]+)"', html); t = re.search(r'data-last-normal-market-timestamp="(\d+)"', html)
    if not p:
        return None
    day = datetime.datetime.fromtimestamp(int(t.group(1)), WIB).strftime("%Y-%m-%d") if t else datetime.datetime.now(WIB).strftime("%Y-%m-%d")
    return float(p.group(1)), (c.group(1) if c else ""), day

def from_google():
    usd, fails, tried = None, 0, 0
    for c, x in items:
        if c in out:
            continue
        tried += 1
        try:
            q = google(c + (":LON" if x else ":IDX"))
        except Exception as e:
            q = None; print("google failed", c, repr(e)[:100], file=sys.stderr)
        if q and q[0] > 0:
            if x:
                if q[1] == "USD" and usd is None:
                    try:
                        usd = google("GBP-USD")[0]
                    except Exception:
                        usd = 0
                p = to_gbp(q[0], q[1], usd)
                if p:
                    out[c] = [round(p, 4), q[2]]; src[c] = "google"
            else:
                out[c] = [round(q[0], 2), q[2]]; src[c] = "google"
        else:
            fails += 1
        if tried == 8 and fails == 8:
            print("google is not answering either"); return
        time.sleep(0.5)

from_yahoo()
print(len(out), "prices from yahoo")
from_google()
print(f"{len(out)} of {len(items)} prices in total; from google: {sum(1 for v in src.values() if v == 'google')}")
print("sample", {k: out.get(k) for k in ("BBCA", "TLKM", "JELI", "VWRA", "SGLN", "IBTA")})
if len(out) < 10:
    sys.exit("Too few prices came back, keeping the old file.")
dest = root / "prices.json"
old = {}
try:
    old = json.loads(dest.read_text()).get("p", {})
except Exception:
    pass
old.update(out)
dest.write_text(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "p": dict(sorted(old.items()))}, separators=(",", ":")) + "\n")
