"""Generate a reproducible synthetic tender dataset for the bid-scoring project.

The data is fully synthetic and created for educational purposes only.
No confidential procurement data is used.
"""

from pathlib import Path

import numpy as np
import pandas as pd

RANDOM_STATE = 42
N_RANDOM = 195  # random rows; 5 more are fixed edge cases -> 200 total

CATEGORIES = [
    "Robotics kits",
    "3D printers",
    "Laptops",
    "Lab equipment",
    "Networking",
    "Furniture",
]


def generate_random_tenders(n: int, seed: int) -> pd.DataFrame:
    """Generate ``n`` random synthetic tender rows with realistic constraints."""
    rng = np.random.default_rng(seed)

    budget = rng.integers(100_000, 5_000_000, size=n)
    # estimated cost is 55%–95% of budget, so budget > estimated_cost always holds
    cost_ratio = rng.uniform(0.55, 0.95, size=n)
    estimated_cost = (budget * cost_ratio).astype(int)

    delivery_days = rng.integers(5, 60, size=n)
    # deadline is delivery + a buffer; mostly positive, occasionally negative
    deadline_days = delivery_days + rng.integers(-5, 45, size=n)
    deadline_days = np.clip(deadline_days, 1, None)  # keep positive

    technical_match = rng.integers(55, 101, size=n)
    risk_score = rng.integers(0, 91, size=n)
    supplier_rating = np.round(rng.uniform(1, 5, size=n), 1)

    df = pd.DataFrame(
        {
            "category": rng.choice(CATEGORIES, size=n),
            "budget_rub": budget,
            "estimated_cost_rub": estimated_cost,
            "delivery_days": delivery_days,
            "deadline_days": deadline_days,
            "technical_match_pct": technical_match,
            "supplier_rating": supplier_rating,
            "risk_score": risk_score,
        }
    )
    return df


def edge_cases() -> pd.DataFrame:
    """Return 5 fixed edge cases with a known expected decision."""
    rows = [
        # 1. High margin, low risk -> expect Go
        {
            "category": "Robotics kits",
            "budget_rub": 2_000_000,
            "estimated_cost_rub": 1_100_000,  # margin 45%
            "delivery_days": 15,
            "deadline_days": 40,
            "technical_match_pct": 95,
            "supplier_rating": 4.8,
            "risk_score": 10,
        },
        # 2. Low margin -> expect No-Go
        {
            "category": "Laptops",
            "budget_rub": 1_000_000,
            "estimated_cost_rub": 960_000,  # margin 4%
            "delivery_days": 20,
            "deadline_days": 45,
            "technical_match_pct": 90,
            "supplier_rating": 4.5,
            "risk_score": 20,
        },
        # 3. High risk -> expect No-Go
        {
            "category": "Networking",
            "budget_rub": 3_000_000,
            "estimated_cost_rub": 1_500_000,  # margin 50%
            "delivery_days": 25,
            "deadline_days": 50,
            "technical_match_pct": 92,
            "supplier_rating": 4.0,
            "risk_score": 90,
        },
        # 4. Delivery later than deadline -> expect No-Go
        {
            "category": "3D printers",
            "budget_rub": 1_500_000,
            "estimated_cost_rub": 800_000,  # margin ~47%
            "delivery_days": 40,
            "deadline_days": 30,  # buffer = -10
            "technical_match_pct": 88,
            "supplier_rating": 4.2,
            "risk_score": 15,
        },
        # 5. Good margin but low technical match -> expect Review or No-Go
        {
            "category": "Lab equipment",
            "budget_rub": 2_500_000,
            "estimated_cost_rub": 1_400_000,  # margin 44%
            "delivery_days": 18,
            "deadline_days": 45,
            "technical_match_pct": 50,  # below 60 threshold
            "supplier_rating": 3.9,
            "risk_score": 25,
        },
    ]
    return pd.DataFrame(rows)


def main() -> None:
    random_df = generate_random_tenders(N_RANDOM, RANDOM_STATE)
    edge_df = edge_cases()

    df = pd.concat([random_df, edge_df], ignore_index=True)
    df.insert(0, "tender_id", [f"T{i:04d}" for i in range(1, len(df) + 1)])

    out_dir = Path(__file__).resolve().parents[1] / "data"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "synthetic_tenders.csv"
    df.to_csv(out_path, index=False)

    print(f"Saved {len(df)} tenders to {out_path}")
    print(df.head())


if __name__ == "__main__":
    main()


