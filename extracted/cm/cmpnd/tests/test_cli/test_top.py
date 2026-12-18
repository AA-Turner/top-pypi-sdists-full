"""Unit tests for top-level Docker-style CLI shortcuts."""

from __future__ import annotations

import argparse
import io
import warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import httpx
import pytest

from cmpnd import authored
from cmpnd.cli.api_client import ApiClient, CliError
from cmpnd.cli.commands import top

PROGRAM_ID = "p_0123456789Ab"
PROGRAM_NAME = "capital-qa"


@pytest.fixture(autouse=True)
def _no_ambient_program_id(monkeypatch):
    # A developer's own CMPND_PROGRAM_ID must not stand in for a flag a test omits.
    monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)


def _stdin(text: str) -> SimpleNamespace:
    """A stdin whose `.buffer.read()` answers, which is what a staging verb reads."""
    return SimpleNamespace(buffer=io.BytesIO(text.encode()), read=lambda: text)


def _fake_client(get_returns=None, post_returns=None):
    c = mock.create_autospec(ApiClient, instance=True)
    c._endpoint = "http://localhost:3000"
    c._api_key = "ct_test_key"
    if get_returns is not None:
        c.get.return_value = get_returns
    if post_returns is not None:
        c.post.return_value = post_returns
        c.post_response.return_value = httpx.Response(
            200, json={"deployment_run_id": "dr_RUNIDENTITY1", "output": post_returns}
        )
    return c


def _now_iso(seconds_ago: int = 0) -> str:
    dt = datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)
    return dt.isoformat()


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


class TestShortId:
    def test_strips_dashes_and_truncates(self):
        assert top._short_id("abc12300-0000-0000-0000-000000000001") == "abc123000000"

    def test_a_d_id_shows_whole(self):
        """A d_ id is short already, and any cut of it names no deployment."""
        assert top._short_id("d_h2NLbDmoX3TD") == "d_h2NLbDmoX3TD"

    def test_empty(self):
        assert top._short_id("") == ""


class TestAge:
    def test_seconds(self):
        assert top._age(_now_iso(5)).endswith("s")

    def test_minutes(self):
        assert top._age(_now_iso(120)).endswith("m")

    def test_none(self):
        assert top._age(None) == "—"


class TestResolveId:
    def test_full_uuid_passthrough(self):
        c = _fake_client()
        out = top._resolve_id(c, "abc12300-0000-0000-0000-000000000001")
        assert out == "abc12300-0000-0000-0000-000000000001"
        c.get.assert_not_called()

    def test_unique_prefix(self):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {"deployment_id": "abc123-aaa", "status": "ready"},
                    {"deployment_id": "def456-bbb", "status": "ready"},
                ]
            }
        )
        assert top._resolve_id(c, "abc") == "abc123-aaa"

    def test_no_match_raises(self):
        c = _fake_client(get_returns={"deployments": []})
        with pytest.raises(CliError):
            top._resolve_id(c, "zzz")

    def test_ambiguous_prefix_raises(self):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {"deployment_id": "abc1-aaa", "status": "ready"},
                    {"deployment_id": "abc2-bbb", "status": "ready"},
                ]
            }
        )
        with pytest.raises(CliError):
            top._resolve_id(c, "abc")

    def test_follows_next_cursor_until_the_last_page(self):
        # An org with more deployments than one page would miss any prefix
        # outside the first page without follow-up reads. next_cursor drives
        # the loop.
        c = _fake_client()
        c.get.side_effect = [
            {
                "deployments": [{"deployment_id": "zzz999-aaa", "status": "ready"}],
                "has_more": True,
                "next_cursor": "after-zzz",
            },
            {
                "deployments": [{"deployment_id": "abc123-target", "status": "ready"}],
                "has_more": False,
                "next_cursor": None,
            },
        ]
        assert top._resolve_id(c, "abc123") == "abc123-target"
        assert [call[1]["params"] for call in c.get.call_args_list] == [
            {"per_page": "200"},
            {"per_page": "200", "cursor": "after-zzz"},
        ]


# --------------------------------------------------------------------------
# ps
# --------------------------------------------------------------------------


