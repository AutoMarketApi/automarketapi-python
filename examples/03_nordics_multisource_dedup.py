"""Inspect cross-portal deduplication in the Nordics (sources[], source_urls{}, equipment[])."""

from __future__ import annotations

import os

from automarketapi import AutoMarketClient


def main() -> None:
    client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

    search_resp = client.nordics(
        make="Volvo",
        model="XC60",
        min_year=2021,
        currency="EUR",
        sort="newest",
        limit=20,
    )

    vehicles = search_resp.get("results", [])
    print(f"Inspected {len(vehicles)} Nordic listings")

    for summary in vehicles:
        detail = client.get_vehicle(summary["id"])
        sources = detail.get("sources", [])
        source_urls = detail.get("source_urls", {})
        equipment = detail.get("equipment", [])

        if len(sources) > 1:
            print(f"\nDeduplicated vehicle ID: {detail['id']}")
            print(f"Title: {detail.get('year')} {detail.get('make')} {detail.get('model')}")
            print(f"Portals ({len(sources)}): {', '.join(sources)}")
            for portal, portal_url in source_urls.items():
                print(f"  - {portal}: {portal_url}")
            print(f"Unified equipment ({len(equipment)} items): {', '.join(equipment[:8])}")
            break
    else:
        print("No multi-source vehicle found in the top 20 results.")


if __name__ == "__main__":
    main()
