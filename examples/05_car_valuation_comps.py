"""Compute comparable market valuation statistics (median, P25, P75) for a vehicle."""

from __future__ import annotations

import os
from statistics import median, quantiles

from automarketapi import AutoMarketClient


def compute_valuation_comps(
    client: AutoMarketClient,
    *,
    region: str,
    make: str,
    model: str,
    min_year: int,
    max_year: int,
    max_mileage: int,
    fuel: str,
    currency: str = "EUR",
) -> None:
    """Gather comparable listings across pages and print price quantiles."""
    prices: list[float] = []

    for car in client.iter_search(
        region=region,
        make=make,
        model=model,
        min_year=min_year,
        max_year=max_year,
        max_mileage=max_mileage,
        fuel=fuel,
        currency=currency,
        sort="newest",
        max_pages=3,
        limit=60,
    ):
        price = car.get("price")
        if price is not None:
            prices.append(float(price))

    if len(prices) < 4:
        print(f"Insufficient comps found ({len(prices)} listings).")
        return

    q25, q50, q75 = quantiles(prices, n=4)
    print(f"Valuation comps for {min_year}-{max_year} {make} {model} ({fuel}, <={max_mileage:,} km):")
    print(f"  Sample size: {len(prices)} verified listings")
    print(f"  Min:    {currency} {min(prices):,.0f}")
    print(f"  P25:    {currency} {q25:,.0f}")
    print(f"  Median: {currency} {median(prices):,.0f} (Q2: {q50:,.0f})")
    print(f"  P75:    {currency} {q75:,.0f}")
    print(f"  Max:    {currency} {max(prices):,.0f}")


def main() -> None:
    client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

    compute_valuation_comps(
        client,
        region="germany",
        make="BMW",
        model="320d",
        min_year=2020,
        max_year=2022,
        max_mileage=80000,
        fuel="diesel",
        currency="EUR",
    )


if __name__ == "__main__":
    main()
