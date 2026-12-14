"""Tests for cmpnd.cli.commands.admin (platform-operator org bootstrap)."""

from __future__ import annotations

import json
from argparse import Namespace
from collections.abc import Callable
from functools import partial
from unittest import mock

import httpx
import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import admin


class TestAdminOrg:
    def test_create_posts_name_and_github_login(self, mock_client):
        mock_client.post.return_value = {"id": "o_1", "name": "Acme", "github_login": "acme"}
        result = admin.handle_org_create(mock_client, Namespace(name="Acme", github_login="acme", owner_email=""))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations",
            json={"name": "Acme", "github_login": "acme"},
        )
        assert result["github_login"] == "acme"

    def test_create_without_owner_email_sends_no_owner_email(self, mock_client):
        mock_client.post.return_value = {"id": "o_1"}
        admin.handle_org_create(mock_client, Namespace(name="Acme", github_login="", owner_email=""))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations",
            json={"name": "Acme", "github_login": ""},
        )

    def test_create_with_owner_email_prepares_the_org_for_its_customer(self, mock_client):
        mock_client.post.return_value = {
            "id": "o_1",
            "owner_invite": {"role": "owner", "email": "founder@acme.com", "url": "https://x/auth/invite/t"},
        }
        result = admin.handle_org_create(
            mock_client, Namespace(name="Acme", github_login="", owner_email="founder@acme.com")
        )
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations",
            json={"name": "Acme", "github_login": "", "owner_email": "founder@acme.com"},
        )
        assert result["owner_invite"]["role"] == "owner"

    def test_invite_owner_posts_email(self, mock_client):
        mock_client.post.return_value = {"role": "owner", "email": "founder@acme.com"}
        result = admin.handle_org_invite_owner(mock_client, Namespace(org_id="o_1", email="founder@acme.com"))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/owner-invite",
            json={"email": "founder@acme.com"},
        )
        assert result["role"] == "owner"

    def test_revoke_invite_posts_email(self, mock_client):
        mock_client.post.return_value = {"org_id": "o_1", "email": "founder@acme.com", "revoked": 1}
        result = admin.handle_org_revoke_invite(mock_client, Namespace(org_id="o_1", email="founder@acme.com"))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/owner-invite/revoke",
            json={"email": "founder@acme.com"},
        )
        assert result["revoked"] == 1

    def test_create_parser_accepts_owner_email(self):
        from argparse import ArgumentParser

        parser = ArgumentParser()
        admin.register(parser.add_subparsers())
        args = parser.parse_args(["admin", "org", "create", "Acme", "--owner-email", "founder@acme.com"])
        assert args.owner_email == "founder@acme.com"
        assert args.func is admin.handle_org_create
        args = parser.parse_args(["admin", "org", "invite", "o_1", "founder@acme.com"])
        assert args.func is admin.handle_org_invite_owner
        args = parser.parse_args(["admin", "org", "revoke-invite", "o_1", "founder@acme.com"])
        assert args.func is admin.handle_org_revoke_invite

    def test_set_owner_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None  # 204 No Content
        result = admin.handle_org_set_owner(mock_client, Namespace(org_id="o_1", email="owner@acme.com"))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/owner",
            json={"email": "owner@acme.com"},
        )
        assert result == {"org_id": "o_1", "owner": "owner@acme.com"}

    def test_list_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"organizations": []}
        result = admin.handle_org_list(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/admin/organizations")
        assert result == {"organizations": []}

    def test_list_filters_by_plan(self, mock_client):
        mock_client.get.return_value = {"organizations": [{"id": "o_1", "plan": "free"}]}
        args = _parse("org", "list", "--plan", "free")
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/organizations", params={"plan": "free"})
        assert result["organizations"][0]["plan"] == "free"

    def test_list_reads_every_page_and_keeps_the_plan(self, mock_client):
        mock_client.get.side_effect = [
            {"organizations": [{"id": "o_first"}], "next_cursor": "cursor1"},
            {"organizations": [{"id": "o_second"}]},
        ]
        args = _parse("org", "list", "--plan", "free")
        assert args.func(mock_client, args) == {"organizations": [{"id": "o_first"}, {"id": "o_second"}]}
        assert mock_client.get.call_args_list == [
            mock.call("/api/v1/admin/organizations", params={"plan": "free"}),
            mock.call("/api/v1/admin/organizations", params={"plan": "free", "cursor": "cursor1"}),
        ]

    def test_list_sends_any_plan_name_for_serve_to_check(self, mock_client):
        mock_client.get.return_value = {"organizations": []}
        args = _parse("org", "list", "--plan", "platinum")
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/organizations", params={"plan": "platinum"})

    def test_get_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"id": "o_1", "name": "Acme"}
        result = admin.handle_org_show(mock_client, Namespace(org_id="o_1"))
        mock_client.get.assert_called_once_with("/api/v1/admin/organizations/o_1")
        assert result["name"] == "Acme"

    def test_set_limit_patches_max_members(self, mock_client):
        mock_client.patch.return_value = {"id": "o_1", "max_members": 25}
        result = admin.handle_org_set_limit(mock_client, Namespace(org_id="o_1", max=25))
        mock_client.patch.assert_called_once_with(
            "/api/v1/admin/organizations/o_1",
            json={"max_members": 25},
        )
        assert result["max_members"] == 25

    def test_set_github_login_patches_login(self, mock_client):
        mock_client.patch.return_value = {"id": "o_1", "github_login": "acme"}
        result = admin.handle_org_set_github_login(mock_client, Namespace(org_id="o_1", login="acme"))
        mock_client.patch.assert_called_once_with(
            "/api/v1/admin/organizations/o_1",
            json={"github_login": "acme"},
        )
        assert result["github_login"] == "acme"

    def test_set_github_login_empty_string_unlinks(self, mock_client):
        # An empty login passes through verbatim to unlink the org.
        mock_client.patch.return_value = {"id": "o_1", "github_login": ""}
        admin.handle_org_set_github_login(mock_client, Namespace(org_id="o_1", login=""))
        mock_client.patch.assert_called_once_with(
            "/api/v1/admin/organizations/o_1",
            json={"github_login": ""},
        )

    def test_elect_owner_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None  # 204 No Content
        result = admin.handle_org_elect_owner(mock_client, Namespace(github_login="acme", user_id="u_1"))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/organizations/elect-owner",
            json={"github_login": "acme", "user_id": "u_1"},
        )
        assert result == {"elected": "u_1", "github_login": "acme"}


