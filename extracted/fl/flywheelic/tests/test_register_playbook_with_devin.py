"""Unit tests for register_playbook_with_devin.py macro handling."""

from __future__ import annotations

import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast
from unittest.mock import patch

import pytest
import requests

from methodology_framework import register_playbook_with_devin as reg


@pytest.fixture(autouse=True)
def _fake_devin_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set the only supported registration credential for every test in this module.

    METH-61 retired org-scoped registration, so DEVIN_ENTERPRISE_API_TOKEN is the
    single credential main() reads.
    """
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "fake-token-for-tests")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_rendered_file(content: str = "# playbook body\n") -> str:
    """Write a temp file with rendered playbook content and return its path."""
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False)
    f.write(content)
    f.close()
    return f.name


# ---------------------------------------------------------------------------
# test_create_payload_includes_macro_when_provided
# ---------------------------------------------------------------------------


def test_create_payload_includes_macro_when_provided() -> None:
    """POST body dict contains 'macro': '!scrum_pickup' when --macro is given."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()

    captured_payloads: list[dict[str, Any]] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured_payloads.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            return {"playbooks": []}
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "test-slug", "id": "test-slug"}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!scrum_pickup",
            ],
        ):
            result = reg.main()

    assert result == 0
    post_calls = [p for p in captured_payloads if p["method"] == "POST"]
    assert len(post_calls) == 1
    assert post_calls[0]["data"]["macro"] == "!scrum_pickup"


# ---------------------------------------------------------------------------
# test_create_payload_omits_macro_by_default
# ---------------------------------------------------------------------------


def test_create_payload_omits_macro_by_default() -> None:
    """METH-50: POST body carries NO 'macro' field when --macro is omitted
    (macros retired — a macro label is itself a pickup trigger)."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()

    captured_payloads: list[dict[str, Any]] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured_payloads.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            return {"playbooks": []}
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "test-slug", "id": "test-slug"}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "test-slug", "--rendered-body", rendered_file],
        ):
            result = reg.main()

    assert result == 0
    post_calls = [p for p in captured_payloads if p["method"] == "POST"]
    assert len(post_calls) == 1
    assert "macro" not in post_calls[0]["data"]


def test_explicit_macro_logs_vendor_issue_7_warning(capsys: pytest.CaptureFixture[str]) -> None:
    """METH-50: an explicit --macro still works but warns, naming vendor issue #7."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if method == "GET" and path == "/playbooks":
            return {"playbooks": []}
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "test-slug", "id": "test-slug"}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!test-slug",
            ],
        ):
            result = reg.main()

    assert result == 0
    stderr = capsys.readouterr().err
    assert "vendor issue #7" in stderr
    assert "--macro" in stderr


# ---------------------------------------------------------------------------
# test_update_payload_includes_macro_when_provided
# ---------------------------------------------------------------------------


def test_update_payload_includes_macro_when_provided() -> None:
    """PUT body dict contains 'macro': '!scrum_pickup' when --macro is given."""
    rendered_file = _make_rendered_file("updated body\n")
    content = Path(rendered_file).read_text()

    captured_payloads: list[dict[str, Any]] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured_payloads.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            return {
                "playbooks": [
                    {
                        "playbook_id": "test-slug",
                        "id": "test-slug",
                        "name": "test-slug",
                        "title": "test-slug",
                        "body": "old body\n",
                        "macro": None,
                    }
                ]
            }
        if method == "PUT":
            return {}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!scrum_pickup",
            ],
        ):
            result = reg.main()

    assert result == 0
    put_calls = [p for p in captured_payloads if p["method"] == "PUT"]
    assert len(put_calls) == 1
    assert put_calls[0]["data"]["macro"] == "!scrum_pickup"


# ---------------------------------------------------------------------------
# test_short_circuit_considers_macro
# ---------------------------------------------------------------------------


def test_short_circuit_considers_macro() -> None:
    """UPDATE skip-short-circuit only triggers if both body SHA256 AND macro match."""
    content = "same body\n"
    rendered_file = _make_rendered_file(content)

    captured_payloads: list[dict[str, Any]] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured_payloads.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            # Body matches but macro differs
            return {
                "playbooks": [
                    {
                        "playbook_id": "test-slug",
                        "id": "test-slug",
                        "name": "test-slug",
                        "title": "test-slug",
                        "body": content,
                        "macro": "!old_macro",
                    }
                ]
            }
        if method == "PUT":
            return {}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!new_macro",
            ],
        ):
            result = reg.main()

    assert result == 0
    # PUT should have been called because macro differs even though body SHA matches
    put_calls = [p for p in captured_payloads if p["method"] == "PUT"]
    assert len(put_calls) == 1
    assert put_calls[0]["data"]["macro"] == "!new_macro"


def test_short_circuit_skips_when_both_match() -> None:
    """Short-circuit fires (no PUT) when both body SHA256 AND macro match."""
    content = "same body\n"
    rendered_file = _make_rendered_file(content)

    captured_payloads: list[dict[str, Any]] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured_payloads.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            return {
                "playbooks": [
                    {
                        "playbook_id": "test-slug",
                        "id": "test-slug",
                        "name": "test-slug",
                        "title": "test-slug",
                        "body": content,
                        "macro": "!scrum_pickup",
                    }
                ]
            }
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!scrum_pickup",
            ],
        ):
            result = reg.main()

    assert result == 0
    # No PUT should have been issued
    put_calls = [p for p in captured_payloads if p["method"] == "PUT"]
    assert len(put_calls) == 0


# ---------------------------------------------------------------------------
# test_macro_format_validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_macro",
    [
        "scrum_pickup",  # missing !
        "!has spaces",  # spaces not allowed
        "!has.dots",  # dots not allowed
        "!",  # just the bang, no word chars
        "",  # empty string
    ],
)
def test_macro_format_validation(bad_macro: str) -> None:
    """CLI flag rejects malformed macro values."""
    rendered_file = _make_rendered_file()

    with patch.object(reg, "_enterprise_request", side_effect=lambda *a, **kw: {}):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                bad_macro,
            ],
        ):
            result = reg.main()

    assert result == 1


def test_macro_format_validation_accepts_valid() -> None:
    """CLI flag accepts well-formed macro values, including hyphenated ids."""
    valid_macros = ["!scrum_pickup", "!A", "!abc123", "!MY_MACRO_2", "!meth-router"]
    for macro in valid_macros:
        assert reg.MACRO_PATTERN.match(macro), f"Expected {macro!r} to match MACRO_PATTERN"


