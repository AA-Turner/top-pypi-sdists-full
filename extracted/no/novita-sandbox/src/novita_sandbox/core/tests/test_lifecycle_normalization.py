import pytest

from novita_sandbox.core.sandbox.sandbox_api import normalize_lifecycle


def test_defaults_to_long_running():
    assert normalize_lifecycle(None, None, None, None) == {
        "longRunning": True,
        "onTimeout": "kill",
        "autoResume": False,
    }


def test_matching_new_and_old_timeouts_are_accepted():
    assert normalize_lifecycle(
        {"timeout": 60, "on_timeout": "pause"}, 60, None, None
    ) == {
        "timeout": 60,
        "longRunning": False,
        "onTimeout": "pause",
        "autoResume": False,
    }


def test_false_long_running_requires_timeout():
    with pytest.raises(ValueError, match="timeout"):
        normalize_lifecycle({"long_running": False}, None, None, None)


def test_new_mode_takes_precedence_over_metadata():
    assert normalize_lifecycle(
        {"long_running": True}, 60, {"long_running": "false"}, None
    ) == {"longRunning": True, "onTimeout": "kill", "autoResume": False}
    assert normalize_lifecycle(
        {"long_running": False}, 60, {"long_running": "true"}, None
    ) == {"timeout": 60, "longRunning": False, "onTimeout": "kill", "autoResume": False}


def test_differing_ordinary_timeouts_are_rejected():
    with pytest.raises(ValueError, match="timeout"):
        normalize_lifecycle({"long_running": False, "timeout": 180}, 600, None, None)


@pytest.mark.parametrize("idle", [0, 60])
def test_matching_old_and_new_idle_values_are_accepted(idle):
    assert normalize_lifecycle(
        {"idle_timeout": idle}, None, {"idle_timeout": f"{idle:03d}"}, None
    ) == {
        "longRunning": True,
        "onTimeout": "pause" if idle else "kill",
        "autoResume": bool(idle),
        "idleTimeout": idle,
    }


def test_idle_timeout_is_allowed_on_ordinary_sandboxes():
    assert normalize_lifecycle(
        {"idle_timeout": 60},
        600,
        {"long_running": "false", "idle_timeout": "60"},
        None,
    ) == {
        "timeout": 600,
        "longRunning": False,
        "onTimeout": "pause",
        "autoResume": True,
        "idleTimeout": 60,
    }


def test_legacy_idle_timeout_is_allowed_on_ordinary_sandboxes():
    assert normalize_lifecycle(
        None, 600, {"long_running": "false", "idle_timeout": "60"}, None
    ) == {
        "timeout": 600,
        "longRunning": False,
        "onTimeout": "pause",
        "autoResume": True,
        "idleTimeout": 60,
    }


@pytest.mark.parametrize("key", ["long_running", "auto_resume"])
@pytest.mark.parametrize("value", ["false", "true", 0, 1])
def test_new_boolean_fields_reject_non_booleans(key, value):
    with pytest.raises(ValueError, match="boolean"):
        normalize_lifecycle({key: value, "on_timeout": "pause"}, None, None, None)


@pytest.mark.parametrize("value", [True, False])
def test_matching_auto_resume_is_still_rejected(value):
    with pytest.raises(ValueError, match="auto_resume"):
        normalize_lifecycle(
            {"auto_resume": value, "on_timeout": "pause"},
            None,
            {"auto_resume": str(value).lower()},
            None,
        )


def test_auto_resume_without_idle_or_pause_is_rejected():
    with pytest.raises(ValueError, match="on_timeout"):
        normalize_lifecycle({"auto_resume": True}, None, None, None)


def test_idle_allows_explicit_kill_without_auto_resume():
    assert normalize_lifecycle(
        {"idle_timeout": 60, "on_timeout": "kill"}, None, None, None
    ) == {
        "longRunning": True,
        "onTimeout": "kill",
        "autoResume": False,
        "idleTimeout": 60,
    }


def test_idle_rejects_kill_with_auto_resume():
    with pytest.raises(ValueError, match="on_timeout"):
        normalize_lifecycle(
            {"idle_timeout": 60, "on_timeout": "kill", "auto_resume": True},
            None,
            None,
            None,
        )


def test_idle_allows_explicit_auto_resume_with_default_pause():
    assert normalize_lifecycle(
        {"idle_timeout": 60, "auto_resume": True}, None, None, None
    ) == {
        "longRunning": True,
        "onTimeout": "pause",
        "autoResume": True,
        "idleTimeout": 60,
    }


def test_idle_keeps_auto_resume_off_when_explicitly_disabled():
    assert normalize_lifecycle(
        {"idle_timeout": 60, "auto_resume": False}, None, None, None
    ) == {
        "longRunning": True,
        "onTimeout": "pause",
        "autoResume": False,
        "idleTimeout": 60,
    }


def test_idle_with_explicit_legacy_auto_pause_false_keeps_kill():
    assert normalize_lifecycle({"idle_timeout": 60}, None, None, False) == {
        "longRunning": True,
        "onTimeout": "kill",
        "autoResume": False,
        "idleTimeout": 60,
    }


