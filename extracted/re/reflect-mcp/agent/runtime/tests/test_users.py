# @scry.entry
# id: code.test-users~a3f8d921
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect", "reflect", "topic:users", "users", "topic:email",
#        "email", "topic:login", "login", "topic:inbox-notification", "inbox-notification",
#        "topic:tests", "tests", "users.yaml", "pytest"]
# summary: >
#   Unit tests for agent/lib/users.py — the users.yaml reader that replaces
#   reflect-dashboard.allowlist. Covers read_users(), login_emails(),
#   inbox_emails(), has_role(), derived groups, explicit group override,
#   empty/missing file behaviour, case-insensitive match.
#   Also: users.yaml reader test, login_emails test, inbox group test.
# rationale: >
#   Phase 1 of inbox email notification design. Without these tests, a future
#   edit to users.py could silently change who can log in or who receives
#   email notifications.
# applies: >
#   changing users.py, testing users.yaml migration, debugging login issues,
#   reviewing inbox group membership
# seeded_questions:
#   - "Test for users.yaml reader"
#   - "login_emails unit test"
#   - "inbox group derived vs explicit override test"
#   - "has_role test"
# @scry.entry.end

"""Unit tests for agent/lib/users.py (Phase 1 inbox-email design)."""
from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

import agent.lib.users as users_mod


@pytest.fixture(autouse=True)
def patch_users_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point REFLECT_ROOT at a tmp directory so tests get an isolated users.yaml."""
    monkeypatch.setenv("REFLECT_ROOT", str(tmp_path))
    # users.py resolves to REFLECT_ROOT/agent/secrets/users.yaml
    (tmp_path / "agent" / "secrets").mkdir(parents=True)
    yield tmp_path


def _write(tmp: Path, content: str) -> None:
    (tmp / "agent" / "secrets" / "users.yaml").write_text(dedent(content))


# ---------------------------------------------------------------------------
# read_users
# ---------------------------------------------------------------------------

class TestReadUsers:
    def test_missing_file_returns_minimal_default(self, tmp_path: Path):
        d = users_mod.read_users()
        assert d["version"] == 1
        assert d["users"] == []
        assert d["groups"] == {}

    def test_parses_full_file(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@example.com
                roles: [login, inbox]
            groups: {}
        """)
        d = users_mod.read_users()
        assert d["version"] == 1
        assert len(d["users"]) == 1

    def test_invalid_yaml_returns_default(self, tmp_path: Path):
        (tmp_path / "users.yaml").write_text("not: valid: yaml: :")
        d = users_mod.read_users()
        assert d["version"] == 1


# ---------------------------------------------------------------------------
# login_emails
# ---------------------------------------------------------------------------

class TestLoginEmails:
    def test_missing_file_returns_empty_set(self, tmp_path: Path):
        assert users_mod.login_emails() == set()

    def test_returns_login_role_addresses(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@example.com
                roles: [login, inbox]
              - email: bob@example.com
                roles: [inbox]
            groups: {}
        """)
        result = users_mod.login_emails()
        assert len(result) == 1
        assert "alice@example.com" in result
        assert "bob@example.com" not in result

    def test_case_normalized_to_lowercase(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: Alice@Example.COM
                roles: [login]
            groups: {}
        """)
        assert "alice@example.com" in users_mod.login_emails()

    def test_multiple_login_users(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: a@x.com
                roles: [login]
              - email: b@x.com
                roles: [login]
              - email: c@x.com
                roles: [inbox]
            groups: {}
        """)
        result = users_mod.login_emails()
        assert len(result) == 2
        assert "c@x.com" not in result


# ---------------------------------------------------------------------------
# inbox_emails
# ---------------------------------------------------------------------------

class TestInboxEmails:
    def test_missing_file_returns_empty_set(self, tmp_path: Path):
        assert users_mod.inbox_emails() == set()

    def test_derived_from_inbox_role(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@x.com
                roles: [login, inbox]
              - email: bob@x.com
                roles: [login]
            groups: {}
        """)
        result = users_mod.inbox_emails()
        assert "alice@x.com" in result
        assert "bob@x.com" not in result

    def test_explicit_group_override(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@x.com
                roles: [login, inbox]
            groups:
              inbox:
                - override@x.com
        """)
        result = users_mod.inbox_emails()
        # Explicit override replaces derived set
        assert "override@x.com" in result
        assert "alice@x.com" not in result

    def test_explicit_group_can_add_non_login_user(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@x.com
                roles: [login, inbox]
            groups:
              inbox:
                - alice@x.com
                - extra@x.com
        """)
        result = users_mod.inbox_emails()
        assert "extra@x.com" in result
        assert "alice@x.com" in result


# ---------------------------------------------------------------------------
# has_role
# ---------------------------------------------------------------------------

class TestHasRole:
    def test_user_with_role_returns_true(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@x.com
                roles: [login, inbox]
            groups: {}
        """)
        assert users_mod.has_role("alice@x.com", "login") is True
        assert users_mod.has_role("alice@x.com", "inbox") is True

    def test_user_without_role_returns_false(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@x.com
                roles: [inbox]
            groups: {}
        """)
        assert users_mod.has_role("alice@x.com", "login") is False

    def test_unknown_user_returns_false(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: alice@x.com
                roles: [login]
            groups: {}
        """)
        assert users_mod.has_role("bob@x.com", "login") is False

    def test_case_insensitive_match(self, tmp_path: Path):
        _write(tmp_path, """\
            version: 1
            users:
              - email: Alice@X.COM
                roles: [login]
            groups: {}
        """)
        assert users_mod.has_role("alice@x.com", "login") is True
        assert users_mod.has_role("ALICE@X.COM", "login") is True

    def test_missing_file_returns_false(self, tmp_path: Path):
        assert users_mod.has_role("anyone@x.com", "login") is False