class TestAdminUser:
    def test_list_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"users": []}
        result = admin.handle_user_list(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/admin/users")
        assert result == {"users": []}

    def test_get_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"id": "u_1", "email": "a@acme.com"}
        result = admin.handle_user_show(mock_client, Namespace(id="u_1"))
        mock_client.get.assert_called_once_with("/api/v1/admin/users/u_1")
        assert result["email"] == "a@acme.com"

    def test_create_without_password_omits_password(self, mock_client):
        mock_client.post.return_value = {"id": "u_1", "email": "a@acme.com"}
        result = admin.handle_user_create(
            mock_client,
            Namespace(email="a@acme.com", name="Ann", org_id="o_1", password="", admin=False),
        )
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/users",
            json={"email": "a@acme.com", "name": "Ann", "org_id": "o_1", "is_admin": False},
        )
        assert result["id"] == "u_1"

    def test_create_with_password_includes_password(self, mock_client):
        mock_client.post.return_value = {"id": "u_2", "email": "b@acme.com"}
        admin.handle_user_create(
            mock_client,
            Namespace(email="b@acme.com", name="", org_id="", password="s3cret", admin=True),
        )
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/users",
            json={
                "email": "b@acme.com",
                "name": "",
                "org_id": "",
                "is_admin": True,
                "password": "s3cret",
            },
        )

    def test_approve_parser_takes_an_optional_org(self):
        from argparse import ArgumentParser

        parser = ArgumentParser()
        admin.register(parser.add_subparsers())
        args = parser.parse_args(["admin", "user", "approve", "u_1", "--org-id", "o_2"])
        assert args.org_id == "o_2"
        assert args.func is admin.handle_user_approve
        assert parser.parse_args(["admin", "user", "approve", "u_1"]).org_id == ""

    def test_promote_patches_is_admin_true(self, mock_client):
        mock_client.patch.return_value = {"id": "u_1", "is_admin": True}
        result = admin.handle_user_promote(mock_client, Namespace(id="u_1"))
        mock_client.patch.assert_called_once_with("/api/v1/admin/users/u_1", json={"is_admin": True})
        assert result["is_admin"] is True

    def test_demote_patches_is_admin_false(self, mock_client):
        mock_client.patch.return_value = {"id": "u_1", "is_admin": False}
        result = admin.handle_user_demote(mock_client, Namespace(id="u_1"))
        mock_client.patch.assert_called_once_with("/api/v1/admin/users/u_1", json={"is_admin": False})
        assert result["is_admin"] is False

    def test_reject_posts_org_id_and_confirms(self, mock_client):
        mock_client.post.return_value = None  # 204 No Content
        result = admin.handle_user_reject(mock_client, Namespace(id="u_1", org_id="o_1"))
        mock_client.post.assert_called_once_with("/api/v1/admin/users/u_1/reject", json={"org_id": "o_1"})
        assert result == {"rejected": "u_1"}

    def test_disable_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None
        result = admin.handle_user_disable(mock_client, Namespace(id="u_1"))
        mock_client.post.assert_called_once_with("/api/v1/admin/users/u_1/disable")
        assert result == {"disabled": "u_1"}

    def test_enable_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None
        result = admin.handle_user_enable(mock_client, Namespace(id="u_1"))
        mock_client.post.assert_called_once_with("/api/v1/admin/users/u_1/enable")
        assert result == {"enabled": "u_1"}

    def test_delete_deletes_and_confirms(self, mock_client):
        # The teardown primitive: DELETE returns 204 (client.delete → None); the
        # handler synthesizes a confirmation. Disable-first is enforced server-side.
        mock_client.delete.return_value = None  # 204 No Content
        result = admin.handle_user_delete(mock_client, Namespace(id="u_1"))
        mock_client.delete.assert_called_once_with("/api/v1/admin/users/u_1")
        assert result == {"deleted": "u_1"}

    def test_reset_password_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None
        result = admin.handle_user_reset_password(mock_client, Namespace(id="u_1", password="n3w"))
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/users/u_1/reset-password",
            json={"password": "n3w"},
        )
        assert result == {"password_reset": "u_1"}

    def test_keys_lists(self, mock_client):
        mock_client.get.return_value = {"keys": []}
        result = admin.handle_user_keys(mock_client, Namespace(id="u_1"))
        mock_client.get.assert_called_once_with("/api/v1/admin/users/u_1/keys")
        assert result == {"keys": []}

    def test_set_scopes_puts_scope_list(self, mock_client):
        mock_client.put.return_value = {"id": "k_1", "scopes": ["read", "write"]}
        result = admin.handle_user_set_scopes(
            mock_client,
            Namespace(id="u_1", key_id="k_1", scopes=["read", "write"]),
        )
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/users/u_1/keys/k_1/scopes",
            json={"scopes": ["read", "write"]},
        )
        assert result["scopes"] == ["read", "write"]