def test_idle_with_explicit_legacy_auto_pause_true_uses_pause():
    assert normalize_lifecycle({"idle_timeout": 60}, None, None, True) == {
        "longRunning": True,
        "onTimeout": "pause",
        "autoResume": True,
        "idleTimeout": 60,
    }


def test_explicit_on_timeout_wins_over_legacy_auto_pause_false():
    assert normalize_lifecycle(
        {"idle_timeout": 60, "on_timeout": "pause"}, None, None, False
    ) == {
        "longRunning": True,
        "onTimeout": "pause",
        "autoResume": True,
        "idleTimeout": 60,
    }


def test_pause_without_idle_keeps_auto_resume_off():
    assert normalize_lifecycle({"on_timeout": "pause"}, None, None, None) == {
        "longRunning": True,
        "onTimeout": "pause",
        "autoResume": False,
    }


@pytest.mark.parametrize("listed", [False, True])
def test_info_reads_long_running_independently_of_end_at(listed):
    from novita_sandbox.core.api.client.models import ListedSandbox, SandboxDetail
    from novita_sandbox.core.sandbox.sandbox_api import SandboxInfo

    model = ListedSandbox if listed else SandboxDetail
    detail = model.from_dict(
        {
            "clientID": "",
            "cpuCount": 2,
            "diskSizeMB": 1024,
            "endAt": "2026-11-06T11:00:00Z",
            "envdVersion": "0.5.7",
            "memoryMB": 512,
            "sandboxID": "sandbox-id",
            "startedAt": "2026-11-06T10:00:00Z",
            "state": "running",
            "templateID": "base",
            "lastActiveAt": "2026-11-06T10:01:00Z",
            "lifecycle": {
                "longRunning": True,
                "onTimeout": "pause",
                "autoResume": True,
                "idleTimeout": 60,
            },
        }
    )
    info = (
        SandboxInfo._from_listed_sandbox(detail)
        if listed
        else SandboxInfo._from_sandbox_detail(detail)
    )
    assert info.end_at.isoformat() == "2026-11-06T11:00:00+00:00"
    assert info.last_active_at is not None
    assert info.lifecycle["long_running"] is True
    assert info.lifecycle["idle_timeout"] == 60


def test_maps_legacy_idle_and_auto_resume():
    assert normalize_lifecycle(
        None, None, {"idle_timeout": "60", "auto_resume": "true"}, True
    ) == {
        "longRunning": True,
        "onTimeout": "pause",
        "autoResume": True,
        "idleTimeout": 60,
    }


def test_duplicate_idle_timeout_rejected():
    with pytest.raises(ValueError, match="idle_timeout"):
        normalize_lifecycle({"idle_timeout": 30}, None, {"idle_timeout": "60"}, None)


def test_zero_timeout_rejected():
    with pytest.raises(ValueError, match="timeout"):
        normalize_lifecycle({"timeout": 0}, None, None, None)


def test_set_timeout_rejects_long_running_without_post(monkeypatch):
    from types import SimpleNamespace
    from novita_sandbox.core.sandbox_sync.sandbox_api import SandboxApi

    monkeypatch.setattr(
        SandboxApi,
        "_cls_get_info",
        lambda *args, **kwargs: SimpleNamespace(lifecycle={"long_running": True}),
    )
    with pytest.raises(Exception, match="long-running"):
        SandboxApi._cls_set_timeout(
            "sandbox-id", 60, api_key="test-key", domain="us-phx-1.sandbox.novita.ai"
        )


@pytest.mark.parametrize("activity", [{}, {"lastActiveAt": None}])
def test_detail_preserves_optional_activity_on_roundtrip(activity):
    from novita_sandbox.core.api.client.models import SandboxDetail

    detail = SandboxDetail.from_dict(
        {
            "clientID": "",
            "cpuCount": 2,
            "diskSizeMB": 1024,
            "envdVersion": "0.5.7",
            "memoryMB": 512,
            "sandboxID": "sandbox-id",
            "state": "running",
            "templateID": "base",
            "startedAt": "2026-11-06T10:00:00Z",
            "endAt": "2026-11-06T11:00:00Z",
            **activity,
        }
    )
    payload = detail.to_dict()
    if activity:
        assert payload["lastActiveAt"] is None
    else:
        assert "lastActiveAt" not in payload


@pytest.mark.asyncio
async def test_async_set_timeout_rejects_long_running_without_post(monkeypatch):
    from types import SimpleNamespace
    from novita_sandbox.core.sandbox_async.sandbox_api import SandboxApi

    async def get_info(*args, **kwargs):
        return SimpleNamespace(lifecycle={"long_running": True})

    monkeypatch.setattr(SandboxApi, "_cls_get_info", get_info)
    with pytest.raises(Exception, match="long-running"):
        await SandboxApi._cls_set_timeout(
            "sandbox-id", 60, api_key="test-key", domain="us-phx-1.sandbox.novita.ai"
        )
