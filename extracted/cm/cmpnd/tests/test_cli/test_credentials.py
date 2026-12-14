"""Tests for cmpnd.cli.credentials."""

from __future__ import annotations

import json
import os
import stat

import pytest

from cmpnd.cli import credentials


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    return tmp_path


class TestRoundTrip:
    def test_load_returns_none_when_no_file(self, config_dir):
        assert credentials.load("https://example.com") is None

    def test_save_then_load(self, config_dir):
        credentials.save("https://example.com", "cmpnd_abc")
        assert credentials.load("https://example.com") == "cmpnd_abc"

    def test_endpoint_trailing_slash_normalized(self, config_dir):
        credentials.save("https://example.com/", "cmpnd_abc")
        assert credentials.load("https://example.com") == "cmpnd_abc"

    def test_multiple_endpoints_coexist(self, config_dir):
        credentials.save("https://prod.example.com", "cmpnd_prod")
        credentials.save("http://localhost:3000", "cmpnd_local")
        assert credentials.load("https://prod.example.com") == "cmpnd_prod"
        assert credentials.load("http://localhost:3000") == "cmpnd_local"

    def test_clear_removes_only_named_endpoint(self, config_dir):
        credentials.save("https://prod.example.com", "cmpnd_prod")
        credentials.save("http://localhost:3000", "cmpnd_local")
        assert credentials.clear("https://prod.example.com") is True
        assert credentials.load("https://prod.example.com") is None
        assert credentials.load("http://localhost:3000") == "cmpnd_local"

    def test_clear_returns_false_when_absent(self, config_dir):
        assert credentials.clear("https://nope.example.com") is False


class TestFilePerms:
    def test_credentials_file_is_0600(self, config_dir):
        credentials.save("https://example.com", "cmpnd_abc")
        mode = stat.S_IMODE(os.stat(credentials.credentials_path()).st_mode)
        assert mode == 0o600


def _write_legacy(path, endpoints):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"endpoints": endpoints}))


