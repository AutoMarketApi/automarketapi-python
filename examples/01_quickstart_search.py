import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from automarketapi import AutoMarketClient

client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

response = client.germany(make="Porsche", model="911", min_year=2020, limit=5)
cars = response.get("cars", [])
print(f"Found {response.get('total_found', len(cars))} matching Porsche 911 listings in Germany (showing {len(cars)}):")

for car in cars:
    print(f"  - {car.get('reg_year')} {car.get('make')} {car.get('model')} | EUR {car.get('price_eur')} | {car.get('mileage_km')} km | {car.get('seller_city')}")

if cars:
    detail = client.get_vehicle(cars[0]["id"])
    car_d = detail.get("car", detail)
    print(f"\nDetail for {car_d.get('id')}: {len(car_d.get('images') or [])} images, {len(car_d.get('equipment') or [])} equipment items")