def test_derive_macro_prefixes_playbook_id() -> None:
    """The default macro is the playbook id prefixed with '!'."""
    assert reg.derive_macro("meth-router") == "!meth-router"
    assert reg.MACRO_PATTERN.match(reg.derive_macro("meth-router"))


# ---------------------------------------------------------------------------
# Macro-conflict semantics in a macro-less world (METH-53 / F1)
# ---------------------------------------------------------------------------


def _playbook(playbook_id: str, macro: str | None = None) -> dict[str, Any]:
    entry: dict[str, Any] = {"playbook_id": playbook_id, "id": playbook_id, "name": playbook_id}
    if macro is not None:
        entry["macro"] = macro
    return entry


def test_find_macro_conflict_ignores_macroless_playbooks() -> None:
    """A macro-less registration never conflicts with other macro-less playbooks."""
    playbooks = [_playbook("other-router"), _playbook("third-router", ""), _playbook("kept", None)]
    assert reg.find_macro_conflict(playbooks, "", "target") is None


def test_find_macro_conflict_ignores_empty_macro_on_existing_playbook() -> None:
    """An empty macro on a discovered playbook is never a conflict (defense in depth)."""
    playbooks = [_playbook("other-router", "")]
    assert reg.find_macro_conflict(playbooks, "!meth-router", "target") is None


def test_find_macro_conflict_still_detects_real_collision() -> None:
    """A genuine collision on the same macro is still reported."""
    playbooks = [_playbook("other-router", "!meth-router")]
    conflict = reg.find_macro_conflict(playbooks, "!meth-router", "target")
    assert conflict is not None
    assert conflict["playbook_id"] == "other-router"


def test_find_macro_conflict_excludes_self() -> None:
    """Re-registering the same playbook is not a self-conflict."""
    playbooks = [_playbook("target", "!meth-router")]
    assert reg.find_macro_conflict(playbooks, "!meth-router", "target") is None


def _enterprise_scope_request(
    existing: list[dict[str, Any]],
    captured: list[dict[str, Any]],
    content: str,
) -> Callable[[str, str, str, dict[str, Any] | None], dict[str, Any]]:
    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            return {"playbooks": existing}
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "test-slug", "id": "test-slug"}
        if method == "PUT" and path.startswith("/playbooks/"):
            return {"playbook_id": "test-slug", "id": "test-slug"}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    return fake_request


def test_create_succeeds_with_multiple_macroless_playbooks() -> None:
    """METH-53/F1: no macro registered + other macro-less playbooks is not a conflict."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()
    captured: list[dict[str, Any]] = []
    existing = [_playbook("other-router"), _playbook("third-router", None)]
    fake_request = _enterprise_scope_request(existing, captured, content)

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "test-slug", "--rendered-body", rendered_file],
        ):
            result = reg.main()

    assert result == 0
    assert [p for p in captured if p["method"] == "POST"]


def test_update_succeeds_with_multiple_macroless_playbooks() -> None:
    """METH-53/F1: the same holds on the update path (target already registered)."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()
    captured: list[dict[str, Any]] = []
    existing = [
        _playbook("other-router"),
        {
            "playbook_id": "test-slug",
            "id": "test-slug",
            "name": "test-slug",
            "content": "# stale body\n",
        },
    ]
    fake_request = _enterprise_scope_request(existing, captured, content)

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "test-slug", "--rendered-body", rendered_file],
        ):
            result = reg.main()

    assert result == 0
    assert [p for p in captured if p["method"] == "PUT"]


def test_real_macro_collision_still_fails_loud(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """METH-53/F1: an explicit macro already held by another playbook still fails."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()
    captured: list[dict[str, Any]] = []
    existing = [_playbook("other-router", "!scrum_pickup")]
    fake_request = _enterprise_scope_request(existing, captured, content)

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!scrum_pickup",
            ],
        ):
            result = reg.main()

    assert result == 1
    assert "already used by a different playbook" in capsys.readouterr().err
    assert not [p for p in captured if p["method"] in {"POST", "PUT"}]


def test_scope_defaults_to_enterprise(monkeypatch: pytest.MonkeyPatch) -> None:
    """Registration scope defaults to enterprise — the only supported store."""
    monkeypatch.delenv("DEVIN_PLAYBOOK_SCOPE", raising=False)

    assert reg._resolve_scope(None) == "enterprise"


def test_retired_org_scope_is_rejected() -> None:
    """METH-61: the retired org scope fails with a message naming the supported path."""
    with pytest.raises(ValueError) as exc:
        reg._resolve_scope("org")

    message = str(exc.value)
    assert "retired" in message
    assert "DEVIN_ENTERPRISE_API_TOKEN" in message


def test_org_scope_cli_fails_without_api_call(capsys: pytest.CaptureFixture[str]) -> None:
    """METH-61: `--scope org` exits 1 before any Devin API call."""
    with patch.object(
        reg, "_enterprise_request", side_effect=AssertionError("should not call API")
    ):
        with patch(
            "sys.argv",
            ["prog", "--scope", "org", "--auth-smoke", "--playbook-id", "auth-smoke"],
        ):
            result = reg.main()

    assert result == 1
    assert "DEVIN_ENTERPRISE_API_TOKEN" in capsys.readouterr().err


def test_scope_uses_env_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """DEVIN_PLAYBOOK_SCOPE selects enterprise mode when --scope is absent."""
    monkeypatch.setenv("DEVIN_PLAYBOOK_SCOPE", "enterprise")

    assert reg._resolve_scope(None) == "enterprise"


# ---------------------------------------------------------------------------
# find_playbook_by_name — lookup tests (SCRUM-123)
# ---------------------------------------------------------------------------


def test_find_by_name_zero_matches_returns_none() -> None:
    """Empty list and non-matching list both return None."""
    assert reg.find_playbook_by_name([], "scrum-router") is None
    playbooks = [
        {"name": "other-playbook", "id": "uuid-1"},
        {"title": "another-playbook", "id": "uuid-2"},
    ]
    assert reg.find_playbook_by_name(playbooks, "scrum-router") is None


def test_find_by_name_one_match_returns_dict() -> None:
    """List with one matching name returns that dict."""
    target = {"name": "scrum-router", "id": "uuid-target"}
    playbooks = [
        {"name": "other-playbook", "id": "uuid-1"},
        target,
        {"title": "third-playbook", "id": "uuid-3"},
    ]
    result = reg.find_playbook_by_name(playbooks, "scrum-router")
    assert result is target


def test_find_by_name_two_matches_main_returns_1() -> None:
    """2+ matching names cause main() to exit with code 1 (duplicates error).

    Design choice: multi-match detection is in main() via list comprehension,
    not in find_playbook_by_name itself. This test exercises the full path.
    """
    rendered_file = _make_rendered_file()

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if method == "GET" and path == "/playbooks":
            return {
                "playbooks": [
                    {"name": "scrum-router", "id": "uuid-dup-1"},
                    {"name": "scrum-router", "id": "uuid-dup-2"},
                    {"name": "other", "id": "uuid-other"},
                ]
            }
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "scrum-router", "--rendered-body", rendered_file],
        ):
            result = reg.main()

    assert result == 1


def test_playbook_name_defaults_to_playbook_id() -> None:
    """When --playbook-name is omitted, the resolved name equals args.playbook_id."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()

    captured_payloads: list[dict[str, Any]] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if data is not None:
            captured_payloads.append({"method": method, "path": path, "data": data})
        if method == "GET" and path == "/playbooks":
            return {"playbooks": []}
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "my-slug", "id": "my-slug"}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "my-slug", "--rendered-body", rendered_file],
        ):
            result = reg.main()

    assert result == 0
    post_calls = [p for p in captured_payloads if p["method"] == "POST"]
    assert len(post_calls) == 1
    assert post_calls[0]["data"]["title"] == "my-slug"


