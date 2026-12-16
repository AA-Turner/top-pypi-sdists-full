"""Tests for cmpnd.cli.commands.org (owner-facing membership + self-report ownership)."""

from __future__ import annotations

import json
from argparse import Namespace
from unittest import mock

import httpx
import pytest

from cmpnd.cli import credentials
from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import auth, org
from cmpnd_ingest.endpoints import Endpoints


class TestOrgMembers:
    def test_pending_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"pending_members": [], "total": 0}
        result = org.handle_members_pending(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/org/members/pending")
        assert result["total"] == 0

    def test_approve_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None  # 204 No Content
        result = org.handle_members_approve(mock_client, Namespace(user_id="u_abc"))
        mock_client.post.assert_called_once_with("/api/v1/org/members/u_abc/approve")
        assert result == {"approved": "u_abc"}

    def test_reject_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None
        result = org.handle_members_reject(mock_client, Namespace(user_id="u_xyz"))
        mock_client.post.assert_called_once_with("/api/v1/org/members/u_xyz/reject")
        assert result == {"rejected": "u_xyz"}

    def test_list_reads_a_page_of_members(self, mock_client):
        mock_client.get.return_value = {"members": [], "next_cursor": None}
        result = org.handle_members_list(mock_client, Namespace(limit=50, cursor=None))
        mock_client.get.assert_called_once_with("/api/v1/org/members", params={"limit": "50"})
        assert result["next_cursor"] is None

    def test_list_resumes_after_the_cursor(self, mock_client):
        mock_client.get.return_value = {"members": [], "next_cursor": None}
        org.handle_members_list(mock_client, Namespace(limit=2, cursor="0.1.m_x"))
        mock_client.get.assert_called_once_with("/api/v1/org/members", params={"limit": "2", "cursor": "0.1.m_x"})

    def test_remove_deletes_the_member_and_confirms(self, mock_client):
        mock_client.delete.return_value = None  # 204 No Content
        result = org.handle_members_remove(mock_client, Namespace(user_id="u_gone"))
        mock_client.delete.assert_called_once_with("/api/v1/org/members/u_gone")
        assert result == {"removed": "u_gone"}

    def test_remove_quotes_the_user_id(self, mock_client):
        mock_client.delete.return_value = None
        org.handle_members_remove(mock_client, Namespace(user_id="u/x"))
        mock_client.delete.assert_called_once_with("/api/v1/org/members/u%2Fx")

    def test_the_parser_reaches_list_and_remove(self):
        import argparse

        parser = argparse.ArgumentParser()
        org.register(parser.add_subparsers())
        args = parser.parse_args(["org", "members", "remove", "u_1"])
        assert args.func is org.handle_members_remove and args.user_id == "u_1"
        args = parser.parse_args(["org", "members", "list"])
        assert args.func is org.handle_members_list

    def test_invite_posts_email_and_returns_url(self, mock_client):
        # The server response carries the single-use invite_url; the handler
        # passes it straight through for the owner to copy.
        mock_client.post.return_value = {"invite_url": "https://x/auth/invite/tok", "id": "inv-1"}
        result = org.handle_members_invite(mock_client, Namespace(email="new@acme.com"))
        mock_client.post.assert_called_once_with("/api/v1/org/members/invites", json={"email": "new@acme.com"})
        assert result["invite_url"] == "https://x/auth/invite/tok"

    def test_invites_lists(self, mock_client):
        mock_client.get.return_value = {"invites": [], "total": 0}
        result = org.handle_members_invites(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/org/members/invites")
        assert result["total"] == 0

    def test_revoke_deletes_and_confirms(self, mock_client):
        mock_client.delete.return_value = None  # 204 No Content
        result = org.handle_members_revoke(mock_client, Namespace(invite_id="inv-9"))
        mock_client.delete.assert_called_once_with("/api/v1/org/members/invites/inv-9")
        assert result == {"revoked": "inv-9"}


class TestOrgOwnership:
    def test_request_ownership_posts_login_body(self, mock_client):
        mock_client.post.return_value = None  # 204 No Content
        result = org.handle_request_ownership(mock_client, Namespace(github_login="acme"))
        mock_client.post.assert_called_once_with("/api/v1/org/ownership-requests", json={"github_login": "acme"})
        assert result == {"requested": "acme"}

    def test_ownership_requests_lists(self, mock_client):
        mock_client.get.return_value = {"ownership_requests": [], "total": 0}
        result = org.handle_ownership_requests(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/org/ownership-requests")
        assert result["total"] == 0

    def test_withdraw_ownership_posts_and_confirms(self, mock_client):
        mock_client.post.return_value = None
        result = org.handle_withdraw_ownership(mock_client, Namespace(github_login="acme"))
        mock_client.post.assert_called_once_with("/api/v1/org/ownership-requests/acme/withdraw")
        assert result == {"withdrawn": "acme"}


class TestOrgKeys:
    def test_list_calls_endpoint(self, mock_client):
        mock_client.get.return_value = {"keys": [], "total": 0}
        result = org.handle_keys_list(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/org/keys")
        assert result["total"] == 0

    def test_create_posts_name_and_scopes_and_returns_token(self, mock_client):
        # The response carries the one-time token; the handler passes it
        # straight through so the user can copy it.
        mock_client.post.return_value = {"id": "k_1", "token": "sk-secret", "scopes": ["read"]}
        result = org.handle_keys_create(mock_client, Namespace(name="ci", scopes=["read", "write"]))
        mock_client.post.assert_called_once_with(
            "/api/v1/org/keys",
            json={"name": "ci", "scopes": ["read", "write"]},
        )
        assert result["token"] == "sk-secret"

    def test_revoke_deletes_and_confirms(self, mock_client):
        mock_client.delete.return_value = None  # 204 No Content
        result = org.handle_keys_revoke(mock_client, Namespace(key_id="k_9"))
        mock_client.delete.assert_called_once_with("/api/v1/org/keys/k_9")
        assert result == {"revoked": "k_9"}


EP = "https://example.com"

MEMBERSHIPS = {
    "organizations": [
        {
            "id": "o_own",
            "name": "Own",
            "slug": "own",
            "role": "owner",
            "approved": True,
            "key_org": True,
            "is_default": False,
        },
        {
            "id": "o_acme",
            "name": "Acme",
            "slug": "acme",
            "role": "member",
            "approved": True,
            "key_org": False,
            "is_default": True,
        },
        {
            "id": "o_beta",
            "name": "Beta",
            "slug": "beta",
            "role": "member",
            "approved": True,
            "key_org": False,
            "is_default": False,
        },
    ],
    "total": 3,
}


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.delenv("CMPND_ENDPOINT", raising=False)
    return tmp_path


def _client_for(api_key: str):
    client = mock.create_autospec(ApiClient, instance=True)
    client._api_key = api_key
    client._endpoint = EP
    type(client).endpoints = mock.PropertyMock(return_value=Endpoints(EP))
    return client


def _switch_args(target: str, *, mint: bool = False) -> Namespace:
    return Namespace(org=target, endpoint=EP, api_key=None, mint=mint)


def _write_legacy(api_key: str) -> None:
    path = credentials.credentials_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"endpoints": {EP: {"api_key": api_key}}}))


class TestOrgKeysCreateForAnotherOrg:
    def test_stores_the_key_under_the_target_org_without_switching(self, config_dir):
        credentials.save(EP, "cmpnd_admin", org_id="o_own", org_slug="own")
        client = _client_for("cmpnd_admin")
        client.post.return_value = {
            "id": "k_1",
            "token": "cmpnd_acme",
            "scopes": ["traces:read"],
            "org_id": "o_acme",
            "org_name": "Acme",
            "org_slug": "acme",
        }

        result = org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))

        client.post.assert_called_once_with(
            "/api/v1/org/keys", json={"name": "seed", "scopes": ["traces:read"], "org_id": "acme"}
        )
        # Printed once, as the one-time reveal.
        assert result["token"] == "cmpnd_acme"
        keys = {k.org_id: k for k in credentials.stored_keys(EP)}
        assert keys["o_acme"].api_key == "cmpnd_acme"
        assert keys["o_acme"].org_slug == "acme"
        assert credentials.active_org(EP) == "o_own"

        # `org switch` then reaches it with no network call.
        with mock.patch.object(org.api_client, "ApiClient", side_effect=AssertionError("no network")):
            org.handle_switch(None, _switch_args("acme"))
        assert credentials.load(EP) == "cmpnd_acme"

    def test_without_org_stores_nothing(self, config_dir):
        client = _client_for("cmpnd_admin")
        client.post.return_value = {"id": "k_1", "token": "cmpnd_x", "org_id": "o_own"}
        org.handle_keys_create(client, Namespace(name="ci", scopes=["traces:read"], org=None))
        assert credentials.stored_keys(EP) == []

    def test_a_failed_save_keeps_the_key_and_says_how_to_revoke_it(self, config_dir, capsys):
        # The server shows the key once. A save that fails must not lose it:
        # the command still returns it, and says how to revoke it.
        client = _client_for("cmpnd_admin")
        client.post.return_value = {"id": "k_1", "token": "cmpnd_acme", "org_id": "o_acme", "org_slug": "acme"}
        with mock.patch.object(
            credentials, "save", autospec=True, side_effect=PermissionError("read-only config directory")
        ):
            result = org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))

        assert result["token"] == "cmpnd_acme"
        err = capsys.readouterr().err
        assert "could not be stored" in err
        assert "read-only config directory" in err
        assert "cmpnd org keys revoke k_1" in err

    def test_a_second_key_for_an_org_names_the_stored_key_it_replaces(self, config_dir, capsys):
        # Storing replaces the org's stored key, which stays active on the
        # server. The command names it so the user can revoke it.
        credentials.save(EP, "cmpnd_admin", org_id="o_own", org_slug="own")
        credentials.save(EP, "cmpnd_firstkey1111", org_id="o_acme", org_slug="acme", activate=False)
        client = _client_for("cmpnd_admin")
        client.post.return_value = {"id": "k_2", "token": "cmpnd_secondkey2222", "org_id": "o_acme", "org_slug": "acme"}

        result = org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))

        assert result["replaced_stored_key"] == credentials.masked("cmpnd_firstkey1111")
        assert {k.org_id: k.api_key for k in credentials.stored_keys(EP)}["o_acme"] == "cmpnd_secondkey2222"
        err = capsys.readouterr().err
        assert credentials.masked("cmpnd_firstkey1111") in err
        assert "cmpnd org keys list" in err

    def test_a_second_key_named_by_id_finds_a_stored_key_saved_by_slug(self, config_dir, capsys):
        # The user may name the org by slug or id. The replaced key is matched
        # on the org id the server returns, so either spelling finds it.
        credentials.save(EP, "cmpnd_admin", org_id="o_own", org_slug="own")
        credentials.save(EP, "cmpnd_firstkey1111", org_id="o_acme", activate=False)
        client = _client_for("cmpnd_admin")
        client.post.return_value = {"id": "k_2", "token": "cmpnd_secondkey2222", "org_id": "o_acme", "org_slug": "acme"}

        result = org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))

        assert result["replaced_stored_key"] == credentials.masked("cmpnd_firstkey1111")

    def test_a_first_key_for_an_org_replaces_nothing(self, config_dir, capsys):
        credentials.save(EP, "cmpnd_admin", org_id="o_own", org_slug="own")
        client = _client_for("cmpnd_admin")
        client.post.return_value = {"id": "k_1", "token": "cmpnd_acme", "org_id": "o_acme", "org_slug": "acme"}

        result = org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))

        assert "replaced_stored_key" not in result
        assert "replaces" not in capsys.readouterr().err

    def test_an_unreadable_credentials_file_stops_before_the_key_is_created(self, config_dir):
        # A credentials file the CLI cannot read must stop the command while
        # nothing exists on the server, and must be left as it was. A directory
        # at the file's path fails to read for every user, root included.
        path = credentials.credentials_path()
        path.mkdir(parents=True)
        client = _client_for("cmpnd_admin")
        with pytest.raises(CliError, match="No key was created. Could not read .*credentials.json"):
            org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))
        client.post.assert_not_called()
        assert path.is_dir()

    def test_an_unparseable_credentials_file_stops_before_the_key_is_created(self, config_dir):
        path = credentials.credentials_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json")
        client = _client_for("cmpnd_admin")
        with pytest.raises(CliError, match="No key was created. Could not parse .*credentials.json"):
            org.handle_keys_create(client, Namespace(name="seed", scopes=["traces:read"], org="acme"))
        client.post.assert_not_called()
        assert path.read_text() == "{not json"