class TestPerOrgKeys:
    EP = "https://example.com"

    def test_second_org_login_keeps_the_first_key(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own", org_name="Own", org_slug="own")
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme", org_name="Acme", org_slug="acme")
        keys = {k.org_id: k for k in credentials.stored_keys(self.EP)}
        assert set(keys) == {"o_own", "o_acme"}
        assert keys["o_acme"].org_slug == "acme"
        assert keys["o_own"].org_name == "Own"
        # The latest login is the active one.
        assert credentials.active_org(self.EP) == "o_acme"
        assert credentials.load(self.EP) == "cmpnd_acme"

    def test_switch_changes_the_loaded_key(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        assert credentials.switch(self.EP, "o_own") is True
        assert credentials.active_org(self.EP) == "o_own"
        assert credentials.load(self.EP) == "cmpnd_own"

    def test_switch_to_an_org_without_a_key_changes_nothing(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        assert credentials.switch(self.EP, "o_other") is False
        assert credentials.switch("https://elsewhere.example.com", "o_own") is False
        assert credentials.load(self.EP) == "cmpnd_own"

    def test_relogin_to_an_org_replaces_its_key(self, config_dir):
        credentials.save(self.EP, "cmpnd_old", org_id="o_own")
        credentials.save(self.EP, "cmpnd_new", org_id="o_own")
        assert [k.api_key for k in credentials.stored_keys(self.EP)] == ["cmpnd_new"]

    def test_save_without_activating_keeps_the_active_org(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme", activate=False)
        assert credentials.active_org(self.EP) == "o_own"
        assert {k.org_id for k in credentials.stored_keys(self.EP)} == {"o_own", "o_acme"}

    def test_save_without_activating_still_activates_the_only_key(self, config_dir):
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme", activate=False)
        assert credentials.load(self.EP) == "cmpnd_acme"

    def test_remove_org_moves_the_active_pointer_to_the_fallback(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        credentials.save(self.EP, "cmpnd_beta", org_id="o_beta")
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        assert credentials.remove_org(self.EP, "o_acme", fallback="o_own") == (True, "o_own")
        assert credentials.load(self.EP) == "cmpnd_own"
        assert {k.org_id for k in credentials.stored_keys(self.EP)} == {"o_own", "o_beta"}

    def test_remove_org_clears_the_pointer_when_nothing_is_left(self, config_dir):
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        assert credentials.remove_org(self.EP, "o_acme", fallback="o_own") == (True, None)
        assert credentials.load(self.EP) is None

    def test_remove_org_that_is_not_active_leaves_the_pointer(self, config_dir):
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        assert credentials.remove_org(self.EP, "o_acme") == (True, None)
        assert credentials.active_org(self.EP) == "o_own"
        assert credentials.remove_org(self.EP, "o_missing") == (False, None)

    def test_clear_removes_every_org_key(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        assert credentials.clear(self.EP) is True
        assert credentials.load(self.EP) is None
        assert credentials.stored_keys(self.EP) == []


class TestAdminMark:
    """A key minted by `cmpnd login --admin` carries a mark; the CLI lists `admin` from it."""

    EP = "https://example.com"

    def test_a_key_saved_with_the_mark_is_admin_while_in_use(self, config_dir):
        credentials.save(self.EP, "cmpnd_op", org_id="o_home", admin=True)
        assert credentials.in_use_is_admin(self.EP)
        assert [k.admin for k in credentials.stored_keys(self.EP)] == [True]

    def test_a_key_saved_without_the_mark_is_not_admin(self, config_dir):
        credentials.save(self.EP, "cmpnd_plain", org_id="o_home")
        assert not credentials.in_use_is_admin(self.EP)
        assert [k.admin for k in credentials.stored_keys(self.EP)] == [False]

    def test_resaving_the_org_without_the_mark_clears_it(self, config_dir):
        credentials.save(self.EP, "cmpnd_op", org_id="o_home", admin=True)
        credentials.save(self.EP, "cmpnd_plain", org_id="o_home")
        assert not credentials.in_use_is_admin(self.EP)

    def test_the_mark_follows_the_key_in_use(self, config_dir):
        credentials.save(self.EP, "cmpnd_op", org_id="o_home", admin=True)
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        assert not credentials.in_use_is_admin(self.EP)
        credentials.switch(self.EP, "o_home")
        assert credentials.in_use_is_admin(self.EP)

    def test_the_mark_is_per_endpoint(self, config_dir):
        credentials.save(self.EP, "cmpnd_op", org_id="o_home", admin=True)
        assert not credentials.in_use_is_admin("http://localhost:8081")

    def test_an_unresolved_key_keeps_its_mark_when_its_org_is_learned(self, config_dir):
        credentials.save(self.EP, "cmpnd_op", admin=True)
        assert credentials.in_use_is_admin(self.EP)
        credentials.bind_unresolved(self.EP, "cmpnd_op", "o_home")
        assert credentials.in_use_is_admin(self.EP)

    def test_nothing_stored_is_not_admin(self, config_dir):
        assert not credentials.in_use_is_admin(self.EP)


class TestLegacyMigration:
    EP = "https://example.com"

    def test_legacy_entry_migrates_in_place_on_first_read(self, config_dir):
        path = credentials.credentials_path()
        _write_legacy(path, {self.EP: {"api_key": "cmpnd_legacy", "saved_at": "2026-01-01T00:00:00+00:00"}})

        # The legacy key is still the one commands use.
        assert credentials.load(self.EP) == "cmpnd_legacy"
        on_disk = json.loads(path.read_text())["endpoints"][self.EP]
        assert on_disk == {
            "active": None,
            "orgs": {},
            "unresolved": {"api_key": "cmpnd_legacy", "saved_at": "2026-01-01T00:00:00+00:00"},
        }
        # Its org is not known yet.
        assert credentials.active_org(self.EP) is None
        assert credentials.stored_keys(self.EP) == []
        assert credentials.unresolved_key(self.EP) == "cmpnd_legacy"

    def test_migration_keeps_file_and_dir_modes(self, config_dir):
        path = credentials.credentials_path()
        _write_legacy(path, {self.EP: {"api_key": "cmpnd_legacy"}})
        os.chmod(path, 0o644)
        credentials.load(self.EP)
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
        assert stat.S_IMODE(os.stat(path.parent).st_mode) == 0o700

    def test_binding_the_org_makes_it_the_active_entry(self, config_dir):
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "cmpnd_legacy"}})
        assert credentials.bind_unresolved(self.EP, "cmpnd_legacy", "o_own", "Own", "own") is True
        assert credentials.unresolved_key(self.EP) is None
        assert credentials.active_org(self.EP) == "o_own"
        assert credentials.load(self.EP) == "cmpnd_legacy"
        [key] = credentials.stored_keys(self.EP)
        assert (key.org_id, key.org_name, key.org_slug) == ("o_own", "Own", "own")

    def test_binding_ignores_a_key_that_is_not_the_unresolved_one(self, config_dir):
        # A command run with --api-key or CMPND_API_KEY learns that key's org,
        # which says nothing about the stored one.
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "cmpnd_legacy"}})
        assert credentials.bind_unresolved(self.EP, "cmpnd_env", "o_other") is False
        assert credentials.unresolved_key(self.EP) == "cmpnd_legacy"

    def test_binding_after_a_newer_login_does_not_move_the_active_pointer(self, config_dir):
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "cmpnd_legacy"}})
        credentials.save(self.EP, "cmpnd_acme", org_id="o_acme")
        assert credentials.load(self.EP) == "cmpnd_acme"
        assert credentials.bind_unresolved(self.EP, "cmpnd_legacy", "o_own") is True
        assert credentials.active_org(self.EP) == "o_acme"
        assert {k.org_id for k in credentials.stored_keys(self.EP)} == {"o_own", "o_acme"}

    def test_binding_to_an_org_with_a_newer_key_keeps_both_keys(self, config_dir):
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "cmpnd_legacy"}})
        credentials.save(self.EP, "cmpnd_newer", org_id="o_own")
        assert credentials.bind_unresolved(self.EP, "cmpnd_legacy", "o_own") is True
        assert [k.api_key for k in credentials.stored_keys(self.EP)] == ["cmpnd_newer"]
        assert credentials.unresolved_key(self.EP) == "cmpnd_legacy"
        assert credentials.unresolved_org(self.EP) == "o_own"
        assert credentials.load(self.EP) == "cmpnd_newer"

    def test_learning_an_org_never_changes_the_key_in_use(self, config_dir):
        # The in-use legacy key and a newer key stored (without activating)
        # for the same org: learning the legacy key's org must neither swap
        # the key commands use nor remove either key from the store.
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "ck_legacy0001"}})
        credentials.save(self.EP, "ck_newer0002", org_id="o_own", activate=False)
        assert credentials.load(self.EP) == "ck_legacy0001"

        assert credentials.bind_unresolved(self.EP, "ck_legacy0001", "o_own", "Own", "own") is True

        assert credentials.load(self.EP) == "ck_legacy0001"
        assert credentials.active_org(self.EP) == "o_own"
        assert credentials.unresolved_key(self.EP) == "ck_legacy0001"
        assert credentials.unresolved_org(self.EP) == "o_own"
        assert [k.api_key for k in credentials.stored_keys(self.EP)] == ["ck_newer0002"]
        # Learning it again changes nothing.
        assert credentials.bind_unresolved(self.EP, "ck_legacy0001", "o_own") is True
        assert credentials.load(self.EP) == "ck_legacy0001"
        assert [k.api_key for k in credentials.stored_keys(self.EP)] == ["ck_newer0002"]

    def test_switch_picks_the_stored_key_for_an_org_the_legacy_key_shares(self, config_dir):
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "ck_legacy0001"}})
        credentials.save(self.EP, "ck_newer0002", org_id="o_own", activate=False)
        credentials.bind_unresolved(self.EP, "ck_legacy0001", "o_own")
        credentials.switch(self.EP, "o_own")
        assert credentials.load(self.EP) == "ck_newer0002"
        assert credentials.unresolved_key(self.EP) == "ck_legacy0001"

    def test_remove_org_drops_a_legacy_key_recorded_for_it(self, config_dir):
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "ck_legacy0001"}})
        credentials.save(self.EP, "ck_newer0002", org_id="o_own", activate=False)
        credentials.save(self.EP, "ck_other0003", org_id="o_other", activate=False)
        credentials.bind_unresolved(self.EP, "ck_legacy0001", "o_own")
        assert credentials.remove_org(self.EP, "o_own") == (True, "o_other")
        assert credentials.unresolved_key(self.EP) is None
        assert credentials.load(self.EP) == "ck_other0003"

    def test_drop_unresolved_moves_the_pointer_when_it_was_in_use(self, config_dir):
        _write_legacy(credentials.credentials_path(), {self.EP: {"api_key": "cmpnd_legacy"}})
        credentials.save(self.EP, "cmpnd_own", org_id="o_own", activate=False)
        assert credentials.load(self.EP) == "cmpnd_legacy"
        assert credentials.drop_unresolved(self.EP, "cmpnd_other") == (False, None)
        assert credentials.drop_unresolved(self.EP, "cmpnd_legacy", fallback="o_own") == (True, "o_own")
        assert credentials.load(self.EP) == "cmpnd_own"
        assert credentials.unresolved_key(self.EP) is None

    def test_save_without_an_org_stores_an_unresolved_key(self, config_dir):
        credentials.save(self.EP, "cmpnd_own", org_id="o_own")
        credentials.save(self.EP, "cmpnd_unknown")
        assert credentials.load(self.EP) == "cmpnd_unknown"
        assert credentials.unresolved_key(self.EP) == "cmpnd_unknown"


