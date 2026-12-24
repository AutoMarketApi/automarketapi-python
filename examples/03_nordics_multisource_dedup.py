import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from automarketapi import AutoMarketClient

client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

res = client.nordics(country="NO", source="drive", limit=20)
cars = res.get("cars", [])
print(f"Inspected {len(cars)} Norway drive.no listings (total_found={res.get('total_found')})")

multi = [c for c in cars if len(c.get("sources") or []) >= 2]
print(f"Multi-source deduplicated vehicles in sample: {len(multi)}/{len(cars)}")
if multi:
    sample = multi[0]
    detail = client.get_vehicle(sample["id"])
    car_d = detail.get("car", detail)
    print(f"  Sample: {car_d.get('reg_year')} {car_d.get('make')} {car_d.get('model')} ({car_d.get('id')})")
    print(f"  Sources: {car_d.get('sources')}")
    print(f"  Source URLs: {car_d.get('source_urls')}")
    print(f"  Unified equipment count: {len(car_d.get('equipment') or [])}")