class TestReadsWithAnUnreadableCredentialsFile:
    # Only `org keys create --org` reads the stored keys strictly. Commands
    # that run on an --api-key or CMPND_API_KEY key still print their result
    # when the credentials file cannot be read.
    @pytest.fixture
    def unreadable(self, config_dir):
        # A directory at the file's path fails to read for every user.
        path = credentials.credentials_path()
        path.mkdir(parents=True)
        yield
        assert path.is_dir()

    def test_auth_me_prints_its_result(self, unreadable):
        client = _client_for("cmpnd_override")
        client.get.return_value = {"user": {"id": "u_1"}, "organization": {"id": "o_own", "name": "Own"}}
        assert auth.handle_me(client, None)["user"]["id"] == "u_1"

    def test_org_list_prints_its_result(self, unreadable):
        client = _client_for("cmpnd_override")
        client.get.return_value = MEMBERSHIPS
        result = org.handle_list(client, Namespace(api_key="cmpnd_override"))
        assert result["total"] == 3
        assert not any(row["key_stored"] for row in result["organizations"])


class TestLearningAnOrgKeepsEveryKey:
    def test_minted_key_survives_the_legacy_key_learning_the_same_org(self, config_dir):
        # A legacy key in use for o_own, then a key minted for o_own and stored
        # without activating. `auth me` learns the legacy key's org: neither
        # key may leave the store, and the legacy key stays the one in use.
        _write_legacy("ck_legacy0001")
        client = _client_for("ck_legacy0001")
        client.post.return_value = {
            "id": "k_1",
            "token": "ck_minted0002",
            "scopes": ["traces:read"],
            "org_id": "o_own",
            "org_name": "Own",
            "org_slug": "own",
        }
        org.handle_keys_create(client, Namespace(name="ci", scopes=["traces:read"], org="own"))
        assert credentials.load(EP) == "ck_legacy0001"

        client.get.return_value = {"user": {"id": "u_1"}, "organization": {"id": "o_own", "name": "Own"}}
        auth.handle_me(client, None)

        assert credentials.load(EP) == "ck_legacy0001"
        assert credentials.unresolved_key(EP) == "ck_legacy0001"
        assert [k.api_key for k in credentials.stored_keys(EP)] == ["ck_minted0002"]
        assert credentials.active_org(EP) == "o_own"

        # `org list` marks o_own active without asking /auth/me again.
        client.get.reset_mock()
        client.get.return_value = MEMBERSHIPS
        with mock.patch.object(org.api_client, "ApiClient", side_effect=AssertionError("no extra lookup")):
            result = org.handle_list(client, Namespace())
        client.get.assert_called_once_with("/api/v1/auth/organizations")
        rows = {r["slug"]: r for r in result["organizations"]}
        assert (rows["own"]["key_stored"], rows["own"]["active"]) == (True, True)
        assert [k.api_key for k in credentials.stored_keys(EP)] == ["ck_minted0002"]

        # `org switch own` picks the stored key.
        with mock.patch.object(org.api_client, "ApiClient", side_effect=AssertionError("no network")):
            org.handle_switch(None, _switch_args("own"))
        assert credentials.load(EP) == "ck_minted0002"


