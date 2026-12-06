"""Superinvestoren: Mail, sobald einer eine neue 13F-Meldung abgibt (neu gekauft, aufgestockt, reduziert, verkauft).

13F = Pflichtmeldung der US-Börsenaufsicht für Fonds ab 100 Mio. $: alle US-Aktien zum Quartalsende,
spätestens 45 Tage danach. Also eine Ideenquelle, kein Echtzeit-Signal (Backtest: Kopieren schlägt den
Markt nicht zuverlässig).
"""
import json

import pandas as pd
from lxml import etree

from tracker import http

MANAGERS = {
    1067983: "Warren Buffett (Berkshire)",
    1562087: "Peter Thiel (Thiel Macro)",
    1336528: "Bill Ackman (Pershing Square)",
    1536411: "Stanley Druckenmiller (Duquesne)",
    1656456: "David Tepper (Appaloosa)",
    1709323: "Li Lu (Himalaya)",
    1549575: "Mohnish Pabrai (Dalal Street)",
    1061768: "Seth Klarman (Baupost)",
    1040273: "Dan Loeb (Third Point)",
    1079114: "David Einhorn (Greenlight)",
    1029160: "George Soros (Soros Fund)",
    1569205: "Terry Smith (Fundsmith)",
    1112520: "Chuck Akre (Akre Capital)",
    1096343: "Tom Gayner (Markel)",
    1649339: "Michael Burry (Scion)",
}
CHANGE = 0.25          # ab ±25 % Stückzahl gilt eine Position als aufgestockt / reduziert
TOP = 8                # je Kategorie höchstens so viele Positionen in der Mail


def filings(cik: int) -> list[dict]:
    """Original-13F-Meldungen (ohne Korrekturen), neueste zuerst."""
    raw = http.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    if not raw:
        return []
    rec = json.loads(raw)["filings"]["recent"]
    out = [dict(acc=a, filed=f, period=p) for a, f, p, form in
           zip(rec["accessionNumber"], rec["filingDate"], rec["reportDate"], rec["form"]) if form == "13F-HR"]
    return sorted(out, key=lambda r: r["filed"], reverse=True)


def parse_infotable(xml: bytes) -> list[dict]:
    try:
        root = etree.fromstring(xml)
    except etree.XMLSyntaxError:
        return []
    rows = []
    for it in root.iter():
        if not isinstance(it.tag, str) or etree.QName(it).localname != "infoTable":
            continue
        val = {etree.QName(x).localname: (x.text or "").strip() for x in it.iter() if isinstance(x.tag, str)}
        rows.append(dict(issuer=val.get("nameOfIssuer", ""), cls=val.get("titleOfClass", ""),
                         cusip=val.get("cusip", "").upper(), putcall=val.get("putCall") or "",
                         value=float(val.get("value") or 0), shares=float(val.get("sshPrnamt") or 0)))
    return rows


def holdings(cik: int, acc: str) -> pd.DataFrame:
    """Bestände einer Meldung, je Wertpapier (CUSIP + Put/Call) zusammengefasst."""
    nod = acc.replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{nod}/"
    idx = http.get(base + "index.json", cache="13f", max_age_h=None)
    rows = []
    if idx:
        for item in json.loads(idx)["directory"]["item"]:
            name = item["name"]
            if name.lower().endswith(".xml") and "primary_doc" not in name.lower():
                rows += parse_infotable(http.get(base + name, cache="13f", max_age_h=None) or b"")
    df = pd.DataFrame(rows, columns=["issuer", "cls", "cusip", "putcall", "value", "shares"])
    df = df[(df["value"] > 0) & (df["cusip"].str.len() >= 6)]
    if df.empty:
        return df.assign(weight=pd.Series(dtype=float))
    df = df.groupby(["cusip", "putcall"], as_index=False).agg(
        issuer=("issuer", "first"), cls=("cls", "first"), value=("value", "sum"), shares=("shares", "sum"))
    df["weight"] = df["value"] / df["value"].sum()
    return df.sort_values("value", ascending=False).reset_index(drop=True)


def diff(cur: pd.DataFrame, prev: pd.DataFrame) -> dict:
    """Vergleicht zwei Meldungen: neu, aufgestockt, reduziert, verkauft."""
    key = ["cusip", "putcall"]
    m = cur.merge(prev[key + ["shares", "weight"]], on=key, how="outer", suffixes=("", "_prev"), indicator=True)
    m["chg"] = m["shares"] / m["shares_prev"] - 1
    pick = lambda d, col: d.sort_values(col, ascending=False).head(TOP).to_dict("records")
    sold = m[m["_merge"] == "right_only"].copy()
    if len(sold):  # Name aus der Vormeldung übernehmen
        sold = sold.drop(columns=["issuer", "cls"]).merge(prev[key + ["issuer", "cls"]], on=key)
    return {
        "new": pick(m[m["_merge"] == "left_only"], "weight"),
        "up": pick(m[(m["_merge"] == "both") & (m["chg"] >= CHANGE)], "weight"),
        "down": pick(m[(m["_merge"] == "both") & (m["chg"] <= -CHANGE)], "weight"),
        "sold": pick(sold, "weight_prev"),
        "top": cur.head(5).to_dict("records"),
        "total": float(cur["value"].sum()),
        "n": len(cur),
        "empty": cur.empty,
    }


def check(meta: dict, log=print) -> list[dict]:
    """Neue Meldungen seit dem letzten Lauf. Beim allerersten Lauf je Investor nur merken, nichts melden."""
    seen = meta.setdefault("13f", {})
    reports = []
    for cik, name in MANAGERS.items():
        try:
            fl = filings(cik)
        except Exception as ex:  # SEC kurz nicht erreichbar: nächster Lauf
            log(f"  13F {name}: {ex}")
            continue
        if not fl:
            continue
        latest = fl[0]
        last_acc = seen.get(str(cik))
        if last_acc == latest["acc"]:
            continue
        seen[str(cik)] = latest["acc"]
        if last_acc is None or len(fl) < 2:
            continue
        try:
            cur, prev = holdings(cik, latest["acc"]), holdings(cik, fl[1]["acc"])
        except Exception as ex:
            log(f"  13F {name}: {ex}")
            continue
        reports.append(dict(name=name, cik=cik, period=latest["period"], filed=latest["filed"],
                            prev_period=fl[1]["period"], **diff(cur, prev)))
    return reports