def test_default_devin_api_root_uses_public_host(monkeypatch: pytest.MonkeyPatch) -> None:
    """Devin API root defaults to the public API when unset."""
    monkeypatch.delenv("DEVIN_API_ROOT", raising=False)

    assert reg._devin_api_root() == "https://api.devin.ai"


def test_empty_devin_api_root_uses_public_host(monkeypatch: pytest.MonkeyPatch) -> None:
    """A blank workflow input still falls back to the public Devin API."""
    monkeypatch.setenv("DEVIN_API_ROOT", "")

    assert reg._devin_api_root() == "https://api.devin.ai"


def test_custom_devin_api_root_is_honored(monkeypatch: pytest.MonkeyPatch) -> None:
    """DEVIN_API_ROOT overrides the public Devin API host."""
    monkeypatch.setenv("DEVIN_API_ROOT", "https://custom.example.com")

    assert reg._devin_api_root() == "https://custom.example.com"
    assert reg._devin_api_base() == "https://custom.example.com/v3"


def test_custom_devin_api_root_trailing_slash_is_stripped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A trailing slash in DEVIN_API_ROOT does not duplicate URL separators."""
    monkeypatch.setenv("DEVIN_API_ROOT", "https://custom.example.com/")

    assert reg._devin_api_root() == "https://custom.example.com"
    assert reg._devin_api_base() == "https://custom.example.com/v3"


@pytest.mark.parametrize(
    ("playbook", "expected"),
    [
        ({"access_type": "enterprise", "org_id": "org-123"}, True),
        ({"access": "enterprise", "org_id": "org-123"}, True),
        ({"access_type": "org", "org_id": None}, False),
        ({"access": "org", "org_id": None}, False),
        ({"org_id": "org-123"}, False),
        ({"org_id": None}, True),
        ({"org_id": ""}, True),
        ({"access_type": "org"}, False),
    ],
)
def test_is_enterprise_playbook_item_scope_detection(
    playbook: dict[str, Any], expected: bool
) -> None:
    """Enterprise scope detection honors access fields before org_id fallback."""
    assert reg.is_enterprise_playbook_item(playbook) is expected


def test_filter_enterprise_playbooks_keeps_only_enterprise_items() -> None:
    """Mixed enterprise endpoint responses are narrowed to enterprise-scoped items."""
    playbooks: list[dict[str, Any]] = [
        {"id": "org-1", "title": "Org Router", "access_type": "org", "org_id": "org-123"},
        {"id": "ent-1", "title": "Enterprise Router", "access_type": "enterprise"},
        {"id": "org-2", "title": "Org Router 2", "org_id": "org-456"},
        {"id": "ent-2", "title": "Enterprise Router 2", "org_id": None},
    ]

    assert [p["id"] for p in reg.filter_enterprise_playbooks(playbooks)] == [
        "ent-1",
        "ent-2",
    ]


class _FakeResponse:
    def __init__(self, payload: dict[str, Any], status_code: int = 200, text: str = "{}") -> None:
        self._payload = payload
        self.text = text
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(response=cast(Any, self))

    def json(self) -> dict[str, Any]:
        return self._payload


def test_enterprise_list_calls_enterprise_endpoint() -> None:
    """Enterprise list uses the v3 account-level playbook endpoint."""
    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        return_value=_FakeResponse({"items": []}),
    ) as req:
        playbooks = reg.list_enterprise_playbooks("enterprise-token")

    assert playbooks == []
    req.assert_called_once()
    method, url = req.call_args.args[:2]
    assert method == "GET"
    assert url == "https://api.devin.ai/v3/enterprise/playbooks"
    assert req.call_args.kwargs["headers"]["Authorization"] == "Bearer enterprise-token"
    assert req.call_args.kwargs["timeout"] == 30


def test_enterprise_list_honors_custom_api_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enterprise list uses the configured Devin API root."""
    monkeypatch.setenv("DEVIN_API_ROOT", "https://custom.example.com/")
    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        return_value=_FakeResponse({"items": []}),
    ) as req:
        reg.list_enterprise_playbooks("enterprise-token")

    method, url = req.call_args.args[:2]
    assert method == "GET"
    assert url == "https://custom.example.com/v3/enterprise/playbooks"


def test_enterprise_get_calls_enterprise_endpoint() -> None:
    """Enterprise get uses the v3 account-level playbook read endpoint."""
    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        return_value=_FakeResponse({"id": "playbook-123", "body": "body\n"}),
    ) as req:
        playbook = reg.get_enterprise_playbook("enterprise-token", "playbook-123")

    assert playbook["id"] == "playbook-123"
    req.assert_called_once()
    method, url = req.call_args.args[:2]
    assert method == "GET"
    assert url == "https://api.devin.ai/v3/enterprise/playbooks/playbook-123"
    assert req.call_args.kwargs["headers"]["Authorization"] == "Bearer enterprise-token"


