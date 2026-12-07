"""Tests for cmpnd.cli.commands.billing: the caller's own Pro subscription."""

from __future__ import annotations

import json
import os
from argparse import Namespace
from collections.abc import Callable
from typing import Any
from unittest import mock

import httpx
import pytest

from cmpnd.cli import main
from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import billing

_REAL_CLIENT = httpx.Client


def _billing_serve(offer: dict[str, Any]) -> Callable[[httpx.Request], httpx.Response]:
    """Answer the offer read and the acceptance the way serve does."""

    def answer(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path == "/api/v1/account/billing/offer":
            return httpx.Response(200, json=offer)
        if request.method == "POST" and request.url.path == "/api/v1/account/billing/acceptance":
            body = json.loads(request.content)
            return httpx.Response(
                201, json={"accepted_at": "2026-11-23T12:00:00Z", "auto_renew": body.get("auto_renew", True)}
            )
        return httpx.Response(404, json={"error": "not found"})

    return answer


def _run(
    argv: list[str], answer: Callable[[httpx.Request], httpx.Response], monkeypatch: pytest.MonkeyPatch
) -> list[httpx.Request]:
    """Run `cmpnd argv` through a real ApiClient over a captured transport and return the requests sent."""
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return answer(request)

    def client(**kw: Any) -> httpx.Client:
        # The injected transport carries its own routing, as network.client_kwargs
        # gives a test's transport: proxy mounts would route ahead of it.
        kw.pop("mounts", None)
        return _REAL_CLIENT(**kw, transport=httpx.MockTransport(handle))

    monkeypatch.setattr(httpx, "Client", client)
    env = {"CMPND_API_KEY": "k", "CMPND_ENDPOINT": "http://serve.test"}
    clean = {k: v for k, v in os.environ.items() if k not in ("CMPND_CLI_ADMIN", "CMPND_API_KEY", "CMPND_ENDPOINT")}
    with mock.patch("sys.argv", ["cmpnd", *argv]), mock.patch.dict(os.environ, {**clean, **env}, clear=True):
        try:
            main()
        except SystemExit as exit_:
            if exit_.code not in (0, None):
                raise
    return sent


class TestBilling:
    def test_show_reads_the_callers_plan_and_subscription(self, mock_client):
        mock_client.get.return_value = {"plan": "free", "subscription": None}
        result = billing.handle_billing_show(mock_client, Namespace())
        mock_client.get.assert_called_once_with("/api/v1/account/billing")
        assert result == {"plan": "free", "subscription": None}

    def test_billing_is_registered(self, mock_client):
        from argparse import ArgumentParser

        parser = ArgumentParser()
        billing.register(parser.add_subparsers())
        for verb, handler in [
            ("show", billing.handle_billing_show),
            ("accept", billing.handle_billing_accept),
            ("checkout", billing.handle_billing_checkout),
            ("portal", billing.handle_billing_portal),
            ("cancel", billing.handle_billing_cancel),
            ("resume", billing.handle_billing_resume),
        ]:
            assert parser.parse_args(["billing", verb]).func is handler

    OFFER = {
        "plan": "pro",
        "price": {"lookup_key": "pro_monthly", "unit_amount": 3000, "currency": "usd", "interval": "month"},
        "terms_version": "2026-12-07",
        "terms_provisional": True,
        "auto_renews": True,
        "cancel_takes_effect": "period_end",
        "refundable": False,
        "how_to_cancel": "Cancel at any time.",
        "disclosures": [
            "Fees are payable monthly in advance, are non-refundable, and exclude taxes.",
            "The subscription renews automatically.",
            "AI provider charges are separate.",
        ],
    }

    @pytest.mark.parametrize(
        ("flags", "auto_renew"),
        [([], True), (["--no-auto-renew"], False)],
    )
    def test_accept_with_yes_sends_an_explicit_acceptance_of_the_offer_shown(self, monkeypatch, flags, auto_renew):
        """`cmpnd billing accept --yes` puts the offer it showed and the renewal choice on the wire.

        Serve treats a missing auto_renew as renewing, but the CLI states the
        choice either way, so the acceptance records what the user chose.
        """
        sent = _run(["billing", "accept", "--yes", *flags], _billing_serve(self.OFFER), monkeypatch)
        assert [(r.method, r.url.path) for r in sent] == [
            ("GET", "/api/v1/account/billing/offer"),
            ("POST", "/api/v1/account/billing/acceptance"),
        ]
        assert json.loads(sent[1].content) == {
            "accepted": True,
            "auto_renew": auto_renew,
            "plan": "pro",
            "terms_version": "2026-12-07",
            "price": self.OFFER["price"],
        }

    def test_accept_with_no_auto_renew_off_a_terminal_names_the_one_period(self, mock_client, monkeypatch):
        mock_client.get.return_value = self.OFFER
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        with pytest.raises(CliError) as exc:
            billing.handle_billing_accept(mock_client, Namespace(yes=False, auto_renew=False))
        assert "Renewal off: you buy one month, then Pro ends and nothing more is charged." in str(exc.value)
        mock_client.post.assert_not_called()

    def test_no_auto_renew_parses_to_renewal_off(self):
        from argparse import ArgumentParser

        parser = ArgumentParser()
        billing.register(parser.add_subparsers())
        assert parser.parse_args(["billing", "accept"]).auto_renew is True
        assert parser.parse_args(["billing", "accept", "--no-auto-renew"]).auto_renew is False

    def test_accept_off_a_terminal_without_yes_shows_the_terms_and_refuses(self, mock_client, monkeypatch):
        mock_client.get.return_value = self.OFFER
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        with pytest.raises(CliError) as exc:
            billing.handle_billing_accept(mock_client, Namespace(yes=False))
        text = str(exc.value)
        for fact in [
            "30.00 USD per month",
            "non-refundable",
            "renews automatically",
            "AI provider charges are separate",
            "2026-12-07 (provisional",
            "--yes",
        ]:
            assert fact in text
        mock_client.post.assert_not_called()

    def test_accept_at_a_terminal_needs_a_typed_yes(self, mock_client, monkeypatch):
        mock_client.get.return_value = self.OFFER
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _prompt: "y")
        with pytest.raises(CliError):
            billing.handle_billing_accept(mock_client, Namespace(yes=False))
        mock_client.post.assert_not_called()
        monkeypatch.setattr("builtins.input", lambda _prompt: "yes")
        billing.handle_billing_accept(mock_client, Namespace(yes=False))
        assert mock_client.post.call_args.kwargs["json"]["accepted"] is True

    @pytest.mark.parametrize(
        ("handler", "path"),
        [
            (billing.handle_billing_checkout, "/api/v1/account/billing/checkout"),
            (billing.handle_billing_portal, "/api/v1/account/billing/portal"),
            (billing.handle_billing_cancel, "/api/v1/account/billing/cancel"),
            (billing.handle_billing_resume, "/api/v1/account/billing/resume"),
        ],
    )
    def test_actions_post_their_route(self, mock_client, handler, path):
        mock_client.post.return_value = {"url": "https://checkout.stripe.test/cs_1"}
        assert handler(mock_client, Namespace()) == {"url": "https://checkout.stripe.test/cs_1"}
        mock_client.post.assert_called_once_with(path)

    @pytest.mark.parametrize("verb", ["show", "accept", "checkout", "portal", "cancel", "resume"])
    def test_no_command_names_an_organization(self, monkeypatch, verb):
        """Billing acts on the account the key reaches: nothing names an org on the wire."""

        def answer(request):
            if request.url.path.endswith("/offer"):
                return httpx.Response(200, json=self.OFFER)
            return httpx.Response(200, json={})

        flags = ["--yes"] if verb == "accept" else []
        sent = _run(["billing", verb, *flags], answer, monkeypatch)
        for request in sent:
            assert "org_id" not in request.url.params
            assert b"org_id" not in request.content

    @pytest.mark.parametrize("verb", ["show", "accept", "checkout", "cancel", "resume"])
    def test_billing_takes_no_org_option(self, verb):
        from argparse import ArgumentParser

        parser = ArgumentParser()
        billing.register(parser.add_subparsers())
        with pytest.raises(SystemExit):
            parser.parse_args(["billing", verb, "--org-id", "org_owned"])
