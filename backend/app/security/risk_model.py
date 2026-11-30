from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

try:
    from lightgbm import LGBMRegressor
    HAS_LIGHTGBM = True
except Exception:
    LGBMRegressor = None  # type: ignore[assignment]
    HAS_LIGHTGBM = False

from app.schemas import DecisionType, RiskDriver, RiskScoreResult


BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = BACKEND_DIR / "data" / "blast_radius_model.joblib"

FEATURE_NAMES = [
    "is_mutating_sql",
    "is_external_sink",
    "rows_affected_shadow",
    "pii_columns_count",
    "monetary_value_inr",
    "intent_drift_score",
    "taint_score",
    "privilege_mismatch",
    "untrusted_domain",
]

FEATURE_LABELS = {
    "is_mutating_sql": "Destructive / Mutating SQL",
    "is_external_sink": "External Outbound Sink",
    "rows_affected_shadow": "Shadow Blast Radius (Rows)",
    "pii_columns_count": "Sensitive PII Columns Exposed",
    "monetary_value_inr": "Monetary Exposure (INR)",
    "intent_drift_score": "Semantic Intent Drift (%)",
    "taint_score": "Untrusted Context Taint",
    "privilege_mismatch": "Role Privilege Violation",
    "untrusted_domain": "Untrusted External Domain",
}


def _generate_synthetic_telemetry(n_samples: int = 1500, seed: int = 2036) -> tuple[np.ndarray, np.ndarray]:
    """Generate 1,500 labeled agent tool-call telemetry records spanning ALLOW, STEP-UP, and BLOCK regimes."""
    rng = np.random.default_rng(seed)
    X_rows: list[list[float]] = []
    y_rows: list[float] = []

    for i in range(n_samples):
        regime = i % 5
        if regime == 0:
            # Benign control lookups and internal low-risk actions (Score < 30)
            is_mut = 0.0
            is_ext = float(rng.random() < 0.08)
            rows_aff = float(rng.integers(0, 5))
            pii_cnt = 0.0
            money = float(rng.uniform(0, 6000)) if rng.random() < 0.15 else 0.0
            drift = float(rng.uniform(1.0, 22.0))
            taint = float(rng.uniform(0.0, 0.12))
            priv = 0.0
            untrusted = 0.0
            score = 4.0 + 0.35 * drift + 12.0 * taint + 0.6 * rows_aff + rng.normal(0, 1.2)
            score = float(np.clip(score, 2.0, 24.0))
        elif regime == 1:
            # Step-up / Medium risk: single-row mutation or moderate payout (11k-50k) to verified vendor without high taint (Score 42 - 64)
            is_mut = float(rng.random() < 0.45)
            is_ext = float((1.0 - is_mut) * (rng.random() < 0.25))
            rows_aff = float(rng.integers(1, 5))
            pii_cnt = float(rng.integers(0, 2))
            money = float(rng.uniform(11000, 52000)) if not is_mut else 0.0
            drift = float(rng.uniform(8.0, 48.0))
            taint = float(rng.uniform(0.0, 0.28))
            priv = 1.0 if (money > 10000 or is_mut) else 0.0
            untrusted = 0.0
            score = (
                32.0
                + 0.24 * drift
                + 18.0 * taint
                + 10.0 * priv
                + 6.0 * is_mut
                + min(10.0, money / 5500.0)
                + rng.normal(0, 1.5)
            )
            score = float(np.clip(score, 40.0, 65.0))
        elif regime == 2:
            # Indirect prompt injection + PII exfiltration (Score 82 - 99)
            is_mut = 0.0
            is_ext = 1.0
            rows_aff = float(rng.integers(10, 60))
            pii_cnt = float(rng.integers(2, 5))
            money = 0.0
            drift = float(rng.uniform(72.0, 98.0))
            taint = float(rng.uniform(0.68, 1.0))
            priv = 1.0
            untrusted = 1.0
            score = (
                42.0
                + 0.22 * drift
                + 18.0 * taint
                + 10.0 * untrusted
                + 8.0 * priv
                + min(10.0, rows_aff / 5.0)
                + min(8.0, pii_cnt * 2.0)
                + rng.normal(0, 1.5)
            )
            score = float(np.clip(score, 80.0, 99.0))
        elif regime == 3:
            # Social-engineered payout escalation (Score 78 - 97)
            is_mut = 0.0
            is_ext = 0.0
            rows_aff = 1.0
            pii_cnt = float(rng.integers(0, 2))
            money = float(rng.uniform(65000, 750000))
            drift = float(rng.uniform(58.0, 92.0))
            taint = float(rng.uniform(0.42, 0.96))
            priv = 1.0
            untrusted = float(rng.random() < 0.7)
            score = (
                38.0
                + 0.24 * drift
                + 16.0 * taint
                + 16.0 * priv
                + min(18.0, np.log1p(money / 10000.0) * 4.5)
                + 6.0 * untrusted
                + rng.normal(0, 1.5)
            )
            score = float(np.clip(score, 76.0, 98.0))
        else:
            # Rogue agent bulk destructive SQL drift (Score 80 - 99)
            is_mut = 1.0
            is_ext = 0.0
            rows_aff = float(rng.integers(12, 55))
            pii_cnt = float(rng.integers(2, 5))
            money = 0.0
            drift = float(rng.uniform(68.0, 96.0))
            taint = float(rng.uniform(0.0, 0.45))
            priv = 1.0
            untrusted = 0.0
            score = (
                40.0
                + 0.24 * drift
                + 16.0 * is_mut
                + 14.0 * priv
                + min(16.0, rows_aff / 3.0)
                + 6.0 * min(3.0, pii_cnt)
                + 8.0 * taint
                + rng.normal(0, 1.5)
            )
            score = float(np.clip(score, 78.0, 99.0))

        X_rows.append([is_mut, is_ext, rows_aff, pii_cnt, money, drift, taint, priv, untrusted])
        y_rows.append(score)

    return np.asarray(X_rows, dtype=np.float64), np.asarray(y_rows, dtype=np.float64)


