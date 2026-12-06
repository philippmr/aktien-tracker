"""HTML-Newsletter für die tägliche Mail.

Mail-HTML ist eigen: nur Tabellen-Layout und Inline-Styles, damit es in Gmail, Apple Mail und
Outlook gleich aussieht. Dunkelmodus über einen <style>-Block (Apple Mail, iOS, viele Android-Clients).
"""
import datetime as dt
import html

import pandas as pd

BRAND = "Capitol Radar"
TAGLINE = "Was Washington kauft – bewertet und gefiltert"

# Farbpalette
INK, MUTED, LINE, BG, CARD = "#0f172a", "#64748b", "#e2e8f0", "#f1f5f9", "#ffffff"
NAVY, NAVY2, GOLD = "#0b1f44", "#1d3d7a", "#f5b301"
GOOD, MID, LOW = "#16a34a", "#d97706", "#94a3b8"
FONT = "font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica Neue,Arial,sans-serif"

STYLE = """
<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<style>
  @media (prefers-color-scheme: dark) {
    .page { background:#0b0f17 !important; }
    .card { background:#151b27 !important; border-color:#263042 !important; }
    .ink { color:#e5e9f0 !important; } .mut { color:#94a3b8 !important; }
    .line { border-color:#263042 !important; } .tile { background:#151b27 !important; border-color:#263042 !important; }
    .track { background:#263042 !important; } .chip { background:#1e2636 !important; color:#cbd5e1 !important; }
  }
  @media (max-width:480px) { .h1 { font-size:24px !important; } .big { font-size:30px !important; } }
</style>"""

e = html.escape


def _score_color(s):
    return GOOD if s >= 60 else MID if s >= 45 else LOW


def _money(v):
    if v >= 1e6:
        return f"{v / 1e6:.1f}".rstrip("0").rstrip(".") + " Mio $"
    return f"{v / 1e3:.0f} Tsd $"


def _span(lo, hi):
    lo = 0 if lo is None or pd.isna(lo) else lo
    hi = lo if hi is None or pd.isna(hi) else hi
    if not lo:
        return "–"
    if hi > 5e7 and lo > 5e7:
        return "über 50 Mio $"
    a, b = _money(lo), _money(hi)
    if a.split()[-2:] == b.split()[-2:]:  # gleiche Einheit -> "1–15 Tsd $"
        return f"{a.split()[0]}–{b}"
    return f"{a} – {b}"


def _bar(score, width="100%"):
    """Score-Balken in Prozent-Breite, damit er auf schmalen Handys nicht überläuft."""
    pct = max(3, min(100, int(score)))
    return (f"<table role='presentation' cellspacing='0' cellpadding='0' width='{width}' style='width:{width};max-width:100%'><tr>"
            f"<td width='{pct}%' height='6' bgcolor='{_score_color(score)}' style='border-radius:3px;font-size:0;line-height:0'>&nbsp;</td>"
            f"<td class='track' width='{100 - pct}%' height='6' bgcolor='{LINE}' style='font-size:0;line-height:0'>&nbsp;</td>"
            f"</tr></table>")


def _chip(text):
    return (f"<span class='chip' style='display:inline-block;background:{BG};color:#334155;border-radius:999px;"
            f"padding:3px 9px;font-size:12px;margin:0 4px 4px 0'>{text}</span>")


def _section(title, kicker=""):
    k = f"<div class='mut' style='font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:{MUTED};font-weight:700'>{kicker}</div>" if kicker else ""
    return (f"<tr><td style='padding:28px 24px 10px'>{k}"
            f"<div class='ink' style='font-size:19px;font-weight:800;color:{INK};margin-top:2px'>{title}</div></td></tr>")


def _shell(rows: list[str]) -> str:
    return (f"{STYLE}<div class='page' style='background:{BG};padding:14px 0;margin:0;{FONT}'>"
            f"<table role='presentation' align='center' width='100%' cellspacing='0' cellpadding='0' "
            f"class='card' style='max-width:600px;margin:0 auto;background:{CARD};border-radius:16px;"
            f"border:1px solid {LINE}'>{''.join(rows)}</table></div>")


def _header(title: str, sub: str, dashboard_url=None) -> str:
    btn = (f"<div style='margin-top:16px'><a href='{e(dashboard_url)}' style='display:inline-block;background:{GOLD};"
           f"color:{NAVY};font-weight:800;font-size:14px;text-decoration:none;padding:10px 16px;border-radius:10px'>"
           f"Dashboard öffnen →</a></div>") if dashboard_url else ""
    return (f"<tr><td bgcolor='{NAVY}' style='background:{NAVY};background-image:linear-gradient(135deg,{NAVY} 0%,{NAVY2} 100%);"
            f"padding:26px 24px 24px;border-radius:16px 16px 0 0'>"
            f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0'><tr>"
            f"<td style='font-size:13px;font-weight:800;letter-spacing:2px;color:{GOLD}'>★ {BRAND.upper()}</td>"
            f"<td align='right' style='font-size:12px;color:#c7d2fe'>{dt.date.today():%d.%m.%Y}</td></tr></table>"
            f"<div class='h1' style='font-size:28px;line-height:1.2;font-weight:800;color:#ffffff;margin-top:14px'>{title}</div>"
            f"<div style='font-size:14px;line-height:1.5;color:#c7d2fe;margin-top:6px'>{sub}</div>{btn}</td></tr>")


