"""Tests for offline dashboard and CSV rendering."""

import csv
from datetime import datetime, timezone

from catalogpulse.visualization import build_dashboard, export_csv


def _datasets():
    stamp = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
    trends = [(2, stamp, "all", 2, 1), (1, stamp, "all", 3, 0)]
    categories = [("apparel", "Apparel", 2, 1, 50.0)]
    recurring = [("SYN-2002", "Apparel", "REQ-APPAREL", 1, 2)]
    comparison = [(2, stamp, "all", 2, 1), (1, stamp, "all", 3, 0)]
    return trends, categories, recurring, comparison


def test_dashboard_is_standalone_html_with_charts():
    html = build_dashboard(*_datasets())
    assert html.startswith("<!doctype html>")
    assert "Active findings by run" in html
    assert "Category quality score" in html
    assert "SYN-2002" in html
    assert "<svg" in html


def test_csv_export_writes_four_readable_files(tmp_path):
    paths = export_csv(tmp_path / "exports", *_datasets())
    assert {path.name for path in paths} == {
        "run_trends.csv", "category_quality.csv", "recurring_listings.csv", "run_comparison.csv"
    }
    with paths[0].open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0][0] == "run_id"
    assert rows[1][0] == "2"