class TestPs:
    @pytest.mark.parametrize(
        ("page", "params"),
        [
            ({"offset": 0, "cursor": "2026-12-14T16:46:00Z~d_1"}, {"cursor": "2026-12-14T16:46:00Z~d_1"}),
            ({"offset": 40, "cursor": None}, {"page": "3"}),
        ],
    )
    def test_the_request_names_its_page(self, page, params):
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"deployments": []})

        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            client = ApiClient(api_key="k", endpoint="http://serve.test")
            top.cmd_ps(client, argparse.Namespace(status=None, limit=20, json=True, **page))
        assert [(r.method, r.url.path) for r in sent] == [("GET", "/api/v1/deployments")]
        assert dict(sent[0].url.params) == {"per_page": "20", **params}

    def test_program_filters_the_table(self, capsys):
        c = _fake_client(get_returns={"deployments": []})
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False, program="trend-spotter"))
        assert c.get.call_args[1]["params"]["program_name"] == "trend-spotter"

    def test_empty_list(self, capsys):
        c = _fake_client(get_returns={"deployments": []})
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False))
        out = capsys.readouterr().out
        assert "no deployments" in out

    def test_table_render(self, capsys):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {
                        "deployment_id": "abc12300-0000-0000-0000-000000000001",
                        "status": "ready",
                        "litellm_model": "groq/x",
                        "program_signature_hash": 123,
                        "created_at": _now_iso(60),
                    },
                    {
                        "deployment_id": "def45600-0000-0000-0000-000000000002",
                        "status": "parsing",
                        "litellm_model": None,
                        "program_signature_hash": 456,
                        "created_at": _now_iso(5),
                    },
                ]
            }
        )
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False))
        out = capsys.readouterr().out
        assert "DEPLOYMENT" in out and "STATUS" in out
        assert "abc123000000" in out
        assert "def456000000" in out
        assert "ready" in out
        assert "parsing" in out

    def test_renders_program_name_when_present(self, capsys):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {
                        "deployment_id": "abc12300-0000-0000-0000-000000000001",
                        "status": "ready",
                        "litellm_model": "groq/x",
                        "program_name": "RAGModule",
                        "program_signature_hash": 123,
                        "created_at": _now_iso(60),
                    },
                ]
            }
        )
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False))
        out = capsys.readouterr().out
        assert "PROGRAM" in out and "PROGRAM HASH" not in out
        assert "RAGModule" in out
        # Hash should NOT appear in the table when a name is available — the
        # whole point of the rename is to stop showing decimal int64s.
        assert "123" not in out.split("RAGModule")[1].split("\n")[0]

    def test_shows_a_dash_and_no_hash_when_no_name(self, capsys):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {
                        "deployment_id": "abc12300-0000-0000-0000-000000000001",
                        "status": "ready",
                        "litellm_model": "groq/x",
                        "program_signature_hash": "9150d0b2c4a5f670",
                        "created_at": _now_iso(60),
                    },
                ]
            }
        )
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False))
        row = capsys.readouterr().out.splitlines()[1]
        # A signature hash is no program handle, so the CLI never shows one.
        assert "—" in row
        assert "#" not in row and "9150d0b2" not in row

    def test_shows_the_program_id_when_no_name(self, capsys):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {
                        "deployment_id": "abc12300-0000-0000-0000-000000000001",
                        "status": "ready",
                        "program_id": PROGRAM_ID,
                        "program_signature_hash": "9150d0b2c4a5f670",
                        "created_at": _now_iso(60),
                    },
                ]
            }
        )
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False))
        row = capsys.readouterr().out.splitlines()[1]
        assert PROGRAM_ID in row
        assert "9150d0b2" not in row

    def test_a_name_wins_over_the_program_id(self, capsys):
        c = _fake_client(
            get_returns={
                "deployments": [
                    {
                        "deployment_id": "abc12300-0000-0000-0000-000000000001",
                        "status": "ready",
                        "program_name": PROGRAM_NAME,
                        "program_id": PROGRAM_ID,
                        "created_at": _now_iso(60),
                    },
                ]
            }
        )
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=False))
        row = capsys.readouterr().out.splitlines()[1]
        assert PROGRAM_NAME in row and PROGRAM_ID not in row

    def test_trace_table_shows_a_dash_and_no_hash_when_no_name(self):
        table = top.render_traces_table(
            [{"trace_id": "abc12300-0000-0000-0000-000000000001", "status": "ok", "program_signature_hash": "-12345"}]
        )
        row = table.splitlines()[1]
        assert "—" in row
        assert "#" not in row and "cfc7" not in row

    def test_status_filter_passes_through(self):
        c = _fake_client(get_returns={"deployments": []})
        top.cmd_ps(c, argparse.Namespace(status="ready", limit=10, offset=0, json=False))
        params = c.get.call_args[1]["params"]
        assert params["status"] == "ready"
        assert params["per_page"] == "10"

    def test_offset_advances_page(self):
        c = _fake_client(get_returns={"deployments": []})
        top.cmd_ps(c, argparse.Namespace(status=None, limit=10, offset=20, json=False))
        params = c.get.call_args[1]["params"]
        assert params == {"page": "3", "per_page": "10"}

    def test_json_mode(self, capsys):
        payload = {"deployments": [], "total": 0}
        c = _fake_client(get_returns=payload)
        top.cmd_ps(c, argparse.Namespace(status=None, limit=50, offset=0, json=True))
        out = capsys.readouterr().out
        assert '"total": 0' in out


# --------------------------------------------------------------------------
# status
# --------------------------------------------------------------------------


