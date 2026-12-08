"""Ensure GitHub Pages bundle in docs/ stays synchronized with static/."""

from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_docs_pages_bundle_synced():
    static_dir = ROOT_DIR / "static"
    docs_dir = ROOT_DIR / "docs"

    assert (docs_dir / ".nojekyll").exists()
    expected_files = [
        "index.html",
        "css/styles.css",
        "js/vendor/chart.umd.min.js",
        "js/dsa.js",
        "js/api.js",
        "js/charts.js",
        "js/app.js",
        "data/categorizer_model.json",
        "data/sample_transactions.json",
    ]
    for rel in expected_files:
        src = static_dir / rel
        dst = docs_dir / rel
        assert src.exists(), f"Missing static file: {src}"
        assert dst.exists(), f"Missing docs GitHub Pages file: {dst}"
        assert src.read_bytes() == dst.read_bytes(), f"Out-of-sync file: {rel}"
