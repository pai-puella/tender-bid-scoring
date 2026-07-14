"""Rule-based scoring logic for tender (procurement) opportunities.

This module contains small, pure functions that:
1. compute business metrics (profit, margin, deadline buffer),
2. normalize the components needed for scoring into a 0-1 range,
3. combine them into a transparent 0-100 bid score,
4. classify each tender as Go / Review / No-Go using explicit rules.

The logic is intentionally rule-based (not ML) so it can be explained
to business stakeholders. All data used is synthetic.
"""

from __future__ import annotations

import pandas as pd

# --- Scoring weights---------------------------------------------------------  
# Positive factors are scaled so they sum to 1.0 (original 35/30/20 -> /85)
# Risk is kept as a separate penalty subtracted from the score.
WEIGHT_MARGIN = 0.35 / 0.85
WEIGHT_TECH = 0.30 / 0.85
WEIGHT_DEADLINE = 0.20 / 0.85
WEIGHT_RISK_PENALTY = 0.15  # subtracted from the score

# --- Critical stop-factor thresholds -----------------------------------------
MIN_TECH_MATCH = 60.0        # technical_match_pct below this -> No-Go
MAX_RISK_SCORE = 80.0        # risk_score above this -> No-Go
MIN_MARGIN_PCT = 10.0        # margin_pct below this -> No-Go
# deadline_buffer_days < 0 -> No-Go (delivery later than deadline)

# --- Decision thresholds on the final bid_score (0-100) ----------------------
GO_THRESHOLD = 70.0
REVIEW_THRESHOLD = 50.0

# Deadline buffer (days) mapped to the 0-1 range for normalization.
DEADLINE_BUFFER_CAP = 30.0


def compute_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add profit, margin and deadline-buffer columns to a copy of ``df``.

    Args:
        df: Tender data with ``budget_rub``, ``estimated_cost_rub``,
            ``delivery_days`` and ``deadline_days`` columns.

    Returns:
        A new DataFrame with ``profit_rub``, ``margin_pct`` and
        ``deadline_buffer_days`` columns added.
    """
    result = df.copy()
    result["profit_rub"] = result["budget_rub"] - result["estimated_cost_rub"]
    result["margin_pct"] = (
        result["profit_rub"] / result["budget_rub"] * 100
    )
    result["deadline_buffer_days"] = (
        result["deadline_days"] - result["delivery_days"]
    )
    return result


def _normalize_margin(margin_pct: float) -> float:
    """Normalize margin percentage to 0-1 (0% -> 0, 50%+ -> 1)."""
    return min(max(margin_pct / 50.0, 0.0), 1.0)


def _normalize_tech(technical_match_pct: float) -> float:
    """Normalize technical match percentage (0-100) to 0-1."""
    return min(max(technical_match_pct / 100.0, 0.0), 1.0)


def _normalize_deadline(deadline_buffer_days: float) -> float:
    """Normalize deadline buffer to 0-1.

    A negative buffer maps to 0. A buffer of ``DEADLINE_BUFFER_CAP`` days
    or more maps to 1.
    """
    return min(max(deadline_buffer_days / DEADLINE_BUFFER_CAP, 0.0), 1.0)


def _normalize_risk(risk_score: float) -> float:
    """Normalize risk score (0-100) to 0-1, where higher means more risk."""
    return min(max(risk_score / 100.0, 0.0), 1.0)


def compute_bid_score(
    margin_pct: float,
    technical_match_pct: float,
    deadline_buffer_days: float,
    risk_score: float,
) -> float:
    """Compute a transparent 0-100 bid score for a single tender.

    The score is a weighted sum of normalized margin, technical match and
    deadline buffer, minus a normalized risk penalty. The result is clipped
    to the 0-100 range.

    Args:
        margin_pct: Profit margin in percent.
        technical_match_pct: Technical fit in percent (0-100).
        deadline_buffer_days: ``deadline_days - delivery_days``.
        risk_score: Risk score (0-100), higher means riskier.

    Returns:
        A float bid score between 0 and 100.
    """
    score = (
        WEIGHT_MARGIN * _normalize_margin(margin_pct)
        + WEIGHT_TECH * _normalize_tech(technical_match_pct)
        + WEIGHT_DEADLINE * _normalize_deadline(deadline_buffer_days)
        - WEIGHT_RISK_PENALTY * _normalize_risk(risk_score)
    )
    return round(min(max(score * 100.0, 0.0), 100.0), 2)


def critical_stop_factors(
    margin_pct: float,
    technical_match_pct: float,
    deadline_buffer_days: float,
    risk_score: float,
) -> list[str]:
    """Return a list of critical stop-factors that force a No-Go decision.

    An empty list means no critical stop-factor was triggered.
    """
    reasons: list[str] = []
    if deadline_buffer_days < 0:
        reasons.append("Delivery later than deadline")
    if technical_match_pct < MIN_TECH_MATCH:
        reasons.append("Technical match below 60%")
    if risk_score > MAX_RISK_SCORE:
        reasons.append("Risk score above 80")
    if margin_pct < MIN_MARGIN_PCT:
        reasons.append("Margin below 10%")
    return reasons


def classify_decision(bid_score: float, stop_factors: list[str]) -> str:
    """Classify a tender as ``Go``, ``Review`` or ``No-Go``.

    Rules (in order):
    1. Any critical stop-factor -> ``No-Go``.
    2. Score >= GO_THRESHOLD -> ``Go``.
    3. Score >= REVIEW_THRESHOLD -> ``Review``.
    4. Otherwise -> ``No-Go``.
    """
    if stop_factors:
        return "No-Go"
    if bid_score >= GO_THRESHOLD:
        return "Go"
    if bid_score >= REVIEW_THRESHOLD:
        return "Review"
    return "No-Go"


def score_tenders(df: pd.DataFrame) -> pd.DataFrame:
    """Run the full scoring pipeline on a tender DataFrame.

    Adds metrics, bid score, stop-factor reasons and a final decision.

    Args:
        df: Raw tender data.

    Returns:
        A new DataFrame with all computed columns added.
    """
    result = compute_metrics(df)

    bid_scores: list[float] = []
    decisions: list[str] = []
    stop_reasons: list[str] = []

    for row in result.itertuples(index=False):
        score = compute_bid_score(
            row.margin_pct,
            row.technical_match_pct,
            row.deadline_buffer_days,
            row.risk_score,
        )
        factors = critical_stop_factors(
            row.margin_pct,
            row.technical_match_pct,
            row.deadline_buffer_days,
            row.risk_score,
        )
        decision = classify_decision(score, factors)

        bid_scores.append(score)
        decisions.append(decision)
        stop_reasons.append("; ".join(factors) if factors else "")

    result["bid_score"] = bid_scores
    result["stop_factors"] = stop_reasons
    result["decision"] = decisions
    return result