class TestAdminFeatureFlags:
    def test_list_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"feature_flags": []}
        result = admin.handle_feature_flags_list(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/admin/feature-flags")
        assert result == {"feature_flags": []}

    def test_set_enables_by_default(self, mock_client):
        mock_client.put.return_value = {"name": "beta", "enabled": True}
        result = admin.handle_feature_flags_set(mock_client, Namespace(name="beta", disabled=False))
        mock_client.put.assert_called_once_with("/api/v1/admin/feature-flags/beta", json={"enabled": True})
        assert result["enabled"] is True

    def test_set_disabled_flag_sends_false(self, mock_client):
        mock_client.put.return_value = {"name": "beta", "enabled": False}
        result = admin.handle_feature_flags_set(mock_client, Namespace(name="beta", disabled=True))
        mock_client.put.assert_called_once_with("/api/v1/admin/feature-flags/beta", json={"enabled": False})
        assert result["enabled"] is False


def _parse(*argv: str) -> Namespace:
    from argparse import ArgumentParser

    parser = ArgumentParser()
    admin.register(parser.add_subparsers())
    return parser.parse_args(["admin", *argv])


class TestAdminUserActivity:
    def test_activity_reads_the_users_history(self, mock_client):
        mock_client.get.return_value = {"user_id": "u_1", "memberships": [], "events": []}
        args = _parse("user", "activity", "u_1")
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/users/u_1/activity")
        assert result["user_id"] == "u_1"


class TestAdminOrgUsage:
    def test_usage_reads_the_orgs_limits_in_use_and_activity(self, mock_client):
        mock_client.get.return_value = {"org_id": "o_1", "in_use": {"members.approved": 2}, "windows": []}
        args = _parse("org", "usage", "o_1")
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/organizations/o_1/usage")
        assert result["in_use"] == {"members.approved": 2}


class TestAdminUserPersonalOrg:
    def test_create_posts_for_the_user_and_answers_the_org(self, mock_client):
        mock_client.post.return_value = {"id": "o_1", "name": "Dana's Org", "plan": "free", "created": True}
        args = _parse("user", "personal-org", "create", "u_1")
        result = args.func(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/admin/users/u_1/personal-org")
        assert result == {"id": "o_1", "name": "Dana's Org", "plan": "free", "created": True}

    def test_a_rerun_shows_the_org_the_user_already_pays_for(self, mock_client):
        mock_client.post.return_value = {"id": "o_1", "name": "Dana's Org", "plan": "pro", "created": False}
        args = _parse("user", "personal-org", "create", "u_1")
        assert args.func(mock_client, args)["created"] is False

    def test_create_needs_the_user_id(self):
        with pytest.raises(SystemExit):
            _parse("user", "personal-org", "create")


class TestAdminUserBilling:
    def test_refund_posts_the_exact_invoice_reason_and_quoted_amount(self, mock_client):
        mock_client.get.return_value = {"amount": 2600, "currency": "usd", "org_id": "o_paid"}
        mock_client.post.return_value = {"status": "pending", "refund_id": "re_one"}
        args = _parse("user", "billing", "refund", "u_1", "in_one", "--reason", "Approved support request", "--yes")
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/users/u_1/billing/invoices/in_one/refund-preview")
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/users/u_1/billing/refunds",
            json={
                "invoice_id": "in_one",
                "reason": "Approved support request",
                "expected_amount": 2600,
                "expected_currency": "usd",
            },
        )
        assert result == {"status": "pending", "refund_id": "re_one"}

    @pytest.mark.parametrize("answer", ["yes", "no"])
    def test_refund_shows_the_amount_before_confirmation(self, mock_client, answer):
        mock_client.get.return_value = {"amount": 2600, "currency": "usd", "org_id": "o_paid"}
        args = _parse("user", "billing", "refund", "u_1", "in_one", "--reason", "Support request")
        with (
            mock.patch("sys.stdin.isatty", autospec=True, return_value=True),
            mock.patch("builtins.input", autospec=True, return_value=answer) as ask,
        ):
            if answer == "yes":
                args.func(mock_client, args)
                mock_client.post.assert_called_once()
            else:
                with pytest.raises(api_client.CliError, match="cancelled"):
                    args.func(mock_client, args)
                mock_client.post.assert_not_called()
        assert "26.00 USD" in ask.call_args.args[0]
        assert "in_one" in ask.call_args.args[0]
        assert "u_1" in ask.call_args.args[0]
        assert "o_paid" in ask.call_args.args[0]

    def test_refund_requires_yes_outside_a_terminal(self, mock_client):
        mock_client.get.return_value = {"amount": 2600, "currency": "usd", "org_id": "o_paid"}
        args = _parse("user", "billing", "refund", "u_1", "in_one", "--reason", "Support request")
        with (
            mock.patch("sys.stdin.isatty", autospec=True, return_value=False),
            pytest.raises(api_client.CliError, match="--yes") as refused,
        ):
            args.func(mock_client, args)
        assert "o_paid" in str(refused.value)
        mock_client.post.assert_not_called()

    @pytest.mark.parametrize("args", [("u_1",), ("u_1", "in_one"), ("u_1", "--reason", "support request")])
    def test_refund_requires_invoice_and_reason(self, args):
        with pytest.raises(SystemExit):
            _parse("user", "billing", "refund", *args)

    def test_billing_shows_the_users_subscription(self, mock_client):
        mock_client.get.return_value = {"user_id": "u_1", "plan": "pro", "subscription": {"status": "active"}}
        args = _parse("user", "billing", "show", "u_1")
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/users/u_1/billing")
        assert result["plan"] == "pro"

    def test_simulate_puts_the_status(self, mock_client):
        args = _parse("user", "billing", "simulate", "u_1", "past_due")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/users/u_1/billing/simulation",
            json={"status": "past_due", "cancel_at_period_end": False},
        )

    def test_simulate_a_cancelling_subscription_with_its_period_end(self, mock_client):
        args = _parse(
            "user", "billing", "simulate", "u_1", "active", "--cancelling", "--period-end", "2031-03-04T05:06:07Z"
        )
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/users/u_1/billing/simulation",
            json={"status": "active", "cancel_at_period_end": True, "current_period_end": "2031-03-04T05:06:07Z"},
        )

    def test_simulate_for_one_org(self, mock_client):
        args = _parse("user", "billing", "simulate", "u_1", "active", "--org-id", "o_1")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/users/u_1/billing/simulation",
            json={"status": "active", "cancel_at_period_end": False, "org_id": "o_1"},
        )

    def test_simulate_leaves_the_status_for_serve_to_check(self, mock_client):
        args = _parse("user", "billing", "simulate", "u_1", "suspended")
        args.func(mock_client, args)
        assert mock_client.put.call_args.kwargs["json"]["status"] == "suspended"