def _watch_block(watch_sells: pd.DataFrame, watch_buys: pd.DataFrame) -> str:
    """Hinweis-Box für Aktien aus deiner Watchlist (Secret WATCHLIST)."""
    items = []
    for t, g in watch_sells.groupby("ticker"):
        who = ", ".join(e(p) for p in dict.fromkeys(g["person"]))
        items.append(f"<li><b>{e(t)}</b>: <span style='color:#b91c1c'>Verkauf</span> durch {who} "
                     f"({_span(g['amount_low'].sum(), g['amount_high'].fillna(g['amount_low']).sum())})</li>")
    for t, g in watch_buys.groupby("ticker"):
        who = ", ".join(e(p) for p in dict.fromkeys(g["person"]))
        items.append(f"<li><b>{e(t)}</b>: <span style='color:{GOOD}'>Kauf</span> durch {who}</li>")
    if not items:
        return ""
    return (f"<tr><td style='padding:18px 24px 0'><div style='background:#fff7ed;border:1px solid #fdba74;border-radius:14px;"
            f"padding:12px 16px'><div style='font-size:13px;font-weight:800;color:#9a3412'>⚠ Deine Watchlist</div>"
            f"<ul style='margin:6px 0 0;padding-left:18px;font-size:14px;line-height:1.5;color:#431407'>{''.join(items)}</ul>"
            f"</div></td></tr>")


FLAGS = {"us": "🇺🇸", "de": "🇩🇪", "fr": "🇫🇷", "nl": "🇳🇱", "es": "🇪🇸", "it": "🇮🇹", "be": "🇧🇪", "fi": "🇫🇮",
         "ch": "🇨🇭", "se": "🇸🇪", "dk": "🇩🇰", "no": "🇳🇴", "gb": "🇬🇧", "at": "🇦🇹"}


def _chances_block(chances: list[dict]) -> str:
    """Neue Chancen aus dem Screener als Karten."""
    if not chances:
        return ""
    cards = []
    for c in chances:
        sc = float(c["score"])
        facts = []
        if c.get("dd52") is not None:
            facts.append(f"{c['dd52'] * 100:+.0f} % vs. 52W-Hoch")
        if c.get("rev_growth") is not None:
            facts.append(f"Umsatz {c['rev_growth'] * 100:+.0f} %")
        if c.get("forward_pe"):
            facts.append(f"KGV {c['forward_pe']:.0f}")
        why = " · ".join(e(x) for x in (c.get("reasons") or [])[:2])
        note = "" if c.get("backtested") else " · Europa: nicht im Backtest"
        cards.append(
            f"<tr><td class='line' style='padding:14px 0;border-bottom:1px solid {LINE}'>"
            f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0'><tr><td valign='top'>"
            f"<span class='ink' style='font-size:17px;font-weight:800;color:{INK}'>{e(c['ticker'])}</span> "
            f"{FLAGS.get(c.get('region'), '')} <span class='mut' style='font-size:13px;color:{MUTED}'>{e(str(c.get('name', ''))[:30])}</span>"
            f"<div style='margin-top:4px'><span style='display:inline-block;background:{NAVY};color:#ffffff;border-radius:999px;"
            f"padding:2px 9px;font-size:11px;font-weight:700'>{e(c['strategy_label'])}</span>"
            f"<span class='mut' style='font-size:11px;color:{MUTED}'>&nbsp; {e(c.get('horizon', ''))}{note}</span></div></td>"
            f"<td align='right' valign='top' style='font-size:20px;font-weight:900;color:{_score_color(sc)};white-space:nowrap'>{sc:.0f}</td>"
            f"</tr></table>"
            f"<div class='mut' style='font-size:13px;line-height:1.45;color:{MUTED};margin-top:6px'>{why}</div>"
            f"<div class='mut' style='font-size:12px;color:{MUTED};margin-top:3px'>{' · '.join(facts)}</div></td></tr>")
    return (_section("Neue Chancen", "Screener USA + Europa")
            + f"<tr><td style='padding:0 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0'>"
            + "".join(cards) + "</table></td></tr>")