class TestOrgLeave:
    LEFT_ACME = {"left": {"id": "o_acme", "name": "Acme", "slug": "acme"}, "default_org_id": "o_own"}

    def test_leaving_the_active_org_drops_its_key_and_moves_to_the_default(self, config_dir, capsys):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_name="Own")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_name="Acme")
        client = _client_for("cmpnd_acme")
        client.delete.return_value = self.LEFT_ACME

        org.handle_leave(client, Namespace(org="acme"))

        client.delete.assert_called_once_with("/api/v1/auth/organizations/acme/membership")
        assert {k.org_id for k in credentials.stored_keys(EP)} == {"o_own"}
        assert credentials.load(EP) == "cmpnd_own"
        out = capsys.readouterr().out
        assert "Left Acme" in out
        assert "Now using the stored key for Own" in out

    def test_leaving_the_only_stored_org_clears_the_pointer_and_says_so(self, config_dir, capsys):
        credentials.save(EP, "cmpnd_acme", org_id="o_acme")
        client = _client_for("cmpnd_acme")
        client.delete.return_value = self.LEFT_ACME

        org.handle_leave(client, Namespace(org="o_acme"))

        assert credentials.load(EP) is None
        assert "No other key is stored" in capsys.readouterr().out

    def test_leaving_an_inactive_org_keeps_the_active_one(self, config_dir):
        credentials.save(EP, "cmpnd_acme", org_id="o_acme")
        credentials.save(EP, "cmpnd_own", org_id="o_own")
        client = _client_for("cmpnd_own")
        client.delete.return_value = self.LEFT_ACME

        org.handle_leave(client, Namespace(org="acme"))

        assert credentials.active_org(EP) == "o_own"
        assert {k.org_id for k in credentials.stored_keys(EP)} == {"o_own"}

    def test_refused_leave_keeps_the_stored_key(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own")
        client = _client_for("cmpnd_own")
        client.delete.side_effect = CliError("you must belong to at least one organization", status_code=409)

        with pytest.raises(CliError, match="at least one organization"):
            org.handle_leave(client, Namespace(org="own"))
        assert credentials.load(EP) == "cmpnd_own"


class TestOrgDefault:
    MEMBERSHIPS = {"organizations": [{"id": "o_own", "slug": "own"}, {"id": "o_acme", "slug": "acme"}]}

    def test_default_resolves_a_slug_and_posts_the_org_id(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own")
        client = _client_for("cmpnd_own")
        client.get.return_value = self.MEMBERSHIPS
        answer = {"default": {"id": "o_acme", "name": "Acme", "slug": "acme"}}
        client.post.return_value = answer

        assert org.handle_default(client, Namespace(org="acme")) == answer

        client.get.assert_called_once_with("/api/v1/auth/organizations")
        client.post.assert_called_once_with("/api/v1/auth/organizations/o_acme/default")
        # Moving the default changes no stored key.
        assert credentials.load(EP) == "cmpnd_own"

    def test_default_takes_an_org_id(self, config_dir):
        client = _client_for("cmpnd_own")
        client.get.return_value = self.MEMBERSHIPS
        client.post.return_value = {"default": {"id": "o_acme"}}

        org.handle_default(client, Namespace(org="o_acme"))

        client.post.assert_called_once_with("/api/v1/auth/organizations/o_acme/default")

    def test_default_sends_an_unknown_org_as_given_and_quoted(self, config_dir):
        client = _client_for("cmpnd_own")
        client.get.return_value = self.MEMBERSHIPS
        client.post.return_value = {"default": {"id": "o_x"}}

        org.handle_default(client, Namespace(org="a/b"))

        client.post.assert_called_once_with("/api/v1/auth/organizations/a%2Fb/default")

    def test_refused_default_raises(self, config_dir):
        client = _client_for("cmpnd_own")
        client.get.return_value = self.MEMBERSHIPS
        client.post.side_effect = CliError("your membership in Globex is awaiting approval", status_code=403)

        with pytest.raises(CliError, match="awaiting approval"):
            org.handle_default(client, Namespace(org="globex"))


class TestLeaveWithALegacyKey:
    def test_legacy_key_for_the_left_org_is_learned_then_dropped(self, config_dir, capsys):
        _write_legacy("cmpnd_legacy")
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_name="Own", activate=False)
        assert credentials.load(EP) == "cmpnd_legacy"
        client = _client_for("cmpnd_legacy")
        client.get.return_value = {"organization": {"id": "o_acme", "name": "Acme", "slug": "acme"}}
        client.delete.return_value = TestOrgLeave.LEFT_ACME

        with mock.patch.object(org.api_client, "ApiClient", return_value=client):
            org.handle_leave(client, Namespace(org="acme"))

        assert credentials.unresolved_key(EP) is None
        assert {k.org_id for k in credentials.stored_keys(EP)} == {"o_own"}
        assert credentials.load(EP) == "cmpnd_own"
        assert "Now using the stored key for Own" in capsys.readouterr().out

    def test_legacy_key_the_server_now_refuses_is_dropped(self, config_dir, capsys):
        # Its org could not be learned before the leave; afterwards the server
        # refuses it, so it was bound to the org just left.
        _write_legacy("cmpnd_legacy")
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_name="Own", activate=False)
        client = _client_for("cmpnd_legacy")
        client.get.side_effect = CliError("Invalid or missing API key.", status_code=401)
        client.delete.return_value = TestOrgLeave.LEFT_ACME

        with mock.patch.object(org.api_client, "ApiClient", return_value=client):
            org.handle_leave(client, Namespace(org="acme"))

        assert credentials.unresolved_key(EP) is None
        assert credentials.load(EP) == "cmpnd_own"
        out = capsys.readouterr().out
        assert "no longer accepts" in out
        assert "Now using the stored key for Own" in out


