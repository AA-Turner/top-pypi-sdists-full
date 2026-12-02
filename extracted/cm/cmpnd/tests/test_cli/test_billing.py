"""Tests for cmpnd.cli.commands.billing: the caller's own Pro subscription."""

from __future__ import annotations

from argparse import Namespace

import pytest

from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import billing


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
        "terms_version": "2026-11-04-draft",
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

    def test_accept_with_yes_sends_an_explicit_acceptance_of_the_offer_shown(self, mock_client):
        mock_client.get.return_value = self.OFFER
        mock_client.post.return_value = {"accepted_at": "2026-11-23T12:00:00Z"}
        billing.handle_billing_accept(mock_client, Namespace(yes=True))
        mock_client.get.assert_called_once_with("/api/v1/account/billing/offer")
        mock_client.post.assert_called_once_with(
            "/api/v1/account/billing/acceptance",
            json={
                "accepted": True,
                "plan": "pro",
                "terms_version": "2026-11-04-draft",
                "price": self.OFFER["price"],
            },
        )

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
            "2026-11-04-draft (provisional",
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