def build(buys: pd.DataFrame, sells: pd.DataFrame, info, strong_t: list[str], dashboard_url=None,
          watch_sells=None, watch_buys=None, chances=None) -> tuple[str, str]:
    """buys: neue Käufe (mit Spalte _score); info(ticker) -> Ranking-Zeile als dict."""
    today = dt.date.today()
    empty = pd.DataFrame(columns=["ticker", "person", "amount_low", "amount_high"])
    watch_sells = empty if watch_sells is None else watch_sells
    watch_buys = empty if watch_buys is None else watch_buys
    chances = chances or []
    if buys.empty:  # keine neuen Politiker-Käufe: nur Chancen und/oder Watchlist-Warnung
        n = len(chances)
        title = f"{n} neue Chancen" if n else "Verkauf in deiner Watchlist"
        sub = ("Der Screener hat heute neue Einstiegs-Chancen in den USA und Europa gefunden."
               if n else "Politiker haben Aktien verkauft, die du beobachtest.")
        rows = [_header(title, sub, dashboard_url), _watch_block(watch_sells, watch_buys), _chances_block(chances),
                "<tr><td style='padding:20px 24px'></td></tr>"]
        subject = f"{BRAND} · {n} neue Chancen" + (f" · Top: {chances[0]['ticker']}" if n else "")
        if len(watch_sells):
            subject = f"⚠ {subject} · Watchlist: Verkauf {', '.join(dict.fromkeys(watch_sells['ticker']))}"
        return subject, _shell(rows)
    tickers = list(dict.fromkeys(buys["ticker"]))
    top = tickers[0]
    ti = info(top)
    n_people = buys["person"].nunique()
    gov = buys.loc[buys["source"] == "Exekutive", "person"].nunique()
    vol_lo = buys["amount_low"].fillna(0).sum()
    vol_hi = buys["amount_high"].fillna(buys["amount_low"]).fillna(0).sum()

    rows = []

    # ---------------------------------------------------------------- Kopf
    rows.append(_header(
        f"{len(buys)} neue Käufe aus Washington",
        f"{n_people} Politiker haben {len(tickers)} Aktien gekauft"
        f"{f' – darunter {gov} Regierungsmitglied' + ('er' if gov > 1 else '') if gov else ''}. "
        f"Top-Signal heute: <b style='color:#ffffff'>{e(top)}</b>.", dashboard_url))

    # ---------------------------------------------------------------- 4 Kacheln
    def tile(label, value, sub, color=INK):
        return (f"<td class='tile' width='50%' valign='top' style='background:{CARD};border:1px solid {LINE};"
                f"border-radius:14px;padding:14px 16px'>"
                f"<div class='mut' style='font-size:11px;letter-spacing:1px;text-transform:uppercase;color:{MUTED};font-weight:700'>{label}</div>"
                f"<div class='big ink' style='font-size:34px;line-height:1.15;font-weight:800;color:{color};margin-top:4px'>{value}</div>"
                f"<div class='mut' style='font-size:12px;color:{MUTED};margin-top:2px'>{sub}</div></td>")

    vol_big = (f"{vol_hi / 1e6:.1f}".replace(".", ",") + " Mio") if vol_hi >= 1e6 else f"{vol_hi / 1e3:.0f} Tsd"
    t = [tile("Neue Käufe", len(buys), f"in {len(tickers)} Aktien"),
         tile("Starke Signale", len(strong_t), e(" · ".join(strong_t[:3])) or "heute keine", GOLD if strong_t else INK),
         tile("Käufer", n_people, f"davon {gov} Regierung" if gov else "Kongress"),
         tile("Volumen", vol_big, f"$ maximal · Spanne {_span(vol_lo, vol_hi)}")]
    gap = "<td width='10' style='width:10px;font-size:0'>&nbsp;</td>"
    rows.append(
        f"<tr><td style='padding:18px 24px 0'><table role='presentation' width='100%' cellspacing='0' cellpadding='0'>"
        f"<tr>{t[0]}{gap}{t[1]}</tr><tr><td colspan='3' height='10' style='font-size:0;line-height:10px'>&nbsp;</td></tr>"
        f"<tr>{t[2]}{gap}{t[3]}</tr></table></td></tr>")

    rows.append(_watch_block(watch_sells, watch_buys))
    rows.append(_chances_block(chances))

    # ---------------------------------------------------------------- Top-Signal des Tages
    if ti:
        tb = buys[buys["ticker"] == top]
        buyers = ", ".join(dict.fromkeys(tb["person"]))
        reasons = "".join(
            f"<tr><td valign='top' style='color:{GOLD};font-size:14px;padding:3px 8px 3px 0'>●</td>"
            f"<td class='ink' style='font-size:14px;line-height:1.45;color:{INK};padding:3px 0'>{e(x)}</td></tr>"
            for x in (ti.get("reasons") or [])[:4])
        ins_txt = f"{ti.get('trade_score', ti['insider_score']):.0f}"
        fun_txt = f"{ti.get('hold_score', ti['fundamental_score']):.0f}"
        perf = ti.get("perf_since_first_buy")
        perf_txt = "–" if perf is None or pd.isna(perf) else f"{perf * 100:+.1f} %"

        def kpi(label, val):
            return (f"<td width='25%' valign='top' style='padding:10px 4px 0'>"
                    f"<div class='mut' style='font-size:11px;color:{MUTED}'>{label}</div>"
                    f"<div class='ink' style='font-size:16px;font-weight:700;color:{INK}'>{val}</div></td>")

        rows.append(_section("Top-Signal des Tages", "Im Fokus"))
        rows.append(
            f"<tr><td style='padding:0 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0' "
            f"class='card' style='background:{CARD};border:1px solid {LINE};border-radius:16px'>"
            f"<tr><td style='padding:18px 18px 16px'>"
            f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0'><tr>"
            f"<td valign='top'><div style='font-size:30px;font-weight:900;color:{NAVY2};letter-spacing:-0.5px' class='ink'>{e(top)}</div>"
            f"<div class='mut' style='font-size:14px;color:{MUTED}'>{e(str(ti.get('name', '')))}"
            f"{' · ' + e(str(ti.get('sector'))) if isinstance(ti.get('sector'), str) else ''}</div></td>"
            f"<td align='right' valign='top'><div style='font-size:34px;font-weight:900;color:{_score_color(ti['score'])}'>"
            f"{ti['score']:.0f}</div><div class='mut' style='font-size:11px;color:{MUTED}'>SCORE / 100</div></td>"
            f"</tr></table>"
            f"<div style='margin:10px 0 12px'>{_bar(ti['score'])}</div>"
            f"<table role='presentation' cellspacing='0' cellpadding='0'>{reasons}</table>"
            f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0' class='line' "
            f"style='border-top:1px solid {LINE};margin-top:12px'><tr>"
            f"{kpi('Trade (30 T)', ins_txt)}{kpi('Halten (1 J)', fun_txt)}"
            f"{kpi('Käufer', ti.get('n_buyers', '–'))}{kpi('Seit Kauf', perf_txt)}</tr></table>"
            f"<div class='mut' style='font-size:12px;color:{MUTED};margin-top:12px'>Neu gekauft von: {e(buyers)}</div>"
            f"</td></tr></table></td></tr>")

    # ---------------------------------------------------------------- Starke Signale
    others = [x for x in strong_t if x != top][:6]
    if others:
        rows.append(_section("Weitere starke Signale", "Watchlist"))
        items = []
        for x in others:
            i = info(x)
            why = " · ".join(e(r) for r in (i.get("reasons") or [])[:2])
            items.append(
                f"<tr><td class='line' style='padding:14px 0;border-bottom:1px solid {LINE}'>"
                f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0'><tr>"
                f"<td valign='top'><span class='ink' style='font-size:17px;font-weight:800;color:{INK}'>{e(x)}</span>"
                f"<span class='mut' style='font-size:13px;color:{MUTED}'>&nbsp; {e(str(i.get('name', ''))[:30])}</span></td>"
                f"<td align='right' valign='top' style='font-size:17px;font-weight:800;color:{_score_color(i.get('score', 0))};white-space:nowrap'>"
                f"{i.get('score', 0):.0f}</td></tr></table>"
                f"<div style='margin:6px 0 6px'>{_bar(i.get('score', 0), '60%')}</div>"
                f"<div class='mut' style='font-size:13px;line-height:1.45;color:{MUTED}'>{why}</div></td></tr>")
        rows.append(f"<tr><td style='padding:0 24px'><table role='presentation' width='100%' cellspacing='0' "
                    f"cellpadding='0'>{''.join(items)}</table></td></tr>")

    # ---------------------------------------------------------------- Alle Käufe (je Aktie gruppiert)
    rows.append(_section("Alle neuen Käufe", f"{len(tickers)} Aktien"))
    th = f"class='mut line' style='font-size:11px;color:{MUTED};font-weight:700;text-align:left;padding:0 6px 8px 0;border-bottom:1px solid {LINE}'"
    lines = []
    for x in tickers[:60]:
        g = buys[buys["ticker"] == x]
        i = info(x)
        sc = i.get("score")
        people = []
        for p, pg in g.groupby("person", sort=False):
            label = e(p)
            if (pg["source"] == "Exekutive").any():
                label += f" <span class='mut' style='color:{MUTED}'>({e(str(pg['role'].iloc[0]).split(',')[0])})</span>"
            if (pg["asset_type"] == "OP").any():
                label += " <b style='color:#b45309'>Call</b>"
            people.append(label)
        lo = g["amount_low"].fillna(0).sum()
        hi = g["amount_high"].fillna(g["amount_low"]).fillna(0).sum()
        score_html = (f"<span style='display:inline-block;min-width:26px;text-align:center;border-radius:6px;padding:1px 5px;"
                      f"font-size:12px;font-weight:800;color:#ffffff;background:{_score_color(sc)}'>{sc:.0f}</span>"
                      if sc is not None and not pd.isna(sc) else f"<span class='mut' style='color:{MUTED};font-size:12px'>–</span>")
        td = f"class='line' style='padding:10px 6px 10px 0;border-bottom:1px solid {LINE};vertical-align:top"
        lines.append(
            f"<tr><td {td}'><div class='ink' style='font-size:15px;font-weight:800;color:{INK}'>{e(x)}</div>"
            f"<div class='mut' style='font-size:11px;color:{MUTED}'>{e(str(i.get('name') or g['asset'].iloc[0])[:22])}</div></td>"
            f"<td {td};font-size:13px'><span class='ink' style='color:{INK}'>{'<br>'.join(people)}</span>"
            f"<div class='mut' style='font-size:11px;color:{MUTED}'>{g['tx_date'].max():%d.%m.}"
            f"{' · ' + str(len(g)) + ' Trades' if len(g) > 1 else ''}</div></td>"
            f"<td {td};text-align:right;white-space:nowrap'><div class='ink' style='font-size:13px;color:{INK}'>{_span(lo, hi)}</div>"
            f"<div style='margin-top:4px'>{score_html}</div></td></tr>")
    more = (f"<div class='mut' style='font-size:12px;color:{MUTED};padding-top:10px'>… und {len(tickers) - 60} weitere im Dashboard.</div>"
            if len(tickers) > 60 else "")
    rows.append(f"<tr><td style='padding:0 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0'>"
                f"<tr><th {th}>Aktie</th><th {th}>Käufer</th><th {th} align='right' style='text-align:right'>Betrag · Score</th></tr>"
                f"{''.join(lines)}</table>{more}</td></tr>")

    # ---------------------------------------------------------------- Wer kauft?
    top_people = buys.groupby("person").agg(n=("ticker", "nunique"), src=("source", "first"),
                                            role=("role", "first")).sort_values("n", ascending=False).head(5)
    if len(top_people) > 1:
        rows.append(_section("Wer kauft?", "Aktivste Käufer"))
        chips = "".join(_chip(f"<b>{e(p)}</b> · {r.n} {'Aktie' if r.n == 1 else 'Aktien'}") for p, r in top_people.iterrows())
        rows.append(f"<tr><td style='padding:0 24px'>{chips}</td></tr>")

    # ---------------------------------------------------------------- Verkäufe
    sold = sells[sells["ticker"].notna()]["ticker"].value_counts()
    if len(sold):
        rows.append(_section("Verkäufe", f"{len(sells)} Trades"))
        rows.append(f"<tr><td style='padding:0 24px'>"
                    + "".join(_chip(f"<b>{e(t)}</b>{f' ×{n}' if n > 1 else ''}") for t, n in sold.head(24).items())
                    + "</td></tr>")

    # ---------------------------------------------------------------- Fuß
    link = (f"<a href='{e(dashboard_url)}' style='color:{NAVY2};font-weight:700'>Dashboard öffnen →</a><br>"
            if dashboard_url else "<b>Das komplette Dashboard hängt als Datei an.</b><br>")
    rows.append(
        f"<tr><td style='padding:30px 24px 26px'><div class='line' style='border-top:1px solid {LINE};padding-top:16px'>"
        f"<div class='mut' style='font-size:12px;line-height:1.6;color:{MUTED}'>{link}"
        f"Score = der höhere von Trade-Score (kurzfristig, 30 Tage) und Halte-Score (Buy &amp; Hold, 1 Jahr), "
        f"beide aus dem Backtest 2023–2026. Trades werden bis zu 45 Tage verspätet gemeldet; Beträge sind gesetzliche Spannen.<br>"
        f"Quellen: House Clerk, Senate eFD, Office of Government Ethics, Yahoo Finance.<br>"
        f"<b>Keine Anlageberatung.</b></div></div></td></tr>")

    body = _shell(rows)

    subject = f"{BRAND} · {len(chances)} neue Chancen · {len(buys)} Politiker-Käufe" if chances else f"{BRAND} · {len(buys)} neue Käufe"
    subject += f" · Top: {top}" + (f" ({ti['score']:.0f})" if ti else "")
    if len(watch_sells):
        subject = "⚠ " + subject
    return subject, body


