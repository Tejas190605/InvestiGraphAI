import numpy as np
import pytest
from sklearn.ensemble import IsolationForest


def test_ml_isolation_forest_eval():
    # Synthetic feature matrix (X): [tx_count, tx_volume, degree]
    # Row 0 & 1 are ordinary; Row 2 is an extreme outlier
    X = np.array([
        [5.0, 1000.0, 2.0],
        [6.0, 1200.0, 2.0],
        [500.0, 999999.0, 45.0],
    ])

    model = IsolationForest(n_estimators=100, random_state=42)
    model.fit(X)

    # raw anomaly score from decision_function: lower is more abnormal
    raw_scores = model.decision_function(X)

    # Convert to 0.0 - 1.0 application anomaly score (inverted)
    min_s, max_s = np.min(raw_scores), np.max(raw_scores)
    norm_scores = 1.0 - (raw_scores - min_s) / (max_s - min_s + 1e-6)

    assert norm_scores[2] > norm_scores[0]
    assert 0.0 <= norm_scores[2] <= 1.0
