"""Zero-dependency HTTP client for the AutoMarketAPI REST service."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterator

DEFAULT_BASE_URL = "https://api.automarketapi.com"

REGIONAL_ROUTES: dict[str, str] = {
    "europe": "/api/v1/europe/search",
    "germany": "/api/v1/germany/search",
    "uk": "/api/v1/uk/search",
    "us": "/api/v1/us/search",
    "canada": "/api/v1/canada/search",
    "japan": "/api/v1/japan/search",
    "nordics": "/api/v1/nordics/search",
    "poland": "/api/v1/poland/search",
    "swiss": "/api/v1/swiss/search",
    "spain": "/api/v1/spain/search",
    "italy": "/api/v1/italy/search",
    "france": "/api/v1/france/search",
    "netherlands": "/api/v1/netherlands/search",
    "czechia": "/api/v1/czechia/search",
    "slovakia": "/api/v1/slovakia/search",
    "portugal": "/api/v1/portugal/search",
    "romania": "/api/v1/romania/search",
}

VALID_SORT_VALUES = frozenset(
    {
        "newest",
        "price_asc",
        "price_desc",
        "mileage_asc",
        "mileage_desc",
        "year_desc",
        "year_asc",
    }
)

MAX_PAGE = 40
MAX_LIMIT = 60
MAX_OFFSET = 2400


class AutoMarketError(Exception):
    """Base exception raised by the AutoMarketAPI SDK."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        payload: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload

    def __str__(self) -> str:
        if self.status_code is not None:
            return f"[{self.status_code}] {self.message}"
        return self.message


class AuthenticationError(AutoMarketError):
    """Raised when the API key is missing, invalid, or lacks permissions."""


class RateLimitError(AutoMarketError):
    """Raised when API rate limits or monthly quotas are exceeded (HTTP 429)."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = 429,
        payload: Any = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code, payload=payload)
        self.retry_after = retry_after


class NotFoundError(AutoMarketError):
    """Raised when the requested vehicle or resource does not exist (HTTP 404)."""


class ValidationError(AutoMarketError):
    """Raised on invalid request parameters or HTTP 400/422 responses."""


class APIError(AutoMarketError):
    """Raised on unexpected API server or network transport errors."""


def _serialize_param_value(value: Any) -> str:
    """Convert Python query parameter values to query-string text."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _extract_error_message(payload: Any, fallback: str) -> str:
    """Extract a readable error message from an API JSON payload."""
    if isinstance(payload, dict):
        for key in ("detail", "message", "error", "msg"):
            val = payload.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
            if isinstance(val, list) and val:
                return "; ".join(str(item) for item in val)
    if isinstance(payload, str) and payload.strip():
        return payload.strip()
    return fallback