class TestAdminOrgPlanPayer:
    def test_plan_payer_names_the_user(self, mock_client):
        mock_client.put.return_value = {"org_id": "o_1", "plan": "free", "plan_source": {"payer_user_id": "u_1"}}
        args = _parse("org", "plan-payer", "update", "o_1", "u_1")
        result = args.func(mock_client, args)
        mock_client.put.assert_called_once_with("/api/v1/admin/organizations/o_1/plan-payer", json={"user_id": "u_1"})
        assert result["plan_source"]["payer_user_id"] == "u_1"


class TestAdminOrgComp:
    def test_comp_for_days_puts_the_plan_the_days_and_the_reason(self, mock_client):
        mock_client.put.return_value = {"org_id": "o_1", "plan": "pro", "plan_source": {"attested_until": "x"}}
        args = _parse("org", "comp", "o_1", "--plan", "pro", "--days", "30", "--reason", "Workshop")
        result = args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/plan", json={"plan": "pro", "days": 30, "reason": "Workshop"}
        )
        assert result["plan"] == "pro"

    def test_comp_until_a_date_sends_the_date_for_serve_to_read(self, mock_client):
        args = _parse("org", "comp", "o_1", "--plan", "pro", "--until", "2027-01-07", "--reason", "Workshop")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/plan", json={"plan": "pro", "until": "2027-01-07", "reason": "Workshop"}
        )

    def test_end_deletes_the_comp(self, mock_client):
        mock_client.delete.return_value = {"org_id": "o_1", "plan": "free"}
        args = _parse("org", "comp", "o_1", "--end")
        result = args.func(mock_client, args)
        mock_client.delete.assert_called_once_with("/api/v1/admin/organizations/o_1/plan-comp")
        assert result["plan"] == "free"

    def test_until_and_days_exclude_each_other(self):
        with pytest.raises(SystemExit):
            _parse("org", "comp", "o_1", "--plan", "pro", "--until", "2027-01-07", "--days", "3", "--reason", "x")

    @pytest.mark.parametrize(
        "argv",
        [
            ("--plan", "pro", "--reason", "x"),
            ("--plan", "pro", "--days", "3"),
            ("--days", "3", "--reason", "x"),
            ("--end", "--plan", "pro"),
            ("--end", "--days", "3"),
        ],
    )
    def test_a_comp_names_plan_end_and_reason_and_end_names_nothing_else(self, mock_client, argv):
        args = _parse("org", "comp", "o_1", *argv)
        with pytest.raises(SystemExit):
            args.func(mock_client, args)
        mock_client.put.assert_not_called()
        mock_client.delete.assert_not_called()

    def test_days_is_a_whole_number(self):
        with pytest.raises(SystemExit):
            _parse("org", "comp", "o_1", "--plan", "pro", "--days", "soon", "--reason", "x")

    @pytest.mark.parametrize("days", ["0", "-3"])
    def test_days_is_one_or_more(self, mock_client, days):
        args = _parse("org", "comp", "o_1", "--plan", "pro", "--days", days, "--reason", "x")
        with pytest.raises(SystemExit, match="one or more"):
            args.func(mock_client, args)
        mock_client.put.assert_not_called()


