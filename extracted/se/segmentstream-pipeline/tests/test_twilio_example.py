"""Exercise the optional workspace report without credentials or calls to Twilio."""

import runpy
from pathlib import Path

import httpx
import pytest
from segmentstream_connections import TwilioConnection

example = runpy.run_path(str(Path(__file__).parents[1] / "examples/twilio/account.py"))
account = example["account"]


class FixtureConnection:
    def __init__(self, respond):
        self.apis = TwilioConnection(key="twilio", account_sid="AC" + "1" * 32).apis
        self.transport = httpx.MockTransport(respond)

    def get_http_client(self, api="api"):
        return httpx.Client(base_url=self.apis[api], transport=self.transport)


def test_paginated_account_report_does_not_follow_provider_urls_or_print_raw_results():
    def respond(request):
        assert request.method == "GET"
        url = request.url
        if url.host == "messaging.twilio.com":
            assert url.path == "/v2/Channels/Senders"
            assert url.params["Channel"] == "whatsapp"
            if "PageToken" not in url.params:
                return httpx.Response(
                    200,
                    json={
                        "senders": [],
                        "meta": {
                            "next_page_url": "https://untrusted.example/?PageToken=WA1&Channel=sms"
                        },
                    },
                )
            assert url.params["PageToken"] == "WA1"
            return httpx.Response(
                200,
                json={
                    "senders": [
                        {"sender_id": "whatsapp:+12025550102", "status": "PENDING_VERIFICATION"}
                    ],
                    "meta": {"next_page_url": None},
                },
            )
        assert url.host == "api.twilio.com"
        assert url.path.startswith("/2010-04-01/Accounts/AC" + "1" * 32 + "/")
        if url.path.endswith("/Balance.json"):
            return httpx.Response(200, json={"balance": "-1.41", "currency": "USD"})
        if url.path.endswith("/Usage/Records/ThisMonth.json"):
            assert url.params["Category"] == "totalprice"
            return httpx.Response(
                200,
                json={
                    "usage_records": [
                        {"category": "totalprice", "price": "0.00217", "price_unit": "usd"}
                    ]
                },
            )
        assert url.path.endswith("/IncomingPhoneNumbers.json")
        if "PageToken" not in url.params:
            return httpx.Response(
                200,
                json={
                    "incoming_phone_numbers": [
                        {
                            "phone_number": "+12025550101",
                            "voice_url": "private",
                            "capabilities": {"voice": True, "sms": False},
                        }
                    ],
                    "next_page_uri": "/ignored?PageToken=PN1",
                },
            )
        assert url.params["PageToken"] == "PN1"
        return httpx.Response(
            200,
            json={
                "incoming_phone_numbers": [
                    {"phone_number": "+12025550102", "capabilities": {"SMS": True}}
                ],
                "next_page_uri": None,
            },
        )

    assert account(FixtureConnection(respond)) == {
        "numbers": [
            {
                "number": "+12025550101",
                "voice": True,
                "sms": False,
                "whatsapp_sender": "not listed",
            },
            {
                "number": "+12025550102",
                "voice": None,
                "sms": True,
                "whatsapp_sender": "PENDING_VERIFICATION",
            },
        ],
        "balance": "-1.41 USD",
        "usage_this_month": "0.00217 USD",
    }


@pytest.mark.parametrize("mode", ["denied", "repeated_page", "malformed"])
def test_missing_permissions_or_incomplete_senders_stay_unknown(mode):
    def respond(request):
        if request.url.path.endswith("/IncomingPhoneNumbers.json"):
            return httpx.Response(
                200,
                json={
                    "incoming_phone_numbers": [{"phone_number": "+12025550101"}],
                    "next_page_uri": None,
                },
            )
        if request.url.path.endswith("/Senders") and mode == "repeated_page":
            return httpx.Response(
                200, json={"senders": [], "meta": {"next_page_url": "?PageToken=loop"}}
            )
        if mode == "malformed":
            return httpx.Response(200, content=b"not json")
        return httpx.Response(403, json={"message": "sensitive details"})

    assert account(FixtureConnection(respond)) == {
        "numbers": [
            {"number": "+12025550101", "voice": None, "sms": None, "whatsapp_sender": None}
        ],
        "balance": None,
        "usage_this_month": None,
    }


def test_empty_account_and_explicit_zero_are_not_access_failures():
    def respond(request):
        assert request.url.host == "api.twilio.com"
        return httpx.Response(
            200,
            json={
                "balance": "0",
                "currency": "eur",
                "incoming_phone_numbers": [],
                "next_page_uri": None,
                "usage_records": [{"category": "sms", "price": "0", "price_unit": "usd"}],
            },
        )

    assert account(FixtureConnection(respond)) == {
        "numbers": [],
        "balance": "0 EUR",
        "usage_this_month": None,
    }
