"""Read rounds.csv, then write tracker.xlsx and a one-page brief.pdf."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

HERE = Path(__file__).parent
SMALL = 150  # USD m: rounds up to this size are the closer comparison for an early company
NUMBERS = ["raised_usd_m", "valuation_low_usd_bn", "valuation_usd_bn", "prior_valuation_usd_bn", "run_rate_usd_m"]


def load(path=HERE / "rounds.csv"):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in NUMBERS:
            r[k] = float(r[k]) if r[k] else None
        r["lead_list"] = [x.strip() for x in r["leads"].split(";") if x.strip()]
        r["investors"] = r["lead_list"] + [x.strip() for x in r["other_investors"].split(";") if x.strip()]
    return rows


def multiples(rows):
    """Valuation divided by annualised run rate, only where the source gives both."""
    return {(r["company"], r["round"]): r["valuation_usd_bn"] * 1000 / r["run_rate_usd_m"]
            for r in rows if r["valuation_usd_bn"] and r["run_rate_usd_m"]}


def step_ups(rows):
    return {(r["company"], r["round"]): r["valuation_usd_bn"] / r["prior_valuation_usd_bn"]
            for r in rows if r["valuation_usd_bn"] and r["prior_valuation_usd_bn"]}


def investor_map(rows):
    """Investor -> companies backed and companies led, most companies first."""
    backed, led = defaultdict(set), defaultdict(set)
    for r in rows:
        for i in r["investors"]:
            backed[i].add(r["company"])
        for i in r["lead_list"]:
            led[i].add(r["company"])
    return [(i, sorted(c), sorted(led[i])) for i, c in sorted(backed.items(), key=lambda x: (-len(x[1]), x[0].lower()))]


def summary(rows):
    small = [r for r in rows if r["raised_usd_m"] <= SMALL]
    total = sum(r["raised_usd_m"] for r in rows)
    return {"rounds": len(rows), "companies": len({r["company"] for r in rows}), "total_bn": total / 1000,
            "small": sorted(small, key=lambda r: r["raised_usd_m"]), "small_share": sum(r["raised_usd_m"] for r in small) / total,
            "small_median": median(r["raised_usd_m"] for r in small)}


def write_excel(rows, path=HERE / "tracker.xlsx"):
    wb = Workbook()
    ws = wb.active
    ws.title = "Rounds"
    cols = [c for c in rows[0] if c not in ("lead_list", "investors")]
    ws.append(cols + ["multiple_of_run_rate", "step_up"])
    c = {name: get_column_letter(i + 1) for i, name in enumerate(cols)}
    for n, r in enumerate(rows, 2):
        v, rr, p = f"{c['valuation_usd_bn']}{n}", f"{c['run_rate_usd_m']}{n}", f"{c['prior_valuation_usd_bn']}{n}"
        ws.append([r[k] for k in cols] + [f'=IF(OR({v}="",{rr}=""),"",{v}*1000/{rr})', f'=IF(OR({v}="",{p}=""),"",{v}/{p})'])
        ws.cell(n, len(cols) + 1).number_format = ws.cell(n, len(cols) + 2).number_format = '0.0"x"'
    wi = wb.create_sheet("Investors")
    wi.append(["investor", "companies backed", "names", "led"])
    for i, backed, led in investor_map(rows):
        wi.append([i, len(backed), "; ".join(backed), "; ".join(led)])
    for s in wb:
        s.freeze_panes = "B2"
        s.auto_filter.ref = s.dimensions
        for cell in s[1]:
            cell.font = Font(bold=True)
        for col in s.columns:
            s.column_dimensions[col[0].column_letter].width = min(40, max(len(str(x.value or "")) for x in col if not str(x.value).startswith("=")) + 2)
    wb.save(path)


def brief_html(rows, extra=""):
    s, m, u = summary(rows), multiples(rows), step_ups(rows)
    src = {(r["company"], r["round"]): r for r in rows}
    who = investor_map(rows)
    names = lambda i: next(b for n, b, _ in who if n == i)
    table = "".join(f"<tr><td>{c}, {r}</td><td>${src[c, r]['valuation_usd_bn']:g}bn</td><td>${src[c, r]['run_rate_usd_m']:,.0f}m</td>"
                    f"<td>{x:.1f}x</td><td>{src[c, r]['run_rate_source']}</td></tr>" for (c, r), x in m.items())
    small = "; ".join(f"{r['company']} ${r['raised_usd_m']:g}m ({r['round']})" for r in s["small"])
    steps = "; ".join(f"{c} {r} {x:.1f}x" for (c, r), x in sorted(u.items(), key=lambda t: -t[1]))
    repeat = "; ".join(f"{i} ({', '.join(b)})" for i, b, _ in who if len(b) > 1 and i not in ("NVIDIA", "Accel"))
    return f"""<h1>AI inference funding in 2026: a one-page brief</h1>