def test_enterprise_update_calls_enterprise_endpoint_and_payload() -> None:
    """Enterprise update uses the v3 account-level playbook update endpoint."""
    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        return_value=_FakeResponse({"id": "playbook-123"}),
    ) as req:
        result = reg.update_enterprise_playbook(
            "enterprise-token",
            "playbook-123",
            "Enterprise Router",
            "# rendered body\n",
            "!enterprise_pickup",
        )

    assert result["id"] == "playbook-123"
    req.assert_called_once()
    method, url = req.call_args.args[:2]
    assert method == "PUT"
    assert url == "https://api.devin.ai/v3/enterprise/playbooks/playbook-123"
    assert req.call_args.kwargs["json"] == {
        "title": "Enterprise Router",
        "body": "# rendered body\n",
        "macro": "!enterprise_pickup",
    }


def test_enterprise_update_honors_custom_api_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enterprise update uses the configured Devin API root."""
    monkeypatch.setenv("DEVIN_API_ROOT", "https://custom.example.com/")
    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        return_value=_FakeResponse({"id": "playbook-123"}),
    ) as req:
        reg.update_enterprise_playbook(
            "enterprise-token",
            "playbook-123",
            "Enterprise Router",
            "# rendered body\n",
        )

    method, url = req.call_args.args[:2]
    assert method == "PUT"
    assert url == "https://custom.example.com/v3/enterprise/playbooks/playbook-123"


def test_enterprise_auth_smoke_logs_token_fingerprint_only(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Enterprise auth smoke logs length/suffix without leaking the full token."""
    token = "enterprise-secret-abc123"
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", token)
    calls: list[tuple[str, str, dict[str, Any] | None]] = []

    def fake_enterprise_request(
        method: str, path: str, passed_token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        assert passed_token == token
        calls.append((method, path, data))
        return {"items": []}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--auth-smoke",
                "--playbook-id",
                "auth-smoke",
            ],
        ):
            result = reg.main()

    assert result == 0
    assert calls == [("GET", "/playbooks", None)]
    err = capsys.readouterr().err
    assert "Devin API root: https://api.devin.ai" in err
    assert "Devin enterprise token fingerprint: len=24 suffix=abc123" in err
    assert token not in err


def test_enterprise_auth_smoke_passes_when_only_org_items_are_visible(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Enterprise auth smoke proves GET authorization even with zero enterprise items."""
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-secret-abc123")

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        assert method == "GET"
        assert path == "/playbooks"
        assert data is None
        return {
            "items": [
                {
                    "id": "org-playbook-1",
                    "title": "meth-router",
                    "access_type": "org",
                    "org_id": "org-123",
                }
            ]
        }

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--auth-smoke",
                "--playbook-id",
                "auth-smoke",
            ],
        ):
            result = reg.main()

    assert result == 0
    err = capsys.readouterr().err
    assert "1 playbook(s) visible to enterprise principal; 0 enterprise-scoped" in err
    assert "Devin enterprise auth smoke PASSED" in err


def test_enterprise_token_whitespace_is_stripped(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Boundary whitespace is stripped before enterprise token use."""
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "  enterprise-secret-abc123  ")
    seen_tokens: list[str] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        seen_tokens.append(token)
        return {"items": []}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--auth-smoke",
                "--playbook-id",
                "auth-smoke",
            ],
        ):
            result = reg.main()

    assert result == 0
    assert seen_tokens == ["enterprise-secret-abc123"]
    assert "len=24 suffix=abc123" in capsys.readouterr().err


def test_enterprise_token_with_embedded_newline_is_rejected(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Embedded newlines are rejected before any enterprise API call."""
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise\nsecret-abc123")

    with patch.object(
        reg, "_enterprise_request", side_effect=AssertionError("should not call API")
    ):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--auth-smoke",
                "--playbook-id",
                "auth-smoke",
            ],
        ):
            result = reg.main()

    assert result == 1
    err = capsys.readouterr().err
    assert "must not contain embedded newline" in err
    assert "enterprise\nsecret-abc123" not in err


def test_enterprise_403_error_includes_fingerprint_not_full_token(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Enterprise auth failures include safe fingerprint diagnostics."""
    token = "enterprise-super-secret-abc123"

    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        return_value=_FakeResponse(
            {"detail": "Unauthorized"},
            status_code=403,
            text='{"detail":"Unauthorized"}',
        ),
    ):
        with pytest.raises(SystemExit) as exc:
            reg.list_enterprise_playbooks(token)

    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "ERROR: Devin enterprise API GET /v3/enterprise/playbooks returned 403." in err
    assert "Token fingerprint: len=30 suffix=abc123" in err
    assert "ManageAccountPlaybooks" in err
    assert token not in err
    assert '{"detail":"Unauthorized"}' not in err


def test_enterprise_create_payload_includes_title_body_and_macro_only() -> None:
    """Enterprise create omits org-only playbook_id and posts title/body/macro."""
    captured_payloads: list[dict[str, Any]] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        captured_payloads.append(
            {"method": method, "path": path, "token": token, "data": data or {}}
        )
        return {"id": "enterprise-playbook"}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        result = reg.create_enterprise_playbook(
            "enterprise-token",
            "Enterprise Router",
            "# rendered body\n",
            "!enterprise_pickup",
        )

    assert result["id"] == "enterprise-playbook"
    assert captured_payloads == [
        {
            "method": "POST",
            "path": "/playbooks",
            "token": "enterprise-token",
            "data": {
                "title": "Enterprise Router",
                "body": "# rendered body\n",
                "macro": "!enterprise_pickup",
            },
        }
    ]
    assert "playbook_id" not in captured_payloads[0]["data"]


