"""Train and evaluate PennyPilot's Smart Expense Auto-Categorizer."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pennypilot.ml.categorizer import SmartCategorizer


def main() -> None:
    dataset_path = ROOT_DIR / "data" / "training_transactions.json"
    model_path = ROOT_DIR / "pennypilot" / "ml" / "model.json"
    static_model_path = ROOT_DIR / "static" / "data" / "categorizer_model.json"

    samples = json.loads(dataset_path.read_text(encoding="utf-8"))

    # Evaluate on stratified 75/25 split first
    probe_model = SmartCategorizer(alpha=0.5)
    eval_metrics = probe_model.evaluate(samples, test_ratio=0.25, seed=42)

    # Train final production model on 100% of labeled corpus and embed evaluation metrics
    final_model = SmartCategorizer(alpha=0.5)
    final_model.fit(samples)
    final_model.metrics = eval_metrics
    final_model.save(model_path)
    final_model.save(static_model_path)

    print("=== PennyPilot Smart Categorizer Training Complete ===")
    print(f"Algorithm     : {eval_metrics['algorithm']}")
    print(f"Total Samples : {eval_metrics['total_samples']}")
    print(f"Train / Test  : {eval_metrics['train_samples']} / {eval_metrics['test_samples']}")
    print(f"Classes       : {eval_metrics['num_classes']}")
    print(f"Vocab Size    : {len(final_model.vocab)}")
    print(f"Test Accuracy : {eval_metrics['accuracy'] * 100:.2f}%")
    print(f"Macro F1      : {eval_metrics['macro_f1'] * 100:.2f}%")
    print(f"Saved Model   : {model_path}")
    print(f"Static Model  : {static_model_path}")

    # Quick smoke predictions on unseen phrases
    smoke_inputs = [
        "Swiggy masala dosa order",
        "Uber auto ride metro",
        "Semester exam fee",
        "Amazon usb charger",
        "BESCOM power bill",
        "Monthly salary credit",
    ]
    print("\nSample Predictions:")
    for title in smoke_inputs:
        pred = final_model.predict(title)
        print(f"  - '{title}' -> {pred['category']} ({pred['confidence'] * 100:.1f}%)")


if __name__ == "__main__":
    main()