class TestCredentialOverride:
    def test_switch_refuses_while_an_override_is_set(self, config_dir, monkeypatch):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_slug="acme")
        monkeypatch.setenv("CMPND_API_KEY", "cmpnd_env")
        with pytest.raises(CliError, match="CMPND_API_KEY is set"):
            org.handle_switch(None, _switch_args("own"))
        assert credentials.active_org(EP) == "o_acme"

    def test_switch_names_the_flag_override(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        with pytest.raises(CliError, match="--api-key is set"):
            org.handle_switch(None, Namespace(org="own", endpoint=EP, api_key="cmpnd_flag"))

    def test_list_marks_the_overrides_org_as_active(self, config_dir, monkeypatch):
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_slug="acme")
        monkeypatch.setenv("CMPND_API_KEY", "cmpnd_env")
        client = _client_for("cmpnd_env")
        client.get.return_value = MEMBERSHIPS  # key_org is o_own
        rows = {r["slug"]: r for r in org.handle_list(client, Namespace())["organizations"]}
        assert rows["own"]["active"] is True
        assert rows["acme"]["active"] is False


class TestHintsFollowShellMode:
    @pytest.fixture
    def shell_mode(self, monkeypatch):
        from cmpnd.cli.commands import top

        monkeypatch.setattr(top, "_SHELL_MODE", True)

    def test_missing_key_hint_in_the_shell(self, config_dir, shell_mode):
        with pytest.raises(CliError, match="in a terminal, then restart the shell"):
            org.handle_switch(None, _switch_args("acme"))

    def test_missing_key_hint_outside_the_shell(self, config_dir):
        with pytest.raises(CliError) as err:
            org.handle_switch(None, _switch_args("acme"))
        assert "`cmpnd login --org acme`" in str(err.value)
        assert "restart the shell" not in str(err.value)


