"""Unit tests for the AutoMarketAPI Python SDK."""

from __future__ import annotations

import io
import json
import os
import unittest
import urllib.error
import urllib.parse
from email.message import Message
from unittest.mock import MagicMock, patch

from automarketapi import (
    APIError,
    AuthenticationError,
    AutoMarketClient,
    NotFoundError,
    RateLimitError,
    ValidationError,
)


def _mock_response(payload: dict, status: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.read.return_value = json.dumps(payload).encode("utf-8")
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


def _http_error(
    status: int,
    payload: dict | str,
    headers: dict[str, str] | None = None,
) -> urllib.error.HTTPError:
    body = json.dumps(payload) if isinstance(payload, dict) else payload
    msg_headers = Message()
    if headers:
        for k, v in headers.items():
            msg_headers[k] = v
    return urllib.error.HTTPError(
        url="https://api.automarketapi.com/api/v1/cars/search",
        code=status,
        msg="Error",
        hdrs=msg_headers,
        fp=io.BytesIO(body.encode("utf-8")),
    )


class TestClientAuthAndConfig(unittest.TestCase):
    def test_requires_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AuthenticationError):
                AutoMarketClient()

    def test_reads_env_api_key(self) -> None:
        with patch.dict(os.environ, {"AUTOMARKET_API_KEY": "ama_live_YOUR_API_KEY"}, clear=True):
            client = AutoMarketClient()
            self.assertEqual(client.api_key, "ama_live_YOUR_API_KEY")

    def test_invalid_auth_header_raises(self) -> None:
        with self.assertRaises(ValidationError):
            AutoMarketClient(api_key="ama_live_YOUR_API_KEY", auth_header="basic")

    def test_invalid_timeout_raises(self) -> None:
        with self.assertRaises(ValidationError):
            AutoMarketClient(api_key="ama_live_YOUR_API_KEY", timeout=0)

    def test_x_api_key_header_sent(self) -> None:
        client = AutoMarketClient(api_key="ama_live_YOUR_API_KEY")
        with patch("urllib.request.urlopen", return_value=_mock_response({"markets": []})) as mock_open:
            client.markets()
        req = mock_open.call_args.args[0]
        self.assertEqual(req.get_header("X-api-key"), "ama_live_YOUR_API_KEY")
        self.assertIsNone(req.get_header("Authorization"))

    def test_bearer_header_sent(self) -> None:
        client = AutoMarketClient(api_key="ama_live_YOUR_API_KEY", auth_header="bearer")
        with patch("urllib.request.urlopen", return_value=_mock_response({"usage": {}})) as mock_open:
            client.usage()
        req = mock_open.call_args.args[0]
        self.assertEqual(req.get_header("Authorization"), "Bearer ama_live_YOUR_API_KEY")
        self.assertIsNone(req.get_header("X-api-key"))


class TestSearchAndRoutes(unittest.TestCase):
    def setUp(self) -> None:
        self.client = AutoMarketClient(api_key="ama_live_YOUR_API_KEY")

    def test_global_search_url_and_params(self) -> None:
        with patch("urllib.request.urlopen", return_value=_mock_response({"results": []})) as mock_open:
            self.client.search(
                make="Porsche",
                model="911",
                country="DE",
                min_year=2020,
                accident_free=True,
                vat_deductible=False,
                min_battery_kwh=75,
                max_co2=120,
                currency="EUR",
                sort="price_asc",
                page=2,
                limit=25,
                unused=None,
            )
        req = mock_open.call_args.args[0]
        parsed = urllib.parse.urlparse(req.full_url)
        qs = urllib.parse.parse_qs(parsed.query)

        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "api.automarketapi.com")
        self.assertEqual(parsed.path, "/api/v1/cars/search")
        self.assertEqual(qs["make"], ["Porsche"])
        self.assertEqual(qs["model"], ["911"])
        self.assertEqual(qs["country"], ["DE"])
        self.assertEqual(qs["min_year"], ["2020"])
        self.assertEqual(qs["accident_free"], ["true"])
        self.assertEqual(qs["vat_deductible"], ["false"])
        self.assertEqual(qs["min_battery_kwh"], ["75"])
        self.assertEqual(qs["max_co2"], ["120"])
        self.assertEqual(qs["currency"], ["EUR"])
        self.assertEqual(qs["sort"], ["price_asc"])
        self.assertEqual(qs["page"], ["2"])
        self.assertEqual(qs["limit"], ["25"])
        self.assertNotIn("unused", qs)

    def test_regional_convenience_methods(self) -> None:
        regions = [
            "europe",
            "germany",
            "uk",
            "us",
            "canada",
            "japan",
            "nordics",
            "poland",
            "swiss",
            "spain",
            "italy",
            "france",
            "netherlands",
            "czechia",
            "slovakia",
            "portugal",
            "romania",
        ]
        for region in regions:
            with patch("urllib.request.urlopen", return_value=_mock_response({"results": []})) as mock_open:
                method = getattr(self.client, region)
                method(make="BMW")
            req = mock_open.call_args.args[0]
            parsed = urllib.parse.urlparse(req.full_url)
            self.assertEqual(parsed.path, f"/api/v1/{region}/search")

    def test_unknown_region_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.client.search(region="mars")

    def test_get_vehicle_encodes_id(self) -> None:
        with patch("urllib.request.urlopen", return_value=_mock_response({"id": "de/123"})) as mock_open:
            res = self.client.get_vehicle("de/123")
        req = mock_open.call_args.args[0]
        self.assertTrue(req.full_url.endswith("/api/v1/cars/de%2F123"))
        self.assertEqual(res["id"], "de/123")

    def test_get_vehicle_empty_id_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.client.get_vehicle("   ")

    def test_markets_and_usage_endpoints(self) -> None:
        with patch("urllib.request.urlopen", return_value=_mock_response({"total": 8000000})) as mock_open:
            self.client.markets()
        self.assertTrue(mock_open.call_args.args[0].full_url.endswith("/api/v1/markets"))

        with patch("urllib.request.urlopen", return_value=_mock_response({"remaining": 950})) as mock_open:
            self.client.usage()
        self.assertTrue(mock_open.call_args.args[0].full_url.endswith("/api/v1/usage"))