def test_enterprise_mode_does_not_require_devin_org_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enterprise scope works with only DEVIN_ENTERPRISE_API_TOKEN."""
    rendered_file = _make_rendered_file("enterprise body\n")
    content = Path(rendered_file).read_text()
    monkeypatch.delenv("DEVIN_ORG_ID", raising=False)
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")

    state = {"get_count": 0}

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        assert token == "enterprise-token"
        if method == "GET":
            state["get_count"] += 1
            if state["get_count"] == 1:
                assert path == "/playbooks"
                return {"playbooks": []}
            assert path == "/playbooks/playbook-ent-1"
            return {"id": "playbook-ent-1", "title": "test-slug", "body": content}
        if method == "POST":
            assert path == "/playbooks"
            # METH-50: no macro registered by default (macros retired).
            assert data == {"title": "test-slug", "body": content}
            return {"id": "playbook-ent-1"}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 0


def test_enterprise_mode_requires_enterprise_token(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Registration fails fast when the enterprise token is missing."""
    rendered_file = _make_rendered_file("enterprise body\n")
    monkeypatch.delenv("DEVIN_ENTERPRISE_API_TOKEN", raising=False)

    with patch.object(
        reg, "_enterprise_request", side_effect=AssertionError("should not call API")
    ):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 1
    assert "DEVIN_ENTERPRISE_API_TOKEN" in capsys.readouterr().err


def test_enterprise_mode_uses_only_the_enterprise_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enterprise requests use only DEVIN_ENTERPRISE_API_TOKEN."""
    rendered_file = _make_rendered_file("enterprise body\n")
    content = Path(rendered_file).read_text()
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")
    seen_tokens: list[str] = []
    state = {"get_count": 0}

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        seen_tokens.append(token)
        if method == "GET":
            state["get_count"] += 1
            if state["get_count"] == 1:
                assert path == "/playbooks"
                return {"items": []}
            assert path == "/playbooks/playbook-ent-1"
            return {"id": "playbook-ent-1", "title": "test-slug", "body": content}
        if method == "POST":
            assert path == "/playbooks"
            return {"id": "playbook-ent-1"}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 0
    assert seen_tokens
    assert set(seen_tokens) == {"enterprise-token"}


def test_enterprise_duplicate_title_fails_clearly(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Enterprise mode refuses to create a duplicate when titles are ambiguous."""
    rendered_file = _make_rendered_file("enterprise body\n")
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        assert method == "GET"
        assert path == "/playbooks"
        assert token == "enterprise-token"
        assert data is None
        return {
            "playbooks": [
                {"id": "ent-1", "title": "test-slug", "updated_at": "2026-10-29T07:16:00Z"},
                {"id": "ent-2", "name": "test-slug", "updated_at": "2026-11-13T07:16:00Z"},
            ]
        }

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 1
    err = capsys.readouterr().err
    assert "Multiple playbooks found with name 'test-slug'" in err
    assert "delete duplicates" in err
    assert "  ent-1  updated_at=2026-10-29T07:16:00Z\n" in err
    assert "  ent-2  updated_at=2026-11-13T07:16:00Z\n" in err
    lines = err.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith("ERROR: Multiple"))
    assert lines[first + 1 : first + 4] == [
        "  ent-1  updated_at=2026-10-29T07:16:00Z",
        "  ent-2  updated_at=2026-11-13T07:16:00Z",
        "Operator action required: delete duplicates in Devin's webapp, "
        "leaving exactly one 'test-slug' playbook. Then re-run.",
    ]


def test_enterprise_existing_changed_playbook_is_updated_not_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enterprise mode updates an existing changed playbook without creating a duplicate."""
    rendered_file = _make_rendered_file("new enterprise body\n")
    content = Path(rendered_file).read_text()
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")
    calls: list[dict[str, Any]] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        calls.append({"method": method, "path": path, "data": data})
        assert token == "enterprise-token"
        if method == "GET" and path == "/playbooks":
            assert data is None
            return {
                "playbooks": [
                    {
                        "id": "playbook-ent-1",
                        "title": "test-slug",
                        "body": "old enterprise body\n",
                        "macro": None,
                    }
                ]
            }
        if method == "PUT" and path == "/playbooks/playbook-ent-1":
            # METH-50: no macro registered by default; existing macro was already
            # None, so nothing to clear -> payload omits 'macro' entirely.
            assert data == {"title": "test-slug", "body": content}
            return {"id": "playbook-ent-1"}
        if method == "GET" and path == "/playbooks/playbook-ent-1":
            assert data is None
            return {"id": "playbook-ent-1", "title": "test-slug", "body": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "test-slug",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 0
    assert [(c["method"], c["path"]) for c in calls] == [
        ("GET", "/playbooks"),
        ("PUT", "/playbooks/playbook-ent-1"),
        ("GET", "/playbooks/playbook-ent-1"),
    ]


def test_enterprise_registration_ignores_org_level_same_title_and_creates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An org-scoped meth-router returned by enterprise list does not block create."""
    rendered_file = _make_rendered_file("enterprise body\n")
    content = Path(rendered_file).read_text()
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")
    calls: list[dict[str, Any]] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        calls.append({"method": method, "path": path, "data": data})
        assert token == "enterprise-token"
        if method == "GET" and path == "/playbooks":
            return {
                "items": [
                    {
                        "id": "org-playbook-1",
                        "title": "meth-router",
                        "body": "org-level body\n",
                        "access_type": "org",
                        "org_id": "org-123",
                    }
                ]
            }
        if method == "POST" and path == "/playbooks":
            # METH-50: no macro registered by default.
            assert data == {"title": "meth-router", "body": content}
            return {"id": "playbook-ent-created"}
        if method == "GET" and path == "/playbooks/playbook-ent-created":
            return {"id": "playbook-ent-created", "title": "meth-router", "body": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 0
    assert [(c["method"], c["path"]) for c in calls] == [
        ("GET", "/playbooks"),
        ("POST", "/playbooks"),
        ("GET", "/playbooks/playbook-ent-created"),
    ]


def test_macro_logged_in_registration_output(capsys: pytest.CaptureFixture[str]) -> None:
    """An explicit --macro is still logged so operators can copy it (legacy path)."""
    rendered_file = _make_rendered_file()
    content = Path(rendered_file).read_text()

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if method == "GET" and path == "/playbooks":
            return {"playbooks": []}
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "meth-router", "id": "meth-router"}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"body": content, "content": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!meth-router",
            ],
        ):
            result = reg.main()

    assert result == 0
    assert "Playbook macro / Jira routing label: !meth-router" in capsys.readouterr().err