class AutoMarketClient:
    """Synchronous zero-dependency client for AutoMarketAPI.

    Authentication supports ``X-API-Key`` (default) or ``Authorization: Bearer``.
    If ``api_key`` is omitted, ``AUTOMARKET_API_KEY`` is read from the environment.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        auth_header: str = "x-api-key",
        user_agent: str = "automarketapi-python/1.0.0",
    ) -> None:
        resolved_key = api_key if api_key is not None else os.environ.get("AUTOMARKET_API_KEY", "")
        resolved_key = resolved_key.strip()
        if not resolved_key:
            raise AuthenticationError(
                "API key is required. Pass api_key=... or set AUTOMARKET_API_KEY."
            )

        normalized_auth = auth_header.strip().lower()
        if normalized_auth not in {"x-api-key", "bearer"}:
            raise ValidationError(
                f"Invalid auth_header {auth_header!r}. Expected 'x-api-key' or 'bearer'."
            )

        if timeout <= 0:
            raise ValidationError("timeout must be positive.")

        self.api_key = resolved_key
        self.base_url = base_url.rstrip("/")
        self.timeout = float(timeout)
        self.auth_header = normalized_auth
        self.user_agent = user_agent

    def _build_headers(self) -> dict[str, str]:
        """Return HTTP headers including authentication."""
        headers = {
            "Accept": "application/json",
            "User-Agent": self.user_agent,
        }
        if self.auth_header == "bearer":
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            headers["X-API-Key"] = self.api_key
        return headers

    def _build_url(self, path: str, params: dict[str, Any] | None = None) -> str:
        """Build a full URL with normalized query parameters."""
        normalized_path = path if path.startswith("/") else f"/{path}"
        url = f"{self.base_url}{normalized_path}"
        if not params:
            return url

        pairs: list[tuple[str, str]] = []
        for key, value in params.items():
            if value is None:
                continue
            if isinstance(value, (list, tuple)):
                for item in value:
                    if item is not None:
                        pairs.append((key, _serialize_param_value(item)))
            else:
                pairs.append((key, _serialize_param_value(value)))

        if not pairs:
            return url
        return f"{url}?{urllib.parse.urlencode(pairs)}"

    @staticmethod
    def _validate_search_params(params: dict[str, Any]) -> None:
        """Validate pagination, offset, and sort constraints before sending a request."""
        page = params.get("page")
        limit = params.get("limit")
        sort = params.get("sort")

        if page is not None:
            if isinstance(page, bool) or not isinstance(page, int) or not (1 <= page <= MAX_PAGE):
                raise ValidationError(f"page must be an integer between 1 and {MAX_PAGE}.")

        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= MAX_LIMIT):
                raise ValidationError(f"limit must be an integer between 1 and {MAX_LIMIT}.")

        effective_page = page if page is not None else 1
        effective_limit = limit if limit is not None else 20
        if (effective_page - 1) * effective_limit >= MAX_OFFSET:
            raise ValidationError(
                f"Pagination offset (page - 1) * limit must be strictly less than {MAX_OFFSET}."
            )

        if sort is not None and sort not in VALID_SORT_VALUES:
            allowed = ", ".join(sorted(VALID_SORT_VALUES))
            raise ValidationError(f"Invalid sort {sort!r}. Allowed values: {allowed}.")

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request and map errors to typed exceptions."""
        url = self._build_url(path, params)
        req = urllib.request.Request(url=url, headers=self._build_headers(), method=method)

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                if not raw:
                    return {}
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise APIError(
                        f"Invalid JSON response from server: {exc}",
                        status_code=getattr(resp, "status", None),
                    ) from exc
                if not isinstance(data, dict):
                    return {"data": data}
                return data
        except urllib.error.HTTPError as exc:
            status = exc.code
            raw_body = ""
            try:
                raw_body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                raw_body = ""

            payload: Any = None
            if raw_body:
                try:
                    payload = json.loads(raw_body)
                except json.JSONDecodeError:
                    payload = raw_body

            msg = _extract_error_message(payload, exc.reason or f"HTTP {status}")

            if status in (401, 403):
                raise AuthenticationError(msg, status_code=status, payload=payload) from exc
            if status == 404:
                raise NotFoundError(msg, status_code=status, payload=payload) from exc
            if status in (400, 422):
                raise ValidationError(msg, status_code=status, payload=payload) from exc
            if status == 429:
                retry_after_raw = exc.headers.get("Retry-After") if exc.headers else None
                retry_after: float | None = None
                if retry_after_raw:
                    try:
                        retry_after = float(retry_after_raw)
                    except ValueError:
                        retry_after = None
                raise RateLimitError(
                    msg,
                    status_code=status,
                    payload=payload,
                    retry_after=retry_after,
                ) from exc
            raise APIError(msg, status_code=status, payload=payload) from exc
        except urllib.error.URLError as exc:
            raise APIError(f"Network error communicating with AutoMarketAPI: {exc.reason}") from exc
        except TimeoutError as exc:
            raise APIError(f"Request timed out after {self.timeout}s") from exc

    def search(
        self,
        *,
        region: str | None = None,
        country: str | None = None,
        source: str | None = None,
        make: str | None = None,
        model: str | None = None,
        q: str | None = None,
        city: str | None = None,
        min_year: int | None = None,
        max_year: int | None = None,
        min_price: float | int | None = None,
        max_price: float | int | None = None,
        min_mileage: int | None = None,
        max_mileage: int | None = None,
        fuel: str | None = None,
        transmission: str | None = None,
        body_type: str | None = None,
        color: str | None = None,
        drivetrain: str | None = None,
        seller_type: str | None = None,
        accident_free: bool | None = None,
        vat_deductible: bool | None = None,
        min_seats: int | None = None,
        min_power_hp: int | None = None,
        max_power_hp: int | None = None,
        min_battery_kwh: float | int | None = None,
        max_co2: float | int | None = None,
        currency: str | None = None,
        sort: str | None = None,
        page: int | None = None,
        limit: int | None = None,
        **extra_params: Any,
    ) -> dict[str, Any]:
        """Search verified vehicle listings globally or on a regional route."""
        if region is None:
            path = "/api/v1/cars/search"
        else:
            normalized_region = region.strip().lower()
            if normalized_region not in REGIONAL_ROUTES:
                available = ", ".join(sorted(REGIONAL_ROUTES))
                raise ValidationError(
                    f"Unsupported region {region!r}. Available regions: {available}."
                )
            path = REGIONAL_ROUTES[normalized_region]

        params: dict[str, Any] = {
            "country": country,
            "source": source,
            "make": make,
            "model": model,
            "q": q,
            "city": city,
            "min_year": min_year,
            "max_year": max_year,
            "min_price": min_price,
            "max_price": max_price,
            "min_mileage": min_mileage,
            "max_mileage": max_mileage,
            "fuel": fuel,
            "transmission": transmission,
            "body_type": body_type,
            "color": color,
            "drivetrain": drivetrain,
            "seller_type": seller_type,
            "accident_free": accident_free,
            "vat_deductible": vat_deductible,
            "min_seats": min_seats,
            "min_power_hp": min_power_hp,
            "max_power_hp": max_power_hp,
            "min_battery_kwh": min_battery_kwh,
            "max_co2": max_co2,
            "currency": currency,
            "sort": sort,
            "page": page,
            "limit": limit,
        }
        params.update(extra_params)
        self._validate_search_params(params)
        return self._request("GET", path, params)

    def iter_search(
        self,
        *,
        region: str | None = None,
        max_pages: int | None = None,
        start_page: int = 1,
        limit: int = MAX_LIMIT,
        **filters: Any,
    ) -> Iterator[dict[str, Any]]:
        """Yield matching vehicles across paginated search responses."""
        if isinstance(start_page, bool) or not isinstance(start_page, int) or not (1 <= start_page <= MAX_PAGE):
            raise ValidationError(f"start_page must be an integer between 1 and {MAX_PAGE}.")
        if max_pages is not None and (isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < 1):
            raise ValidationError("max_pages must be a positive integer.")

        page = start_page
        pages_fetched = 0

        while page <= MAX_PAGE:
            if max_pages is not None and pages_fetched >= max_pages:
                break
            if (page - 1) * limit >= MAX_OFFSET:
                break

            response = self.search(region=region, page=page, limit=limit, **filters)
            items = self._extract_items(response)
            if not items:
                break

            for item in items:
                yield item

            pages_fetched += 1
            if len(items) < limit:
                break
            if response.get("has_more") is False:
                break
            total_pages = response.get("total_pages")
            if isinstance(total_pages, int) and page >= total_pages:
                break

            page += 1

    @staticmethod
    def _extract_items(response: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract the list of vehicle dictionaries from a search payload."""
        for key in ("results", "vehicles", "cars", "items", "data"):
            val = response.get(key)
            if isinstance(val, list):
                return val
        return []

    def get_vehicle(self, car_id: str) -> dict[str, Any]:
        """Fetch full details for a single vehicle by its car_id."""
        if not isinstance(car_id, str) or not car_id.strip():
            raise ValidationError("car_id must be a non-empty string.")
        encoded_id = urllib.parse.quote(car_id.strip(), safe="")
        return self._request("GET", f"/api/v1/cars/{encoded_id}")

    def markets(self) -> dict[str, Any]:
        """Retrieve live per-country listing counts, currencies, and portals."""
        return self._request("GET", "/api/v1/markets")

    def usage(self) -> dict[str, Any]:
        """Retrieve current API key quota and usage statistics."""
        return self._request("GET", "/api/v1/usage")

    def europe(self, **filters: Any) -> dict[str, Any]:
        """Search across European markets (/api/v1/europe/search)."""
        return self.search(region="europe", **filters)

    def germany(self, **filters: Any) -> dict[str, Any]:
        """Search German vehicle listings (/api/v1/germany/search)."""
        return self.search(region="germany", **filters)

    def uk(self, **filters: Any) -> dict[str, Any]:
        """Search UK vehicle listings (/api/v1/uk/search)."""
        return self.search(region="uk", **filters)

    def us(self, **filters: Any) -> dict[str, Any]:
        """Search US vehicle listings (/api/v1/us/search)."""
        return self.search(region="us", **filters)

    def canada(self, **filters: Any) -> dict[str, Any]:
        """Search Canadian vehicle listings (/api/v1/canada/search)."""
        return self.search(region="canada", **filters)

    def japan(self, **filters: Any) -> dict[str, Any]:
        """Search Japanese vehicle listings (/api/v1/japan/search)."""
        return self.search(region="japan", **filters)

    def nordics(self, **filters: Any) -> dict[str, Any]:
        """Search Nordic vehicle listings (/api/v1/nordics/search)."""
        return self.search(region="nordics", **filters)

    def poland(self, **filters: Any) -> dict[str, Any]:
        """Search Polish vehicle listings (/api/v1/poland/search)."""
        return self.search(region="poland", **filters)

    def swiss(self, **filters: Any) -> dict[str, Any]:
        """Search Swiss vehicle listings (/api/v1/swiss/search)."""
        return self.search(region="swiss", **filters)

    def spain(self, **filters: Any) -> dict[str, Any]:
        """Search Spanish vehicle listings (/api/v1/spain/search)."""
        return self.search(region="spain", **filters)

    def italy(self, **filters: Any) -> dict[str, Any]:
        """Search Italian vehicle listings (/api/v1/italy/search)."""
        return self.search(region="italy", **filters)

    def france(self, **filters: Any) -> dict[str, Any]:
        """Search French vehicle listings (/api/v1/france/search)."""
        return self.search(region="france", **filters)

    def netherlands(self, **filters: Any) -> dict[str, Any]:
        """Search Dutch vehicle listings (/api/v1/netherlands/search)."""
        return self.search(region="netherlands", **filters)

    def czechia(self, **filters: Any) -> dict[str, Any]:
        """Search Czech vehicle listings (/api/v1/czechia/search)."""
        return self.search(region="czechia", **filters)

    def slovakia(self, **filters: Any) -> dict[str, Any]:
        """Search Slovak vehicle listings (/api/v1/slovakia/search)."""
        return self.search(region="slovakia", **filters)

    def portugal(self, **filters: Any) -> dict[str, Any]:
        """Search Portuguese vehicle listings (/api/v1/portugal/search)."""
        return self.search(region="portugal", **filters)

    def romania(self, **filters: Any) -> dict[str, Any]:
        """Search Romanian vehicle listings (/api/v1/romania/search)."""
        return self.search(region="romania", **filters)