class TestCorruptFile:
    def test_garbage_file_is_treated_as_empty(self, config_dir):
        path = credentials.credentials_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json")
        assert credentials.load("https://example.com") is None
        # And we can still save over the top.
        credentials.save("https://example.com", "cmpnd_abc")
        assert credentials.load("https://example.com") == "cmpnd_abc"

    def test_a_file_that_is_not_utf8_reads_as_empty(self, config_dir):
        path = credentials.credentials_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\xff\xfe\x00bad")
        assert credentials.load("https://example.com") is None
        assert not credentials.in_use_is_admin("https://example.com")
        with pytest.raises(credentials.CredentialsUnreadable, match="Could not parse"):
            credentials.stored_keys("https://example.com", strict=True)

    def test_bad_bytes_inside_a_json_string_still_read_as_unparseable(self, config_dir):
        # The damage sits inside a quoted value, where a lenient decode would
        # parse. A strict reader must still refuse, and nothing rewrites the file.
        path = credentials.credentials_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        damaged = b'{"endpoints": {"https://example.com": {"active": "o_1", "orgs": {"o_1": {"api_key": "k\xff"}}}}}'
        path.write_bytes(damaged)
        with pytest.raises(credentials.CredentialsUnreadable, match="Could not parse"):
            credentials.stored_keys("https://example.com", strict=True)
        assert credentials.load("https://example.com") is None
        assert not credentials.in_use_is_admin("https://example.com")
        assert path.read_bytes() == damaged