class TestAdminOrgPlan:
    def test_plan_shows_the_orgs_plan(self, mock_client):
        mock_client.get.return_value = {"org_id": "o_1", "plan": "free", "limits": []}
        args = _parse("org", "plan", "show", "o_1")
        result = args.func(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/admin/organizations/o_1/plan")
        assert result["plan"] == "free"

    def test_set_plan_puts_the_plan(self, mock_client):
        args = _parse("org", "plan", "update", "o_1", "pro")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with("/api/v1/admin/organizations/o_1/plan", json={"plan": "pro"})

    def test_override_limit_sends_a_number(self, mock_client):
        args = _parse("org", "overrides", "update", "o_1", "optimizations.concurrent", "3")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/limits/optimizations.concurrent", json={"value": 3}
        )

    def test_override_limit_none_lifts_the_limit(self, mock_client):
        # "none" sends null, which lifts the plan's limit for this org. That is a
        # different state from clearing the override.
        args = _parse("org", "overrides", "update", "o_1", "optimizations.concurrent", "none")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/organizations/o_1/limits/optimizations.concurrent", json={"value": None}
        )

    def test_override_limit_rejects_a_word_that_is_not_none(self):
        import pytest

        with pytest.raises(SystemExit):
            _parse("org", "overrides", "update", "o_1", "optimizations.concurrent", "lots")

    def test_clear_limit_override_deletes_it(self, mock_client):
        args = _parse("org", "overrides", "delete", "o_1", "optimizations.concurrent")
        args.func(mock_client, args)
        mock_client.delete.assert_called_once_with("/api/v1/admin/organizations/o_1/limits/optimizations.concurrent")


