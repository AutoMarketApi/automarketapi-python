import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from automarketapi import AutoMarketClient

client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

res = client.japan(make="Toyota", min_year=2020, limit=5)
cars = res.get("cars", [])
print(f"Japan Toyota listings (JPY vs EUR, showing {len(cars)} of {res.get('total_found')}):")
for car in cars:
    print(
        f"  - {car.get('reg_year')} {car.get('make')} {car.get('model')} | "
        f"JPY {car.get('price_original'):,} (EUR {car.get('price_eur'):,}) | "
        f"{car.get('fuel_raw')} | {car.get('transmission_raw')} | {car.get('seller_city')}"
    )
