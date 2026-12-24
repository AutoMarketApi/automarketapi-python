"""Quickstart example: search verified listings and inspect a vehicle record."""

from __future__ import annotations

import os

from automarketapi import AutoMarketClient


def main() -> None:
    client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

    # Search German listings for a Porsche 911 from 2020 onward
    response = client.germany(
        make="Porsche",
        model="911",
        min_year=2020,
        accident_free=True,
        currency="EUR",
        sort="price_asc",
        limit=10,
    )

    vehicles = response.get("results", [])
    print(f"Found {len(vehicles)} vehicles on page 1")

    for car in vehicles[:5]:
        print(
            f"- {car.get('year')} {car.get('make')} {car.get('model')} | "
            f"{car.get('price')} {car.get('currency')} | "
            f"{car.get('mileage_km')} km | {car.get('city')}"
        )

    if vehicles:
        first_id = vehicles[0]["id"]
        detail = client.get_vehicle(first_id)
        print("\nFull vehicle detail:")
        print(f"URL: {detail.get('url')}")
        print(f"Power (kW): {detail.get('power_kw')}")
        print(f"Images: {len(detail.get('images', []))}")
        print(f"Equipment tags: {len(detail.get('equipment', []))}")


if __name__ == "__main__":
    main()
