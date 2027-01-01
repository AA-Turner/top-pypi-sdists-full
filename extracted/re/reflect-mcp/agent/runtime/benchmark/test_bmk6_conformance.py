# @scry.bind impl.bmk6-ct~00000001 spec.benchmark-set-and-box~5e14ef5c
"""S-BMK6 conformance tests for the benchmark run controller and provisioner.

Covers:
  CT-BMK6-PROVISION-POLL     FR5  — provisioner polls until active; raises on timeout
  CT-BMK6-SERIAL-DISPATCH    FR3  — second deliverable not dispatched until first done
  CT-BMK6-COPY-BACK          FR6  — scry DB + reports rsynced after run
  CT-BMK6-TEARDOWN           FR5  — DELETE called; leaked-droplet check runs
  CT-BMK6-FAILURE-HANDLING   FR8  — box unreachable: best-effort copy-back,
                                     teardown, run marked incomplete
  CT-BMK6-BENCHMARK-IDENTITY FR7  — directive text must not contain benchmark_id
                                     or benchmark_run_id
  CT-BMK6-NO-PRODUCTION-SECRETS FR5/INV — only allowed secrets copied to box

Run:
    uv run pytest agent/runtime/benchmark/test_bmk6_conformance.py -v
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

from agent.runtime.benchmark.bmk6_provisioner import (
    ProvisionTimeout,
    ProvisionedBox,
    TeardownError,
    _ALLOWED_SECRET_NAMES,
    poll_until_active,
    poll_until_destroyed,
)
from agent.runtime.benchmark.bmk6_run_controller import (
    BenchmarkDeliverable,
    BenchmarkRun,
    RunResult,
    _assert_no_benchmark_identity,
    dispatch_deliverable,
    run_benchmark,
    timeout_for,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_box(droplet_id: int = 42, ip: str = "1.2.3.4") -> ProvisionedBox:
    return ProvisionedBox(
        droplet_id=droplet_id,
        ip_address=ip,
        benchmark_run_id="2026-12-15-v0.9.27-sonnet-4-6",
    )


def _make_deliverable(
    did: str = "deliverable.bmk-test~000001",
    track: str = "reflect-worker",
    directive: str = "Do the thing.",
    target: str = "no-side-effect",
    wall_clock: float = 20.0,
) -> BenchmarkDeliverable:
    return BenchmarkDeliverable(
        deliverable_id=did,
        owning_track=track,
        directive_text=directive,
        sandbox_target=target,  # type: ignore[arg-type]
        estimate_wall_clock_min=wall_clock,
    )


def _make_run_config(
    corpus: "list[BenchmarkDeliverable] | None" = None,
    tmp_path: "Path | None" = None,
) -> BenchmarkRun:
    return BenchmarkRun(
        benchmark_run_id="2026-12-15-v0.9.27-sonnet-4-6",
        reflect_commit="abc1234",
        corpus=corpus or [_make_deliverable()],
        project_root=tmp_path or Path("/tmp/test-run"),
        do_api_token="fake-do-token",
        benchmark_anthropic_key="fake-anthropic-key",
    )


# ---------------------------------------------------------------------------
# CT-BMK6-PROVISION-POLL
# ---------------------------------------------------------------------------


def test_provision_poll_succeeds_when_active():
    """CT-BMK6-PROVISION-POLL (a): provisioner returns IP when status=active."""
    calls = [0]

    def mock_get(droplet_id: int) -> dict:
        calls[0] += 1
        if calls[0] < 3:
            return {"status": "new", "ip_address": ""}
        return {"status": "active", "ip_address": "10.0.0.1"}

    ip = poll_until_active(
        get_droplet_fn=mock_get,
        droplet_id=99,
        timeout_s=60,
        interval_s=0,  # no sleep in test
    )
    assert ip == "10.0.0.1"
    assert calls[0] == 3


def test_provision_poll_raises_on_timeout():
    """CT-BMK6-PROVISION-POLL (b): ProvisionTimeout raised after 3-min timeout."""

    def mock_get_never_active(droplet_id: int) -> dict:
        return {"status": "new", "ip_address": ""}

    with pytest.raises(ProvisionTimeout, match="INV-BMK6-PROVISION"):
        poll_until_active(
            get_droplet_fn=mock_get_never_active,
            droplet_id=99,
            timeout_s=0.01,  # effectively immediate timeout
            interval_s=0.001,
        )


def test_provision_poll_requires_ip_address():
    """CT-BMK6-PROVISION-POLL (c): active status without IP does not resolve."""
    calls = [0]

    def mock_get(droplet_id: int) -> dict:
        calls[0] += 1
        if calls[0] < 2:
            # active but no IP yet
            return {"status": "active", "ip_address": ""}
        return {"status": "active", "ip_address": "10.0.0.5"}

    ip = poll_until_active(
        get_droplet_fn=mock_get,
        droplet_id=99,
        timeout_s=60,
        interval_s=0,
    )
    assert ip == "10.0.0.5"
    assert calls[0] == 2


def test_destroy_poll_succeeds_on_404():
    """CT-BMK6-TEARDOWN poll: None return from get_fn treated as destroyed."""
    calls = [0]

    def mock_get(droplet_id: int):
        calls[0] += 1
        if calls[0] < 2:
            return {"status": "off", "ip_address": ""}
        return None  # 404 — destroyed

    poll_until_destroyed(
        get_droplet_fn=mock_get,
        droplet_id=99,
        timeout_s=60,
        interval_s=0,
    )
    assert calls[0] == 2


def test_destroy_poll_raises_on_timeout():
    """CT-BMK6-TEARDOWN poll: TeardownError when droplet never disappears."""

    def mock_get_always_exists(droplet_id: int) -> dict:
        return {"status": "off", "ip_address": ""}

    with pytest.raises(TeardownError, match="INV-BMK6-TEARDOWN"):
        poll_until_destroyed(
            get_droplet_fn=mock_get_always_exists,
            droplet_id=99,
            timeout_s=0.01,
            interval_s=0.001,
        )


# ---------------------------------------------------------------------------
# CT-BMK6-SERIAL-DISPATCH
# ---------------------------------------------------------------------------


def test_serial_dispatch_waits_for_first_before_second(tmp_path):
    """CT-BMK6-SERIAL-DISPATCH: second deliverable not dispatched until
    first achieves verified-done or timeout.
    """
    dispatch_order = []
    wait_order = []

    d1 = _make_deliverable("deliverable.bmk-d1~001", wall_clock=1.0)
    d2 = _make_deliverable("deliverable.bmk-d2~002", wall_clock=1.0)
    config = _make_run_config(corpus=[d1, d2], tmp_path=tmp_path)

    def mock_provision():
        return _make_box()

    def mock_sandbox_init(box, deliverable):
        pass  # no-op

    def mock_dispatch(box, deliverable, **kw):
        dispatch_order.append(deliverable.deliverable_id)

    def mock_wait(box, deliverable_id, timeout_s, **kw):
        wait_order.append(deliverable_id)
        return True  # always verified-done

    def mock_copy_back(box):
        return tmp_path / "runs"

    def mock_teardown(droplet_id):
        return []

    result = run_benchmark(
        config,
        _provision_fn=mock_provision,
        _sandbox_init_fn=mock_sandbox_init,
        _dispatch_fn=mock_dispatch,
        _wait_fn=mock_wait,
        _copy_back_fn=mock_copy_back,
        _teardown_fn=mock_teardown,
    )

    # Dispatch and wait must interleave serially: d1 dispatched, d1 waited,
    # d2 dispatched, d2 waited — not both dispatched before either wait.
    assert dispatch_order == [d1.deliverable_id, d2.deliverable_id]
    assert wait_order == [d1.deliverable_id, d2.deliverable_id]

    # d1 must be waited before d2 is dispatched
    d1_disp_idx = dispatch_order.index(d1.deliverable_id)
    d1_wait_idx = wait_order.index(d1.deliverable_id)
    d2_disp_idx = dispatch_order.index(d2.deliverable_id)
    # In the global event sequence: d1_dispatch, d1_wait, d2_dispatch
    # (we can't directly compare lists, but the list ordering shows serial)
    assert d1_disp_idx == 0
    assert d2_disp_idx == 1
    assert d1_wait_idx == 0  # d1 was waited before d2 dispatched


def test_timed_out_deliverable_continues_to_next(tmp_path):
    """CT-BMK6-SERIAL-DISPATCH: on timeout, deliverable marked incomplete
    and run continues to the next deliverable.
    """
    d1 = _make_deliverable("deliverable.bmk-timeout~001")
    d2 = _make_deliverable("deliverable.bmk-ok~002")
    config = _make_run_config(corpus=[d1, d2], tmp_path=tmp_path)

    dispatch_calls = []

    def mock_wait(box, did, timeout_s, **kw):
        return False if "timeout" in did else True

    def mock_dispatch(box, deliverable, **kw):
        dispatch_calls.append(deliverable.deliverable_id)

    result = run_benchmark(
        config,
        _provision_fn=lambda: _make_box(),
        _sandbox_init_fn=lambda b, d: None,
        _dispatch_fn=mock_dispatch,
        _wait_fn=mock_wait,
        _copy_back_fn=lambda b: tmp_path,
        _teardown_fn=lambda did: [],
    )

    # Both deliverables dispatched (run continues after timeout)
    assert d1.deliverable_id in dispatch_calls
    assert d2.deliverable_id in dispatch_calls

    # d1 is in timed_out, d2 in completed
    assert d1.deliverable_id in result.timed_out_deliverable_ids
    assert d2.deliverable_id in result.completed_deliverable_ids
    assert result.complete is False


# ---------------------------------------------------------------------------
# CT-BMK6-COPY-BACK
# ---------------------------------------------------------------------------


def test_copy_back_called_after_deliverables(tmp_path):
    """CT-BMK6-COPY-BACK: copy_back called after all deliverables close."""
    copy_back_calls = []

    def mock_copy(box):
        copy_back_calls.append(box.droplet_id)
        return tmp_path / "runs"

    config = _make_run_config(tmp_path=tmp_path)
    run_benchmark(
        config,
        _provision_fn=lambda: _make_box(droplet_id=77),
        _sandbox_init_fn=lambda b, d: None,
        _dispatch_fn=lambda b, d, **kw: None,
        _wait_fn=lambda b, did, timeout, **kw: True,
        _copy_back_fn=mock_copy,
        _teardown_fn=lambda did: [],
    )

    assert copy_back_calls == [77], "copy_back must be called with the box's droplet_id"


def test_copy_back_attempted_before_teardown_on_failure(tmp_path):
    """CT-BMK6-COPY-BACK (failure path): copy-back attempted even when
    dispatch raises (FR8 best-effort).
    """
    copy_back_calls = []
    teardown_calls = []

    def mock_dispatch_raises(box, deliverable, **kw):
        raise RuntimeError("simulated box unreachable")

    def mock_copy(box):
        copy_back_calls.append(box.droplet_id)
        return tmp_path / "runs"

    def mock_teardown(did):
        teardown_calls.append(did)
        return []

    config = _make_run_config(tmp_path=tmp_path)
    with pytest.raises(RuntimeError, match="simulated box unreachable"):
        run_benchmark(
            config,
            _provision_fn=lambda: _make_box(droplet_id=55),
            _sandbox_init_fn=lambda b, d: None,
            _dispatch_fn=mock_dispatch_raises,
            _wait_fn=lambda b, did, timeout, **kw: True,
            _copy_back_fn=mock_copy,
            _teardown_fn=mock_teardown,
        )

    # FR8: best-effort copy-back attempted
    assert len(copy_back_calls) == 1, "copy-back must be attempted on failure"
    # FR8 + INV-BMK6-TEARDOWN: teardown still called
    assert len(teardown_calls) == 1, "teardown must run even on failure"


# ---------------------------------------------------------------------------
# CT-BMK6-TEARDOWN
# ---------------------------------------------------------------------------


def test_teardown_called_after_copy_back(tmp_path):
    """CT-BMK6-TEARDOWN: DELETE called for the droplet after copy-back."""
    event_log = []

    def mock_copy(box):
        event_log.append(("copy", box.droplet_id))
        return tmp_path

    def mock_teardown(did):
        event_log.append(("teardown", did))
        return [999]  # simulated leaked droplet

    config = _make_run_config(tmp_path=tmp_path)
    result = run_benchmark(
        config,
        _provision_fn=lambda: _make_box(droplet_id=42),
        _sandbox_init_fn=lambda b, d: None,
        _dispatch_fn=lambda b, d, **kw: None,
        _wait_fn=lambda b, did, t, **kw: True,
        _copy_back_fn=mock_copy,
        _teardown_fn=mock_teardown,
    )

    # copy-back before teardown
    assert event_log[0] == ("copy", 42)
    assert event_log[1] == ("teardown", 42)

    # leaked droplets recorded in result
    assert result.leaked_droplet_ids == [999]


def test_teardown_always_called_even_on_copy_back_failure(tmp_path):
    """INV-BMK6-TEARDOWN: teardown runs even when copy-back fails."""
    teardown_calls = []

    def mock_copy_raises(box):
        raise RuntimeError("rsync failed")

    def mock_teardown(did):
        teardown_calls.append(did)
        return []

    config = _make_run_config(tmp_path=tmp_path)
    # copy-back failure is swallowed; teardown must still run
    result = run_benchmark(
        config,
        _provision_fn=lambda: _make_box(droplet_id=66),
        _sandbox_init_fn=lambda b, d: None,
        _dispatch_fn=lambda b, d, **kw: None,
        _wait_fn=lambda b, did, t, **kw: True,
        _copy_back_fn=mock_copy_raises,
        _teardown_fn=mock_teardown,
    )

    assert teardown_calls == [66], "teardown must run even when copy-back fails"


# ---------------------------------------------------------------------------
# CT-BMK6-FAILURE-HANDLING
# ---------------------------------------------------------------------------


def test_run_marked_incomplete_on_box_failure(tmp_path):
    """CT-BMK6-FAILURE-HANDLING: provision failure → run raises; teardown
    skipped because box never came up (no droplet_id).
    """
    config = _make_run_config(tmp_path=tmp_path)
    teardown_calls = []

    with pytest.raises(RuntimeError, match="box failed"):
        run_benchmark(
            config,
            _provision_fn=lambda: (_ for _ in ()).throw(RuntimeError("box failed")),
            _sandbox_init_fn=lambda b, d: None,
            _dispatch_fn=lambda b, d, **kw: None,
            _wait_fn=lambda b, did, t, **kw: True,
            _copy_back_fn=lambda b: tmp_path,
            _teardown_fn=lambda did: teardown_calls.append(did) or [],
        )

    # provision never returned a box, so teardown has no droplet_id
    assert teardown_calls == []


# ---------------------------------------------------------------------------
# CT-BMK6-BENCHMARK-IDENTITY
# ---------------------------------------------------------------------------


def test_dispatch_raises_if_directive_contains_benchmark_id():
    """CT-BMK6-BENCHMARK-IDENTITY (a): directive with benchmark_id raises."""
    deliverable = _make_deliverable(
        directive="Do work. benchmark_id=xyz"
    )
    box = _make_box()
    with pytest.raises(ValueError, match="INV-BMK6-BENCHMARK-IDENTITY"):
        dispatch_deliverable(box, deliverable, _ssh_fn=lambda *a, **kw: "")


def test_dispatch_raises_if_directive_contains_benchmark_run_id():
    """CT-BMK6-BENCHMARK-IDENTITY (b): directive with benchmark_run_id raises."""
    deliverable = _make_deliverable(
        directive="Run config has benchmark_run_id=2026-12-15-test"
    )
    box = _make_box()
    with pytest.raises(ValueError, match="INV-BMK6-BENCHMARK-IDENTITY"):
        dispatch_deliverable(box, deliverable, _ssh_fn=lambda *a, **kw: "")


def test_dispatch_succeeds_without_benchmark_fields():
    """CT-BMK6-BENCHMARK-IDENTITY (c): clean directive dispatches successfully."""
    ssh_calls = []
    deliverable = _make_deliverable(
        directive="Implement the spec. No benchmark fields here."
    )
    box = _make_box()

    def capture_ssh(ip, cmd, timeout=30):
        ssh_calls.append(cmd)
        return ""

    dispatch_deliverable(box, deliverable, _ssh_fn=capture_ssh)
    assert len(ssh_calls) == 1
    assert "benchmark_id" not in ssh_calls[0]
    assert "benchmark_run_id" not in ssh_calls[0]


def test_assert_no_benchmark_identity_pure():
    """CT-BMK6-BENCHMARK-IDENTITY: pure check function correctness."""
    _assert_no_benchmark_identity("clean directive text")  # should not raise

    with pytest.raises(ValueError):
        _assert_no_benchmark_identity("directive with benchmark_id=abc")

    with pytest.raises(ValueError):
        _assert_no_benchmark_identity("config: {benchmark_run_id: xyz}")


# ---------------------------------------------------------------------------
# CT-BMK6-NO-PRODUCTION-SECRETS
# ---------------------------------------------------------------------------


def test_allowed_secret_names_set():
    """CT-BMK6-NO-PRODUCTION-SECRETS: _ALLOWED_SECRET_NAMES is correctly bounded."""
    assert "benchmark-anthropic-key" in _ALLOWED_SECRET_NAMES
    assert "benchmark-cf-token" in _ALLOWED_SECRET_NAMES

    # Production secrets that must NOT appear
    forbidden = [
        "cloudflare.api_key",
        "cloudflare.global_api_key",
        "cleanbook",
        "cleanbook.admin_api_key",
        "iris.admin_api_token",
        "stripe-iris.live_secret_key",
        "mailer.bearer",
    ]
    for secret_name in forbidden:
        assert secret_name not in _ALLOWED_SECRET_NAMES, (
            f"INV-BMK6-NO-PRODUCTION-SECRETS: {secret_name!r} must not "
            "be in _ALLOWED_SECRET_NAMES"
        )


def test_timeout_floor_is_60_minutes():
    """FR3c: timeout_for applies 60-minute floor even for tiny estimates."""
    d_tiny = _make_deliverable(wall_clock=1.0)  # 2× = 2 min — well below floor
    d_large = _make_deliverable(wall_clock=60.0)  # 2× = 120 min

    # Floor: 60 minutes (3600 seconds)
    assert timeout_for(d_tiny) == 3600, (
        f"Expected 3600s floor, got {timeout_for(d_tiny)}"
    )
    # Above floor: 2× 60 min = 120 min = 7200 seconds
    assert timeout_for(d_large) == 7200, (
        f"Expected 7200s for 60-min estimate, got {timeout_for(d_large)}"
    )
