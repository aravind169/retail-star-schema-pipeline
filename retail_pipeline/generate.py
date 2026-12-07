"""Generate a seeded, synthetic raw extract: customers, products, stores and orders.

Everything here is fictional. The same seed always produces byte-identical CSVs,
which keeps the tests and the README numbers reproducible.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

from retail_pipeline.config import RAW_DIR, REFERENCE_DIR, GenerationConfig

STATE_CITIES: dict[str, list[str]] = {
    "NSW": ["Sydney", "Newcastle", "Wollongong"],
    "VIC": ["Melbourne", "Geelong", "Ballarat"],
    "QLD": ["Brisbane", "Gold Coast", "Townsville"],
    "WA": ["Perth", "Bunbury"],
    "SA": ["Adelaide", "Mount Gambier"],
    "TAS": ["Hobart", "Launceston"],
    "ACT": ["Canberra"],
}
# Approximate population shares, used to weight where customers and stores sit.
STATE_WEIGHTS: dict[str, float] = {
    "NSW": 0.31, "VIC": 0.26, "QLD": 0.21, "WA": 0.11, "SA": 0.07, "TAS": 0.02, "ACT": 0.02,
}
STATE_REGION: dict[str, str] = {
    "NSW": "East", "ACT": "East", "QLD": "North", "VIC": "South",
    "TAS": "South", "SA": "Central", "WA": "West",
}
CATALOGUE: dict[str, tuple[list[str], tuple[int, int]]] = {
    "Outdoor": (["Tents", "Backpacks", "Camping Chairs", "Coolers"], (40, 450)),
    "Kitchen": (["Cookware", "Knives", "Small Appliances", "Storage"], (15, 320)),
    "Home": (["Bedding", "Lighting", "Rugs", "Decor"], (20, 380)),
    "Electronics": (["Headphones", "Speakers", "Chargers", "Smart Home"], (25, 600)),
    "Sport": (["Footwear", "Fitness", "Cycling", "Swim"], (20, 280)),
}
BRANDS: list[str] = [
    "Bluegum", "Coastline", "Driftwood", "Fernleaf",
    "Granite Peak", "Harbourside", "Ironbark", "Saltbush",
]
SEGMENTS: list[str] = ["Consumer", "Premium", "Business"]


def _weighted_state(rng: np.random.Generator, exclude: str | None = None) -> str:
    """Pick a state using population weights, optionally excluding one."""
    states = [s for s in STATE_WEIGHTS if s != exclude]
    weights = np.array([STATE_WEIGHTS[s] for s in states])
    return str(rng.choice(states, p=weights / weights.sum()))


def generate_stores(rng: np.random.Generator) -> pd.DataFrame:
    """One store per city, with an opening date before the sales window."""
    rows = []
    for number, (state, city) in enumerate(
        ((state, city) for state, cities in STATE_CITIES.items() for city in cities), start=1
    ):
        opened = date(2015, 1, 1) + timedelta(days=int(rng.integers(0, 365 * 7)))
        rows.append(
            {
                "store_id": f"S{number:03d}",
                "store_name": f"{city} Store",
                "city": city,
                "state": state,
                "region": STATE_REGION[state],
                "open_date": opened.isoformat(),
            }
        )
    return pd.DataFrame(rows)


def generate_products(config: GenerationConfig, rng: np.random.Generator, fake: Faker) -> pd.DataFrame:
    """Products with a list price and a unit cost that gives a 25-55% margin."""
    rows = []
    for number in range(1, config.n_products + 1):
        category = str(rng.choice(list(CATALOGUE)))
        subcategories, (low, high) = CATALOGUE[category]
        subcategory = str(rng.choice(subcategories))
        brand = str(rng.choice(BRANDS))
        price = round(float(rng.uniform(low, high))) - 0.01
        margin = float(rng.uniform(0.25, 0.55))
        rows.append(
            {
                "product_id": f"P{number:04d}",
                "product_name": f"{brand} {subcategory} {fake.bothify('??-##').upper()}",
                "category": category,
                "subcategory": subcategory,
                "brand": brand,
                "unit_cost": round(price * (1 - margin), 2),
                "list_price": price,
            }
        )
    return pd.DataFrame(rows)


def _customer_versions(
    customer_id: str, created: datetime, config: GenerationConfig, rng: np.random.Generator, fake: Faker
) -> list[dict]:
    """Build a change history for one customer: a first record plus 0-2 changes.

    Each change either moves the customer to another state or changes their
    segment, so downstream SCD Type 2 logic has real history to track.
    """
    first_name, last_name = fake.first_name(), fake.last_name()
    state = _weighted_state(rng)
    current = {
        "customer_id": customer_id,
        "first_name": first_name,
        "last_name": last_name,
        "email": f"{first_name}.{last_name}.{customer_id}@example.com".lower(),
        "city": str(rng.choice(STATE_CITIES[state])),
        "state": state,
        "segment": str(rng.choice(SEGMENTS, p=[0.7, 0.2, 0.1])),
        "record_updated_at": created,
    }
    versions = [current.copy()]
    for _ in range(int(rng.choice([0, 1, 2], p=[0.7, 0.22, 0.08]))):
        changed_at = current["record_updated_at"] + timedelta(days=int(rng.integers(60, 400)))
        if changed_at.date() > config.end_date:
            break
        if rng.random() < 0.6:
            current["state"] = _weighted_state(rng, exclude=current["state"])
            current["city"] = str(rng.choice(STATE_CITIES[current["state"]]))
        else:
            current["segment"] = str(rng.choice([s for s in SEGMENTS if s != current["segment"]]))
        current["record_updated_at"] = changed_at
        versions.append(current.copy())
    return versions


def generate_customers(config: GenerationConfig, rng: np.random.Generator, fake: Faker) -> pd.DataFrame:
    """Customer change records (one row per version), as a CDC-style extract."""
    window_start = config.start_date - timedelta(days=365)
    window_days = (config.end_date - timedelta(days=180) - window_start).days
    rows: list[dict] = []
    for number in range(1, config.n_customers + 1):
        created_day = window_start + timedelta(days=int(rng.integers(0, window_days)))
        created = datetime.combine(created_day, time(hour=int(rng.integers(7, 22))))
        rows.extend(_customer_versions(f"C{number:05d}", created, config, rng, fake))
    customers = pd.DataFrame(rows)
    customers["record_updated_at"] = customers["record_updated_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return customers


def load_national_holidays(reference_dir: Path = REFERENCE_DIR) -> set[date]:
    """National public holidays from the downloaded Nager.Date snapshot."""
    holidays = pd.read_csv(reference_dir / "au_public_holidays.csv", parse_dates=["holiday_date"])
    return set(holidays.loc[holidays["is_national"], "holiday_date"].dt.date)


def daily_demand_weights(config: GenerationConfig, holidays: set[date]) -> tuple[pd.DatetimeIndex, np.ndarray]:
    """Relative order volume per day: growth, weekends, Nov/Dec peak and public holidays."""
    days = pd.date_range(config.start_date, config.end_date, freq="D")
    years_in = np.asarray((days - days[0]).days) / 365.25
    weights = 1 + 0.08 * years_in
    weights *= np.where(days.day_of_week >= 5, 1.25, 1.0)
    weights *= np.select([days.month == 12, days.month == 11], [1.6, 1.2], default=1.0)
    weights *= np.where(days.to_series().dt.date.isin(holidays), 1.4, 1.0)
    return days, np.asarray(weights / weights.sum())


def generate_orders(
    config: GenerationConfig,
    rng: np.random.Generator,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    stores: pd.DataFrame,
    holidays: set[date],
) -> pd.DataFrame:
    """Order lines (the grain of the eventual fact table).

    Orders are only assigned to customers who already existed on the order date,
    and a small share of customers place most orders (Pareto-style weights).
    """
    days, day_weights = daily_demand_weights(config, holidays)
    order_dates = np.sort(rng.choice(days.values, size=config.n_orders, p=day_weights))

    first_seen = (
        customers.assign(created=pd.to_datetime(customers["record_updated_at"]).dt.normalize())
        .groupby("customer_id", as_index=False)["created"].min()
        .sort_values("created", ignore_index=True)
    )
    loyalty = np.cumsum(rng.pareto(1.5, size=len(first_seen)) + 1)
    eligible_count = np.searchsorted(first_seen["created"].values, order_dates, side="right")
    picks = np.searchsorted(loyalty, rng.random(config.n_orders) * loyalty[eligible_count - 1], side="right")
    order_customers = first_seen["customer_id"].to_numpy()[picks]

    store_weights = stores["state"].map(STATE_WEIGHTS) / stores.groupby("state")["state"].transform("size")
    order_stores = rng.choice(stores["store_id"], size=config.n_orders, p=store_weights / store_weights.sum())

    popularity = 1 / np.arange(1, len(products) + 1) ** 0.8
    popularity = rng.permutation(popularity / popularity.sum())
    prices = products.set_index("product_id")["list_price"]

    rows = []
    for number, (order_date, customer_id, store_id) in enumerate(
        zip(order_dates, order_customers, order_stores), start=1
    ):
        n_lines = int(rng.choice([1, 2, 3, 4], p=[0.45, 0.30, 0.15, 0.10]))
        line_products = rng.choice(products["product_id"], size=n_lines, replace=False, p=popularity)
        for line_number, product_id in enumerate(line_products, start=1):
            rows.append(
                {
                    "order_id": f"O{number:06d}",
                    "line_number": line_number,
                    "order_date": pd.Timestamp(order_date).date().isoformat(),
                    "customer_id": customer_id,
                    "store_id": store_id,
                    "product_id": product_id,
                    "quantity": int(rng.choice([1, 2, 3, 4], p=[0.7, 0.2, 0.07, 0.03])),
                    "unit_price": prices[product_id],
                    "discount_pct": float(rng.choice([0, 0.05, 0.1, 0.15, 0.2], p=[0.6, 0.15, 0.12, 0.08, 0.05])),
                }
            )
    return pd.DataFrame(rows)


def write_raw_extract(
    config: GenerationConfig = GenerationConfig(),
    output_dir: Path = RAW_DIR,
    reference_dir: Path = REFERENCE_DIR,
) -> dict[str, int]:
    """Generate all raw tables, write them as CSVs and return their row counts."""
    rng = np.random.default_rng(config.seed)
    fake = Faker("en_AU")
    fake.seed_instance(config.seed)

    stores = generate_stores(rng)
    products = generate_products(config, rng, fake)
    customers = generate_customers(config, rng, fake)
    orders = generate_orders(config, rng, customers, products, stores, load_national_holidays(reference_dir))

    output_dir.mkdir(parents=True, exist_ok=True)
    tables = {"customers": customers, "products": products, "stores": stores, "orders": orders}
    for name, frame in tables.items():
        frame.to_csv(output_dir / f"{name}.csv", index=False)
    return {name: len(frame) for name, frame in tables.items()}