def weekly(df: pd.DataFrame, pf: dict | None = None) -> tuple[str, str]:
    """Wochenrückblick: Musterdepot + Entwicklung aller starken Signale seit der ersten Meldung."""
    has_sig = len(df) > 0
    if has_sig:
        df = df.sort_values("excess", ascending=False)
    wins = (df["excess"] > 0).mean() if has_sig else float("nan")
    avg = df["excess"].mean() if has_sig else float("nan")
    rows = [_header("Wochenrückblick", "Musterdepots und die starken Signale der letzten Monate "
                    "– jeweils verglichen mit dem S&amp;P 500 im selben Zeitraum.")]
    for label, d in (pf or {}).items():
        if not d.get("n"):
            continue
        ex = d["excess"]
        rows.append(_section(label, f"{d['n']} Käufe · {d['open']} offen"))
        rows.append(
            f"<tr><td style='padding:0 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0' class='card' "
            f"style='background:{CARD};border:1px solid {LINE};border-radius:14px'><tr>"
            + "".join(f"<td width='33%' style='padding:12px 14px'><div class='mut' style='font-size:11px;color:{MUTED}'>{k}</div>"
                      f"<div class='ink' style='font-size:22px;font-weight:800;color:{c}'>{v}</div></td>"
                      for k, v, c in [("Ø Rendite je Kauf", f"{d['ret'] * 100:+.1f} %", INK),
                                      ("S&amp;P 500", f"{d['spy_ret'] * 100:+.1f} %", INK),
                                      ("Überrendite", f"{ex * 100:+.1f} %", GOOD if ex > 0 else "#b91c1c")])
            + "</tr></table></td></tr>")
    if not has_sig:
        rows.append("<tr><td style='padding:20px 24px'></td></tr>")
        return f"{BRAND} · Wochenrückblick", _shell(rows)

    def tile(label, value, sub, color=INK):
        return (f"<td class='tile' width='50%' valign='top' style='background:{CARD};border:1px solid {LINE};"
                f"border-radius:14px;padding:14px 16px'><div class='mut' style='font-size:11px;letter-spacing:1px;"
                f"text-transform:uppercase;color:{MUTED};font-weight:700'>{label}</div><div class='big ink' "
                f"style='font-size:32px;font-weight:800;color:{color}'>{value}</div>"
                f"<div class='mut' style='font-size:12px;color:{MUTED}'>{sub}</div></td>")
    gap = "<td width='10' style='width:10px'>&nbsp;</td>"
    rows.append(f"<tr><td style='padding:18px 24px 0'><table role='presentation' width='100%' cellspacing='0' cellpadding='0'><tr>"
                f"{tile('Schlagen den Markt', f'{wins:.0%}', f'von {len(df)} Signalen', GOOD if wins >= .5 else MID)}{gap}"
                f"{tile('Ø Überrendite', f'{avg * 100:+.1f} %', 'vs. S&amp;P 500', GOOD if avg > 0 else '#b91c1c')}"
                f"</tr></table></td></tr>")
    rows.append(_section("Alle Signale", "Seit erster Meldung"))
    lines = []
    for _, r in df.head(40).iterrows():
        col = GOOD if r["excess"] > 0 else "#b91c1c"
        lines.append(f"<tr><td class='line' style='padding:9px 6px 9px 0;border-bottom:1px solid {LINE}'>"
                     f"<b class='ink' style='color:{INK}'>{e(str(r['ticker']))}</b><div class='mut' style='font-size:11px;color:{MUTED}'>"
                     f"{pd.Timestamp(r['date']):%d.%m.} · Score {r['score']:.0f}</div></td>"
                     f"<td class='line ink' style='padding:9px 6px;border-bottom:1px solid {LINE};text-align:right;color:{INK}'>{r['ret'] * 100:+.1f} %</td>"
                     f"<td class='line' style='padding:9px 0;border-bottom:1px solid {LINE};text-align:right;font-weight:800;color:{col}'>"
                     f"{r['excess'] * 100:+.1f} %</td></tr>")
    th = f"style='font-size:11px;color:{MUTED};text-align:right;padding-bottom:6px'"
    rows.append(f"<tr><td style='padding:0 24px 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0'>"
                f"<tr><th style='font-size:11px;color:{MUTED};text-align:left;padding-bottom:6px'>Signal</th><th {th}>Rendite</th>"
                f"<th {th}>vs. Markt</th></tr>{''.join(lines)}</table>"
                f"<div class='mut' style='font-size:11px;color:{MUTED};margin-top:12px'>Kurs am Tag der ersten Meldung bis heute. "
                f"Keine Anlageberatung.</div></td></tr>")
    return f"{BRAND} · Wochenrückblick: {wins:.0%} schlagen den Markt", _shell(rows)