def test_reregister_same_macro_is_noop() -> None:
    """Re-registering identical body AND explicit macro short-circuits (no PUT)."""
    content = "same body\n"
    rendered_file = _make_rendered_file(content)
    sha = reg.sha256hex(content)
    assert sha  # sanity

    methods: list[str] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        methods.append(method)
        if method == "GET" and path == "/playbooks":
            return {
                "playbooks": [
                    {
                        "playbook_id": "meth-router",
                        "id": "meth-router",
                        "name": "meth-router",
                        "title": "meth-router",
                        "body": content,
                        "macro": "!meth-router",
                    }
                ]
            }
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!meth-router",
            ],
        ):
            result = reg.main()

    assert result == 0
    assert "PUT" not in methods
    assert "POST" not in methods


def test_registration_fails_on_macro_conflict(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A different playbook already holding an explicit macro fails loud (no write)."""
    rendered_file = _make_rendered_file()
    methods: list[str] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        methods.append(method)
        if method == "GET" and path == "/playbooks":
            return {
                "playbooks": [
                    {
                        "playbook_id": "some-other-playbook",
                        "id": "some-other-playbook",
                        "name": "some-other-playbook",
                        "title": "some-other-playbook",
                        "macro": "!meth-router",
                    }
                ]
            }
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!meth-router",
            ],
        ):
            result = reg.main()

    assert result == 1
    assert "PUT" not in methods
    assert "POST" not in methods
    err = capsys.readouterr().err
    assert "!meth-router" in err
    assert "some-other-playbook" in err
    assert "meth-router" in err


def test_enterprise_registration_fails_on_macro_conflict(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Enterprise registration fails loud when another enterprise playbook owns the macro."""
    rendered_file = _make_rendered_file("enterprise body\n")
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")
    methods: list[str] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        methods.append(method)
        if method == "GET" and path == "/playbooks":
            return {
                "items": [
                    {
                        "id": "other-enterprise-playbook",
                        "title": "other-enterprise-playbook",
                        "access_type": "enterprise",
                        "macro": "!meth-router",
                    }
                ]
            }
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
                "--macro",
                "!meth-router",
            ],
        ):
            result = reg.main()

    assert result == 1
    assert "PUT" not in methods
    assert "POST" not in methods
    err = capsys.readouterr().err
    assert "!meth-router" in err
    assert "other-enterprise-playbook" in err


def test_enterprise_registration_matches_enterprise_same_title_over_org_level(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When org and enterprise copies share a title, update only the enterprise one."""
    rendered_file = _make_rendered_file("new enterprise body\n")
    content = Path(rendered_file).read_text()
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")
    calls: list[dict[str, Any]] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        calls.append({"method": method, "path": path, "data": data})
        assert token == "enterprise-token"
        if method == "GET" and path == "/playbooks":
            return {
                "items": [
                    {
                        "id": "org-playbook-1",
                        "title": "meth-router",
                        "body": "org-level body\n",
                        "access": "org",
                        "org_id": "org-123",
                    },
                    {
                        "id": "playbook-ent-1",
                        "title": "meth-router",
                        "body": "old enterprise body\n",
                        "access_type": "enterprise",
                        "org_id": None,
                    },
                ]
            }
        if method == "PUT" and path == "/playbooks/playbook-ent-1":
            # METH-50: no macro registered by default.
            assert data == {"title": "meth-router", "body": content}
            return {"id": "playbook-ent-1"}
        if method == "GET" and path == "/playbooks/playbook-ent-1":
            return {"id": "playbook-ent-1", "title": "meth-router", "body": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 0
    assert [(c["method"], c["path"]) for c in calls] == [
        ("GET", "/playbooks"),
        ("PUT", "/playbooks/playbook-ent-1"),
        ("GET", "/playbooks/playbook-ent-1"),
    ]


def test_enterprise_duplicate_detection_ignores_org_level_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Duplicate-title protection only considers enterprise-scoped playbooks."""
    rendered_file = _make_rendered_file("enterprise body\n")
    content = Path(rendered_file).read_text()
    monkeypatch.setenv("DEVIN_ENTERPRISE_API_TOKEN", "enterprise-token")
    calls: list[dict[str, Any]] = []

    def fake_enterprise_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        calls.append({"method": method, "path": path, "data": data})
        assert token == "enterprise-token"
        if method == "GET" and path == "/playbooks":
            return {
                "items": [
                    {
                        "id": "org-playbook-1",
                        "title": "meth-router",
                        "access_type": "org",
                        "org_id": "org-123",
                    },
                    {
                        "id": "org-playbook-2",
                        "title": "meth-router",
                        "access": "org",
                        "org_id": "org-456",
                    },
                ]
            }
        if method == "POST" and path == "/playbooks":
            # METH-50: no macro registered by default.
            assert data == {"title": "meth-router", "body": content}
            return {"id": "playbook-ent-created"}
        if method == "GET" and path == "/playbooks/playbook-ent-created":
            return {"id": "playbook-ent-created", "title": "meth-router", "body": content}
        return {}

    with patch.object(reg, "_enterprise_request", side_effect=fake_enterprise_request):
        with patch(
            "sys.argv",
            [
                "prog",
                "--scope",
                "enterprise",
                "--playbook-id",
                "meth-router",
                "--rendered-body",
                rendered_file,
            ],
        ):
            result = reg.main()

    assert result == 0
    assert [(c["method"], c["path"]) for c in calls] == [
        ("GET", "/playbooks"),
        ("POST", "/playbooks"),
        ("GET", "/playbooks/playbook-ent-created"),
    ]


def test_reusable_workflow_interface_unchanged() -> None:
    """build-and-register.yml derives the macro from playbook-id; no new input.

    Macro routing must add zero interface surface to the reusable workflow: the
    register invocation passes no --macro, and neither the workflow_call nor
    workflow_dispatch inputs gain a macro-related key.
    """
    import yaml

    workflow_path = (
        Path(__file__).resolve().parents[1] / ".github" / "workflows" / "build-and-register.yml"
    )
    text = workflow_path.read_text()
    assert "--macro" not in text

    workflow = yaml.safe_load(text)
    # `on:` parses to the YAML boolean True key.
    triggers = workflow[True]
    for trigger in ("workflow_call", "workflow_dispatch"):
        input_names = set(triggers[trigger].get("inputs", {}))
        assert not any("macro" in name for name in input_names), input_names


# ---------------------------------------------------------------------------
# Paged playbook list (METH-202)
# ---------------------------------------------------------------------------


def _filler_page(count: int = 100) -> list[dict[str, Any]]:
    return [
        {
            "playbook_id": f"playbook-filler-{i}",
            "title": f"other-router-{i}",
            "body": "other body\n",
            "macro": None,
            "access_type": "enterprise",
            "org_id": None,
        }
        for i in range(count)
    ]


def _paged_request(
    pages: dict[str | None, dict[str, Any]],
    calls: list[tuple[str, str, dict[str, str] | None]],
    content: str,
) -> Callable[..., dict[str, Any]]:
    """Fake ``_enterprise_request`` serving list pages keyed by the ``after`` cursor."""

    def fake_request(
        method: str,
        path: str,
        token: str,
        data: dict[str, Any] | None = None,
        *,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        calls.append((method, path, params))
        if method == "GET" and path == "/playbooks":
            cursor = params.get("after") if params else None
            assert params is None or set(params) == {"after"}
            return pages[cursor]
        if method == "POST" and path == "/playbooks":
            return {"playbook_id": "playbook-created"}
        if method == "PUT" and path.startswith("/playbooks/"):
            return {"playbook_id": path.rsplit("/", 1)[-1]}
        if method == "GET" and path.startswith("/playbooks/"):
            return {"playbook_id": path.rsplit("/", 1)[-1], "body": content}
        return {}

    return fake_request


def _run_registration(fake_request: Callable[..., dict[str, Any]]) -> int:
    rendered_file = _make_rendered_file("new body\n")
    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "test-slug", "--rendered-body", rendered_file],
        ):
            return reg.main()


