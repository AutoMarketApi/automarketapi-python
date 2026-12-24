"""Compare electric vehicle pricing across Germany (DE), Denmark (DK), and Poland (PL)."""

from __future__ import annotations

import os
from statistics import median

from automarketapi import AutoMarketClient


def fetch_country_ev_stats(
    client: AutoMarketClient,
    country: str,
    make: str,
    model: str,
) -> dict[str, float | int]:
    """Fetch EV listings in EUR for a target country and compute median price."""
    response = client.europe(
        country=country,
        make=make,
        model=model,
        fuel="electric",
        min_year=2022,
        min_battery_kwh=60,
        currency="EUR",
        sort="price_asc",
        limit=60,
    )
    prices = [
        float(car["price"])
        for car in response.get("results", [])
        if car.get("price") is not None
    ]
    if not prices:
        return {"count": 0, "min_eur": 0.0, "median_eur": 0.0}

    return {
        "count": len(prices),
        "min_eur": round(min(prices), 2),
        "median_eur": round(median(prices), 2),
    }


def main() -> None:
    client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

    make = "Tesla"
    model = "Model Y"
    markets = ("DE", "DK", "PL")

    print(f"Cross-border EV comparison in EUR for {make} {model} (2022+, >=60 kWh):")
    for country in markets:
        stats = fetch_country_ev_stats(client, country, make, model)
        print(
            f"  {country}: {stats['count']} listings | "
            f"min EUR {stats['min_eur']:,.0f} | median EUR {stats['median_eur']:,.0f}"
        )


if __name__ == "__main__":
    main()