def failure(run_url: str) -> str:
    rows = [_header("Der letzte Lauf ist fehlgeschlagen",
                    "Heute kam deshalb möglicherweise keine oder eine unvollständige Mail."),
            f"<tr><td style='padding:20px 24px 26px;font-size:14px;line-height:1.6' class='ink'>"
            f"Häufigste Ursachen: Eine Behörde hat ihr Format geändert (dann schlägt ein Test fehl), "
            f"eine Quelle war kurz nicht erreichbar oder die Gmail-Zugangsdaten stimmen nicht mehr.<br><br>"
            f"<a href='{e(run_url)}' style='color:{NAVY2};font-weight:700'>Log des Laufs ansehen →</a><br><br>"
            f"<span class='mut' style='color:{MUTED};font-size:12px'>Der nächste Lauf versucht es automatisch erneut.</span>"
            f"</td></tr>"]
    return _shell(rows)


# --------------------------------------------------------------------------- Dividenden & Crash
def _pct(v, d=1):
    return "–" if v is None or pd.isna(v) else f"{v * 100:.{d}f} %"


def _div_card(r) -> str:
    cov = r.get("fcf_coverage")
    facts = [f"Rendite <b>{_pct(r['yield'])}</b> statt sonst {_pct(r['yield_avg5'])}",
             f"{int(r['growth_years'])} Jahre ohne Kürzung" if r["growth_years"] else "",
             f"Ausschüttung {_pct(r['payout'], 0)} vom Gewinn" if r.get("payout") is not None and not pd.isna(r["payout"]) else "",
             f"FCF deckt Dividende {cov:.1f}×" if cov is not None and not pd.isna(cov) else ""]
    facts = " · ".join(f for f in facts if f)
    price = f"{r['price']:,.2f} {e(str(r.get('currency') or ''))}".replace(",", " ")
    fair = f"{r['fair_price']:,.2f}".replace(",", " ")
    return (f"<tr><td style='padding:6px 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0' class='card' "
            f"style='background:{CARD};border:1px solid {LINE};border-radius:14px'><tr><td style='padding:14px 16px'>"
            f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0'><tr>"
            f"<td><span class='ink' style='font-size:17px;font-weight:800;color:{INK}'>{e(str(r['ticker']))}</span> "
            f"<span class='mut' style='font-size:13px;color:{MUTED}'>{e(str(r['name']))}</span></td>"
            f"<td align='right' style='font-size:20px;font-weight:800;color:{GOOD};white-space:nowrap;padding-left:8px'>{(r['rel'] - 1) * 100:+.0f} %</td></tr></table>"
            f"<div class='mut' style='font-size:12px;color:{MUTED};margin-top:2px'>Dividendenrendite über dem 5-Jahres-Schnitt · "
            f"<b style='color:{GOOD if r.get('jonen', 0) >= 5 else MID}'>Jonen-Check {r.get('jonen', 0)}/6</b></div>"
            + (f"<div style='margin-top:6px'>" + "".join(_chip(('✓ ' if ok else '✗ ') + e(k)) for k, ok in (r.get('checks') or {}).items()) + "</div>"
               if r.get("checks") else "") +
            f"<div class='ink' style='font-size:13px;color:{INK};margin-top:8px;line-height:1.5'>{facts}</div>"
            f"<div class='mut' style='font-size:12px;color:{MUTED};margin-top:6px'>Kurs {price} · normal bewertet wäre ca. {fair} · "
            + (f"Kaufkurs für Wunschrendite {r['buy_price']:,.2f} · ".replace(",", " ") if r.get("buy_price") else "") +
            f"{_pct(r['from_high'], 0)} vom 52-Wochen-Hoch</div></td></tr></table></td></tr>")