class TestStatus:
    def _ns(self, **kw):
        defaults = {"id": "abc12300-0000-0000-0000-000000000001", "follow": False, "timeout": 600, "json": False}
        defaults.update(kw)
        return argparse.Namespace(**defaults)

    def test_ready_renders_invoke_hint(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "ready",
                "litellm_model": "groq/x",
                "program_signature_hash": 123,
                "created_at": _now_iso(180),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "ready" in out
        assert "cmpnd run" in out
        assert "OpenAPI" in out

    def test_shows_no_program_hash(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "ready",
                "program_signature_hash": "9150d0b2c4a5f670",
                "created_at": _now_iso(180),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Program hash" not in out
        assert "9150d0b2" not in out

    def test_shows_the_program_id(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "ready",
                "program_id": PROGRAM_ID,
                "created_at": _now_iso(180),
            }
        )
        top.cmd_status(c, self._ns())
        assert f"Program id:    {PROGRAM_ID}" in capsys.readouterr().out

    def test_parsing_warns_about_silent_failure(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "parsing",
                "created_at": _now_iso(20),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Parser is running" in out

    def test_failed_without_reason_falls_back_to_inspect(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "failed",
                "created_at": _now_iso(30),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Failed" in out
        assert "cmpnd inspect" in out

    def test_failed_with_reason_surfaces_it(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "failed",
                "failure_reason": "ImportError: foo",
                "failure_phase": "signature_extraction",
                "created_at": _now_iso(30),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "ImportError: foo" in out
        assert "signature_extraction" in out

    def test_optimizing_renders_iteration_budget_best_score(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "optimizing",
                "created_at": _now_iso(60),
                "last_progress": {"iteration": 14, "total_evals": 42, "budget": 100, "best_score": 0.82},
                "last_status_polled_at": _now_iso(14),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Optimizing" in out
        assert "iteration 14" in out
        assert "budget 100" in out
        assert "best_score=0.82" in out
        # Polled-Xs-ago hint lets users tell a stale read from a stuck one.
        assert "polled" in out

    def test_optimizing_without_progress_shows_awaiting(self, capsys):
        # Rails has accepted the optimizing status but no progress.json
        # checkpoint has landed yet. Better to say so than to print empty
        # zeroes that look like stalled progress.
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "optimizing",
                "created_at": _now_iso(60),
            }
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Optimizing" in out
        assert "Awaiting" in out

    _DID = "abc12300-0000-0000-0000-000000000001"

    def _answers(self, deployment: dict[str, Any], worker: dict[str, Any] | Exception):
        """A client whose deployment read answers deployment and whose worker read answers worker."""

        def get(path: str, *args: Any, **kwargs: Any) -> dict[str, Any]:
            if path == f"/api/v1/deployments/{self._DID}/status":
                if isinstance(worker, Exception):
                    raise worker
                return worker
            assert path == f"/api/v1/deployments/{self._DID}", path
            return deployment

        c = _fake_client()
        c.get.side_effect = get
        return c

    def test_shows_the_workers_state_and_a_failed_parse_phase(self, capsys):
        c = self._answers(
            {"deployment_id": self._DID, "status": "parsing", "created_at": _now_iso(20)},
            {
                "deployment_id": self._DID,
                "held": True,
                "status": "failed",
                "phase": "signature_extraction",
                "error": "ImportError: foo",
            },
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Worker:        failed (phase: signature_extraction)" in out
        assert "Worker error:  ImportError: foo" in out

    def test_says_when_no_worker_holds_the_program(self, capsys):
        c = self._answers(
            {"deployment_id": self._DID, "status": "pending", "created_at": _now_iso(5)},
            {"deployment_id": self._DID, "held": False},
        )
        top.cmd_status(c, self._ns())
        assert "Worker:        holds no copy of the program" in capsys.readouterr().out

    def test_a_worker_that_does_not_answer_leaves_the_record(self, capsys):
        c = self._answers(
            {"deployment_id": self._DID, "status": "ready", "created_at": _now_iso(60)},
            CliError("the worker did not answer", status_code=502),
        )
        top.cmd_status(c, self._ns())
        out = capsys.readouterr().out
        assert "Worker:        did not answer" in out
        assert "Ready to invoke" in out

    def test_json_carries_the_workers_answer(self, capsys):
        worker = {"deployment_id": self._DID, "held": True, "status": "ready", "lm": {"model": "groq/x"}}
        c = self._answers({"deployment_id": self._DID, "status": "ready", "created_at": _now_iso(60)}, worker)
        top.cmd_status(c, self._ns(json=True))
        import json as _json

        assert _json.loads(capsys.readouterr().out)["worker"] == worker

    def test_follow_loop_honors_timeout(self, capsys, monkeypatch):
        # Without an upper bound, a stuck-in-parsing deployment would spin
        # forever — Ctrl+C is a poor UX contract. With --timeout=0 the
        # loop must exit after the first non-terminal poll and tell the
        # user how to re-check manually.
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "parsing",
                "created_at": _now_iso(5),
            }
        )
        monkeypatch.setattr(top.time, "sleep", lambda _s: None)
        top.cmd_status(c, self._ns(follow=True, timeout=0))
        out = capsys.readouterr().out
        assert "timed out" in out
        assert "cmpnd status" in out


class TestInspect:
    _ID = "abc12300-0000-0000-0000-000000000001"

    def test_source_without_a_path_prints_the_program_member(self, capsysbinary):
        client = _fake_client()
        client.get.return_value = {"program": "pkg/program.py", "members": ["manifest.json", "pkg/program.py"]}
        client.get_bytes.return_value = b"program = build_program()\n"

        top.cmd_inspect(client, argparse.Namespace(id=self._ID, source=""))

        assert capsysbinary.readouterr().out == b"program = build_program()\n"
        client.get_bytes.assert_called_once_with(
            f"/api/v1/deployments/{self._ID}/source", params={"path": "pkg/program.py"}
        )

    def test_source_path_preserves_the_member_bytes_without_adding_a_newline(self, capsysbinary):
        client = _fake_client()
        client.get_bytes.return_value = b"\xffAnswer briefly."

        top.cmd_inspect(client, argparse.Namespace(id=self._ID, source="prompts/system.txt"))

        assert capsysbinary.readouterr().out == b"\xffAnswer briefly."
        client.get.assert_not_called()


# --------------------------------------------------------------------------
# logs
# --------------------------------------------------------------------------


class TestLogs:
    def test_ready_timeline_uses_real_transition_timestamps(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "ready",
                "litellm_model": "groq/x",
                "program_signature_hash": 123,
                "created_at": _now_iso(180),
                "parsing_started_at": _now_iso(170),
                "ready_at": _now_iso(120),
            },
            post_returns={"traces": [], "total": 0},
        )
        top.cmd_logs(c, argparse.Namespace(id="abc12300-0000-0000-0000-000000000001", json=False))
        out = capsys.readouterr().out
        assert "created" in out
        assert "parsing" in out
        assert "ready" in out
        assert "groq/x" in out
        # Trace summary now uses the deployment_id filter (gap 2.5 — landed).
        assert "cmpnd traces list --all --deployment" in out

    def test_failed_timeline_shows_failure_reason_and_phase(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "failed",
                "program_signature_hash": 123,
                "created_at": _now_iso(180),
                "parsing_started_at": _now_iso(170),
                "failed_at": _now_iso(120),
                "failure_reason": "ImportError: No module named 'foo'",
                "failure_phase": "signature_extraction",
            },
            post_returns={"traces": [], "total": 0},
        )
        top.cmd_logs(c, argparse.Namespace(id="abc12300-0000-0000-0000-000000000001", json=False))
        out = capsys.readouterr().out
        assert "failed" in out
        assert "ImportError: No module named 'foo'" in out
        assert "signature_extraction" in out

    def test_logs_renders_real_trace_count_when_present(self, capsys):
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "ready",
                "litellm_model": "groq/x",
                "program_signature_hash": 123,
                "created_at": _now_iso(180),
                "ready_at": _now_iso(60),
            },
            post_returns={
                "traces": [
                    {
                        "trace_id": "t-1",
                        "start_time": _now_iso(10),
                        "deployment_id": "abc12300-0000-0000-0000-000000000001",
                    }
                ],
                "total": 7,
            },
        )
        top.cmd_logs(c, argparse.Namespace(id="abc12300-0000-0000-0000-000000000001", json=False))
        out = capsys.readouterr().out
        assert "Traces: 7 produced" in out
        # The search call was made with the deployment_id filter, not the hash.
        c.post.assert_called_once()
        called_args, called_kwargs = c.post.call_args
        assert called_args[0] == "/api/v1/traces/search"
        assert called_kwargs["json"]["deployment_id"] == "abc12300-0000-0000-0000-000000000001"

    def test_logs_warns_when_server_does_not_support_deployment_filter(self, capsys):
        # Pre-platform-PR servers slice their filter list to the legacy keys,
        # so a deployment_id filter is silently dropped and the response is
        # unfiltered. Detect by the absence of deployment_id on returned
        # traces and avoid claiming a bogus count.
        c = _fake_client(
            get_returns={
                "deployment_id": "abc12300-0000-0000-0000-000000000001",
                "status": "ready",
                "litellm_model": "groq/x",
                "program_signature_hash": 123,
                "created_at": _now_iso(180),
                "ready_at": _now_iso(60),
            },
            post_returns={
                "traces": [{"trace_id": "t-1", "start_time": _now_iso(10)}],
                "total": 999,
            },
        )
        top.cmd_logs(c, argparse.Namespace(id="abc12300-0000-0000-0000-000000000001", json=False))
        out = capsys.readouterr().out
        assert "deployment_id filter not yet supported" in out
        assert "999 produced" not in out