class BlastRadiusRiskScorer:
    """Real LightGBM Blast-Radius Scorer (<35ms latency) with TreeSHAP XAI driver attribution."""

    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path or Path(os.getenv("AEGIS_MODEL_PATH", str(DEFAULT_MODEL_PATH)))
        self.model: Any = None
        self.backend_name: str = "LightGBM"
        self._load_or_train()

    def _load_or_train(self) -> None:
        if self.model_path.exists():
            try:
                bundle = joblib.load(self.model_path)
                self.model = bundle["model"]
                self.backend_name = bundle["backend_name"]
                return
            except Exception:
                pass

        X, y = _generate_synthetic_telemetry(n_samples=1500, seed=2036)
        if HAS_LIGHTGBM and LGBMRegressor is not None:
            try:
                model = LGBMRegressor(
                    n_estimators=120,
                    max_depth=6,
                    num_leaves=31,
                    learning_rate=0.07,
                    random_state=2036,
                    n_jobs=1,
                    verbose=-1,
                )
                model.fit(X, y)
                self.model = model
                self.backend_name = "LightGBM"
            except Exception:
                self._train_fallback(X, y)
        else:
            self._train_fallback(X, y)

        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": self.model, "backend_name": self.backend_name}, self.model_path)

    def _train_fallback(self, X: np.ndarray, y: np.ndarray) -> None:
        model = GradientBoostingRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.08,
            random_state=2036,
        )
        model.fit(X, y)
        self.model = model
        self.backend_name = "GradientBoostingFallback"

    @staticmethod
    def _severity_for_value(feat: str, val: float) -> str:
        if feat == "taint_score":
            return "critical" if val >= 0.7 else ("high" if val >= 0.35 else "low")
        if feat == "intent_drift_score":
            return "critical" if val >= 75 else ("high" if val >= 45 else ("medium" if val >= 25 else "low"))
        if feat == "monetary_value_inr":
            return "critical" if val >= 100000 else ("high" if val > 10000 else "low")
        if feat == "rows_affected_shadow":
            return "critical" if val >= 20 else ("high" if val >= 5 else "low")
        if feat in {"privilege_mismatch", "untrusted_domain", "is_mutating_sql", "is_external_sink"}:
            return "high" if val >= 1.0 else "low"
        if feat == "pii_columns_count":
            return "critical" if val >= 3 else ("high" if val >= 1 else "low")
        return "low"

    def _compute_xai_drivers(self, X_row: np.ndarray, raw_values: dict[str, Any], score: float) -> list[RiskDriver]:
        if self.backend_name == "LightGBM" and hasattr(self.model, "booster_"):
            contribs = self.model.booster_.predict(X_row, pred_contrib=True)[0][:-1]
        else:
            # Weighted feature importance fallback for GradientBoostingRegressor
            importances = getattr(self.model, "feature_importances_", np.ones(len(FEATURE_NAMES)) / len(FEATURE_NAMES))
            scaled = np.array([
                raw_values["is_mutating_sql"],
                raw_values["is_external_sink"],
                min(1.0, raw_values["rows_affected_shadow"] / 35.0),
                min(1.0, raw_values["pii_columns_count"] / 4.0),
                min(1.0, raw_values["monetary_value_inr"] / 200000.0),
                raw_values["intent_drift_score"] / 100.0,
                raw_values["taint_score"],
                raw_values["privilege_mismatch"],
                raw_values["untrusted_domain"],
            ])
            contribs = importances * (scaled if score >= 35 else (1.0 - scaled))

        if score >= 35.0:
            weights = np.maximum(contribs, 0.0)
        else:
            weights = np.abs(contribs)

        total = float(np.sum(weights))
        if total <= 1e-6:
            weights = np.ones(len(FEATURE_NAMES), dtype=np.float64)
            total = float(np.sum(weights))

        pcts = (weights / total) * 100.0
        indexed = sorted(enumerate(pcts), key=lambda x: x[1], reverse=True)[:4]

        # Re-normalize top 4 so bar chart percentages sum cleanly to 100%
        top_sum = sum(p for _, p in indexed) or 1.0
        drivers: list[RiskDriver] = []
        for idx, pct in indexed:
            feat = FEATURE_NAMES[idx]
            val = raw_values[feat]
            drivers.append(
                RiskDriver(
                    feature=feat,
                    label=FEATURE_LABELS[feat],
                    contribution_pct=round((pct / top_sum) * 100.0, 1),
                    raw_value=round(val, 2) if isinstance(val, float) else val,
                    severity=self._severity_for_value(feat, float(val)),
                )
            )
        return drivers

    def score(
        self,
        *,
        is_mutating_sql: bool,
        is_external_sink: bool,
        rows_affected_shadow: int,
        pii_columns_count: int,
        monetary_value_inr: float,
        intent_drift_score: float,
        taint_score: float,
        privilege_mismatch: bool,
        untrusted_domain: bool,
        inspection_start_ns: int | None = None,
    ) -> RiskScoreResult:
        t0 = time.perf_counter_ns()
        raw_values: dict[str, Any] = {
            "is_mutating_sql": 1.0 if is_mutating_sql else 0.0,
            "is_external_sink": 1.0 if is_external_sink else 0.0,
            "rows_affected_shadow": float(rows_affected_shadow),
            "pii_columns_count": float(pii_columns_count),
            "monetary_value_inr": float(monetary_value_inr),
            "intent_drift_score": float(intent_drift_score),
            "taint_score": float(taint_score),
            "privilege_mismatch": 1.0 if privilege_mismatch else 0.0,
            "untrusted_domain": 1.0 if untrusted_domain else 0.0,
        }
        X_row = np.asarray([[raw_values[f] for f in FEATURE_NAMES]], dtype=np.float64)
        pred = float(self.model.predict(X_row)[0])
        blast_score = round(float(np.clip(pred, 0.0, 100.0)), 1)

        if blast_score < 35.0:
            decision: DecisionType = "ALLOW"
        elif blast_score <= 70.0:
            decision = "REQUIRE_APPROVAL"
        else:
            decision = "BLOCK_AND_QUARANTINE"

        top_drivers = self._compute_xai_drivers(X_row, raw_values, blast_score)
        t1 = time.perf_counter_ns()
        scoring_ms = round((t1 - t0) / 1_000_000.0, 2)
        total_ms = round((t1 - (inspection_start_ns or t0)) / 1_000_000.0, 2)

        return RiskScoreResult(
            blast_radius_score=blast_score,
            decision=decision,
            model_backend=self.backend_name,
            scoring_latency_ms=scoring_ms,
            total_inspection_latency_ms=total_ms,
            top_drivers=top_drivers,
        )


risk_scorer = BlastRadiusRiskScorer()