def _writes(calls: list[tuple[str, str, dict[str, str] | None]]) -> list[tuple[str, str]]:
    return [(m, p) for m, p, _ in calls if m in {"POST", "PUT"}]


def test_registration_updates_a_playbook_listed_on_the_second_page() -> None:
    """METH-202 regression: a playbook past the first hundred is updated, not duplicated."""
    calls: list[tuple[str, str, dict[str, str] | None]] = []
    pages: dict[str | None, dict[str, Any]] = {
        None: {"items": _filler_page(), "has_next_page": True, "end_cursor": "c1"},
        "c1": {
            "items": [
                {
                    "playbook_id": "playbook-page-2",
                    "title": "test-slug",
                    "body": "old body\n",
                    "macro": None,
                    "access_type": "enterprise",
                    "org_id": None,
                }
            ],
            "has_next_page": False,
        },
    }

    result = _run_registration(_paged_request(pages, calls, "new body\n"))

    assert [(m, p) for m, p, _ in calls] == [
        ("GET", "/playbooks"),
        ("GET", "/playbooks"),
        ("PUT", "/playbooks/playbook-page-2"),
        ("GET", "/playbooks/playbook-page-2"),
    ]
    assert calls[0][2] is None
    assert calls[1][2] == {"after": "c1"}
    assert ("PUT", "/playbooks/playbook-page-2") in [(m, p) for m, p, _ in calls]
    assert not [c for c in calls if c[0] == "POST"]
    assert result == 0


def test_duplicate_line_without_updated_at_prints_question_mark(
    capsys: pytest.CaptureFixture[str],
) -> None:
    reg._print_duplicate_title_error(
        "test-slug", [{"playbook_id": "playbook-a"}, {"playbook_id": "playbook-b"}]
    )
    err = capsys.readouterr().err
    assert "  playbook-a  updated_at=?\n" in err
    assert "  playbook-b  updated_at=?\n" in err


def test_list_sends_after_cursor_as_query_param_on_later_pages() -> None:
    """The first request carries no params; the next carries ``after=<end_cursor>``."""
    responses = [
        _FakeResponse(
            {"items": [{"playbook_id": "p1"}], "has_next_page": True, "end_cursor": "c1"}
        ),
        _FakeResponse({"items": [{"playbook_id": "p2"}], "has_next_page": False}),
    ]
    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        side_effect=responses,
    ) as req:
        playbooks = reg.list_enterprise_playbooks("enterprise-token")

    assert [p["playbook_id"] for p in playbooks] == ["p1", "p2"]
    assert req.call_count == 2
    assert req.call_args_list[0].kwargs["params"] is None
    assert req.call_args_list[1].kwargs["params"] == {"after": "c1"}
    for call in req.call_args_list:
        assert call.args[:2] == ("GET", "https://api.devin.ai/v3/enterprise/playbooks")


def test_list_concatenates_three_pages_in_order() -> None:
    calls: list[tuple[str, str, dict[str, str] | None]] = []
    pages: dict[str | None, dict[str, Any]] = {
        None: {"items": [{"playbook_id": "a"}], "has_next_page": True, "end_cursor": "c1"},
        "c1": {"playbooks": [{"playbook_id": "b"}], "has_next_page": True, "end_cursor": "c2"},
        "c2": {"data": [{"playbook_id": "c"}], "has_next_page": False, "end_cursor": None},
    }
    with patch.object(reg, "_enterprise_request", side_effect=_paged_request(pages, calls, "")):
        playbooks = reg.list_enterprise_playbooks("t")

    assert [p["playbook_id"] for p in playbooks] == ["a", "b", "c"]
    assert [c[2] for c in calls] == [None, {"after": "c1"}, {"after": "c2"}]


def test_list_bare_list_response_is_one_complete_page() -> None:
    calls: list[str] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> Any:
        calls.append(path)
        return [{"playbook_id": "a"}, {"playbook_id": "b"}]

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        playbooks = reg.list_enterprise_playbooks("t")

    assert [p["playbook_id"] for p in playbooks] == ["a", "b"]
    assert calls == ["/playbooks"]