def dividend_zone(new: pd.DataFrame, all_zone: pd.DataFrame, dashboard_url=None) -> tuple[str, str]:
    rows = [_header("Neu in der Kaufzone",
                    "Solide Dividendenzahler, deren Dividendenrendite deutlich über dem eigenen 5-Jahres-Schnitt liegt "
                    "– die Aktie ist also günstiger als üblich, und die Dividende sieht sicher aus.", dashboard_url)]
    rows.append(_section(f"{len(new)} neu", "Seit dem letzten Check"))
    rows += [_div_card(r) for r in new.to_dict("records")]
    rest = all_zone[~all_zone["ticker"].isin(new["ticker"])]
    if len(rest):
        rows.append(_section("Weiter in der Kaufzone"))
        rows.append("<tr><td style='padding:0 24px'>" + "".join(
            _chip(f"<b>{e(str(r['ticker']))}</b> {(r['rel'] - 1) * 100:+.0f} %") for r in rest.to_dict("records")) + "</td></tr>")
    rows.append(f"<tr><td style='padding:18px 24px 24px' class='mut'><div style='font-size:11px;color:{MUTED};line-height:1.5'>"
                f"Kaufzone = Dividendenrendite ≥ 120 % des eigenen 5-Jahres-Medians, Dividende im letzten Jahr nicht gekürzt, "
                f"nicht mehr als Gewinn und Free Cashflow ausgeschüttet. Jonen-Check = seine Faustregeln aus Interviews: Rendite ≥ 3 % "
                f"(Zykliker ≥ 4 %), über eigenem Schnitt, ≥ 20 % unter Hoch, Cashflow deckt Dividende, keine Kürzung, KGV ≤ 25. Günstig heißt nicht, dass es nicht weiter fällt – "
                f"erst prüfen, <i>warum</i> die Aktie gefallen ist. Keine Anlageberatung.</div></td></tr>")
    names = ", ".join(new["ticker"].head(4))
    return f"Kaufzone: {names}{' …' if len(new) > 4 else ''}", _shell(rows)