class TestAdminPlans:
    def test_list(self, mock_client):
        mock_client.get.return_value = {"plans": []}
        args = _parse("plans", "list")
        assert args.func(mock_client, args) == {"plans": []}
        mock_client.get.assert_called_once_with("/api/v1/admin/plans")

    def test_draft_update_writes_the_draft_and_none_sends_null(self, mock_client):
        args = _parse("plans", "draft", "update", "pro", "optimizations.concurrent", "5")
        args.func(mock_client, args)
        mock_client.put.assert_called_with(
            "/api/v1/admin/plans/pro/draft/limits/optimizations.concurrent", json={"value": 5}
        )
        args = _parse("plans", "draft", "update", "free", "optimizations.concurrent", "none")
        args.func(mock_client, args)
        mock_client.put.assert_called_with(
            "/api/v1/admin/plans/free/draft/limits/optimizations.concurrent", json={"value": None}
        )

    def test_draft_delete(self, mock_client):
        args = _parse("plans", "draft", "delete", "pro", "optimizations.concurrent")
        args.func(mock_client, args)
        mock_client.delete.assert_called_once_with("/api/v1/admin/plans/pro/draft/limits/optimizations.concurrent")

    def test_draft_publish_sends_the_note(self, mock_client):
        mock_client.post.return_value = {"plan": "pro", "version": 2}
        args = _parse("plans", "draft", "publish", "pro", "--note", "Five at a time")
        assert args.func(mock_client, args) == {"plan": "pro", "version": 2}
        mock_client.post.assert_called_once_with(
            "/api/v1/admin/plans/pro/draft/publish", json={"note": "Five at a time"}
        )
        args = _parse("plans", "draft", "publish", "free")
        args.func(mock_client, args)
        mock_client.post.assert_called_with("/api/v1/admin/plans/free/draft/publish", json={"note": ""})

    def test_move_by_version_or_by_org(self, mock_client):
        mock_client.post.return_value = {"plan": "pro", "version": 2, "moved": 3}
        args = _parse("plans", "move", "pro", "2", "--from-version", "1")
        assert args.func(mock_client, args)["moved"] == 3
        mock_client.post.assert_called_with("/api/v1/admin/plans/pro/versions/2/move", json={"from_version": 1})
        args = _parse("plans", "move", "pro", "2", "--org", "o_1")
        args.func(mock_client, args)
        mock_client.post.assert_called_with("/api/v1/admin/plans/pro/versions/2/move", json={"org_id": "o_1"})

    def test_move_needs_exactly_one_source_and_a_whole_version(self):
        import pytest

        for argv in (
            ("plans", "move", "pro", "2"),
            ("plans", "move", "pro", "2", "--from-version", "1", "--org", "o_1"),
            ("plans", "move", "pro", "two", "--org", "o_1"),
            ("plans", "move", "pro", "0", "--org", "o_1"),
            ("plans", "move", "pro", "2", "--from-version", "zero"),
        ):
            with pytest.raises(SystemExit):
                _parse(*argv)

    def test_the_in_place_limit_commands_are_gone(self):
        import pytest

        with pytest.raises(SystemExit):
            _parse("plans", "limits", "update", "pro", "optimizations.concurrent", "5")

    def test_set_flag_enables_by_default_and_disables_with_the_flag(self, mock_client):
        args = _parse("plans", "flags", "update", "free", "beta")
        args.func(mock_client, args)
        mock_client.put.assert_called_with("/api/v1/admin/plans/free/feature-flags/beta", json={"enabled": True})
        args = _parse("plans", "flags", "update", "free", "beta", "--disabled")
        args.func(mock_client, args)
        mock_client.put.assert_called_with("/api/v1/admin/plans/free/feature-flags/beta", json={"enabled": False})

    def test_clear_flag(self, mock_client):
        args = _parse("plans", "flags", "delete", "free", "beta")
        args.func(mock_client, args)
        mock_client.delete.assert_called_once_with("/api/v1/admin/plans/free/feature-flags/beta")

    def test_plan_names_are_serves_to_check(self, mock_client):
        args = _parse("plans", "draft", "update", "platinum", "optimizations.concurrent", "5")
        args.func(mock_client, args)
        mock_client.put.assert_called_once_with(
            "/api/v1/admin/plans/platinum/draft/limits/optimizations.concurrent", json={"value": 5}
        )


