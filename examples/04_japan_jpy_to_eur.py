"""Search Japanese vehicle listings with JPY and EUR currency conversion."""

from __future__ import annotations

import os

from automarketapi import AutoMarketClient


def main() -> None:
    client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

    # Fetch Japanese listings priced in JPY and EUR
    jpy_resp = client.japan(
        make="Toyota",
        model="Land Cruiser",
        min_year=2018,
        currency="JPY",
        sort="price_asc",
        limit=10,
    )
    eur_resp = client.japan(
        make="Toyota",
        model="Land Cruiser",
        min_year=2018,
        currency="EUR",
        sort="price_asc",
        limit=10,
    )

    jpy_by_id = {car["id"]: car for car in jpy_resp.get("results", []) if "id" in car}
    eur_by_id = {car["id"]: car for car in eur_resp.get("results", []) if "id" in car}

    print("Japan Toyota Land Cruiser listings (JPY vs EUR):")
    for car_id, jpy_car in list(jpy_by_id.items())[:5]:
        eur_car = eur_by_id.get(car_id, {})
        print(
            f"- {jpy_car.get('year')} {jpy_car.get('make')} {jpy_car.get('model')} | "
            f"JPY {jpy_car.get('price')} (~EUR {eur_car.get('price', 'N/A')}) | "
            f"Transmission: {jpy_car.get('transmission')} | "
            f"Fuel: {jpy_car.get('fuel')}"
        )


if __name__ == "__main__":
    main()
