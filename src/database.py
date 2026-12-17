"""SQLite database manager and 100+ asset inventory seeder for CEA Tracker."""

import os
import random
import sqlite3
from pathlib import Path
from typing import Dict, List

DB_PATH = os.getenv("CEA_TRACKER_DB", "cea_tracker.db")
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def seed_demo_assets(count: int = 105, db_path: str = DB_PATH) -> int:
    """Populate 100+ realistic e-commerce & collectible SKUs for testing."""
    categories = ["Pokemon TCG", "Electronics", "Outerwear", "Watches", "Accessories"]
    channels = ["Amazon", "Walmart", "Target", "Best Buy", "Facebook Marketplace", "OfferUp"]
    rng = random.Random(42)

    rows = []
    for i in range(1, count + 1):
        cat = categories[i % len(categories)]
        chan = channels[i % len(channels)]
        qty = rng.randint(0, 28)
        reorder = rng.randint(4, 10)
        cost = round(rng.uniform(25.0, 240.0), 2)
        market = round(cost * rng.uniform(0.92, 1.65), 2)
        status = "OUT_OF_STOCK" if qty == 0 else ("LOW_STOCK" if qty <= reorder else "IN_STOCK")
        rows.append((f"CEA-{i:04d}", f"{cat} Asset #{i}", cat, chan, qty, reorder, cost, market, status))

    with get_connection(db_path) as conn:
        conn.executemany(
            """INSERT OR IGNORE INTO assets
            (sku, name, category, channel, quantity, reorder_point, cost_basis, market_price, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        conn.commit()
    return len(rows)


def fetch_all_assets(db_path: str = DB_PATH) -> List[Dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM assets ORDER BY sku").fetchall()
        return [dict(r) for r in rows]