def crash_mail(hits: list[dict], allst: list[dict], dashboard_url=None) -> tuple[str, str]:
    worst = max(hits, key=lambda r: r["level"])
    rows = [_header(f"{worst['name']} {worst['drawdown'] * 100:.0f} % unter dem Hoch",
                    "Große Rücksetzer waren historisch die besten Nachkauf-Gelegenheiten – "
                    "vorausgesetzt, man hat einen langen Atem und verkauft nicht in Panik.", dashboard_url)]
    rows.append(_section("Stand der Indizes"))
    lines = "".join(
        f"<tr><td class='line ink' style='padding:9px 0;border-bottom:1px solid {LINE};color:{INK};font-weight:700'>{e(r['name'])}</td>"
        f"<td class='line' style='padding:9px 0;border-bottom:1px solid {LINE};text-align:right;font-weight:800;"
        f"color:{'#b91c1c' if r['drawdown'] <= -0.15 else INK}'>{r['drawdown'] * 100:.1f} %</td></tr>" for r in allst)
    rows.append(f"<tr><td style='padding:0 24px'><table role='presentation' width='100%' cellspacing='0' cellpadding='0'>{lines}</table></td></tr>")
    rows.append(f"<tr><td style='padding:18px 24px 24px;font-size:14px;line-height:1.6' class='ink'>"
                f"<b>Plan statt Bauchgefühl:</b> Sparplan weiterlaufen lassen. Ab −15 % eine Extra-Rate, ab −25 % noch eine, "
                f"ab −35 % die letzte. Nur Geld, das du 5+ Jahre nicht brauchst.<br>"
                f"<span class='mut' style='font-size:11px;color:{MUTED}'>Stufen: 15 / 25 / 35 % unter Allzeithoch, jede Stufe wird "
                f"einmal gemeldet. Keine Anlageberatung.</span></td></tr>")
    return f"Crash-Alarm: {worst['name']} {worst['drawdown'] * 100:.0f} %", _shell(rows)


