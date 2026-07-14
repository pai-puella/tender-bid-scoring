"""Tests for the tender scoring logic, focused on the 5 known edge cases.

The synthetic dataset places the 5 edge cases in the last rows with fixed
tender ids T0196-T0200. Each has a known expected decision.
"""

from pathlib import Path

import pandas as pd
import pytest

from src.scoring import (
    classify_decision,
    compute_bid_score,
    compute_metrics,
    critical_stop_factors,
    score_tenders,
)

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_tenders.csv"


@pytest.fixture(scope="module")
def scored() -> pd.DataFrame:
    """Load the synthetic data and run the full scoring pipeline once."""
    df = pd.read_csv(DATA_PATH)
    return score_tenders(df).set_index("tender_id")


# --- Edge case 1: high margin, low risk -> Go --------------------------------
def test_edge_case_high_margin_low_risk_is_go(scored: pd.DataFrame) -> None:
    row = scored.loc["T0196"]
    assert row["decision"] == "Go"
    assert row["stop_factors"] == ""


# --- Edge case 2: low margin -> No-Go ----------------------------------------
def test_edge_case_low_margin_is_no_go(scored: pd.DataFrame) -> None:
    row = scored.loc["T0197"]
    assert row["decision"] == "No-Go"
    assert "Margin below 10%" in row["stop_factors"]


# --- Edge case 3: high risk -> No-Go -----------------------------------------
def test_edge_case_high_risk_is_no_go(scored: pd.DataFrame) -> None:
    row = scored.loc["T0198"]
    assert row["decision"] == "No-Go"
    assert "Risk score above 80" in row["stop_factors"]


# --- Edge case 4: delivery later than deadline -> No-Go ----------------------
def test_edge_case_late_delivery_is_no_go(scored: pd.DataFrame) -> None:
    row = scored.loc["T0199"]
    assert row["decision"] == "No-Go"
    assert "Delivery later than deadline" in row["stop_factors"]


# --- Edge case 5: good margin but low technical match -> Review or No-Go ------
def test_edge_case_low_tech_match_is_review_or_no_go(scored: pd.DataFrame) -> None:
    row = scored.loc["T0200"]
    assert row["decision"] in {"Review", "No-Go"}
    assert "Technical match below 60%" in row["stop_factors"]


# --- Extra unit tests for the pure functions ---------------------------------
def test_stop_factor_empty_for_healthy_tender() -> None:
    factors = critical_stop_factors(
        margin_pct=40.0,
        technical_match_pct=90.0,
        deadline_buffer_days=20.0,
        risk_score=10.0,
    )
    assert factors == []


def test_bid_score_in_valid_range() -> None:
    score = compute_bid_score(
        margin_pct=40.0,
        technical_match_pct=90.0,
        deadline_buffer_days=20.0,
        risk_score=10.0,
    )
    assert 0.0 <= score <= 100.0


def test_classify_go_when_no_stop_and_high_score() -> None:
    assert classify_decision(bid_score=85.0, stop_factors=[]) == "Go"


def test_classify_no_go_when_stop_factor_present() -> None:
    # Even a high score must become No-Go if a stop factor is present.
    assert classify_decision(bid_score=95.0, stop_factors=["Risk score above 80"]) == "No-Go"


def test_compute_metrics_adds_expected_columns() -> None:
    df = pd.DataFrame(
        {
            "budget_rub": [1000],
            "estimated_cost_rub": [600],
            "delivery_days": [10],
            "deadline_days": [25],
        }
    )
    result = compute_metrics(df)
    assert result["profit_rub"].iloc[0] == 400
    assert result["margin_pct"].iloc[0] == pytest.approx(40.0)
    assert result["deadline_buffer_days"].iloc[0] == 15
