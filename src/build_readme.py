"""Write the project README.md to the repo root.

Run once: ``python src/build_readme.py``
"""

from pathlib import Path

README = """# Tender Bid Scoring

A Python tool for scoring and prioritizing procurement opportunities
(tenders) using margin, technical fit, delivery feasibility and risk.

## Project overview

This project implements a transparent, **rule-based** scoring model that
helps a supplier decide which tenders to prioritize for a bid. Each tender
is scored 0-100 and classified as **Go**, **Review** or **No-Go**. The model
is intentionally not machine-learning based, so every decision can be
explained to business stakeholders.

## Business problem

A supplier receives far more tender opportunities than it can realistically
bid on. Analysts must manually decide which ones are worth the effort. This
tool supports that manual triage by ranking tenders on four business
dimensions and flagging critical stop-factors, so analysts focus their time
on the most promising opportunities.

## Dataset

The dataset is **synthetic and created for educational purposes.
No confidential procurement data was used.**

It contains 200 tenders (`data/synthetic_tenders.csv`), generated
reproducibly with `random_state=42`, including 5 fixed edge cases with known
expected decisions. Fields:

| Field | Description |
|---|---|
| tender_id | Unique tender id (T0001-T0200) |
| category | Equipment category |
| budget_rub | Customer budget, RUB |
| estimated_cost_rub | Estimated cost to fulfill, RUB |
| delivery_days | Estimated delivery time, days |
| deadline_days | Customer deadline, days |
| technical_match_pct | Technical fit, 0-100 |
| supplier_rating | Supplier rating, 1-5 |
| risk_score | Risk score, 0-100 (higher = riskier) |

## Scoring methodology

Three positive factors are normalized to 0-1 and combined with weights that
sum to 1.0; risk is subtracted as a separate penalty:

| Factor | Weight |
|---|---|
| Margin | 0.35 / 0.85 (~0.41) |
| Technical match | 0.30 / 0.85 (~0.35) |
| Deadline buffer | 0.20 / 0.85 (~0.24) |
| Risk penalty | 0.15 (subtracted) |

The weighted result is scaled to a 0-100 `bid_score`.

## Decision rules

A tender is classified as:

- **No-Go** if any critical stop-factor is triggered:
  - delivery later than deadline (`deadline_buffer_days < 0`)
  - technical match below 60%
  - risk score above 80
  - margin below 10%
- **Go** if no stop-factor and `bid_score >= 70`
- **Review** if no stop-factor and `bid_score >= 50`
- **No-Go** otherwise

Stop-factors always override the score: a high-scoring tender still becomes
No-Go if it crosses a critical line.

## Tech stack

Python 3, Pandas, NumPy, Plotly, pytest, Jupyter Notebook.

## Key findings

On the synthetic dataset of 200 tenders:

- **36 Go (18%)**, **50 Review (25%)**, **114 No-Go (57%)** — a balanced
  triage funnel.
- No-Go reasons are spread across all four stop-factors (late delivery,
  low margin, high risk, low technical match), so the filter rejects tenders
  on multiple independent dimensions rather than one dominant flaw.
- All top-10 tenders by score combine high margin, technical match above 60%
  and a positive deadline buffer at moderate risk.

![Margin vs Risk](images/margin_vs_risk.png)
![Score distribution](images/score_distribution.png)
![Tenders by decision](images/decisions_by_status.png)
![No-Go reasons](images/no_go_reasons.png)

## Project structure

```text
tender-bid-scoring/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   └── synthetic_tenders.csv
├── notebooks/
│   └── tender_scoring_analysis.ipynb
├── src/
│   ├── generate_data.py
│   ├── scoring.py
│   └── build_notebook.py
├── tests/
│   └── test_scoring.py
└── images/
```

## How to run

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\\\Scripts\\\\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate data and build the notebook
python src/generate_data.py
python src/build_notebook.py

# 4. Run tests
pytest -v

# 5. Open the analysis
jupyter notebook notebooks/tender_scoring_analysis.ipynb
```

## Limitations

- **Synthetic data.** The dataset is randomly generated and does not reflect
  a real procurement market.
- **Subjective weights.** Scoring weights are set by domain judgment, not
  learned from data.
- **No historical outcomes.** The model does not learn from real win/loss
  results and does not predict win probability.
- **Decision support, not automation.** The tool helps analysts prioritize
  tenders for manual review; it does not search for tenders, and it does not
  make the final decision.
- **Thresholds need calibration.** Go/Review thresholds were tuned on the
  synthetic score distribution and should be recalibrated on real data.

## Future improvements

- Add a second version with an ML ranking model (e.g. XGBoost) trained on
  historical win/loss data, compared against this rule-based baseline.
"""


def build() -> None:
    out_path = Path(__file__).resolve().parents[1] / "README.md"
    out_path.write_text(README, encoding="utf-8")
    print(f"README written to {out_path}")


if __name__ == "__main__":
    build()
