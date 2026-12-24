# AutoMarketAPI Python SDK

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](https://github.com/AutoMarketApi/automarketapi-python)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Official, zero-dependency Python SDK for **[AutoMarketAPI](https://automarketapi.com)** — query **8M+ live verified vehicle listings** across **21 countries & 28 automotive portals** with multi-currency pricing, electric vehicle (EV) specifications, and cross-portal deduplication.

- **API Documentation:** [https://automarketapi.com/docs](https://automarketapi.com/docs)
- **Base URL:** `https://api.automarketapi.com`
- **Free Trial & API Keys:** [https://automarketapi.com](https://automarketapi.com)
- **Support:** [support@automarketapi.com](mailto:support@automarketapi.com)

---

## Features

- **Zero Runtime Dependencies:** Built purely on Python 3.9+ standard library (`urllib.request`, `json`).
- **Global & Regional Search:** Dedicated helpers for global search, Europe, Germany, UK, US, Canada, Japan, Nordics, Poland, Switzerland, Spain, Italy, France, Netherlands, Czechia, Slovakia, Portugal, and Romania.
- **Cross-Portal Deduplication:** Inspect `sources[]`, `source_urls{}`, unified `equipment[]`, `images[]`, and `power_kw` per vehicle.
- **Pagination Iterator:** `iter_search()` automatically walks pages while respecting API bounds (`page` 1..40, `limit` 1..60, `offset < 2400`).
- **Typed Exceptions:** Explicit handling for `AuthenticationError`, `RateLimitError`, `NotFoundError`, `ValidationError`, and `APIError`.

---

## Installation

```bash
pip install git+https://github.com/AutoMarketApi/automarketapi-python.git
```

Or install directly from GitHub:

```bash
pip install git+https://github.com/AutoMarketApi/automarketapi-python.git
```

---

## Quickstart

Set your API key in the environment (`AUTOMARKET_API_KEY`) or pass it directly to `AutoMarketClient`:

```python
import os
from automarketapi import AutoMarketClient

# Reads AUTOMARKET_API_KEY automatically, or pass api_key=os.environ["AUTOMARKET_API_KEY"]
client = AutoMarketClient(api_key=os.environ.get("AUTOMARKET_API_KEY", "ama_live_YOUR_API_KEY"))

# Search German listings for a Porsche 911
results = client.germany(
    make="Porsche",
    model="911",
    min_year=2020,
    accident_free=True,
    currency="EUR",
    sort="price_asc",
    limit=10,
)

for car in results.get("results", []):
    print(car["reg_year"], car["make"], car["model"], car["price_eur"], car["currency"])

# Fetch full vehicle detail (images[], equipment[], sources[], source_urls{})
if results.get("results"):
    detail = client.get_vehicle(results["results"][0]["id"])
    print("Portals:", detail.get("sources"))
    print("Power (kW):", detail.get("power_kw"))
```

### Authentication

AutoMarketAPI supports either `X-API-Key` (default) or `Authorization: Bearer`:

```python
# Default: X-API-Key header
client = AutoMarketClient(api_key=os.environ["AUTOMARKET_API_KEY"])

# Alternative: Authorization: Bearer header
bearer_client = AutoMarketClient(
    api_key=os.environ["AUTOMARKET_API_KEY"],
    auth_header="bearer",
)
```

---

## Endpoints & Regional Methods

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `client.search(...)` | `GET /api/v1/cars/search` | Global vehicle search across all 21 countries |
| `client.europe(...)` | `GET /api/v1/europe/search` | Pan-European vehicle listings |
| `client.germany(...)` | `GET /api/v1/germany/search` | Germany listings |
| `client.uk(...)` | `GET /api/v1/uk/search` | United Kingdom listings |
| `client.us(...)` | `GET /api/v1/us/search` | United States listings |
| `client.canada(...)` | `GET /api/v1/canada/search` | Canada listings |
| `client.japan(...)` | `GET /api/v1/japan/search` | Japan listings (with JPY/EUR & English specs) |
| `client.nordics(...)` | `GET /api/v1/nordics/search` | Nordic countries (SE, NO, DK, FI) |
| `client.poland(...)` | `GET /api/v1/poland/search` | Poland listings |
| `client.swiss(...)` | `GET /api/v1/swiss/search` | Switzerland listings |
| `client.spain(...)` | `GET /api/v1/spain/search` | Spain listings |
| `client.italy(...)` | `GET /api/v1/italy/search` | Italy listings |
| `client.france(...)` | `GET /api/v1/france/search` | France listings |
| `client.netherlands(...)` | `GET /api/v1/netherlands/search` | Netherlands listings |
| `client.czechia(...)` | `GET /api/v1/czechia/search` | Czechia listings |
| `client.slovakia(...)` | `GET /api/v1/slovakia/search` | Slovakia listings |
| `client.portugal(...)` | `GET /api/v1/portugal/search` | Portugal listings |
| `client.romania(...)` | `GET /api/v1/romania/search` | Romania listings |
| `client.get_vehicle(car_id)` | `GET /api/v1/cars/{car_id}` | Full vehicle record (`images[]`, `equipment[]`, `sources[]`, `source_urls{}`) |
| `client.markets()` | `GET /api/v1/markets` | Live per-country counts, currencies, and portals |
| `client.usage()` | `GET /api/v1/usage` | Current API quota and usage statistics |

You can also target any region dynamically via `client.search(region="nordics", ...)`.

---

## Search Filters Reference

All search methods accept the following keyword arguments:

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `country` | `str` | ISO country code (e.g., `"DE"`, `"DK"`, `"PL"`, `"JP"`, `"US"`) |
| `source` | `str` | Filter by portal identifier |
| `make` | `str` | Vehicle manufacturer (e.g., `"BMW"`, `"Porsche"`, `"Toyota"`) |
| `model` | `str` | Vehicle model (e.g., `"911"`, `"Model Y"`, `"XC60"`) |
| `q` | `str` | Free-text keyword search |
| `city` | `str` | City or locality name |
| `min_year` / `max_year` | `int` | Registration / model year range |
| `min_price` / `max_price` | `int \| float` | Price range in requested `currency` |
| `min_mileage` / `max_mileage` | `int` | Odometer range in kilometers |
| `fuel` | `str` | Fuel type (e.g., `"electric"`, `"hybrid"`, `"petrol"`, `"diesel"`) |
| `transmission` | `str` | Gearbox type (e.g., `"automatic"`, `"manual"`) |
| `body_type` | `str` | Body style (e.g., `"suv"`, `"sedan"`, `"wagon"`, `"coupe"`) |
| `color` | `str` | Exterior color |
| `drivetrain` | `str` | Drivetrain (e.g., `"awd"`, `"rwd"`, `"fwd"`) |
| `seller_type` | `str` | `"dealer"` or `"private"` |
| `accident_free` | `bool` | Filter accident-free vehicles (`True` / `False`) |
| `vat_deductible` | `bool` | Filter VAT-deductible listings (`True` / `False`) |
| `min_seats` | `int` | Minimum seat count |
| `min_power_hp` / `max_power_hp` | `int` | Engine output range in horsepower |
| `min_battery_kwh` | `int \| float` | Minimum EV/PHEV battery capacity in kWh |
| `max_co2` | `int \| float` | Maximum CO2 emissions (g/km) |
| `currency` | `str` | Target currency conversion (e.g., `"EUR"`, `"USD"`, `"GBP"`, `"JPY"`) |
| `sort` | `str` | `"newest"`, `"price_asc"`, `"price_desc"`, `"mileage_asc"`, `"mileage_desc"`, `"year_desc"`, `"year_asc"` |
| `page` | `int` | Page number (`1` to `40`) |
| `limit` | `int` | Results per page (`1` to `60`, with `(page - 1) * limit < 2400`) |

---

## Cross-Portal Deduplication Example

When a vehicle is listed across multiple portals in the same region, `GET /api/v1/cars/{car_id}` consolidates images, normalized equipment, and every originating portal link into a single record:

```json
{
  "id": "no_finn_384910221",
  "make": "Volvo",
  "model": "XC60",
  "year": 2022,
  "price": 46900,
  "currency": "EUR",
  "mileage_km": 38500,
  "power_kw": 250,
  "fuel": "plug_in_hybrid",
  "url": "https://api.automarketapi.com/api/v1/cars/nd_finn_483295097",
  "sources": [
    "finn_no",
    "bilbasen_dk"
  ],
  "source_urls": {
    "finn_no": "https://www.finn.no/mobility/item/483295097",
    "bilbasen_dk": "https://www.bilbasen.dk/brugt/bil/volvo/xc60/..."
  },
  "images": [
    "https://images.finncdn.no/dynamic/1600w/example-01.jpg",
    "https://images.finncdn.no/dynamic/1600w/example-02.jpg"
  ],
  "equipment": [
    "adaptive_cruise_control",
    "heated_seats",
    "panoramic_sunroof",
    "360_camera"
  ]
}
```

---

## Included Examples

Runnable scripts in [`examples/`](examples/):

- [`examples/01_quickstart_search.py`](examples/01_quickstart_search.py) — Search German listings and inspect full vehicle details
- [`examples/02_cross_border_ev_arbitrage.py`](examples/02_cross_border_ev_arbitrage.py) — Compare EV median prices across DE, DK, and PL in EUR
- [`examples/03_nordics_multisource_dedup.py`](examples/03_nordics_multisource_dedup.py) — Inspect `sources[]`, `source_urls{}`, and unified `equipment[]`
- [`examples/04_japan_jpy_to_eur.py`](examples/04_japan_jpy_to_eur.py) — Query Japanese listings with JPY and EUR currency conversion
- [`examples/05_car_valuation_comps.py`](examples/05_car_valuation_comps.py) — Compute P25/median/P75 market valuation comps using `iter_search()`

---

## Error Handling

```python
from automarketapi import (
    APIError,
    AuthenticationError,
    AutoMarketClient,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

client = AutoMarketClient(api_key="ama_live_YOUR_API_KEY")

try:
    car = client.get_vehicle("nonexistent-id")
except AuthenticationError:
    print("Check AUTOMARKET_API_KEY")
except RateLimitError as exc:
    print(f"Rate limit reached; retry after {exc.retry_after}s")
except NotFoundError:
    print("Vehicle listing no longer available")
except ValidationError as exc:
    print(f"Invalid query parameter: {exc}")
except APIError as exc:
    print(f"Upstream service error: {exc}")
```

---

## Pricing & Free Trial

Start building immediately with a **free developer trial** at **[automarketapi.com](https://automarketapi.com)** — check live market coverage with `client.markets()` and track your request allowance anytime with `client.usage()`.

---

## Ecosystem & Related SDKs

- **JavaScript / TypeScript SDK:** [`AutoMarketApi/automarketapi-js`](https://github.com/AutoMarketApi/automarketapi-js)
- **Model Context Protocol (MCP) Server:** [`AutoMarketApi/automarketapi-mcp`](https://github.com/AutoMarketApi/automarketapi-mcp)

---

## Development & Tests

```bash
python -m unittest discover tests
```

## License

MIT License — see [LICENSE](LICENSE).
