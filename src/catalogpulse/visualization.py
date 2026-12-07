"""Offline HTML dashboard and CSV exports for historical reports."""

import csv
from html import escape
from collections.abc import Iterable
from pathlib import Path


def _bar_chart(title: str, labels: list[str], values: list[float], suffix: str = "") -> str:
    width, height, left, top, chart_width, chart_height = 720, 260, 48, 42, 640, 165
    maximum = max(values, default=0) or 1
    bars = []
    slot = chart_width / max(len(values), 1)
    bar_width = min(42, slot * 0.58)
    for index, (label, value) in enumerate(zip(labels, values)):
        x = left + index * slot + (slot - bar_width) / 2
        bar_height = chart_height * value / maximum
        y = top + chart_height - bar_height
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height:.1f}" rx="5" fill="#5276a7"/>'
            f'<text x="{x + bar_width / 2:.1f}" y="{y - 8:.1f}" '
            f'text-anchor="middle" class="value">{value:g}{escape(suffix)}</text>'
            f'<text x="{x + bar_width / 2:.1f}" y="{top + chart_height + 22}" '
            f'text-anchor="middle" class="axis">{escape(label)}</text>'
        )
    return (
        f'<section class="panel"><h2>{escape(title)}</h2>'
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
        f'<line x1="{left}" y1="{top + chart_height}" x2="{left + chart_width}" '
        f'y2="{top + chart_height}" stroke="#d7dce4"/>{"".join(bars)}</svg></section>'
    )


def _table(title: str, headers: tuple[str, ...], rows: Iterable[tuple]) -> str:
    head = "".join(f"<th>{escape(item)}</th>" for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>"
        for row in rows
    )
    if not body:
        body = f'<tr><td colspan="{len(headers)}" class="empty">No data yet</td></tr>'
    return (
        f'<section class="panel"><h2>{escape(title)}</h2><div class="table-wrap">'
        f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
        "</div></section>"
    )


def build_dashboard(trends: list[tuple], categories: list[tuple],
                    recurring: list[tuple], comparison: list[tuple]) -> str:
    """Render a self-contained HTML dashboard from reporting query results."""
    ordered_trends = list(reversed(trends))
    trend_labels = [str(row[0]) for row in ordered_trends]
    active_chart = _bar_chart(
        "Active findings by run", trend_labels, [float(row[3]) for row in ordered_trends]
    )
    quality_chart = _bar_chart(
        "Category quality score", [str(row[1]) for row in categories],
        [float(row[4]) for row in categories], "%"
    )
    total_runs = len(trends)
    latest_active = trends[0][3] if trends else 0
    latest_quality = round(sum(float(row[4]) for row in categories) / len(categories), 1) if categories else 0
    cards = (
        f'<div class="metric"><span>Runs shown</span><strong>{total_runs}</strong></div>'
        f'<div class="metric"><span>Latest active findings</span><strong>{latest_active}</strong></div>'
        f'<div class="metric"><span>Average category score</span><strong>{latest_quality}%</strong></div>'
    )
    tables = "".join([
        _table("Run history", ("Run", "Started", "Scope", "Active", "Resolved"), [
            (r[0], r[1].strftime("%Y-%m-%d %H:%M"), r[2], r[3], r[4]) for r in trends
        ]),
        _table("Category quality", ("Category", "Active listings", "Affected", "Score"), [
            (r[1], r[2], r[3], f"{r[4]}%") for r in categories
        ]),
        _table("Recurring listings", ("Listing", "Category", "Rules", "Active findings", "Runs"), recurring),
        _table("Latest run comparison", ("Run", "Started", "Scope", "Active", "Resolved"), [
            (r[0], r[1].strftime("%Y-%m-%d %H:%M"), r[2], r[3], r[4]) for r in comparison
        ]),
    ])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CatalogPulse | Quality dashboard</title>
<style>
:root{{color-scheme:light;--ink:#172235;--muted:#68758a;--line:#e4e8ef;--paper:#f4f6fa}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:36px 24px}}header{{margin-bottom:26px}}.eyebrow{{color:#5276a7;font-weight:700;letter-spacing:.12em;text-transform:uppercase;font-size:12px}}
h1{{font-size:32px;margin:5px 0}}.sub{{color:var(--muted)}}.metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:22px 0}}
.metric,.panel{{background:white;border:1px solid var(--line);border-radius:14px;padding:20px}}.metric span{{display:block;color:var(--muted);font-size:13px}}.metric strong{{font-size:27px}}
.charts{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}h2{{font-size:17px;margin:0 0 16px}}svg{{width:100%;height:auto}}.value{{font-size:12px;fill:var(--ink)}}.axis{{font-size:11px;fill:var(--muted)}}
.tables{{display:grid;gap:14px;margin-top:14px}}.table-wrap{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);white-space:nowrap}}th{{color:var(--muted);font-weight:600}}.empty{{color:var(--muted)}}footer{{margin-top:24px;color:var(--muted);font-size:12px}}
@media(max-width:760px){{main{{padding:22px 14px}}.metrics,.charts{{grid-template-columns:1fr}}h1{{font-size:26px}}}}
</style></head><body><main><header><div class="eyebrow">CatalogPulse · Offline report</div>
<h1>Catalog quality overview</h1><div class="sub">Historical findings, category coverage and recurring issues</div></header>
<div class="metrics">{cards}</div><div class="charts">{active_chart}{quality_chart}</div>
<div class="tables">{tables}</div><footer>Generated from CatalogPulse reporting queries. Scores are catalogue coverage indicators, not revenue-weighted metrics.</footer>
</main></body></html>"""


def export_csv(output_dir: Path, trends: list[tuple], categories: list[tuple],
               recurring: list[tuple], comparison: list[tuple]) -> list[Path]:
    """Write the four report datasets as UTF-8 CSV files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    datasets = {
        "run_trends.csv": (("run_id", "started_at", "scope", "active_findings", "resolved_findings"), [
            (r[0], r[1].isoformat(), r[2], r[3], r[4]) for r in trends
        ]),
        "category_quality.csv": (("category_code", "category_name", "active_listings", "affected_listings", "quality_score"), categories),
        "recurring_listings.csv": (("listing_id", "category", "rules", "active_findings", "runs_observed"), recurring),
        "run_comparison.csv": (("run_id", "started_at", "scope", "active_findings", "resolved_findings"), [
            (r[0], r[1].isoformat(), r[2], r[3], r[4]) for r in comparison
        ]),
    }
    paths = []
    for filename, (headers, rows) in datasets.items():
        path = output_dir / filename
        with path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows)
        paths.append(path)
    return paths
