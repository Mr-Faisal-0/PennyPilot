"""Generate deterministic 1,000-transaction sample dataset for PennyPilot."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pennypilot.dsa.benchmark import generate_synthetic_transactions


def main() -> None:
    count = 1000
    dataset = generate_synthetic_transactions(count=count, seed=42)

    data_path = ROOT_DIR / "data" / "sample_1000_transactions.json"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(json.dumps(dataset, indent=2), encoding="utf-8")

    static_sample_path = ROOT_DIR / "static" / "data" / "sample_transactions.json"
    static_sample_path.parent.mkdir(parents=True, exist_ok=True)
    static_sample_path.write_text(json.dumps(dataset, separators=(",", ":")), encoding="utf-8")

    print(f"Generated {len(dataset)} transactions -> {data_path}")
    print(f"Synced compact static demo dataset -> {static_sample_path}")


if __name__ == "__main__":
    main()