class TestAdminSignup:
    def test_show(self, mock_client):
        mock_client.get.return_value = {"mode": "invite", "mode_source": "installation"}
        args = _parse("signup", "show")
        assert args.func(mock_client, args)["mode"] == "invite"
        mock_client.get.assert_called_once_with("/api/v1/admin/signup")

    def test_set_sends_only_what_was_given(self, mock_client):
        args = _parse("signup", "update", "--mode", "closed")
        args.func(mock_client, args)
        mock_client.patch.assert_called_with("/api/v1/admin/signup", json={"mode": "closed"})
        args = _parse("signup", "update", "--default-plan", "free")
        args.func(mock_client, args)
        mock_client.patch.assert_called_with("/api/v1/admin/signup", json={"default_plan": "free"})

    def test_installation_mode_sends_null(self, mock_client):
        # null hands signups back to the installation's CMPND_SERVE_SIGNUP_MODE.
        args = _parse("signup", "update", "--mode", "installation", "--default-plan", "pro")
        args.func(mock_client, args)
        mock_client.patch.assert_called_once_with("/api/v1/admin/signup", json={"mode": None, "default_plan": "pro"})

    def test_set_with_nothing_to_change_exits(self, mock_client):
        import pytest

        args = _parse("signup", "update")
        with pytest.raises(SystemExit):
            args.func(mock_client, args)
        mock_client.patch.assert_not_called()


