"""Pure-Python Multinomial Naive Bayes transaction auto-categorizer.

Trained on labeled Indian Rupee transaction descriptions to suggest spending
or income categories in O(T) inference time where T is token count.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


STOPWORDS = frozenset({
    "the", "a", "an", "for", "to", "from", "at", "in", "on", "of", "and", "with", "via", "by", "rs", "inr"
})

DEFAULT_TYPE_MAP = {
    "Food": "expense",
    "Travel": "expense",
    "Education": "expense",
    "Shopping": "expense",
    "Utilities & Bills": "expense",
    "Housing & Rent": "expense",
    "Entertainment": "expense",
    "Health & Wellness": "expense",
    "Salary": "income",
    "Freelance & Stipend": "income",
    "Investments & Returns": "income",
    "Other": "expense",
}


def tokenize_text(text: str) -> list[str]:
    """Extract normalized unigrams and bigrams from a transaction description."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower())
    words = [w for w in cleaned.split() if w and w not in STOPWORDS and not w.isdigit()]
    if not words:
        return []
    tokens = list(words)
    for i in range(len(words) - 1):
        tokens.append(f"{words[i]}_{words[i + 1]}")
    return tokens


class SmartCategorizer:
    """Multinomial Naive Bayes classifier with Laplace smoothing."""

    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = float(alpha)
        self.classes: list[str] = []
        self.class_log_priors: dict[str, float] = {}
        self.token_log_probs: dict[str, dict[str, float]] = {}
        self.unk_log_probs: dict[str, float] = {}
        self.vocab: set[str] = set()
        self.category_types: dict[str, str] = dict(DEFAULT_TYPE_MAP)
        self.metrics: dict[str, Any] = {}

    def fit(self, samples: list[dict[str, Any]]) -> "SmartCategorizer":
        """Train Multinomial Naive Bayes parameters from labeled transaction dicts."""
        if not samples:
            raise ValueError("Training dataset cannot be empty")

        class_doc_counts: Counter[str] = Counter()
        token_counts: dict[str, Counter[str]] = defaultdict(Counter)
        total_tokens_per_class: Counter[str] = Counter()
        vocab: set[str] = set()

        for item in samples:
            label = str(item["category"]).strip()
            if "type" in item and item["type"] in ("income", "expense"):
                self.category_types[label] = item["type"]
            tokens = tokenize_text(str(item["title"]))
            if not tokens:
                tokens = ["__empty__"]
            class_doc_counts[label] += 1
            for tok in tokens:
                token_counts[label][tok] += 1
                total_tokens_per_class[label] += 1
                vocab.add(tok)

        total_docs = sum(class_doc_counts.values())
        self.classes = sorted(class_doc_counts.keys())
        self.vocab = vocab
        vocab_size = max(1, len(vocab))

        self.class_log_priors = {}
        self.token_log_probs = {}
        self.unk_log_probs = {}

        for cls in self.classes:
            self.class_log_priors[cls] = math.log(class_doc_counts[cls] / total_docs)
            denom = total_tokens_per_class[cls] + self.alpha * vocab_size
            self.unk_log_probs[cls] = math.log(self.alpha / denom)
            self.token_log_probs[cls] = {
                tok: math.log((token_counts[cls][tok] + self.alpha) / denom)
                for tok in vocab
            }

        return self

    def predict(self, title: str, top_k: int = 3) -> dict[str, Any]:
        """Predict the most likely category and softmax probability distribution."""
        if not self.classes:
            return {
                "category": "Other",
                "suggested_type": "expense",
                "confidence": 0.0,
                "alternatives": [],
            }

        tokens = tokenize_text(title)
        if not tokens:
            return {
                "category": "Other" if "Other" in self.classes else self.classes[0],
                "suggested_type": "expense",
                "confidence": 0.0,
                "alternatives": [],
            }

        log_scores: dict[str, float] = {}
        for cls in self.classes:
            score = self.class_log_priors[cls]
            cls_probs = self.token_log_probs[cls]
            unk = self.unk_log_probs[cls]
            for tok in tokens:
                if tok in self.vocab:
                    score += cls_probs.get(tok, unk)
            log_scores[cls] = score

        max_log = max(log_scores.values())
        exp_scores = {cls: math.exp(val - max_log) for cls, val in log_scores.items()}
        total_exp = sum(exp_scores.values()) or 1.0
        probs = {cls: exp_scores[cls] / total_exp for cls in self.classes}

        ranked = sorted(probs.items(), key=lambda pair: pair[1], reverse=True)
        best_cat, best_prob = ranked[0]

        return {
            "category": best_cat,
            "suggested_type": self.category_types.get(best_cat, "expense"),
            "confidence": round(best_prob, 4),
            "alternatives": [
                {"category": cat, "confidence": round(prob, 4)}
                for cat, prob in ranked[:top_k]
            ],
        }

    def evaluate(
        self,
        samples: list[dict[str, Any]],
        test_ratio: float = 0.25,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Perform stratified train/test split evaluation and return metrics."""
        rng = random.Random(seed)
        by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for sample in samples:
            by_class[str(sample["category"]).strip()].append(sample)

        train_set: list[dict[str, Any]] = []
        test_set: list[dict[str, Any]] = []

        for cls in sorted(by_class.keys()):
            items = list(by_class[cls])
            rng.shuffle(items)
            n_test = max(1, int(round(len(items) * test_ratio)))
            if len(items) - n_test < 1:
                n_test = 0
            test_set.extend(items[:n_test])
            train_set.extend(items[n_test:])

        evaluator = SmartCategorizer(alpha=self.alpha)
        evaluator.fit(train_set)

        tp: Counter[str] = Counter()
        fp: Counter[str] = Counter()
        fn: Counter[str] = Counter()
        correct = 0

        for item in test_set:
            actual = str(item["category"]).strip()
            pred = evaluator.predict(str(item["title"]))["category"]
            if pred == actual:
                correct += 1
                tp[actual] += 1
            else:
                fp[pred] += 1
                fn[actual] += 1

        per_class: dict[str, dict[str, float]] = {}
        f1_scores: list[float] = []
        for cls in sorted(by_class.keys()):
            precision = tp[cls] / (tp[cls] + fp[cls]) if (tp[cls] + fp[cls]) > 0 else 0.0
            recall = tp[cls] / (tp[cls] + fn[cls]) if (tp[cls] + fn[cls]) > 0 else 0.0
            f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
            f1_scores.append(f1)
            per_class[cls] = {
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1": round(f1, 4),
                "support": tp[cls] + fn[cls],
            }

        accuracy = correct / len(test_set) if test_set else 0.0
        macro_f1 = sum(f1_scores) / len(f1_scores) if f1_scores else 0.0

        metrics = {
            "algorithm": "Multinomial Naive Bayes (Unigrams + Bigrams)",
            "total_samples": len(samples),
            "train_samples": len(train_set),
            "test_samples": len(test_set),
            "num_classes": len(by_class),
            "vocab_size": len(evaluator.vocab),
            "accuracy": round(accuracy, 4),
            "macro_f1": round(macro_f1, 4),
            "per_class": per_class,
        }
        return metrics

    def to_dict(self) -> dict[str, Any]:
        return {
            "alpha": self.alpha,
            "classes": self.classes,
            "class_log_priors": self.class_log_priors,
            "token_log_probs": self.token_log_probs,
            "unk_log_probs": self.unk_log_probs,
            "vocab": sorted(self.vocab),
            "category_types": self.category_types,
            "metrics": self.metrics,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SmartCategorizer":
        obj = cls(alpha=float(payload.get("alpha", 1.0)))
        obj.classes = list(payload.get("classes", []))
        obj.class_log_priors = dict(payload.get("class_log_priors", {}))
        obj.token_log_probs = dict(payload.get("token_log_probs", {}))
        obj.unk_log_probs = dict(payload.get("unk_log_probs", {}))
        obj.vocab = set(payload.get("vocab", []))
        obj.category_types = dict(payload.get("category_types", DEFAULT_TYPE_MAP))
        obj.metrics = dict(payload.get("metrics", {}))
        return obj

    def save(self, path: str | Path) -> None:
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "SmartCategorizer":
        src = Path(path)
        payload = json.loads(src.read_text(encoding="utf-8"))
        return cls.from_dict(payload)
