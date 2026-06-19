"""Probability calibration for model outputs (pure NumPy, no sklearn)."""

import numpy as np
from typing import Optional


class _IsotonicRegression:
    """Simple isotonic regression using PAVA (Pool Adjacent Violators)."""

    def __init__(self):
        self.boundaries: Optional[np.ndarray] = None
        self.values: Optional[np.ndarray] = None

    def fit(self, y_prob: np.ndarray, y_true: np.ndarray):
        order = np.argsort(y_prob)
        yt = y_true[order]
        n = len(yt)
        # PAVA algorithm
        w = np.ones(n)
        v = yt.astype(float)
        i = 0
        while i < n - 1:
            j = i + 1
            while j < n and v[j] < v[i] / w[i] * w[i]:
                w[i] += w[j]
                v[i] += v[j]
                j += 1
            if j > i + 1:
                v[i] /= w[i]
                w[i] = 1.0
                for k in range(i + 1, j):
                    v[k] = v[i]
                    w[k] = 1.0
                i = j
            else:
                i += 1
        self.boundaries = np.sort(y_prob)
        self.values = v[np.argsort(order)]

    def predict(self, y_prob: np.ndarray) -> np.ndarray:
        if self.boundaries is None:
            return y_prob
        return np.interp(y_prob, self.boundaries, self.values, left=0, right=1)


class ProbabilityCalibrator:
    """Calibrate model probabilities using Platt scaling or isotonic regression."""

    def __init__(self, method: str = "sigmoid"):
        self.method = method
        self.calibrator = None

    def fit(self, y_true: np.ndarray, y_prob: np.ndarray):
        """Fit calibrator on validation set."""
        if self.method == "isotonic":
            self.calibrator = _IsotonicRegression()
            self.calibrator.fit(y_prob, y_true)
        else:
            # Platt scaling via simple gradient descent (no scipy needed)
            a, b = 1.0, 0.0
            lr = 0.01
            for _ in range(500):
                p = 1.0 / (1.0 + np.exp(-np.clip(a * y_prob + b, -20, 20)))
                p = np.clip(p, 1e-12, 1 - 1e-12)
                da = np.mean((p - y_true) * y_prob)
                db = np.mean(p - y_true)
                a -= lr * da
                b -= lr * db
                lr *= 0.995
            self.calibrator = [a, b]

    def calibrate(self, y_prob: np.ndarray) -> np.ndarray:
        """Apply calibration to probability estimates."""
        if self.calibrator is None:
            return y_prob

        if self.method == "isotonic":
            return self.calibrator.predict(y_prob)

        a, b = self.calibrator
        return np.clip(1.0 / (1.0 + np.exp(-(a * y_prob + b))), 0.0, 1.0)


def compute_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE)."""
    bin_edges = np.linspace(0, 1, bins + 1)
    ece = 0.0

    for i in range(bins):
        in_bin = (y_prob >= bin_edges[i]) & (y_prob < bin_edges[i + 1])
        if in_bin.sum() == 0:
            continue
        bin_acc = y_true[in_bin].mean()
        bin_conf = y_prob[in_bin].mean()
        ece += abs(bin_acc - bin_conf) * (in_bin.sum() / len(y_true))

    return ece
