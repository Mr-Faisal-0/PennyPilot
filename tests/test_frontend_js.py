"""Verify JavaScript modules (GitHub Pages Demo Engine & DSA mirror) using Node.js."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
NODE_BIN = shutil.which("node") or "/opt/homebrew/bin/node"


@pytest.mark.skipif(not Path(NODE_BIN).exists(), reason="Node.js not installed")
def test_js_syntax_and_demo_engine_end_to_end():
    for rel in ("static/js/dsa.js", "static/js/api.js", "static/js/charts.js", "static/js/app.js"):
        proc = subprocess.run(
            [NODE_BIN, "--check", str(ROOT_DIR / rel)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"Syntax check failed for {rel}: {proc.stderr}"

    script = """
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const store = new Map();
globalThis.localStorage = {
  getItem: (k) => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: (k) => store.delete(k),
};
globalThis.window = {
  location: { protocol: 'https:', hostname: 'mr-faisal-0.github.io' },
};
globalThis.fetch = async (url) => {
  const clean = url.replace(/^\\.\\//, '');
  const full = path.join(root, 'static', clean);
  if (!fs.existsSync(full)) return { ok: false, status: 404 };
  const text = fs.readFileSync(full, 'utf8');
  return { ok: true, status: 200, json: async () => JSON.parse(text) };
};

const { PennyApiClient } = await import('./static/js/api.js');
const api = new PennyApiClient();
await api.detectMode();
assert.equal(api.mode, 'demo');

const authRes = await api.launchDemoUser();
assert.equal(authRes.user.email, 'demo@pennypilot.in');

const initial = await api.getTransactions({ sort_by: 'amount', sort_order: 'desc' });
assert.ok(initial.transactions.length >= 10);
assert.ok(initial.summary.total_income > 0);

const pred = await api.suggestCategory('Swiggy biryani dinner');
assert.equal(pred.category, 'Food');

// Set tight budget and trigger FIFO notification alert
const month = new Date().toISOString().slice(0, 7);
await api.saveBudget({ category: 'Food', month, monthly_limit: 1000, alert_threshold: 80 });
const created = await api.createTransaction({
  title: 'Swiggy Party Meal',
  type: 'expense',
  amount: 650,
  txn_date: `${month}-08`,
  category: 'Food',
});
assert.ok(created.alerts.length >= 1);

// Binary search by exact amount
const searchRes = await api.getTransactions({ search: '650' });
assert.equal(searchRes.dsa_telemetry.search.mode, 'binary_amount');
assert.ok(searchRes.transactions.some((t) => t.title === 'Swiggy Party Meal'));

// Undo Stack reversal
await api.undoTransaction();
const afterUndo = await api.getTransactions({});
assert.ok(!afterUndo.transactions.some((t) => t.title === 'Swiggy Party Meal'));

// Seed 1,000 transactions & run benchmark
const seeded = await api.seed1000Transactions();
assert.equal(seeded.inserted, 1000);
const bench = await api.getDsaBenchmark();
assert.equal(bench.scaling_results.length, 5);
assert.ok(bench.live_dataset_analysis.n >= 1000);

const csv = await api.exportCsv({});
assert.ok(csv.includes('Amount (INR)'));
console.log('ALL_JS_DEMO_CHECKS_PASSED');
"""
    proc = subprocess.run(
        [NODE_BIN, "--input-type=module", "-e", script],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"JS Demo Engine test failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
    assert "ALL_JS_DEMO_CHECKS_PASSED" in proc.stdout