class TestOrgList:
    def test_marks_stored_keys_and_the_active_org(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_slug="acme")
        credentials.switch(EP, "o_own")
        client = _client_for("cmpnd_own")
        client.get.return_value = MEMBERSHIPS

        result = org.handle_list(client, Namespace())

        client.get.assert_called_once_with("/api/v1/auth/organizations")
        rows = {r["slug"]: r for r in result["organizations"]}
        assert rows["own"]["is_default"] is False
        assert rows["acme"]["is_default"] is True
        assert (rows["own"]["key_stored"], rows["own"]["active"]) == (True, True)
        assert (rows["acme"]["key_stored"], rows["acme"]["active"]) == (True, False)
        assert (rows["beta"]["key_stored"], rows["beta"]["active"]) == (False, False)

    def test_legacy_key_learns_its_org_from_the_listing(self, config_dir):
        # The listing marks the calling key's org, so a legacy key's org is
        # learned with no extra call.
        _write_legacy("cmpnd_own")
        client = _client_for("cmpnd_own")
        client.get.return_value = MEMBERSHIPS

        result = org.handle_list(client, Namespace())

        client.get.assert_called_once_with("/api/v1/auth/organizations")
        assert credentials.active_org(EP) == "o_own"
        rows = {r["slug"]: r for r in result["organizations"]}
        assert (rows["own"]["key_stored"], rows["own"]["active"]) == (True, True)