def _serve(answer: Callable[[httpx.Request], httpx.Response]):
    """A real ApiClient over a captured transport: `sent` collects each request."""
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return answer(request)

    patch = mock.patch("httpx.Client", partial(httpx.Client, transport=httpx.MockTransport(handle)))
    return api_client.ApiClient("k", "http://serve.test"), sent, patch


def _wire(sent: list[httpx.Request]) -> list[tuple[str, str, object]]:
    return [(r.method, r.url.path, json.loads(r.content) if r.content else None) for r in sent]


class TestAdminUserApproveWire:
    def test_approve_posts_the_named_org(self):
        client, sent, patch = _serve(lambda _r: httpx.Response(200, json={"newly_approved": True}))
        with patch:
            result = admin.handle_user_approve(client, _parse("user", "approve", "u_1", "--org-id", "o_2"))
        assert _wire(sent) == [("POST", "/api/v1/admin/users/u_1/approve", {"org_id": "o_2"})]
        assert result["newly_approved"] is True

    def test_approve_without_org_approves_the_active_org(self):
        def answer(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, json={"id": "u_1", "org_id": "o_1"})
            return httpx.Response(200, json={"newly_approved": True})

        client, sent, patch = _serve(answer)
        with patch:
            admin.handle_user_approve(client, _parse("user", "approve", "u_1"))
        assert _wire(sent) == [
            ("GET", "/api/v1/admin/users/u_1", None),
            ("POST", "/api/v1/admin/users/u_1/approve", {"org_id": "o_1"}),
        ]

    def test_a_missing_membership_keeps_the_servers_words(self):
        def answer(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, json={"id": "u_1", "org_id": "o_1"})
            return httpx.Response(404, json={"error": "no membership for that user in that org"})

        client, sent, patch = _serve(answer)
        with patch, pytest.raises(api_client.CliError, match="no membership"):
            admin.handle_user_approve(client, _parse("user", "approve", "u_1"))
        assert [r.method for r in sent] == ["GET", "POST"]


class TestAdminOrgFlagsWire:
    def _run(self, *argv: str) -> list[tuple[str, str, object]]:
        client, sent, patch = _serve(lambda _r: httpx.Response(200, json={"org_id": "o_1", "flags": []}))
        args = _parse("org", "flags", *argv)
        with patch:
            args.func(client, args)
        return _wire(sent)

    def test_list_reads_every_flag_as_it_resolves_for_the_org(self):
        assert self._run("list", "o_1") == [("GET", "/api/v1/admin/organizations/o_1/feature-flags", None)]

    def test_update_pins_the_flag_on_by_default(self):
        assert self._run("update", "o_1", "beta") == [
            ("PUT", "/api/v1/admin/organizations/o_1/feature-flags/beta", {"enabled": True})
        ]

    def test_update_disabled_pins_the_flag_off(self):
        assert self._run("update", "o_1", "beta", "--disabled") == [
            ("PUT", "/api/v1/admin/organizations/o_1/feature-flags/beta", {"enabled": False})
        ]

    def test_delete_removes_the_orgs_row(self):
        assert self._run("delete", "o_1", "beta") == [
            ("DELETE", "/api/v1/admin/organizations/o_1/feature-flags/beta", None)
        ]


class TestAdminTraceStorage:
    def test_show_reads_the_swap_readiness(self, mock_client):
        mock_client.get.return_value = {"verdict": "not_ready", "missing": ["the trace parity check has not started"]}
        args = _parse("trace-storage", "show")
        assert args.func(mock_client, args)["verdict"] == "not_ready"
        mock_client.get.assert_called_once_with("/api/v1/admin/trace-storage/swap-readiness")


def test_org_show_follows_member_pages(mock_client):
    mock_client.get.side_effect = [
        {"id": "o_1", "members": [{"user_id": "u_1"}], "next_members_cursor": "c"},
        {"id": "o_1", "members": [{"user_id": "u_2"}]},
    ]
    result = admin.handle_org_show(mock_client, Namespace(org_id="o_1"))
    assert result == {"id": "o_1", "members": [{"user_id": "u_1"}, {"user_id": "u_2"}]}
    mock_client.get.assert_called_with("/api/v1/admin/organizations/o_1", params={"members_cursor": "c"})
