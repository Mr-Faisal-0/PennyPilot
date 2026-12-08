"""Tests for PennyPilot's trained Naive Bayes Smart Auto-Categorizer."""

from __future__ import annotations

import json
from pathlib import Path

from pennypilot.ml import SmartCategorizer

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_categorizer_training_evaluation_and_roundtrip(tmp_path):
    dataset = json.loads(
        (ROOT_DIR / "data" / "training_transactions.json").read_text(encoding="utf-8")
    )
    model = SmartCategorizer(alpha=0.5)
    metrics = model.evaluate(dataset, test_ratio=0.25, seed=42)
    assert metrics["accuracy"] >= 0.88
    assert metrics["macro_f1"] >= 0.88

    model.fit(dataset)
    model.metrics = metrics
    save_path = tmp_path / "model.json"
    model.save(save_path)

    loaded = SmartCategorizer.load(save_path)
    assert loaded.predict("Swiggy biryani dinner")["category"] == "Food"
    assert loaded.predict("Uber auto metro commute")["category"] == "Travel"
    assert loaded.predict("Monthly software salary credit")["category"] == "Salary"
    assert loaded.predict("BESCOM electricity utility bill")["category"] == "Utilities & Bills"
    assert loaded.predict("")["confidence"] == 0.0