# --------------------------------------------------------------------------
# run
# --------------------------------------------------------------------------


class TestRun:
    def test_invalid_json_raises(self):
        c = _fake_client()
        with pytest.raises(CliError):
            top.cmd_run(
                c,
                argparse.Namespace(id="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", body="not json", json=False),
            )


def _parse_optimize(argv: list[str]) -> argparse.Namespace:
    """Parse `cmpnd <argv>` through the real registration so the test also
    exercises the optimizer-first-positional argparse wiring."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers()
    top.register(subparsers)
    return parser.parse_args(argv)


class _FakeResult:
    """Stand-in for the DeployedProgram that optimization.optimize_authored() returns."""

    def __init__(self):
        self.deployment_id = "d_best"
        self.score = 0.86


_OPTIMIZE_FILE = "program = object()\ntrainset = [1]\nvalset = [1]\ndef metric(example, pred):\n    return 1.0\n"


def _prepared(program_bundle=b"zip"):
    """A staged optimize file, as `authored.prepare_optimize_*` returns one."""
    return authored.PreparedOptimize(
        optimization_bundle=b"zip+datasets",
        program_bundle=program_bundle,
        members={"program.py": b"program = object()\n"},
        facts=authored.OptimizeFacts(program_entrypoint="program"),
        dependency_versions={"python": "3.12.0", "dspy": "3.3.1", "cmpnd": "0.0.0"},
    )


class TestOptimize:
    def test_decision_optimizers(self, monkeypatch):
        assert _parse_optimize(["optimize", "reanchor", "task.py"]).optimizer == "reanchor"
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        args = _parse_optimize(
            [
                "optimize",
                "side_questions",
                "-",
                PROGRAM_NAME,
                "--reflection-model",
                "openai/gpt-4o",
                "--max-questions",
                "7",
                "--C",
                "0.3",
                "--class-weight",
                "balanced",
                "--check-fraction",
                "0",
                "--n-folds",
                "3",
                "--reflection-minibatch-size",
                "12",
            ]
        )
        with (
            mock.patch("cmpnd.authored.prepare_optimize_stdin", autospec=True, return_value=_prepared()),
            mock.patch("cmpnd.optimization.optimize_authored", autospec=True, return_value=_FakeResult()) as run,
        ):
            top.cmd_optimize(_fake_client(), args)
        assert run.call_args.kwargs["config"] == {
            "max_questions": 7,
            "C": 0.3,
            "class_weight": "balanced",
            "check_fraction": 0,
            "n_folds": 3,
            "reflection_minibatch_size": 12,
        }

    def test_optimizer_is_first_class_positional(self):
        args = _parse_optimize(["optimize", "gepa", "task.py"])
        assert args.optimizer == "gepa"
        assert args.source == "task.py"

    def test_rejects_unknown_optimizer_at_parse_time(self):
        with pytest.raises(SystemExit):
            _parse_optimize(["optimize", "nope", "task.py"])

    def test_retired_optimizer_is_answered_at_parse_time(self, capsys):
        """A retired name fails before the file is staged, and says what to run.

        At parse time on purpose: the alternative is staging and importing the caller's
        program and then refusing, which spends their setup to deliver the same
        sentence. And the sentence is the library's own — the CLI defers to it — so the
        two front-ends cannot tell a caller two different things about the same name.
        """
        with pytest.raises(SystemExit):
            _parse_optimize(["optimize", "random_search", "task.py"])
        err = capsys.readouterr().err
        assert "retired" in err and "gepa" in err

    def test_stages_the_file_and_optimizes_what_it_staged(self, monkeypatch, capsys):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        c = _fake_client()
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME, "--seed", "1"])
        prepared = _prepared()

        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", return_value=prepared) as m_stage,
            mock.patch("cmpnd.optimization.optimize_authored", return_value=_FakeResult()) as m_opt,
        ):
            top.cmd_optimize(c, args)

        _, stage_kwargs = m_stage.call_args
        assert stage_kwargs["optimizer"] == "gepa"
        # No deployment id, so the file is expected to bind its own program.
        assert stage_kwargs["program_allowed"] is True
        opt_args, opt_kwargs = m_opt.call_args
        assert opt_args[0] is prepared
        assert opt_kwargs["seed"] == 1
        assert "max_steps" not in opt_kwargs and "patience" not in opt_kwargs
        assert "d_best" in capsys.readouterr().out

    def test_the_proposal_budget_reaches_the_run(self, monkeypatch):
        """`--max-proposals` names the run's budget in proposals, alone or beside
        `--max-metric-calls`."""
        for argv, want in (
            (["--max-proposals", "10"], (10, None)),
            (["--max-proposals", "10", "--max-metric-calls", "400"], (10, 400)),
        ):
            monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
            args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME, *argv])
            with (
                mock.patch("cmpnd.configuration.configure", autospec=True),
                mock.patch("cmpnd.authored.prepare_optimize_stdin", autospec=True, return_value=_prepared()),
                mock.patch("cmpnd.optimization.optimize_authored", autospec=True, return_value=_FakeResult()) as m_opt,
            ):
                top.cmd_optimize(_fake_client(), args)
            kwargs = m_opt.call_args.kwargs
            assert (kwargs["max_proposals"], kwargs["max_metric_calls"]) == want

    def test_a_deployment_id_means_the_file_must_not_bind_a_program(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        c = _fake_client()
        args = _parse_optimize(["optimize", "gepa", "-", "--deployment-id", "d_abc"])

        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", return_value=_prepared(None)) as m_stage,
            mock.patch("cmpnd.optimization.optimize_authored", return_value=_FakeResult()),
        ):
            top.cmd_optimize(c, args)

        assert m_stage.call_args.kwargs["program_allowed"] is False

    def test_include_and_source_root_reach_the_stager(self, tmp_path):
        file = tmp_path / "task.py"
        file.write_text(_OPTIMIZE_FILE)
        judge = tmp_path / "judge.py"
        judge.write_text("JUDGE = 1\n")
        c = _fake_client()
        args = _parse_optimize(
            [
                "optimize",
                "gepa",
                str(file),
                PROGRAM_NAME,
                "--include",
                str(judge),
                "--source-root",
                str(tmp_path),
            ]
        )

        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch("cmpnd.authored.prepare_optimize_file", return_value=_prepared()) as m_stage,
            mock.patch("cmpnd.optimization.optimize_authored", return_value=_FakeResult()),
        ):
            top.cmd_optimize(c, args)

        kwargs = m_stage.call_args.kwargs
        assert [Path(item).name for item in kwargs["includes"]] == ["judge.py"]
        assert Path(kwargs["source_root"]) == tmp_path

    def test_a_refused_file_is_a_clierror(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin("trainset = [1]\n"))
        c = _fake_client()
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME])
        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch(
                "cmpnd.authored.prepare_optimize_stdin",
                side_effect=authored.SourceCheckError("the optimize file binds no 'valset'"),
            ),
            pytest.raises(CliError, match="valset"),
        ):
            top.cmd_optimize(c, args)

    def test_optimize_error_is_mapped_to_clierror(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        c = _fake_client()
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME])
        import cmpnd

        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", return_value=_prepared()),
            mock.patch(
                "cmpnd.optimization.optimize_authored",
                side_effect=cmpnd.OptimizeError("no data to reuse", status_code=409),
            ),
            pytest.raises(CliError, match="no data to reuse"),
        ):
            top.cmd_optimize(c, args)

    def test_json_output(self, monkeypatch, capsys):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        c = _fake_client()
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME, "--json"])
        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", return_value=_prepared()),
            mock.patch("cmpnd.optimization.optimize_authored", return_value=_FakeResult()),
        ):
            top.cmd_optimize(c, args)
        out = capsys.readouterr().out
        assert '"best_deployment_id": "d_best"' in out
        assert '"best_score": 0.86' in out


class TestParseDeployMetadata:
    """`cmpnd deploy --metadata` parsing (CMP-293 review fix): every bad input
    must surface as a clean CliError, not a raw Python traceback."""

    def test_none_returns_none(self):
        assert top._parse_deploy_metadata(None) is None

    def test_valid_object_returns_dict(self):
        assert top._parse_deploy_metadata('{"checkpoint": "ckpt_42", "step": 7}') == {
            "checkpoint": "ckpt_42",
            "step": 7,
        }

    def test_invalid_json_raises_cli_error(self):
        with pytest.raises(CliError, match="--metadata JSON is invalid"):
            top._parse_deploy_metadata("{not json")

    def test_json_array_raises_cli_error_not_typeerror(self):
        # `[1,2,3]` is valid JSON but not an object; must be a CliError, not the
        # raw TypeError that the deploy's validator would otherwise raise.
        with pytest.raises(CliError, match="--metadata"):
            top._parse_deploy_metadata("[1, 2, 3]")

    def test_json_scalar_raises_cli_error(self):
        with pytest.raises(CliError, match="--metadata"):
            top._parse_deploy_metadata("42")

    def test_oversized_object_raises_cli_error_not_valueerror(self):
        import json as _json

        big = _json.dumps({"blob": "x" * (64 * 1024)})
        with pytest.raises(CliError, match="--metadata"):
            top._parse_deploy_metadata(big)


# --------------------------------------------------------------------------
# `cmpnd deploy <file>` runs the snippet as a real module
# --------------------------------------------------------------------------

# A deploy file whose signature names a type the same file declares. With
# `from __future__ import annotations` the annotation is stored as the string
# "Genre", and whatever resolves it later — DSPy rebuilding the signature for
# ChainOfThought, pydantic rebuilding the model — looks the defining module up
# in sys.modules. Exec'd into a bare dict there is no such module, the string
# stays a ForwardRef, and deploy fails with "Field types must be types".
_SNIPPET_WITH_A_LOCAL_TYPE = '''from __future__ import annotations

import dspy
from typing_extensions import TypedDict


class Genre(TypedDict):
    name: str
    confidence: float


class Classify(dspy.Signature):
    """Classify the text."""

    text: str = dspy.InputField()
    genre: Genre = dspy.OutputField()


program = dspy.ChainOfThought(Classify)
'''

_SNIPPET_WITHOUT_A_PROGRAM_BINDING = """import dspy