class TestOrgSwitch:
    def test_switch_by_stored_id_needs_no_network(self, config_dir, capsys):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_name="Own")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_name="Acme")
        with mock.patch.object(org.api_client, "ApiClient", side_effect=AssertionError("no network")):
            org.handle_switch(None, _switch_args("o_own"))
        assert credentials.load(EP) == "cmpnd_own"
        assert "Own" in capsys.readouterr().out

    def test_switch_by_stored_slug_needs_no_network(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_slug="acme")
        credentials.switch(EP, "o_own")
        with mock.patch.object(org.api_client, "ApiClient", side_effect=AssertionError("no network")):
            org.handle_switch(None, _switch_args("acme"))
        assert credentials.load(EP) == "cmpnd_acme"

    def test_stored_target_needs_no_network_even_with_a_legacy_key(self, config_dir):
        _write_legacy("cmpnd_legacy")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_slug="acme", activate=False)
        with mock.patch.object(org.api_client, "ApiClient", side_effect=AssertionError("no network")):
            org.handle_switch(None, _switch_args("acme"))
        assert credentials.load(EP) == "cmpnd_acme"

    def test_member_without_a_stored_key_is_told_how_to_get_one(self, config_dir, monkeypatch):
        # With no terminal to ask in and no --mint, nothing is minted: the
        # error names both ways to get the key.
        monkeypatch.setattr(org.sys.stdin, "isatty", lambda: False)
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        client = _client_for("cmpnd_own")
        client.get.return_value = MEMBERSHIPS
        with mock.patch.object(org.api_client, "ApiClient", return_value=client):
            with pytest.raises(CliError) as err:
                org.handle_switch(None, _switch_args("beta"))
        assert "cmpnd login --org beta" in str(err.value)
        assert "cmpnd org switch beta --mint" in str(err.value)
        client.get.assert_called_once_with("/api/v1/auth/organizations")
        client.post.assert_not_called()
        assert credentials.load(EP) == "cmpnd_own"

    def test_non_member_is_refused(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own")
        client = _client_for("cmpnd_own")
        client.get.return_value = MEMBERSHIPS
        with mock.patch.object(org.api_client, "ApiClient", return_value=client):
            with pytest.raises(CliError, match="not a member"):
                org.handle_switch(None, _switch_args("nope"))
        assert credentials.load(EP) == "cmpnd_own"

    def test_without_any_key_names_the_login_command(self, config_dir):
        with pytest.raises(CliError, match="cmpnd login --org acme"):
            org.handle_switch(None, _switch_args("acme"))

    def test_legacy_key_learns_its_org_before_switching(self, config_dir):
        # A key stored before keys were kept per org has no org id. Switching
        # must not strand it, so its org is learned first.
        _write_legacy("cmpnd_legacy")
        credentials.save(EP, "cmpnd_acme", org_id="o_acme", org_slug="acme")

        legacy = _client_for("cmpnd_legacy")
        legacy.get.return_value = {"organization": {"id": "o_own", "name": "Own", "slug": "own"}}
        with mock.patch.object(org.api_client, "ApiClient", return_value=legacy) as ctor:
            org.handle_switch(None, _switch_args("own"))
        ctor.assert_called_once_with("cmpnd_legacy", Endpoints(EP))
        legacy.get.assert_called_once_with("/api/v1/auth/me")
        assert credentials.load(EP) == "cmpnd_legacy"
        assert credentials.active_org(EP) == "o_own"


MINTED_BETA = {
    "id": "k_beta",
    "name": "CLI: box 2026-10-29",
    "token": "cmpnd_beta",
    "scopes": ["traces:read"],
    "org_id": "o_beta",
    "org_name": "Beta",
    "org_slug": "beta",
}


class TestOrgSwitchMintsAMissingKey:
    """`org switch` to a member org with no stored key offers to mint one."""

    @pytest.fixture
    def own_key(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        client = _client_for("cmpnd_own")
        client.get.return_value = MEMBERSHIPS
        with mock.patch.object(org.api_client, "ApiClient", autospec=True) as ctor:
            ctor.return_value = client
            yield client, ctor

    def test_mint_flag_mints_and_switches(self, own_key, capsys):
        client, ctor = own_key
        client.post.return_value = MINTED_BETA

        org.handle_switch(None, _switch_args("beta", mint=True))

        ctor.assert_called_once_with("cmpnd_own", Endpoints(EP))
        client.post.assert_called_once()
        assert credentials.load(EP) == "cmpnd_beta"
        assert credentials.active_org(EP) == "o_beta"
        # The key it switched from stays stored.
        assert {k.org_id for k in credentials.stored_keys(EP)} == {"o_own", "o_beta"}
        assert "Beta" in capsys.readouterr().out

    def test_terminal_prompt_yes_mints(self, own_key, monkeypatch):
        client, _ = own_key
        client.post.return_value = MINTED_BETA
        monkeypatch.setattr(org.sys.stdin, "isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _prompt="": "")

        org.handle_switch(None, _switch_args("beta"))

        assert credentials.load(EP) == "cmpnd_beta"

    def test_ctrl_d_at_the_prompt_declines(self, own_key, monkeypatch):
        client, _ = own_key
        monkeypatch.setattr(org.sys.stdin, "isatty", lambda: True)

        def eof(_prompt=""):
            raise EOFError

        monkeypatch.setattr("builtins.input", eof)

        with pytest.raises(CliError, match="cmpnd login --org beta"):
            org.handle_switch(None, _switch_args("beta"))

        client.post.assert_not_called()
        assert credentials.load(EP) == "cmpnd_own"

    def test_terminal_prompt_no_mints_nothing(self, own_key, monkeypatch):
        client, _ = own_key
        monkeypatch.setattr(org.sys.stdin, "isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _prompt="": "n")

        with pytest.raises(CliError, match="cmpnd login --org beta"):
            org.handle_switch(None, _switch_args("beta"))

        client.post.assert_not_called()
        assert credentials.load(EP) == "cmpnd_own"

    @pytest.mark.parametrize("status", [400, 403])
    def test_a_refused_mint_falls_back_to_the_login_hint(self, own_key, status):
        # A key without the scopes to mint, or a serve that refuses the
        # request, leaves `cmpnd login --org` as the way to get the key.
        client, _ = own_key
        client.post.side_effect = CliError("the calling key holds no non-admin scopes to grant", status_code=status)

        with pytest.raises(CliError) as err:
            org.handle_switch(None, _switch_args("beta", mint=True))

        assert "no non-admin scopes" in str(err.value)
        assert "cmpnd login --org beta" in str(err.value)
        assert credentials.load(EP) == "cmpnd_own"
        assert {k.org_id for k in credentials.stored_keys(EP)} == {"o_own"}

    def test_a_transport_failure_is_not_turned_into_a_login_hint(self, own_key):
        client, _ = own_key
        client.post.side_effect = CliError("could not connect")

        with pytest.raises(CliError) as err:
            org.handle_switch(None, _switch_args("beta", mint=True))

        assert str(err.value) == "could not connect"
        assert credentials.load(EP) == "cmpnd_own"

    def test_pending_membership_is_not_offered_a_key(self, own_key):
        client, _ = own_key
        pending = {
            "organizations": [
                *MEMBERSHIPS["organizations"][:2],
                {**MEMBERSHIPS["organizations"][2], "approved": False},
            ],
            "total": 3,
        }
        client.get.return_value = pending

        with pytest.raises(CliError, match="not approved"):
            org.handle_switch(None, _switch_args("beta", mint=True))

        client.post.assert_not_called()
        assert credentials.load(EP) == "cmpnd_own"


class TestOrgSwitchMintOverTheWire:
    """The mint request as a real ``httpx.Client`` sends it."""

    def test_mint_request_names_no_scopes_and_authenticates_with_the_current_key(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            if request.method == "GET" and request.url.path == "/api/v1/auth/organizations":
                return httpx.Response(200, json=MEMBERSHIPS)
            if request.method == "POST" and request.url.path == "/api/v1/org/keys":
                return httpx.Response(201, json=MINTED_BETA)
            return httpx.Response(404, json={"error": "not found"})

        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            org.handle_switch(None, _switch_args("beta", mint=True))

        posts = [r for r in sent if r.method == "POST"]
        assert len(posts) == 1
        assert posts[0].url == httpx.URL(f"{EP}/api/v1/org/keys")
        assert posts[0].headers["X-API-Key"] == "cmpnd_own"
        body = json.loads(posts[0].content)
        # No scopes in the body: serve grants the calling key's own non-admin
        # scopes, so the minted key is never broader than the one in use.
        assert set(body) == {"name", "org_id"}
        assert body["org_id"] == "o_beta"
        assert body["name"].startswith("CLI: ")
        assert credentials.load(EP) == "cmpnd_beta"
        assert credentials.active_org(EP) == "o_beta"


class TestOrgJoin:
    def test_join_sends_the_token_from_an_invite_link(self, mock_client, capsys):
        mock_client.post.return_value = {"organization": {"id": "o_acme", "name": "Acme"}, "role": "member"}
        result = org.handle_join(
            mock_client, Namespace(invite="https://platform.cmpnd.ai/auth/invite/tok123?x=1", switch=False)
        )
        mock_client.post.assert_called_once_with("/api/v1/auth/invites/redeem", json={"token": "tok123"})
        assert result["organization"]["id"] == "o_acme"
        # The key in use stays bound to its own org, so the command says how
        # to work in the one just joined.
        assert "cmpnd org switch o_acme --mint" in capsys.readouterr().err

    def test_join_takes_a_bare_token(self, mock_client):
        mock_client.post.return_value = {"organization": {"id": "o_acme", "name": "Acme"}, "role": "member"}
        org.handle_join(mock_client, Namespace(invite=" tok123 ", switch=False))
        mock_client.post.assert_called_once_with("/api/v1/auth/invites/redeem", json={"token": "tok123"})

    def test_join_refuses_a_link_with_no_token(self, mock_client):
        with pytest.raises(CliError, match="names no token"):
            org.handle_join(mock_client, Namespace(invite="https://platform.cmpnd.ai/auth/invite/", switch=False))
        mock_client.post.assert_not_called()


class TestOrgCreate:
    def test_create_posts_the_name_and_github_org(self, mock_client, capsys):
        mock_client.post.return_value = {"id": "o_new", "name": "Initech", "slug": "initech"}
        result = org.handle_create(mock_client, Namespace(name="Initech", github_org="initech", switch=False))
        mock_client.post.assert_called_once_with(
            "/api/v1/auth/organizations", json={"name": "Initech", "github_org": "initech"}
        )
        assert result["slug"] == "initech"
        assert "cmpnd org switch o_new --mint" in capsys.readouterr().err

    def test_create_sends_no_github_org_when_none_is_given(self, mock_client):
        mock_client.post.return_value = {"id": "o_new", "name": "Initech", "slug": "initech"}
        org.handle_create(mock_client, Namespace(name="Initech", github_org=None, switch=False))
        mock_client.post.assert_called_once_with("/api/v1/auth/organizations", json={"name": "Initech"})


class TestOrgJoinSwitchOverTheWire:
    """`org join --switch` as a real ``httpx.Client`` sends it."""

    def test_join_then_mints_and_switches_to_a_key_for_the_joined_org(self, config_dir):
        credentials.save(EP, "cmpnd_own", org_id="o_own", org_slug="own")
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            if request.method == "POST" and request.url.path == "/api/v1/auth/invites/redeem":
                return httpx.Response(200, json={"organization": {"id": "o_beta", "name": "Beta"}, "role": "member"})
            if request.method == "POST" and request.url.path == "/api/v1/org/keys":
                return httpx.Response(201, json=MINTED_BETA)
            return httpx.Response(404, json={"error": "not found"})

        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            client = ApiClient("cmpnd_own", EP)
            org.handle_join(client, Namespace(invite=f"{EP}/auth/invite/tok123", switch=True))

        assert [(r.method, r.url.path) for r in sent] == [
            ("POST", "/api/v1/auth/invites/redeem"),
            ("POST", "/api/v1/org/keys"),
        ]
        assert json.loads(sent[0].content) == {"token": "tok123"}
        assert json.loads(sent[1].content)["org_id"] == "o_beta"
        assert credentials.load(EP) == "cmpnd_beta"
        assert credentials.active_org(EP) == "o_beta"