class TestValidationAndPagination(unittest.TestCase):
    def setUp(self) -> None:
        self.client = AutoMarketClient(api_key="ama_live_YOUR_API_KEY")

    def test_pagination_bounds(self) -> None:
        with self.assertRaises(ValidationError):
            self.client.search(page=0)
        with self.assertRaises(ValidationError):
            self.client.search(page=41)
        with self.assertRaises(ValidationError):
            self.client.search(limit=0)
        with self.assertRaises(ValidationError):
            self.client.search(limit=61)
        with self.assertRaises(ValidationError):
            self.client.search(sort="invalid_sort")

    def test_valid_max_pagination_bound(self) -> None:
        with patch("urllib.request.urlopen", return_value=_mock_response({"results": []})) as mock_open:
            self.client.search(page=40, limit=60)
        self.assertEqual(mock_open.call_count, 1)

    def test_iter_search_paginates_until_short_page(self) -> None:
        page1 = {"results": [{"id": "1"}, {"id": "2"}], "has_more": True}
        page2 = {"results": [{"id": "3"}], "has_more": False}

        with patch("urllib.request.urlopen", side_effect=[_mock_response(page1), _mock_response(page2)]) as mock_open:
            items = list(self.client.iter_search(region="germany", make="Audi", limit=2))

        self.assertEqual([item["id"] for item in items], ["1", "2", "3"])
        self.assertEqual(mock_open.call_count, 2)

    def test_iter_search_respects_max_pages(self) -> None:
        page1 = {"results": [{"id": "1"}, {"id": "2"}], "has_more": True}
        page2 = {"results": [{"id": "3"}, {"id": "4"}], "has_more": True}

        with patch("urllib.request.urlopen", side_effect=[_mock_response(page1), _mock_response(page2)]) as mock_open:
            items = list(self.client.iter_search(limit=2, max_pages=1))

        self.assertEqual([item["id"] for item in items], ["1", "2"])
        self.assertEqual(mock_open.call_count, 1)


class TestErrorHandling(unittest.TestCase):
    def setUp(self) -> None:
        self.client = AutoMarketClient(api_key="ama_live_YOUR_API_KEY")

    def test_http_401_raises_authentication_error(self) -> None:
        err = _http_error(401, {"detail": "Invalid API key"})
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(AuthenticationError) as ctx:
                self.client.markets()
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn("Invalid API key", str(ctx.exception))

    def test_http_404_raises_not_found_error(self) -> None:
        err = _http_error(404, {"detail": "Vehicle not found"})
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(NotFoundError):
                self.client.get_vehicle("missing-id")

    def test_http_422_raises_validation_error(self) -> None:
        err = _http_error(422, {"detail": "Invalid filter"})
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(ValidationError):
                self.client.search(make="BMW")

    def test_http_429_raises_rate_limit_error_with_retry_after(self) -> None:
        err = _http_error(429, {"detail": "Rate limit exceeded"}, headers={"Retry-After": "12"})
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RateLimitError) as ctx:
                self.client.search(make="BMW")
        self.assertEqual(ctx.exception.retry_after, 12.0)

    def test_http_500_raises_api_error(self) -> None:
        err = _http_error(500, {"detail": "Internal server error"})
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(APIError):
                self.client.usage()

    def test_url_error_raises_api_error(self) -> None:
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("DNS failure")):
            with self.assertRaises(APIError):
                self.client.markets()


if __name__ == "__main__":
    unittest.main()
