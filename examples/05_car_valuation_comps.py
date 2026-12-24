import os
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from automarketapi import AutoMarketClient

client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

comps = list(client.iter_search(
    region="germany",
    make="BMW",
    model="320",
    min_year=2020,
    max_year=2023,
    min_mileage=30000,
    max_mileage=90000,
    limit=30,
    max_pages=2,
))
prices = [c["price_eur"] for c in comps if c.get("price_eur")]
if prices:
    print(
        f"Valuation comps for 2020-2023 BMW 320 (30k-90k km, DE): "
        f"{len(prices)} comps | min EUR {min(prices):,} | median EUR {int(statistics.median(prices)):,} | max EUR {max(prices):,}"
    )
else:
    print("No comps found.")
