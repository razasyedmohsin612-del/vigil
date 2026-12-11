"""Isolation Forest wrapper. Unsupervised: it is fitted on features only, never on labels."""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

from app.config import MODEL_PATH
from app.features import FEATURES


class AnomalyModel:
    def __init__(self, forest: IsolationForest, train_scores: np.ndarray):
        self.forest = forest
        self.train_scores = np.sort(train_scores)   # higher = more anomalous

    @classmethod
    def fit(cls, X: np.ndarray, seed: int = 42, n_estimators: int = 200) -> "AnomalyModel":
        forest = IsolationForest(
            n_estimators=n_estimators,
            max_samples=min(256, len(X)),
            contamination="auto",
            random_state=seed,
        )
        forest.fit(X)
        return cls(forest, -forest.score_samples(X))

    def percentile(self, X: np.ndarray) -> np.ndarray:
        """Share of training days that look less unusual than each row (0 to 1)."""
        s = -self.forest.score_samples(X)
        return np.searchsorted(self.train_scores, s, side="right") / len(self.train_scores)

    def save(self, path: Path = MODEL_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"forest": self.forest, "train_scores": self.train_scores, "features": FEATURES}, path)

    @classmethod
    def load(cls, path: Path = MODEL_PATH) -> "AnomalyModel | None":
        if not path.exists():
            return None
        blob = joblib.load(path)
        if blob["features"] != FEATURES:
            raise RuntimeError("Saved model was trained on a different feature set. Re-run init-demo.")
        return cls(blob["forest"], blob["train_scores"])