def test_list_mapping_without_has_next_page_is_one_complete_page() -> None:
    calls: list[str] = []

    def fake_request(
        method: str, path: str, token: str, data: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        calls.append(path)
        return {"items": [{"playbook_id": "a"}], "end_cursor": "c1"}

    with patch.object(reg, "_enterprise_request", side_effect=fake_request):
        playbooks = reg.list_enterprise_playbooks("t")

    assert [p["playbook_id"] for p in playbooks] == ["a"]
    assert calls == ["/playbooks"]


def _assert_incomplete_exit(
    pages: dict[str | None, dict[str, Any]],
    reason: str,
    n_pages: int,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[tuple[str, str, dict[str, str] | None]] = []
    with pytest.raises(SystemExit) as excinfo:
        _run_registration(_paged_request(pages, calls, "new body\n"))

    assert excinfo.value.code == 1
    assert _writes(calls) == []
    err = capsys.readouterr().err
    expected = (
        f"ERROR: Devin playbook list is incomplete after {n_pages} page(s): {reason}. "
        "Refusing to register — a truncated list creates a duplicate playbook."
    )
    assert [line for line in err.splitlines() if line.startswith("ERROR:")] == [expected]
    assert "Listed " not in err


@pytest.mark.parametrize("end_cursor", ["missing", None, ""])
def test_incomplete_list_without_end_cursor_refuses_to_register(
    end_cursor: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    first: dict[str, Any] = {"items": _filler_page(), "has_next_page": True}
    if end_cursor != "missing":
        first["end_cursor"] = end_cursor
    _assert_incomplete_exit({None: first}, "no end_cursor", 1, capsys)


def test_incomplete_list_when_cursor_does_not_advance_refuses_to_register(
    capsys: pytest.CaptureFixture[str],
) -> None:
    pages: dict[str | None, dict[str, Any]] = {
        None: {"items": _filler_page(), "has_next_page": True, "end_cursor": "c1"},
        "c1": {"items": _filler_page(1), "has_next_page": True, "end_cursor": "c1"},
    }
    _assert_incomplete_exit(pages, "cursor did not advance", 2, capsys)


def test_incomplete_list_at_page_limit_refuses_to_register(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert reg.MAX_PLAYBOOK_LIST_PAGES == 100
    pages: dict[str | None, dict[str, Any]] = {
        None: {"items": _filler_page(1), "has_next_page": True, "end_cursor": "c1"},
    }
    for i in range(1, reg.MAX_PLAYBOOK_LIST_PAGES + 1):
        pages[f"c{i}"] = {"items": [], "has_next_page": True, "end_cursor": f"c{i + 1}"}
    _assert_incomplete_exit(pages, "page limit 100 reached", 100, capsys)


def test_list_reading_exactly_the_page_limit_is_complete() -> None:
    calls: list[tuple[str, str, dict[str, str] | None]] = []
    pages: dict[str | None, dict[str, Any]] = {
        None: {"items": [], "has_next_page": True, "end_cursor": "c1"},
    }
    for i in range(1, reg.MAX_PLAYBOOK_LIST_PAGES):
        last = i == reg.MAX_PLAYBOOK_LIST_PAGES - 1
        pages[f"c{i}"] = {"items": [], "has_next_page": not last, "end_cursor": f"c{i + 1}"}
    with patch.object(reg, "_enterprise_request", side_effect=_paged_request(pages, calls, "")):
        assert reg.list_enterprise_playbooks("t") == []
    assert len(calls) == reg.MAX_PLAYBOOK_LIST_PAGES


def test_http_503_on_second_page_refuses_to_register(
    capsys: pytest.CaptureFixture[str],
) -> None:
    rendered_file = _make_rendered_file("new body\n")
    sent: list[tuple[str, dict[str, str] | None]] = []

    def fake_http(method: str, url: str, **kwargs: Any) -> _FakeResponse:
        sent.append((method, kwargs.get("params")))
        if method != "GET":
            return _FakeResponse({"playbook_id": "playbook-created"})
        if kwargs.get("params") is None:
            return _FakeResponse(
                {"items": _filler_page(), "has_next_page": True, "end_cursor": "c1"}
            )
        return _FakeResponse({}, status_code=503, text="service unavailable")

    with patch(
        "methodology_framework.register_playbook_with_devin.requests.request",
        side_effect=fake_http,
    ):
        with patch(
            "sys.argv",
            ["prog", "--playbook-id", "test-slug", "--rendered-body", rendered_file],
        ):
            with pytest.raises(SystemExit) as excinfo:
                reg.main()

    assert excinfo.value.code == 1
    assert sent == [("GET", None), ("GET", {"after": "c1"})]
    assert "GET /v3/enterprise/playbooks returned 503" in capsys.readouterr().err


def test_same_title_on_two_pages_is_a_duplicate(capsys: pytest.CaptureFixture[str]) -> None:
    def slug_item(playbook_id: str) -> dict[str, Any]:
        return {
            "playbook_id": playbook_id,
            "title": "test-slug",
            "body": "old body\n",
            "macro": None,
            "access_type": "enterprise",
            "org_id": None,
        }

    calls: list[tuple[str, str, dict[str, str] | None]] = []
    pages: dict[str | None, dict[str, Any]] = {
        None: {
            "items": [*_filler_page(99), slug_item("playbook-page-1")],
            "has_next_page": True,
            "end_cursor": "c1",
        },
        "c1": {"items": [slug_item("playbook-page-2")], "has_next_page": False},
    }

    result = _run_registration(_paged_request(pages, calls, "new body\n"))

    assert result == 1
    assert _writes(calls) == []
    err = capsys.readouterr().err
    assert "Multiple playbooks found with name 'test-slug'" in err
    assert "  playbook-page-1  updated_at=?" in err
    assert "  playbook-page-2  updated_at=?" in err


def _two_page_listing() -> dict[str | None, dict[str, Any]]:
    return {
        None: {"items": _filler_page(), "has_next_page": True, "end_cursor": "c1"},
        "c1": {"items": _filler_page(1), "has_next_page": False},
    }


def _assert_listed_line_precedes_found_line(err: str) -> None:
    lines = err.splitlines()
    listed = [i for i, line in enumerate(lines) if line.startswith("Listed ")]
    assert [lines[i] for i in listed] == ["Listed 101 playbook(s) across 2 page(s)."]
    assert lines[listed[0] + 1] == (
        "Found 101 playbook(s) visible to enterprise principal; "
        "101 enterprise-scoped after filtering."
    )


def test_registration_logs_page_count_before_found_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[tuple[str, str, dict[str, str] | None]] = []
    assert _run_registration(_paged_request(_two_page_listing(), calls, "new body\n")) == 0
    _assert_listed_line_precedes_found_line(capsys.readouterr().err)


def test_auth_smoke_logs_page_count_before_found_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[tuple[str, str, dict[str, str] | None]] = []
    fake = _paged_request(_two_page_listing(), calls, "")
    with patch.object(reg, "_enterprise_request", side_effect=fake):
        with patch("sys.argv", ["prog", "--auth-smoke", "--playbook-id", "auth-smoke"]):
            assert reg.main() == 0
    assert _writes(calls) == []
    _assert_listed_line_precedes_found_line(capsys.readouterr().err)