<p class="d">{s['rounds']} rounds, {s['companies']} companies, public sources read on 29 December 2026. Not a full list of the market.</p>
<h2>1. Most of the money went to a few companies</h2>
<p>The {s['rounds']} rounds add up to ${s['total_bn']:.1f}bn. Rounds of ${SMALL}m or less are {len(s['small'])} of the {s['rounds']} but only {s['small_share']:.0%} of the money. For a company raising a Series A or B, these are the closer comparison: {small}.</p>
<h2>2. Where both figures are public, investors paid about {min(m.values()):.0f} to {max(m.values()):.0f} times run rate</h2>
<table><tr><th>Round</th><th>Valuation</th><th>Run rate</th><th>Multiple</th><th>Run rate from</th></tr>{table}</table>
<p>Read these as upper limits: the run rates are given as "more than" a figure. All {len(m)} rounds raised $355m or more, so they are a poor guide to the price of a small round. No small round here gives both figures.</p>
<h2>3. Prices rose quickly between rounds</h2>
<p>Valuation against the earlier round: {steps}. The Baseten figures use the higher of two prices in each round.</p>
<h2>4. The same investors appear again and again</h2>
<p><b>NVIDIA</b> backed {len(names('NVIDIA'))} of the {s['companies']} companies: {', '.join(names('NVIDIA'))}. <b>Accel</b> backed {len(names('Accel'))}: {', '.join(names('Accel'))}. Others with two or more: {repeat}.</p>
{extra}
<h2>What this brief cannot tell you</h2>
<p>Several sources are news reports, not company filings. Investor lists can be partial, and most sources do not say whether a valuation is before or after the new money. Baseten's run rate and Together AI's bookings are left out of the multiples because the first is a press estimate and the second is not revenue. Sources for every row are in rounds.csv.</p>"""


CSS = "body{font-family:sans-serif;font-size:9.6px;line-height:1.38;color:#222} h1{font-size:17px;margin:0} h2{font-size:11.5px;margin:9px 0 2px;color:#1f3a5f} p{margin:2px 0} .d{color:#555} table{margin:4px 0} td,th{padding:1px 14px 1px 0;text-align:left}"


def write_pdf(html, path):
    """Write one A4 page. Fails if the text does not fit."""
    page = pymupdf.paper_rect("a4")
    writer = pymupdf.DocumentWriter(str(path))
    story = pymupdf.Story(html=html, user_css=CSS)
    dev = writer.begin_page(page)
    more, _ = story.place(page + (48, 44, -48, -40))
    story.draw(dev)
    writer.end_page()
    writer.close()
    if more:
        raise ValueError("brief is longer than one page")


if __name__ == "__main__":
    data = load()
    write_excel(data)
    write_pdf(brief_html(data), HERE / "brief.pdf")
    print(summary(data)["rounds"], "rounds;", {k: round(v, 1) for k, v in multiples(data).items()})