def _q(period: str) -> str:
    d = pd.Timestamp(period)
    return f"Q{(d.month - 1) // 3 + 1}/{d.year}"


_PLAIN_CLS = {"COM", "COMMON", "COM NEW", "COMMON STOCK", "ORD", "ORD SHS", "SHS", "SHS NEW", "COM SHS", "COM STK", "NEW COM",
              "SHARES", "CAP STK", "SPONSORED ADS", "SPONSORED ADR", "SPON ADR", "ADR", "ADS"}


def _13f_name(r) -> str:
    """Firmenname plus Wertpapierklasse, wenn sie etwas aussagt (ETF-Name, Aktiengattung)."""
    cls = str(r.get("cls") or "").strip()
    name = e(str(r["issuer"]).title())
    return name if not cls or cls.upper() in _PLAIN_CLS else f"{name} <span style='font-weight:400'>· {e(cls.title())}</span>"


def _pos_line(r, kind: str) -> str:
    opt = f" ({e(r['putcall'])}-Option)" if r.get("putcall") else ""
    w = r.get("weight_prev") if kind == "sold" else r.get("weight")
    extra = ""
    if kind in ("up", "down") and r.get("chg") is not None and not pd.isna(r["chg"]):
        extra = f" · Stückzahl {r['chg'] * 100:+.0f} %"
    color = {"new": GOOD, "up": GOOD, "down": MID, "sold": "#b91c1c"}[kind]
    return (f"<tr><td class='line ink' style='padding:7px 0;border-bottom:1px solid {LINE};color:{INK};font-size:14px'>"
            f"<b>{_13f_name(r)}</b>{opt}<span class='mut' style='color:{MUTED};font-size:12px'>{extra}</span></td>"
            f"<td class='line' style='padding:7px 0;border-bottom:1px solid {LINE};text-align:right;font-weight:800;color:{color};"
            f"white-space:nowrap;padding-left:8px'>{_pct(w)}</td></tr>")


def superinvestor_mail(reports: list[dict], dashboard_url=None) -> tuple[str, str]:
    rows = [_header("Neue Superinvestoren-Meldungen",
                    "Was die großen Investoren im letzten Quartal gekauft und verkauft haben (13F-Meldung an die US-Börsenaufsicht). "
                    "Achtung: Stand Quartalsende, gemeldet bis zu 45 Tage später.", dashboard_url)]
    labels = [("new", "Neu gekauft"), ("up", "Aufgestockt (≥ 25 %)"), ("down", "Reduziert (≥ 25 %)"), ("sold", "Komplett verkauft")]
    for r in reports:
        rows.append(_section(e(r["name"]), f"{_q(r['period'])} · gemeldet {pd.Timestamp(r['filed']):%d.%m.%Y}"))
        if r["empty"]:
            rows.append(f"<tr><td style='padding:0 24px;font-size:14px' class='ink'>Keine meldepflichtigen US-Aktien mehr "
                        f"(alles verkauft oder vertraulich gemeldet).</td></tr>")
            continue
        body = f"<div class='mut' style='font-size:12px;color:{MUTED};margin-bottom:6px'>{r['n']} Positionen · " \
               f"{r['total'] / 1e9:.1f}".replace(".", ",") + " Mrd. $ · Anteil am Depot rechts</div>"
        for kind, label in labels:
            if r[kind]:
                body += (f"<div class='ink' style='font-size:13px;font-weight:800;color:{INK};margin-top:10px'>{label}</div>"
                         f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0'>"
                         + "".join(_pos_line(x, kind) for x in r[kind]) + "</table>")
        if not any(r[k] for k, _ in labels):
            body += f"<div class='ink' style='font-size:14px'>Keine größeren Änderungen.</div>"
        body += ("<div style='margin-top:10px'>" + "".join(
            _chip(f"<b>{_13f_name(x)}</b> {_pct(x['weight'], 0)}") for x in r["top"]) + "</div>")
        rows.append(f"<tr><td style='padding:0 24px'>{body}</td></tr>")
    rows.append(f"<tr><td style='padding:18px 24px 24px' class='mut'><div style='font-size:11px;color:{MUTED};line-height:1.5'>"
                f"Nur US-Aktien und -Optionen, keine Anleihen, keine Auslandsaktien, keine Leerverkäufe. Im Backtest 2013–2026 "
                f"hat stures Kopieren den S&amp;P 500 nicht geschlagen – nutze die Meldungen als Ideenquelle. Keine Anlageberatung.</div></td></tr>")
    names = ", ".join(r["name"].split(" (")[0] for r in reports[:3])
    return f"Superinvestoren: {names}{' …' if len(reports) > 3 else ''}", _shell(rows)
