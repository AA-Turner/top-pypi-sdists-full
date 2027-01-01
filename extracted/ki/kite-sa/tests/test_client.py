import json
import os
import pathlib
import unittest
import urllib.error

import kite_sa
from kite_sa import Kite, KiteError
from kite_sa import client as client_module
from kite_sa.client import _Response, encode_query


class FakeTransport:
    """Answers from a queue and records the requests."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, request, timeout):
        self.requests.append(request)
        reply = self.replies.pop(0) if self.replies else (200, {}, {})
        if isinstance(reply, Exception):
            raise reply
        status, headers, body = reply
        return _Response(status, headers, json.dumps(body).encode())


def client(transport, **kw):
    c = Kite("dk_live_test", base_url="https://api.test/v1", transport=transport, **kw)
    c._sleep = lambda s: None  # no real waiting in tests
    return c


class EncodeQueryTest(unittest.TestCase):
    def test_lists_bools_and_none(self):
        self.assertEqual(
            encode_query({"city": "riyadh", "property_type": ["apartment", "villa"], "furnished": True, "beds": None}),
            "?city=riyadh&property_type=apartment%2Cvilla&furnished=true",
        )
        self.assertEqual(encode_query({}), "")


class ClientTest(unittest.TestCase):
    def test_sends_bearer_key_and_parses_json(self):
        t = FakeTransport((200, {}, {"data": [{"slug": "riyadh"}]}))
        self.assertEqual(client(t).cities.list(), {"data": [{"slug": "riyadh"}]})
        self.assertEqual(t.requests[0].full_url, "https://api.test/v1/cities")
        self.assertEqual(t.requests[0].get_header("Authorization"), "Bearer dk_live_test")

    def test_needs_a_key(self):
        saved = os.environ.pop("KITE_API_KEY", None)
        try:
            with self.assertRaises(ValueError):
                Kite()
        finally:
            if saved is not None:
                os.environ["KITE_API_KEY"] = saved

    def test_interrupted_response_retries_same_write(self):
        from http.client import IncompleteRead
        t = FakeTransport(IncompleteRead(b"{", 3), (200, {}, {"ok": True}))
        self.assertEqual(client(t).request("POST", "/exports", body={}), {"ok": True})
        keys = [req.get_header("Idempotency-key") for req in t.requests]
        self.assertTrue(keys[0])
        self.assertEqual(keys, [keys[0], keys[0]])

    def test_retries_429_and_5xx(self):
        t = FakeTransport(
            (429, {"Retry-After": "2"}, {"error": {"code": "rate_limited"}}),
            (503, {}, {}),
            (200, {}, {"data": []}),
        )
        waits = []
        c = client(t)
        c._sleep = waits.append
        self.assertEqual(c.enums(), {"data": []})
        self.assertEqual(len(t.requests), 3)
        self.assertEqual(waits[0], 2.0)

    def test_does_not_wait_out_a_monthly_quota(self):
        t = FakeTransport(
            (
                429,
                {"Retry-After": "86400", "X-Request-Id": "req_1"},
                {"error": {"type": "rate_limit_error", "code": "monthly_quota_exceeded", "message": "over"}},
            )
        )
        with self.assertRaises(KiteError) as ctx:
            client(t).enums()
        e = ctx.exception
        self.assertEqual((e.status, e.code, e.request_id, e.retry_after), (429, "monthly_quota_exceeded", "req_1", 86400.0))
        self.assertEqual(len(t.requests), 1)

    def test_http_date_retry_after(self):
        from email.utils import formatdate
        from time import time

        t = FakeTransport((503, {"Retry-After": formatdate(time() + 180, usegmt=True)}, {}))
        with self.assertRaises(KiteError) as ctx:
            client(t).enums()
        self.assertGreater(ctx.exception.retry_after, 60)
        self.assertEqual(len(t.requests), 1)

    def test_client_errors_are_not_retried(self):
        t = FakeTransport((400, {}, {"error": {"type": "invalid_request", "code": "unknown_parameter", "param": "bed"}}))
        with self.assertRaises(KiteError) as ctx:
            client(t).listings.count(city="riyadh", listing_type="rent", bed=2)
        self.assertEqual(ctx.exception.param, "bed")
        self.assertEqual(len(t.requests), 1)

    def test_network_errors_retry_then_raise(self):
        t = FakeTransport(urllib.error.URLError("down"), urllib.error.URLError("down"))
        with self.assertRaises(urllib.error.URLError):
            client(t, max_retries=1).enums()
        self.assertEqual(len(t.requests), 2)

    def test_post_reuses_one_generated_idempotency_key_across_retries(self):
        t = FakeTransport(urllib.error.URLError("lost"), (503, {}, {}), (200, {}, {"data": {}}))
        client(t).organization.keys.create(name="ci")
        keys = [r.get_header("Idempotency-key") for r in t.requests]
        self.assertEqual(len(keys), 3)
        self.assertTrue(keys[0])
        self.assertEqual(len(set(keys)), 1)
        # A separate call is a separate write: it gets its own key.
        t2 = FakeTransport()
        c = client(t2)
        c.organization.keys.create(name="a")
        c.organization.keys.create(name="b")
        self.assertNotEqual(t2.requests[0].get_header("Idempotency-key"), t2.requests[1].get_header("Idempotency-key"))

    def test_caller_idempotency_key_is_sent_on_every_attempt(self):
        t = FakeTransport((502, {}, {}), (200, {}, {}))
        client(t).organization.keys.create(name="ci", idempotency_key="mine-1")
        self.assertEqual([r.get_header("Idempotency-key") for r in t.requests], ["mine-1", "mine-1"])
        t = FakeTransport()
        client(t).organization.keys.revoke("key_1", idempotency_key="mine-2")
        self.assertEqual(t.requests[0].get_header("Idempotency-key"), "mine-2")

    def test_get_sends_no_idempotency_key_and_headers_cannot_replace_auth(self):
        t = FakeTransport()
        client(t).request("GET", "/enums", headers={"Authorization": "Bearer other", "X-Extra": "1"})
        r = t.requests[0]
        self.assertIsNone(r.get_header("Idempotency-key"))
        self.assertEqual(r.get_header("Authorization"), "Bearer dk_live_test")
        self.assertEqual(r.get_header("X-extra"), "1")

    def test_non_object_error_bodies_become_retryable_kite_errors(self):
        for body in (b"null", b"[]", b'{"error":"str"}', b'"x"', b"not json"):
            with self.subTest(body=body):
                raw = lambda request, timeout, body=body: _Response(503, {}, body)
                with self.assertRaises(KiteError) as ctx:
                    client(raw, max_retries=0).enums()
                self.assertEqual((ctx.exception.status, ctx.exception.code), (503, "http_503"))
                calls = []

                def flaky(request, timeout, body=body, calls=calls):
                    calls.append(1)
                    return _Response(503, {}, body) if len(calls) == 1 else _Response(200, {}, b"{}")

                self.assertEqual(client(flaky).enums(), {})
                self.assertEqual(len(calls), 2)

    def test_sync_preserves_timestamp_and_id_across_windows_and_runs(self):
        stamp = "2026-12-14T09:00:00.123456Z"

        def page(i, more):
            return (200, {}, {"data": [{"id": i, "updated_at": stamp}],
                              "pagination": {"has_more": False, "result_window_reached": more}})

        t = FakeTransport(page(7, True), page(8, False), (200, {}, {"data": []}))
        c = client(t)
        filters = dict(city="riyadh", listing_type="rent")
        pages = list(c.listings.sync(**filters))
        self.assertEqual([p["checkpoint"]["updated_after_id"] for p in pages], [7, 8])
        self.assertEqual(list(c.listings.sync(**filters, **pages[-1]["checkpoint"])), [])
        self.assertIn("sort=updated_asc", t.requests[0].full_url)
        for request, i in zip(t.requests[1:], [7, 8]):
            self.assertIn("updated_after_id=" + str(i), request.full_url)
            self.assertIn("updated_since=" + urllib.parse.quote(stamp), request.full_url)
            self.assertNotIn("cursor=", request.full_url)

    def test_search_all_follows_cursors(self):
        def page(ids, nxt):
            return (200, {}, {"data": [{"id": i} for i in ids], "pagination": {"next_cursor": nxt, "has_more": nxt is not None}})

        t = FakeTransport(page([1, 2], "c2"), page([3], None))
        ids = [l["id"] for l in client(t).listings.search_all(city="riyadh", listing_type="rent", limit=2)]
        self.assertEqual(ids, [1, 2, 3])
        self.assertIn("cursor=c2", t.requests[1].full_url)


class PaginateTest(unittest.TestCase):
    def test_paginate_follows_any_cursor_endpoint(self):
        def page(ids, nxt):
            return (200, {}, {"data": [{"id": i} for i in ids], "pagination": {"next_cursor": nxt, "has_more": nxt is not None}})

        t = FakeTransport(page([1, 2], "c2"), page([3], None))
        c = client(t)
        ids = [r["id"] for r in c.paginate(c.transactions.search, city="riyadh")]
        self.assertEqual(ids, [1, 2, 3])
        self.assertIn("/transactions?city=riyadh", t.requests[0].full_url)
        self.assertIn("cursor=c2", t.requests[1].full_url)

    def test_paginate_nested_advertisers(self):
        def page(name, nxt):
            return (200, {}, {"data": {"totals": {"advertisers": 2}, "advertisers": [{"name": name}]},
                              "pagination": {"next_cursor": nxt, "has_more": nxt is not None}})

        t = FakeTransport(page("Office A", "c2"), page("Office B", None))
        c = client(t)
        names = [r["name"] for r in c.paginate(c.analytics.advertisers, city="riyadh", listing_type="rent")]
        self.assertEqual(names, ["Office A", "Office B"])
        self.assertIn("cursor=c2", t.requests[1].full_url)

    def test_paginate_with_a_path_argument(self):
        t = FakeTransport((200, {}, {"data": [{"id": 1}], "pagination": {"next_cursor": None, "has_more": False}}))
        c = client(t)
        self.assertEqual([r["id"] for r in c.paginate(lambda **p: c.projects.units(42, **p), beds=2)], [1])
        self.assertIn("/projects/42/units?beds=2", t.requests[0].full_url)


if __name__ == "__main__":
    unittest.main()


class TestUserAgent(unittest.TestCase):
    """The hardcoded string drifted from __version__ once; keep them together."""

    def test_matches_the_package_version(self) -> None:
        import tomllib

        root = pathlib.Path(__file__).resolve().parents[1]
        with open(root / "pyproject.toml", "rb") as fh:
            version = tomllib.load(fh)["project"]["version"]
        self.assertEqual(kite_sa.__version__, version)
        self.assertEqual(client_module._user_agent(), f"kite-sa-python/{version}")
