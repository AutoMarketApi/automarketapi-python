import os
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from automarketapi import AutoMarketClient

client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

print("Cross-border EV comparison in EUR for Hyundai Kona Electric (2022-2024):")
for country in ("DE", "DK", "PL"):
    res = client.search(
        country=country,
        make="Hyundai",
        model="Kona",
        fuel="Electric",
        min_year=2022,
        max_year=2024,
        limit=30,
    )
    cars = res.get("cars", [])
    prices = [c["price_eur"] for c in cars if c.get("price_eur")]
    if prices:
        print(f"  {country}: {len(cars)} sampled | min EUR {min(prices):,} | median EUR {int(statistics.median(prices)):,}")
    else:
        print(f"  {country}: 0 listings")