anything = dspy.Predict("question -> answer")
"""

_SNIPPET_THAT_RAISES = """raise RuntimeError("boom")
"""


class _DeployedStub:
    def __init__(self, deployment_id: str) -> None:
        self.deployment_id = deployment_id


_HELD_CREDENTIALS = {
    "credentials": [
        {"name": "luna-exec", "protocols": ["chat_completions"], "api_base": "https://gw.lunaroute.com"},
        {"name": "openai", "protocols": ["chat_completions"], "api_base": "https://api.openai.com"},
    ]
}


def _cli_client() -> ApiClient:
    """A real transport, so the credential lookup and the deploy both cross ``httpx``."""
    return ApiClient("ct_test_key", "http://localhost:3000")


def _deploy_args(source: str, program_name: str | None = PROGRAM_NAME) -> argparse.Namespace:
    return argparse.Namespace(
        source=source,
        program_name=program_name,
        run=None,
        json=False,
        metadata=None,
        entrypoint="program",
        source_root=None,
        include=[],
    )


class TestDeployNamesItsProgram:
    """`cmpnd deploy` names its program by program name, and refuses the deprecated id inputs."""

    def _stubs(self, monkeypatch):
        from cmpnd import deployment

        prepare_file = mock.create_autospec(authored.prepare_file)
        prepare_stdin = mock.create_autospec(authored.prepare_stdin)
        deploy = mock.create_autospec(deployment.deploy_bundle)
        monkeypatch.setattr(authored, "prepare_file", prepare_file)
        monkeypatch.setattr(authored, "prepare_stdin", prepare_stdin)
        monkeypatch.setattr(deployment, "deploy_bundle", deploy)
        return prepare_file, prepare_stdin, deploy

    def test_a_deploy_sends_its_program_name_and_no_id(self, monkeypatch):
        prepare_file, _, deploy = self._stubs(monkeypatch)
        prepare_file.return_value = mock.Mock(bundle=b"zip", facts=authored.ProgramFacts.minimal())
        deploy.return_value = _DeployedStub("d_0123456789ab")

        top.cmd_deploy(_fake_client(), _deploy_args("program.py"))

        assert deploy.call_args.kwargs["program_name"] == PROGRAM_NAME
        assert "program_id" not in deploy.call_args.kwargs

    def test_a_serve_refusal_for_a_missing_id_names_the_name_flag_and_cmpnd_program(self, monkeypatch):
        from cmpnd import deployment

        prepare_file, _, deploy = self._stubs(monkeypatch)
        prepare_file.return_value = mock.Mock(bundle=b"zip", facts=authored.ProgramFacts.minimal())
        deploy.side_effect = ValueError(deployment.MISSING_PROGRAM_ID)

        with pytest.raises(CliError) as refused:
            top.cmd_deploy(_fake_client(), _deploy_args("program.py", program_name=None))

        assert "cmpnd deploy SOURCE PROGRAM_NAME" in str(refused.value)
        assert "cmpnd.Program" in str(refused.value)


class TestOptimizeLabels:
    def test_label_folds_and_reaches_the_run(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        args = _parse_optimize(
            [
                "optimize",
                "gepa",
                "-",
                PROGRAM_NAME,
                "--label",
                "experiment=tone-v3",
                "--label",
                "teams=search",
                "--label",
                "teams=support",
            ]
        )
        with (
            mock.patch("cmpnd.configuration.configure", autospec=True),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", autospec=True, return_value=_prepared()),
            mock.patch("cmpnd.optimization.optimize_authored", autospec=True, return_value=_FakeResult()) as m_opt,
        ):
            top.cmd_optimize(_fake_client(), args)
        assert m_opt.call_args.kwargs["labels"] == {"experiment": "tone-v3", "teams": ("search", "support")}

    def test_without_label_the_run_has_none(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME])
        with (
            mock.patch("cmpnd.configuration.configure", autospec=True),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", autospec=True, return_value=_prepared()),
            mock.patch("cmpnd.optimization.optimize_authored", autospec=True, return_value=_FakeResult()) as m_opt,
        ):
            top.cmd_optimize(_fake_client(), args)
        assert m_opt.call_args.kwargs["labels"] is None

    @pytest.mark.parametrize(
        ("argv", "message"),
        [
            (["--label", "dspy.version=3"], "--label: label key 'dspy.version' is in the reserved dspy.*"),
            (["--label", "optimization_phase=metric"], "--label: label key 'optimization_phase' names the"),
            (
                [arg for i in range(113) for arg in ("--label", f"k{i:03d}=v")],
                "--label holds 113 keys; a user sets at most 112",
            ),
        ],
    )
    def test_a_label_past_a_rule_is_refused_before_staging(self, monkeypatch, argv, message):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME, *argv])
        with (
            mock.patch("cmpnd.authored.prepare_optimize_stdin", autospec=True) as m_stage,
            mock.patch("cmpnd.optimization.optimize_authored", autospec=True) as m_opt,
            pytest.raises(CliError) as refused,
        ):
            top.cmd_optimize(_fake_client(), args)
        assert message in str(refused.value)
        m_stage.assert_not_called()
        m_opt.assert_not_called()

    def test_a_label_key_that_cannot_be_a_label_is_refused_at_parse_time(self, capsys):
        with pytest.raises(SystemExit):
            _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME, "--label", "env"])
        assert "must be KEY=VALUE, got 'env'" in capsys.readouterr().err


class TestOptimizeNamesItsProgram:
    def test_a_file_that_deploys_its_program_sends_its_name_and_no_id(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        args = _parse_optimize(["optimize", "gepa", "-", PROGRAM_NAME])
        with (
            mock.patch("cmpnd.configuration.configure", autospec=True),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", autospec=True, return_value=_prepared()),
            mock.patch("cmpnd.optimization.optimize_authored", autospec=True, return_value=_FakeResult()) as m_opt,
        ):
            top.cmd_optimize(_fake_client(), args)
        assert m_opt.call_args.kwargs["program_name"] == PROGRAM_NAME
        assert "program_id" not in m_opt.call_args.kwargs

    def test_a_reused_deployment_needs_no_name(self, monkeypatch):
        monkeypatch.setattr("sys.stdin", _stdin(_OPTIMIZE_FILE))
        args = _parse_optimize(["optimize", "gepa", "-", "--deployment-id", "d_abc"])
        with (
            mock.patch("cmpnd.configuration.configure"),
            mock.patch("cmpnd.authored.prepare_optimize_stdin", return_value=_prepared(None)),
            mock.patch("cmpnd.optimization.optimize_authored", return_value=_FakeResult()) as m_opt,
        ):
            top.cmd_optimize(_fake_client(), args)
        assert m_opt.call_args.kwargs["program_name"] is None
        assert "program_id" not in m_opt.call_args.kwargs


class TestDeployStagesAuthoredSource:
    def test_stdin_bytes_reach_the_authored_bundle_unchanged(self, monkeypatch):
        from cmpnd import authored, deployment

        raw = b"# coding: latin-1\nlabel = 'caf\xe9'\nprogram = object()\n"
        stdin = mock.Mock(buffer=io.BytesIO(raw))
        prepared = mock.Mock(bundle=b"zip", facts=authored.ProgramFacts.minimal())
        prepare = mock.Mock(return_value=prepared)
        monkeypatch.setattr(top.sys, "stdin", stdin)
        monkeypatch.setattr(authored, "prepare_stdin", prepare)
        monkeypatch.setattr(
            deployment,
            "deploy_bundle",
            lambda *_args, **_kwargs: _DeployedStub("d_0123456789ab"),
        )

        top.cmd_deploy(_fake_client(), _deploy_args("-"))

        assert prepare.call_args.args == (raw,)

    def test_command_does_not_execute_source_in_the_parent(self, tmp_path, monkeypatch):
        from cmpnd import authored, deployment

        path = tmp_path / "program.py"
        path.write_text('raise RuntimeError("the parent executed me")\n')
        prepared = mock.Mock(bundle=b"zip", facts=authored.ProgramFacts.minimal())
        prepare = mock.Mock(return_value=prepared)
        deploy = mock.Mock(return_value=_DeployedStub("d_0123456789ab"))
        monkeypatch.setattr(authored, "prepare_file", prepare)
        monkeypatch.setattr(deployment, "deploy_bundle", deploy)

        client = _fake_client()
        top.cmd_deploy(client, _deploy_args(str(path)))

        prepare.assert_called_once()
        deploy.assert_called_once_with(
            b"zip",
            prepared.facts,
            metadata=None,
            program_name=PROGRAM_NAME,
            config=mock.ANY,
            credential_name=None,
            kernel_line=None,
            dependency_versions=prepared.dependency_versions,
            lm_overrides=None,
            from_candidate=None,
        )
        sent = deploy.call_args.kwargs["config"]
        assert (sent.api_key, sent.program_id) == (client._api_key, None)

    def test_the_provider_flag_looks_its_name_up_then_sends_it(self, tmp_path):
        """A real staging child and a real httpx client: the lookup comes first, and the name reaches the deploy."""
        import json

        from tests.test_deploy import _CREATE_BODY, _platform, _Script

        path = tmp_path / "program.py"
        path.write_text('import dspy\nprogram = dspy.Predict("question -> answer")\n')
        args = _deploy_args(str(path), program_name=None)
        args.provider = "luna-exec"
        script = _Script(
            post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})],
            get=[
                httpx.Response(200, json=_HELD_CREDENTIALS),
                httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"}),
            ],
        )

        with _platform(script), warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            top.cmd_deploy(_cli_client(), args)

        assert script.requests[0].method == "GET"
        assert script.requests[0].url.path == "/api/v1/org/credentials"
        assert script.requests[0].headers["X-API-Key"] == "ct_test_key"
        # The lookup is the Client's, so the CLI never warns about the deprecated module call.
        assert not [w for w in caught if "cmpnd.credentials" in str(w.message)]
        [create] = script.sent("POST")
        assert json.loads(create.content)["credential"] == "luna-exec"
        assert script.count("PUT") == 1

    @pytest.mark.parametrize("program_id", ["not-a-program-id", "p_stale0000000000000000000000"])
    def test_the_lookup_ignores_cmpnd_program_id(self, monkeypatch, program_id):
        """The CLI ignores ``CMPND_PROGRAM_ID`` when a program name is given, so a stale or
        malformed value in the shell never stops a provider lookup."""
        from tests.test_deploy import _platform, _Script

        monkeypatch.setenv("CMPND_PROGRAM_ID", program_id)
        script = _Script(get=[httpx.Response(200, json=_HELD_CREDENTIALS)])

        with _platform(script):
            luna = top._ProviderLookup(_cli_client())("--provider luna-exec", "luna-exec")

        assert luna.name == "luna-exec"
        assert script.requests[0].headers["X-API-Key"] == "ct_test_key"

    def test_a_mistyped_credential_fails_before_the_source_is_staged_or_sent(self, tmp_path, monkeypatch):
        from tests.test_deploy import _platform, _Script

        stage = mock.create_autospec(authored.prepare_file)
        monkeypatch.setattr(authored, "prepare_file", stage)
        args = _deploy_args(str(tmp_path / "program.py"))
        args.provider = "luna-exce"
        script = _Script(get=[httpx.Response(200, json=_HELD_CREDENTIALS)])

        with _platform(script), pytest.raises(CliError, match=r"--provider luna-exce.*Did you mean 'luna-exec'"):
            top.cmd_deploy(_cli_client(), args)

        stage.assert_not_called()
        assert [r.method for r in script.requests] == ["GET"]

    def test_a_deploy_that_names_no_credential_looks_nothing_up(self, tmp_path):
        from tests.test_deploy import _CREATE_BODY, _platform, _Script

        path = tmp_path / "program.py"
        path.write_text('import dspy\nprogram = dspy.Predict("question -> answer")\n')
        script = _Script(
            post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})],
            get=[httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"})],
        )

        with _platform(script):
            top.cmd_deploy(_cli_client(), _deploy_args(str(path), program_name=None))

        assert "/api/v1/org/credentials" not in [r.url.path for r in script.requests]
        [create] = script.sent("POST")
        assert b'"credential"' not in create.content

    def test_the_parser_takes_a_provider_name(self):
        parser = argparse.ArgumentParser()
        top.register(parser.add_subparsers())
        args = parser.parse_args(["deploy", "program.py", "capital-qa", "--provider", "luna-exec"])
        assert args.provider == "luna-exec"

    def test_command_forwards_bundle_options(self, tmp_path, monkeypatch):
        from cmpnd import authored, deployment

        path = tmp_path / "program.py"
        path.write_text("program = object()\n")
        args = _deploy_args(str(path))
        args.entrypoint = "build_program"
        args.source_root = str(tmp_path)
        args.include = [str(tmp_path / "prompts")]
        prepared = mock.Mock(bundle=b"zip", facts=authored.ProgramFacts.minimal())
        prepare = mock.Mock(return_value=prepared)
        monkeypatch.setattr(authored, "prepare_file", prepare)
        monkeypatch.setattr(deployment, "deploy_bundle", lambda *_args, **_kwargs: _DeployedStub("d_0123456789ab"))

        top.cmd_deploy(_fake_client(), args)

        assert prepare.call_args.kwargs["entrypoint"] == "build_program"
        assert prepare.call_args.kwargs["source_root"] == tmp_path
        assert prepare.call_args.kwargs["includes"] == [tmp_path / "prompts"]


_VARIADIC_DETAIL = (
    "the program's forward() takes *args or **kwargs, so serve cannot list the inputs a run takes. "
    "Name each input as a forward() parameter, then deploy it again"
)


def _unknown_metadata(reason: str) -> dict[str, Any]:
    from tests._deployment_signature_helpers import known_metadata

    metadata = known_metadata()
    metadata["interface"] = {"status": "unknown", "provenance": "inspected", "reason": reason}
    return metadata


class TestDeployOfAnUnknownInterface:
    """`cmpnd deploy` of a version whose interface is unknown prints its id and no warning.

    Each optimization dataset row states its own split, so an unknown interface never
    blocks an optimization, and the deploy has nothing to warn about. A real staging child
    and a real httpx client: the output comes from what serve answered.
    """

    def test_a_forward_that_takes_kwargs_deploys_without_a_warning(self, tmp_path, capsys):
        from tests._deployment_signature_helpers import available_signature
        from tests.test_deploy import _CREATE_BODY, _platform, _Script

        path = tmp_path / "program.py"
        path.write_text('import dspy\nprogram = dspy.Predict("question -> answer")\n')
        ready = {
            "deployment_id": "dep-123",
            "status": "ready",
            "interface": {
                "status": "unknown",
                "reason": "forward_takes_variadic_arguments",
                "detail": _VARIADIC_DETAIL,
            },
        }
        signature = available_signature("dep-123", metadata=_unknown_metadata("forward_takes_variadic_arguments"))
        script = _Script(
            post=[httpx.Response(201, json={**_CREATE_BODY, "source_format": "authored"})],
            get=[httpx.Response(200, json=ready), httpx.Response(200, json=signature)],
        )
        with _platform(script):
            top.cmd_deploy(_cli_client(), _deploy_args(str(path), program_name=None))
        captured = capsys.readouterr()

        assert captured.out.strip() == "dep-123"
        assert "interface" not in captured.err
        assert "optimiz" not in captured.err
