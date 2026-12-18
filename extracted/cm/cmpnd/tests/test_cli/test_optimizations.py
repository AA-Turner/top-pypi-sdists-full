"""Tests for cmpnd.cli.commands.optimizations."""

from __future__ import annotations

import argparse
import json
import re
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import _http
from cmpnd.cli.api_client import ApiClient, ApiError, CliError
from cmpnd.cli.commands import optimizations, top
from cmpnd.cli.commands.optimizations import (
    handle_cancel,
    handle_candidate,
    handle_candidates,
    handle_compare,
    handle_compare_failed_examples,
    handle_compiled_program,
    handle_continue,
    handle_dataset_analysis,
    handle_delete,
    handle_failing_examples,
    handle_iterations,
    handle_list,
    handle_pause,
    handle_resume,
    handle_show,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    optimizations.register(sub)
    return parser


class TestOptimizationsCompiledProgram:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"run_id": "op_1", "program_name": "RAG", "compiled_program": {}}
        args = argparse.Namespace(id="op_1")
        result = handle_compiled_program(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/optimizations/op_1/compiled-program")
        assert result["program_name"] == "RAG"


class TestOptimizationsList:
    def test_minimal_list(self, mock_client):
        mock_client.post.return_value = {"optimization_runs": []}
        args = argparse.Namespace(
            status=None, program_name=None, optimizer_type=None, min_score=None, limit=50, offset=0
        )
        handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body == {"per_page": 50}

    def test_with_filters(self, mock_client):
        mock_client.post.return_value = {"optimization_runs": []}
        args = argparse.Namespace(
            status="completed", program_name="RAG", optimizer_type="GEPA", min_score=0.8, limit=50, offset=0
        )
        handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["status"] == "completed"
        assert body["min_score"] == 0.8

    def test_uses_the_same_filters_as_the_web_index(self):
        # Drive a real ApiClient over MockTransport so the assertion reads the
        # JSON that goes on the wire, not the arguments a mock accepted.
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"optimization_runs": []})

        args = _build_parser().parse_args(
            [
                "optimizations",
                "list",
                "--status",
                "running",
                "--status",
                "completed",
                "--model",
                "x",
                "--model",
                "y",
                "--q",
                "news",
                "--owner",
                "mine",
                "--program-id",
                "p_000000000001",
            ]
        )
        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            handle_list(ApiClient(api_key="k", endpoint="http://serve.test"), args)
        assert [(r.method, r.url.path) for r in sent] == [("POST", "/api/v1/optimizations/search")]
        assert json.loads(sent[0].content) == {
            "per_page": 50,
            "statuses": ["running", "completed"],
            "models": ["x", "y"],
            "q": "news",
            "owner": "mine",
            "program_id": "p_000000000001",
        }

    def test_cannot_combine_queue_with_started_run_filters(self, mock_client):
        for flags in [["--status", "running"], ["--owner", "mine"]]:
            args = _build_parser().parse_args(["optimizations", "list", "--status", "queued", *flags])
            with pytest.raises(CliError, match="queued"):
                handle_list(mock_client, args)
            mock_client.get.assert_not_called()
            mock_client.post.assert_not_called()

    def test_queued_lists_the_waiting_runs(self, mock_client):
        # A queued run has no run record yet, so the run search cannot find it. The
        # queued status reads the org's waiting runs from their own route.
        mock_client.get.side_effect = [
            {"optimizations": [{"optimization_id": "op_1", "position": 1}], "next_cursor": "page2"},
            {"optimizations": [{"optimization_id": "op_2", "position": 2}]},
        ]
        args = argparse.Namespace(
            status="queued", program_name=None, optimizer_type=None, min_score=None, limit=50, offset=0
        )
        result = handle_list(mock_client, args)
        assert mock_client.get.call_count == 2
        assert mock_client.get.call_args.kwargs["params"] == {"cursor": "page2"}
        assert len(result["optimizations"]) == 2
        mock_client.post.assert_not_called()
        assert result["optimizations"][0]["optimization_id"] == "op_1"

    def test_queued_refuses_filters_it_cannot_apply(self, mock_client):
        args = argparse.Namespace(
            status="queued", program_name="RAG", optimizer_type=None, min_score=None, limit=50, offset=0
        )
        with pytest.raises(CliError, match="--status queued"):
            handle_list(mock_client, args)
        mock_client.get.assert_not_called()

    def test_deprecated_search_verb_dispatches_and_is_marked(self, mock_client):
        # The warning is the dispatcher's job (see test_main.py); the wiring is this one's.
        parser = _build_parser()
        args = parser.parse_args(["optimizations", "search"])
        assert args.func is handle_list
        assert args._deprecated_as == ("search", "list")
        mock_client.post.return_value = {"optimization_runs": []}
        args.func(mock_client, args)

    def test_deprecated_paging_still_works_and_warns(self, mock_client, capsys):
        parser = _build_parser()
        args = parser.parse_args(["optimizations", "list", "--page", "2", "--per-page", "5"])
        mock_client.post.return_value = {"optimization_runs": []}
        handle_list(mock_client, args)
        assert mock_client.post.call_args[1]["json"] == {"page": 2, "per_page": 5}
        assert "deprecated" in capsys.readouterr().err

    def test_non_multiple_offset_errors(self, mock_client):
        parser = _build_parser()
        args = parser.parse_args(["optimizations", "list", "--limit", "10", "--offset", "5"])
        with pytest.raises(CliError):
            handle_list(mock_client, args)

    def test_a_cursor_reads_the_page_after_it(self, mock_client, capsys):
        args = _build_parser().parse_args(
            ["optimizations", "list", "--limit", "10", "--cursor", "2026-12-14T09:00:00Z~op_1"]
        )
        mock_client.post.return_value = {"optimization_runs": []}
        handle_list(mock_client, args)
        assert mock_client.post.call_args[1]["json"] == {"per_page": 10, "cursor": "2026-12-14T09:00:00Z~op_1"}
        assert capsys.readouterr().err == ""

    def test_offset_warns_and_names_cursor(self, mock_client, capsys):
        args = _build_parser().parse_args(["optimizations", "list", "--limit", "10", "--offset", "20"])
        mock_client.post.return_value = {"optimization_runs": []}
        handle_list(mock_client, args)
        assert mock_client.post.call_args[1]["json"] == {"page": 3, "per_page": 10}
        assert "'--offset' is deprecated; use '--cursor' instead." in capsys.readouterr().err

    def test_a_cursor_beside_offset_is_refused(self, mock_client):
        args = _build_parser().parse_args(["optimizations", "list", "--cursor", "c", "--offset", "50"])
        with pytest.raises(CliError, match="--cursor"):
            handle_list(mock_client, args)
        mock_client.post.assert_not_called()

    def test_the_table_names_the_next_cursor(self, mock_client, capsys):
        args = _build_parser().parse_args(["optimizations", "list", "--limit", "1", "--text"])
        mock_client.post.return_value = {
            "optimization_runs": [{"run_id": "op_1", "status": "completed"}],
            "total": 4,
            "next_cursor": "2026-12-14T09:00:00Z~op_1",
        }
        handle_list(mock_client, args)
        assert "1 of 4 runs. Read the next page with --cursor 2026-12-14T09:00:00Z~op_1" in capsys.readouterr().out

    def test_the_last_page_names_no_cursor(self, mock_client, capsys):
        args = _build_parser().parse_args(["optimizations", "list", "--text"])
        mock_client.post.return_value = {
            "optimization_runs": [{"run_id": "op_1", "status": "completed"}],
            "total": 1,
            "next_cursor": None,
        }
        handle_list(mock_client, args)
        assert "--cursor" not in capsys.readouterr().out


_WRIGHT_MAP = {
    "run_id": "op_abc",
    "winner_id": "ca_win",
    "seed_id": "ca_seed",
    "improvement_pts": 12.5,
    "winner_vs_seed": {"won": 8, "lost": 2, "verdict": "gain"},
    "penalized": False,
    "converged": True,
    "candidates": [
        {
            "id": "ca_win",
            "idx": 3,
            "letter": "A",
            "picks": ["most_accurate"],
            "tier": "primary",
            "is_winner": True,
            "is_seed": False,
            "accuracy": 82.5,
            "logit": 1.234,
            "logit_se": 0.31,
        },
        {
            "id": "ca_seed",
            "idx": 0,
            "tier": "primary",
            "is_winner": False,
            "is_seed": True,
            "accuracy": 70.0,
            "logit": -0.5,
            "logit_se": 0.28,
        },
    ],
    "examples": [
        {"id": "e1", "name": "q1", "reservoir": "saturated", "solved_count": 2, "scored_count": 2},
        {"id": "e2", "name": "q2", "solved_count": 1, "scored_count": 2, "logit": 0.2, "inconsistent": True},
        {"id": "e3", "name": "q3", "reservoir": "unsolved", "solved_count": 0, "scored_count": 2},
    ],
    "scores": [[1, 1, 0], [1, 0, 0]],
}

_DECISION_SETTINGS = {
    "outputs": [
        {
            "iteration": 0,
            "predictor": "classify",
            "field": "is_spam",
            "kind": "noul",
            "start": {"threshold": 0.5},
            "fitted": {"threshold": 0.62},
            "kept": True,
            "moved": True,
        },
        {
            "iteration": 1,
            "predictor": "grade",
            "field": "label",
            "kind": "choice",
            "start": {"weights": {"a": 1.0, "b": 1.0}},
            "fitted": {"weights": {"a": 1.0, "b": 1.4}},
            "kept": False,
            "moved": False,
            "reason": "no training gain",
        },
    ],
    "train_score_before": 0.71,
    "train_score_after": 0.78,
    "train_examples": 40,
    "moved": 1,
    "evidence_traces": 40,
}


def _routes(answers: dict[str, object]):
    """A `get` that answers each path from answers, and raises an answer that is an error."""

    def get(path: str, *args: object, **kwargs: object) -> object:
        answer = answers[path]
        if isinstance(answer, BaseException):
            raise answer
        return answer

    return get


class TestOptimizationsShow:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"optimization_run_id": "abc"}
        args = argparse.Namespace(id="abc")
        handle_show(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/optimizations/abc")

    def test_wright_map_and_decision_settings_join_the_run(self, mock_client):
        mock_client.get.side_effect = _routes(
            {
                "/api/v1/optimizations/op_abc": {"run_id": "op_abc", "status": "completed"},
                "/api/v1/optimizations/op_abc/wright-map": _WRIGHT_MAP,
                "/api/v1/optimizations/op_abc/decision-settings": _DECISION_SETTINGS,
            }
        )
        args = _build_parser().parse_args(["optimizations", "show", "op_abc", "--wright-map", "--decision-settings"])
        result = handle_show(mock_client, args)
        assert [c.args[0] for c in mock_client.get.call_args_list] == [
            "/api/v1/optimizations/op_abc",
            "/api/v1/optimizations/op_abc/wright-map",
            "/api/v1/optimizations/op_abc/decision-settings",
        ]
        assert result == {
            "run_id": "op_abc",
            "status": "completed",
            "wright_map": _WRIGHT_MAP,
            "decision_settings": _DECISION_SETTINGS,
        }

    def test_without_the_flags_reads_the_run_alone(self, mock_client):
        mock_client.get.return_value = {"run_id": "op_abc"}
        result = handle_show(mock_client, _build_parser().parse_args(["optimizations", "show", "op_abc"]))
        mock_client.get.assert_called_once_with("/api/v1/optimizations/op_abc")
        assert result == {"run_id": "op_abc"}

    @pytest.mark.parametrize(
        ("flag", "path", "key", "code"),
        [
            ("--wright-map", "wright-map", "wright_map", "wright_map_not_found"),
            ("--decision-settings", "decision-settings", "decision_settings", "decision_settings_not_found"),
        ],
    )
    def test_a_run_without_one_answers_null(self, mock_client, flag, path, key, code):
        mock_client.get.side_effect = _routes(
            {
                "/api/v1/optimizations/op_abc": {"run_id": "op_abc"},
                f"/api/v1/optimizations/op_abc/{path}": ApiError("none here", status_code=404, error_code=code),
            }
        )
        result = handle_show(mock_client, _build_parser().parse_args(["optimizations", "show", "op_abc", flag]))
        assert result == {"run_id": "op_abc", key: None}

    def test_a_map_serve_cannot_fit_is_refused(self, mock_client):
        refusal = ApiError("scores out of range", status_code=422, error_code="wright_map_scores_out_of_range")
        mock_client.get.side_effect = _routes(
            {
                "/api/v1/optimizations/op_abc": {"run_id": "op_abc"},
                "/api/v1/optimizations/op_abc/wright-map": refusal,
            }
        )
        with pytest.raises(ApiError) as raised:
            handle_show(mock_client, _build_parser().parse_args(["optimizations", "show", "op_abc", "--wright-map"]))
        assert raised.value is refusal

    def test_text_prints_the_map_and_the_settings(self, mock_client, capsys):
        mock_client.get.side_effect = _routes(
            {
                "/api/v1/optimizations/op_abc": {"run_id": "op_abc", "status": "completed", "program_name": "spam"},
                "/api/v1/optimizations/op_abc/wright-map": _WRIGHT_MAP,
                "/api/v1/optimizations/op_abc/decision-settings": _DECISION_SETTINGS,
            }
        )
        args = _build_parser().parse_args(
            ["optimizations", "show", "op_abc", "--text", "--wright-map", "--decision-settings"]
        )
        assert handle_show(mock_client, args) is None
        out = capsys.readouterr().out
        assert "op_abc  completed  spam" in out
        assert "Wright map: winner ca_win vs seed ca_seed, +12.5 pts (better on 8, worse on 2: gain)" in out
        assert re.search(r"A\s+ca_win\s+3\s+82\.5\s+1\.23 ± 0\.31\s+primary\s+winner", out)
        assert re.search(r"ca_seed\s+0\s+70\.0\s+-0\.50 ± 0\.28\s+primary\s+seed", out)
        assert "Examples: 1 fitted, 1 every candidate solves, 1 none solves, 1 inconsistent" in out
        assert "Decision settings: training score 0.710 → 0.780 over 40 examples, 1 of 2 outputs moved" in out
        assert re.search(r"classify\.is_spam\s+noul\s+threshold 0\.5\s+threshold 0\.62\s+kept", out)
        assert re.search(r"grade\.label\s+choice\s+a 1, b 1\s+a 1, b 1\.4\s+not kept: no training gain", out)

    def test_text_says_when_a_run_has_neither(self, mock_client, capsys):
        mock_client.get.side_effect = _routes(
            {
                "/api/v1/optimizations/op_abc": {"run_id": "op_abc", "status": "running"},
                "/api/v1/optimizations/op_abc/wright-map": ApiError(
                    "no Wright map: the run has not completed", status_code=404, error_code="wright_map_not_found"
                ),
                "/api/v1/optimizations/op_abc/decision-settings": ApiError(
                    "no ReAnchor run with this id", status_code=404, error_code="decision_settings_not_found"
                ),
            }
        )
        args = _build_parser().parse_args(
            ["optimizations", "show", "op_abc", "--text", "--wright-map", "--decision-settings"]
        )
        handle_show(mock_client, args)
        out = capsys.readouterr().out
        assert "Wright map: none. The run has not completed, or fewer than two candidates carry" in out
        assert "Decision settings: none. Only a ReAnchor run has them." in out


class TestOptimizationsShowOverHTTP:
    """The flags read the routes serve mounts, over a real client."""

    def test_the_flags_send_the_three_reads(self):
        paths: list[str] = []

        def handle(request: httpx.Request) -> httpx.Response:
            paths.append(request.url.path)
            if request.url.path.endswith("/wright-map"):
                return httpx.Response(200, json=_WRIGHT_MAP)
            if request.url.path.endswith("/decision-settings"):
                return httpx.Response(
                    404,
                    json={"error": "no ReAnchor run with this id", "error_code": "decision_settings_not_found"},
                )
            return httpx.Response(200, json={"run_id": "op_abc"})

        real = httpx.Client
        with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
            client = ApiClient(api_key="k", endpoint="http://serve.test")
            result = handle_show(
                client,
                _build_parser().parse_args(["optimizations", "show", "op_abc", "--wright-map", "--decision-settings"]),
            )
        assert paths == [
            "/api/v1/optimizations/op_abc",
            "/api/v1/optimizations/op_abc/wright-map",
            "/api/v1/optimizations/op_abc/decision-settings",
        ]
        assert result == {"run_id": "op_abc", "wright_map": _WRIGHT_MAP, "decision_settings": None}

    def test_text_prints_the_priced_floor_and_the_breakdown(self, mock_client, capsys):
        mock_client.get.return_value = {
            "run_id": "op_abc",
            "status": "completed",
            "program_name": "trend-finder",
            "derived_total_cost": {
                "amount": None,
                "resolved_amount": "289.740000001",
                "availability": "no_evidence",
                "coverage": {"canonical_calls": 400, "unpriced_calls": 12, "traces_without_calls": 1},
            },
            "cost_attribution": [
                {
                    "execution_role": "reflection",
                    "binding": None,
                    "model": "claude-opus-5-5",
                    "cost": {"amount": "4.82", "availability": "available", "coverage": {"canonical_calls": 5}},
                },
                {
                    "execution_role": "rollout",
                    "binding": "judge",
                    "model": "typesafe/jev-latest",
                    "cost": {
                        "amount": None,
                        "resolved_amount": "0.00005",
                        "availability": "no_evidence",
                        "coverage": {"canonical_calls": 26303, "unpriced_calls": 5},
                    },
                },
            ],
        }
        args = _build_parser().parse_args(["optimizations", "show", "op_abc", "--text"])
        assert handle_show(mock_client, args) is None
        out = capsys.readouterr().out
        assert "op_abc  completed  trend-finder" in out
        assert "Cost: at least $289.74 (12 calls unpriced, 1 trace made no model call)" in out
        assert re.search(r"Reflection · claude-opus-5-5\s+5 calls\s+\$4\.82", out)
        assert re.search(r"Rollout · judge · typesafe/jev-latest\s+26,303 calls, 5 unpriced\s+at least <\$0\.0001", out)

    # One setting set apart, as a hosted run's effective config and a local run's
    # recorded config each state it. Serve answers the config as JSON text.
    _HOSTED_CONFIG = {
        "max_metric_calls": 120,
        "reflection_model": "openai/gpt-4o",
        "reflection_sampling": {"temperature": 1.0},
        "candidate_selection_strategy": "pareto",
        "reflection_minibatch_size": 6,
        "seed": 0,
        "component_selector": "round_robin",
        "perfect_score": 1.0,
        "skip_perfect_score": True,
        "use_merge": True,
        "max_merge_invocations": 5,
        "add_format_failure_as_feedback": False,
    }
    _LOCAL_CONFIG = {
        **_HOSTED_CONFIG,
        "reflection_minibatch_size": None,
        "batch_sampler": "FailureWeightedSampler",
        "failure_score": 0.0,
        "log_dir": "runs/mb6",
        "components": [{"name": "predict", "inputs": ["question"], "outputs": ["answer"]}],
    }

    def _settings_text(self, mock_client, capsys, config: dict) -> list[str]:
        mock_client.get.return_value = {"run_id": "op_abc", "status": "completed", "config": json.dumps(config)}
        handle_show(mock_client, _build_parser().parse_args(["optimizations", "show", "op_abc", "--text"]))
        out = capsys.readouterr().out
        assert "Settings:" in out
        return out.split("Settings:\n", 1)[1].split("\n\n", 1)[0].splitlines()

    def test_text_prints_hosted_and_local_settings_in_one_shape(self, mock_client, capsys):
        hosted = self._settings_text(mock_client, capsys, self._HOSTED_CONFIG)
        local = self._settings_text(mock_client, capsys, self._LOCAL_CONFIG)

        def keys(lines: list[str]) -> list[str]:
            return [line.split()[0] for line in lines]

        # The settings both runs hold print in one order, so the two read side by side.
        shared = [key for key in keys(local) if key in keys(hosted)]
        assert shared == keys(hosted)
        assert keys(hosted)[:3] == ["max_metric_calls", "reflection_model", "reflection_sampling"]
        assert re.search(r"^  reflection_minibatch_size\s+6$", "\n".join(hosted), re.M)
        assert re.search(r"^  reflection_minibatch_size\s+none$", "\n".join(local), re.M)
        assert re.search(r"^  batch_sampler\s+FailureWeightedSampler$", "\n".join(local), re.M)
        assert re.search(r'^  reflection_sampling\s+\{"temperature": 1\.0\}$', "\n".join(local), re.M)
        assert re.search(r"^  log_dir\s+runs/mb6$", "\n".join(local), re.M)
        assert "components" not in keys(local), "the program's components are not a setting"

    def test_text_says_when_a_run_recorded_no_settings(self, mock_client, capsys):
        mock_client.get.return_value = {"run_id": "op_abc", "status": "completed", "config": "{}"}
        handle_show(mock_client, _build_parser().parse_args(["optimizations", "show", "op_abc", "--text"]))
        assert "Settings: none recorded" in capsys.readouterr().out

    @pytest.mark.parametrize(
        ("cost", "shown"),
        [
            ({"amount": "8.95", "availability": "available"}, "Cost: $8.95"),
            ({"amount": "0", "availability": "available"}, "Cost: $0.0000"),
            ({"amount": None, "availability": "no_evidence", "coverage": {"unpriced_calls": 3}}, "Cost: Not priced"),
            ({"amount": None, "resolved_amount": "1", "availability": "pending"}, "Cost: Not priced"),
            (None, "Cost: Not priced"),
        ],
    )
    def test_text_prints_full_and_unpriced_costs(self, mock_client, capsys, cost, shown):
        mock_client.get.return_value = {"run_id": "op_abc", "status": "completed", "derived_total_cost": cost}
        handle_show(mock_client, _build_parser().parse_args(["optimizations", "show", "op_abc", "--text"]))
        out = capsys.readouterr().out
        assert shown in out
        assert "ROLE" not in out


class TestOptimizationsIterations:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"iterations": []}
        args = _build_parser().parse_args(["optimizations", "iterations", "abc"])
        handle_iterations(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/optimizations/abc/iterations", params=None)

    def test_full_asks_for_each_proposals_texts(self, mock_client):
        """`--full` returns what each iteration proposed and what it started from,
        rejected proposals included, which the candidates route never holds."""
        mock_client.get.return_value = {"iterations": []}
        args = _build_parser().parse_args(["optimizations", "iterations", "abc", "--full"])
        handle_iterations(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/abc/iterations", params={"include": "instructions"}
        )


class TestOptimizationsCandidates:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"candidates": []}
        args = _build_parser().parse_args(["optimizations", "candidates", "abc"])
        handle_candidates(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/optimizations/abc/candidates", params=None)

    def test_full_asks_for_the_instruction_text(self, mock_client):
        """`--full` is the only way to see what an optimization actually wrote.

        The route omits the program text unless asked, because the blobs dwarf
        the metrics beside them — so a missing `include` is not a smaller
        response, it is a different question answered."""
        mock_client.get.return_value = {"candidates": []}
        args = _build_parser().parse_args(["optimizations", "candidates", "abc", "--full"])
        handle_candidates(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/abc/candidates", params={"include": "instructions"}
        )


class TestOptimizationsFailingExamples:
    def test_default_uses_min_failures(self, mock_client):
        mock_client.get.return_value = {"families": [], "total": 0}
        args = argparse.Namespace(program="RAG", min_failures=2, all_models=False)
        handle_failing_examples(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/failing-examples",
            params={"program": "RAG", "min_failures": 2},
        )

    def test_custom_min_failures(self, mock_client):
        mock_client.get.return_value = {"families": []}
        args = argparse.Namespace(program="RAG", min_failures=3, all_models=False)
        handle_failing_examples(mock_client, args)
        assert mock_client.get.call_args[1]["params"]["min_failures"] == 3

    def test_all_flag_overrides_min_failures(self, mock_client):
        mock_client.get.return_value = {"families": []}
        args = argparse.Namespace(program="RAG", min_failures=2, all_models=True)
        handle_failing_examples(mock_client, args)
        params = mock_client.get.call_args[1]["params"]
        assert params == {"program": "RAG", "all": "true"}
        assert "min_failures" not in params


class TestOptimizationsDatasetAnalysis:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"total_examples": 0}
        args = argparse.Namespace(id="op_abc")
        handle_dataset_analysis(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/optimizations/op_abc/dataset-analysis")


class TestOptimizationsCancel:
    def test_posts_to_the_cancel_route(self, mock_client):
        mock_client.post.return_value = {"optimization_id": "op_abc", "status": "cancelled"}
        args = argparse.Namespace(id="op_abc")
        result = handle_cancel(mock_client, args)
        mock_client.post.assert_called_once_with("/api/v1/optimizations/op_abc/cancel")
        assert result == {"optimization_id": "op_abc", "status": "cancelled"}

    def test_parses_from_the_command_line(self):
        args = _build_parser().parse_args(["optimizations", "cancel", "op_abc"])
        assert args.func is handle_cancel
        assert args.id == "op_abc"


class TestOptimizationsPauseAndResume:
    @pytest.mark.parametrize(("verb", "handler"), [("pause", handle_pause), ("resume", handle_resume)])
    def test_posts_to_the_runs_route(self, mock_client, verb, handler):
        mock_client.post.return_value = {"optimization_id": "op_abc", "status": "pausing"}
        result = handler(mock_client, argparse.Namespace(id="op_abc"))
        mock_client.post.assert_called_once_with(f"/api/v1/optimizations/op_abc/{verb}")
        assert result == {"optimization_id": "op_abc", "status": "pausing"}

    @pytest.mark.parametrize(("verb", "handler"), [("pause", handle_pause), ("resume", handle_resume)])
    def test_parses_from_the_command_line(self, verb, handler):
        args = _build_parser().parse_args(["optimizations", verb, "op_abc"])
        assert args.func is handler
        assert args.id == "op_abc"

    @pytest.mark.parametrize("status", ["pausing", "paused"])
    def test_a_pausing_or_paused_run_is_open(self, status):
        assert status in optimizations._OPEN_STATUSES


_STARTED = {
    "optimization_id": "op_child",
    "status": "queued",
    "deployment_id": "d_candidate",
    "optimizer": "gepa",
    "continued_from_run_id": "op_abc",
    "continued_from_candidate_id": "ca_U0IdawjhyJbz",
    "candidate_score": 1.0,
    "candidate_instructions": {"self": "Answer with the word `correct`.\nThen stop."},
}


class _Result:
    """Stand-in for the DeployedProgram that optimization.wait_for_continuation() returns."""

    deployment_id = "d_best"
    score = 1.0


def _client_with_account(mock_client):
    mock_client._endpoint = "http://localhost:3000"
    mock_client._api_key = "ct_test_key"
    return mock_client


class TestOptimizationsContinue:
    """`continue` runs an optimization as `cmpnd optimize` does: it waits, and prints the same result."""

    def _run(self, mock_client, argv, started=_STARTED):
        args = _build_parser().parse_args(["optimizations", "continue", "op_abc", *argv])
        assert args.func is handle_continue
        with (
            mock.patch("cmpnd.optimization.start_continuation", autospec=True, return_value=started) as m_start,
            mock.patch("cmpnd.optimization.wait_for_continuation", autospec=True, return_value=_Result()) as m_wait,
        ):
            returned = handle_continue(_client_with_account(mock_client), args)
        return returned, m_start, m_wait

    def test_it_takes_a_proposal_budget(self, mock_client):
        _, m_start, _ = self._run(mock_client, ["--max-proposals", "5"])
        kwargs = m_start.call_args.kwargs
        assert (kwargs["max_proposals"], kwargs["max_metric_calls"], kwargs["auto"]) == (5, None, None)

    def test_it_waits_and_prints_the_best_program_as_optimize_does(self, mock_client, capsys):
        returned, m_start, m_wait = self._run(
            mock_client, ["--candidate", "ca_U0IdawjhyJbz", "--max-metric-calls", "30"]
        )
        assert returned is None
        assert m_start.call_args.args == ("op_abc",)
        kwargs = m_start.call_args.kwargs
        assert (kwargs["candidate"], kwargs["max_metric_calls"], kwargs["auto"]) == ("ca_U0IdawjhyJbz", 30, None)
        assert (kwargs["cfg"].api_key, kwargs["cfg"].endpoint) == ("ct_test_key", "http://localhost:3000")
        assert m_wait.call_args.args == (_STARTED,)
        out, err = capsys.readouterr()
        assert out == "d_best\n"
        assert "continuing op_abc from ca_U0IdawjhyJbz (score 1.000): Answer with the word `correct`." in err
        assert "optimizing with gepa" in err
        assert "best score: 1.0" in err

    def test_json_prints_optimizes_summary_and_the_lineage(self, mock_client, capsys):
        self._run(mock_client, ["--auto", "light", "--json"])
        assert json.loads(capsys.readouterr().out) == {
            "best_deployment_id": "d_best",
            "best_score": 1.0,
            "optimization_id": "op_child",
            "continued_from_run_id": "op_abc",
            "continued_from_candidate_id": "ca_U0IdawjhyJbz",
        }

    def test_a_sweep_names_its_model_and_looks_up_its_credential(self, mock_client, capsys):
        """`--model` makes the continuation a sweep, and `--provider` is looked up as `optimize` looks it up."""
        bedrock = cmpnd.credentials._mint("bedrock", ("converse",), "https://bedrock-runtime.us-east-1.amazonaws.com")
        swept = {**_STARTED, "model": "bedrock/us.amazon.nova-micro-v1:0", "credential_name": "bedrock"}
        with mock.patch("cmpnd.credentials._get", autospec=True, return_value=bedrock) as m_get:
            _, m_start, _ = self._run(
                mock_client,
                [
                    "--model",
                    "bedrock/us.amazon.nova-micro-v1:0",
                    "--provider",
                    "bedrock",
                    "--auto",
                    "light",
                    "--json",
                ],
                started=swept,
            )
        name, connect, _ = m_get.call_args.args
        assert name == "bedrock"
        transport = connect()
        assert (transport._api_key, transport._endpoint) == ("ct_test_key", "http://localhost:3000")
        kwargs = m_start.call_args.kwargs
        assert (kwargs["model"], kwargs["credential_name"]) == ("bedrock/us.amazon.nova-micro-v1:0", "bedrock")
        out, err = capsys.readouterr()
        assert "on bedrock/us.amazon.nova-micro-v1:0 with the provider bedrock" in err
        summary = json.loads(out)
        assert (summary["model"], summary["credential_name"]) == ("bedrock/us.amazon.nova-micro-v1:0", "bedrock")

    def test_a_new_reflection_model_names_itself_and_looks_up_its_provider(self, mock_client, capsys):
        """`--reflection-provider` is looked up as `--provider` is, apart from the student's."""
        anthropic = cmpnd.credentials._mint("anthropic", ("chat_completions",), "https://api.anthropic.com")
        reflecting = {
            **_STARTED,
            "reflection_model": "anthropic/claude-opus-4",
            "reflection_credential_name": "anthropic",
        }
        with mock.patch("cmpnd.credentials._get", autospec=True, return_value=anthropic) as m_get:
            _, m_start, _ = self._run(
                mock_client,
                [
                    "--reflection-model",
                    "anthropic/claude-opus-4",
                    "--reflection-provider",
                    "anthropic",
                    "--auto",
                    "light",
                    "--json",
                ],
                started=reflecting,
            )
        assert m_get.call_args.args[0] == "anthropic"
        kwargs = m_start.call_args.kwargs
        assert (kwargs["reflection_model"], kwargs["reflection_credential_name"]) == (
            "anthropic/claude-opus-4",
            "anthropic",
        )
        assert (kwargs["model"], kwargs["credential_name"]) == (None, None)
        out, err = capsys.readouterr()
        assert "reflecting with anthropic/claude-opus-4 on the provider anthropic" in err
        summary = json.loads(out)
        assert (summary["reflection_model"], summary["reflection_credential_name"]) == (
            "anthropic/claude-opus-4",
            "anthropic",
        )

    def test_an_unknown_reflection_provider_is_refused_before_the_continuation(self, mock_client):
        args = _build_parser().parse_args(
            ["optimizations", "continue", "op_abc", "--reflection-provider", "anthropc", "--auto", "light"]
        )
        missing = cmpnd.credentials.ProviderNotFound("anthropc", ["anthropic"], "anthropic")
        with (
            mock.patch("cmpnd.credentials._get", autospec=True, side_effect=missing),
            mock.patch("cmpnd.optimization.start_continuation", autospec=True) as m_start,
            pytest.raises(CliError, match="--reflection-provider anthropc"),
        ):
            handle_continue(_client_with_account(mock_client), args)
        m_start.assert_not_called()

    def test_lm_overrides_set_the_students_settings_and_name_themselves(self, mock_client, capsys):
        """`--lm-override` builds `cmpnd.LMOverrides` as `cmpnd deploy` does, and the receipt names them."""
        tuned = {**_STARTED, "lm_overrides": {"reasoning_effort": "high", "max_tokens": 2000}}
        _, m_start, _ = self._run(
            mock_client,
            ["--lm-override", "reasoning_effort=high", "--lm-override", "max_tokens=2000", "--auto", "light", "--json"],
            started=tuned,
        )
        overrides = m_start.call_args.kwargs["lm_overrides"]
        assert overrides == cmpnd.LMOverrides(reasoning_effort="high", max_tokens=2000)
        out, err = capsys.readouterr()
        assert "with the student settings max_tokens=2000, reasoning_effort=high" in err
        assert json.loads(out)["lm_overrides"] == {"reasoning_effort": "high", "max_tokens": 2000}

    def test_a_continuation_with_no_lm_overrides_sends_none(self, mock_client, capsys):
        _, m_start, _ = self._run(mock_client, ["--auto", "light"])
        assert m_start.call_args.kwargs["lm_overrides"] is None
        assert "student settings" not in capsys.readouterr().err

    @pytest.mark.parametrize(
        ("argv", "message"),
        [
            (["--lm-override", "temprature=0.2"], "temperature"),
            (["--lm-override", "max_tokens=lots"], "max_tokens takes an integer"),
        ],
        ids=["an unknown key", "a value of the wrong type"],
    )
    def test_an_lm_override_the_parser_cannot_read_is_refused(self, argv, message, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["optimizations", "continue", "op_abc", "--auto", "light", *argv])
        assert message in capsys.readouterr().err

    def test_a_continuation_with_no_model_sends_none(self, mock_client, capsys):
        _, m_start, _ = self._run(mock_client, ["--auto", "light"])
        kwargs = m_start.call_args.kwargs
        assert (kwargs["model"], kwargs["credential_name"]) == (None, None)
        assert (kwargs["reflection_model"], kwargs["reflection_credential_name"]) == (None, None)
        assert "reflecting with" not in capsys.readouterr().err

    def test_an_unknown_credential_is_refused_before_the_continuation(self, mock_client):
        args = _build_parser().parse_args(
            ["optimizations", "continue", "op_abc", "--provider", "bedrok", "--auto", "light"]
        )
        missing = cmpnd.credentials.ProviderNotFound("bedrok", ["bedrock"], "bedrock")
        with (
            mock.patch("cmpnd.credentials._get", autospec=True, side_effect=missing),
            mock.patch("cmpnd.optimization.start_continuation", autospec=True) as m_start,
            pytest.raises(CliError, match="--provider bedrok"),
        ):
            handle_continue(_client_with_account(mock_client), args)
        m_start.assert_not_called()

    def test_async_returns_the_queued_run_without_waiting(self, mock_client):
        returned, m_start, m_wait = self._run(mock_client, ["--auto", "light", "--async"])
        assert returned == _STARTED
        assert m_start.call_args.kwargs["candidate"] is None
        m_wait.assert_not_called()

    @pytest.mark.parametrize(
        "argv",
        [[], ["--auto", "light", "--max-metric-calls", "5"]],
        ids=["no budget", "two budgets"],
    )
    def test_a_budget_is_refused_as_optimize_refuses_it(self, mock_client, argv):
        """The SDK checks the budget, so `continue` words its refusal as `optimize` does.

        A continuation takes no config, so the refusal leaves out optimize's config clause.
        """
        args = _build_parser().parse_args(["optimizations", "continue", "op_abc", *argv])
        with pytest.raises(CliError, match="budget") as refused:
            handle_continue(_client_with_account(mock_client), args)
        message = str(refused.value)
        assert "max_metric_calls" in message and "auto" in message
        assert "config" not in message and "max_full_evals" not in message
        mock_client.post.assert_not_called()

    def test_an_unknown_auto_size_is_refused_at_parse_time(self):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["optimizations", "continue", "op_abc", "--auto", "enormous"])

    def test_label_sends_the_runs_labels_on_the_wire(self, monkeypatch):
        """`--label` folds as on `cmpnd run`, and the continue body carries the map."""
        seen: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(201, json=_STARTED)

        real = _http.new_client
        monkeypatch.setattr(_http, "new_client", lambda **kw: real(transport=httpx.MockTransport(answer), **kw))
        args = _build_parser().parse_args(
            [
                "optimizations",
                "continue",
                "op_abc",
                "--auto",
                "light",
                "--async",
                "--label",
                "experiment=sweep",
                "--label",
                "teams=search",
                "--label",
                "teams=support",
            ]
        )
        client = ApiClient("ct_test_key", "http://serve.test")
        assert handle_continue(client, args) == _STARTED
        (request,) = seen
        assert (request.method, request.url.path) == ("POST", "/api/v1/optimizations/op_abc/continue")
        assert json.loads(request.content) == {
            "auto": "light",
            "labels": {"experiment": "sweep", "teams": ["search", "support"]},
        }

    def test_without_label_the_body_names_no_labels(self, mock_client):
        _, m_start, _ = self._run(mock_client, ["--auto", "light"])
        assert m_start.call_args.kwargs["labels"] is None

    @pytest.mark.parametrize(
        ("argv", "message"),
        [
            (["--label", "cmpnd.optimization.phase=metric"], "--label: label key 'cmpnd.optimization.phase' is in"),
            (["--label", "m=" + "v" * 300], "--label: label 'm' holds a value of 300 bytes, past the 256-byte cap"),
        ],
    )
    def test_a_label_past_a_rule_is_refused_before_the_continuation(self, mock_client, argv, message):
        args = _build_parser().parse_args(["optimizations", "continue", "op_abc", "--auto", "light", *argv])
        with (
            mock.patch("cmpnd.optimization.start_continuation", autospec=True) as m_start,
            pytest.raises(CliError, match=re.escape(message)),
        ):
            handle_continue(_client_with_account(mock_client), args)
        m_start.assert_not_called()


class TestOptimizationsDeploy:
    """`deploy` asks for the version that runs one candidate and prints its id."""

    _ANSWER = {"deployment_id": "d_version", "status": "pending", "program_id": "p_1", "created": True}

    def _deploy(self, monkeypatch, argv, status=201, body=None):
        seen: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(status, json=self._ANSWER if body is None else body)

        real = _http.new_client
        monkeypatch.setattr(_http, "new_client", lambda **kw: real(transport=httpx.MockTransport(answer), **kw))
        args = _build_parser().parse_args(["optimizations", "deploy", "op_abc", *argv])
        assert args.func is optimizations.handle_deploy
        return optimizations.handle_deploy(ApiClient("ct_test_key", "http://serve.test"), args), seen

    def test_it_posts_the_route_and_prints_the_version(self, monkeypatch, capsys):
        returned, seen = self._deploy(monkeypatch, ["--candidate", "ca_one"])
        assert returned is None
        (request,) = seen
        assert (request.method, request.url.path) == ("POST", "/api/v1/optimizations/op_abc/candidates/ca_one/deploy")
        out, err = capsys.readouterr()
        assert out.strip() == "d_version"
        assert (
            "Created d_version from ca_one of op_abc. To send runs to it, point a tag at it: "
            "`cmpnd programs tag <program> <tag> d_version`." in err
        )

    def test_the_tag_hint_comes_from_the_hint_helper(self, monkeypatch):
        real = top.hint_programs
        with mock.patch.object(top, "hint_programs", autospec=True, side_effect=real) as hint:
            self._deploy(monkeypatch, ["--candidate", "ca_one"])
        hint.assert_called_once_with("tag", "<program>", "<tag>", "d_version")

    def test_an_existing_version_says_so(self, monkeypatch, capsys):
        self._deploy(monkeypatch, ["--candidate", "ca_one"], status=200, body={**self._ANSWER, "created": False})
        out, err = capsys.readouterr()
        assert out.strip() == "d_version"
        assert "ca_one already has a deployment, d_version." in err

    def test_json_prints_the_answer(self, monkeypatch):
        returned, _ = self._deploy(monkeypatch, ["--candidate", "ca_one", "--json"])
        assert returned == self._ANSWER

    def test_a_refusal_is_a_cli_error(self, monkeypatch):
        body = {"error": "optimization op_abc did not start from a deployment", "error_code": "no_deployment"}
        with pytest.raises(CliError, match="did not start from a deployment"):
            self._deploy(monkeypatch, ["--candidate", "ca_one"], status=409, body=body)

    def test_a_missing_candidate_is_refused_before_any_request(self, monkeypatch):
        def fail(**kw):
            raise AssertionError("a request went out")

        monkeypatch.setattr(_http, "new_client", fail)
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["optimizations", "deploy", "op_abc"])


class TestOptimizationsDelete:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.delete.return_value = None
        args = argparse.Namespace(id="op_abc")
        result = handle_delete(mock_client, args)
        mock_client.delete.assert_called_once_with("/api/v1/optimizations/op_abc")
        assert result == {"deleted": "op_abc"}

    def test_parses_from_the_command_line(self):
        args = _build_parser().parse_args(["optimizations", "delete", "op_abc"])
        assert args.func is handle_delete
        assert args.id == "op_abc"

    def test_help_states_which_runs_can_be_deleted(self, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["optimizations", "--help"])
        listing = " ".join(capsys.readouterr().out.split())
        assert "completed, cancelled, failed, interrupted or paused" in listing
        assert "Cancel a running, pausing or queued run" in listing

    def test_a_run_in_progress_surfaces_serves_message(self, monkeypatch):
        sent: list[httpx.Request] = []
        refusal = {
            "error": "optimization run is running; cancel it before you delete it",
            "error_code": "optimization_in_progress",
            "code": "optimization_in_progress",
            "status": "running",
            "optimization_id": "op_abc",
        }

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(409, json=refusal)

        real = httpx.Client
        monkeypatch.setattr(httpx, "Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)))
        client = ApiClient(api_key="test-key", endpoint="http://localhost:3000")
        with pytest.raises(CliError, match="cancel it before you delete it"):
            handle_delete(client, argparse.Namespace(id="op_abc"))
        assert [(r.method, r.url.path) for r in sent] == [("DELETE", "/api/v1/optimizations/op_abc")]


class TestOptimizationsCompare:
    def test_sends_the_comparability_key(self, mock_client):
        mock_client.get.return_value = {"run_count": 3}
        parser = _build_parser()
        args = parser.parse_args(
            [
                "optimizations",
                "compare",
                "--component-signature-hash",
                "c0ffee",
                "--valset-identity-hash",
                "va15e7",
            ]
        )
        assert args.func is handle_compare
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/compare",
            params={"component_signature_hash": "c0ffee", "valset_identity_hash": "va15e7"},
        )

    def test_metric_hash_is_optional(self, mock_client):
        mock_client.get.return_value = {"run_count": 1}
        parser = _build_parser()
        args = parser.parse_args(
            [
                "optimizations",
                "compare",
                "--component-signature-hash",
                "c0ffee",
                "--valset-identity-hash",
                "va15e7",
                "--metric-hash",
                "m3tr1c",
            ]
        )
        args.func(mock_client, args)
        assert mock_client.get.call_args[1]["params"]["metric_hash"] == "m3tr1c"

    def test_missing_key_half_is_refused_before_the_request(self, mock_client):
        parser = _build_parser()
        args = parser.parse_args(["optimizations", "compare", "--component-signature-hash", "c0ffee"])
        with pytest.raises(CliError):
            args.func(mock_client, args)
        mock_client.get.assert_not_called()


class TestOptimizationsCompareFailedExamples:
    def test_uses_the_nested_route(self, mock_client):
        mock_client.get.return_value = {"examples": [], "total": 0}
        parser = _build_parser()
        args = parser.parse_args(
            [
                "optimizations",
                "compare",
                "failed-examples",
                "--component-signature-hash",
                "c0ffee",
                "--valset-identity-hash",
                "va15e7",
            ]
        )
        assert args.func is handle_compare_failed_examples
        args.func(mock_client, args)
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/compare/failed-examples",
            params={
                "component_signature_hash": "c0ffee",
                "valset_identity_hash": "va15e7",
                "min_failures": 2,
            },
        )

    def test_custom_min_failures(self, mock_client):
        mock_client.get.return_value = {"examples": []}
        parser = _build_parser()
        args = parser.parse_args(
            [
                "optimizations",
                "compare",
                "failed-examples",
                "--component-signature-hash",
                "c0ffee",
                "--valset-identity-hash",
                "va15e7",
                "--min-failures",
                "4",
            ]
        )
        args.func(mock_client, args)
        assert mock_client.get.call_args[1]["params"]["min_failures"] == 4

    def test_no_flat_spelling_beside_failing_examples(self):
        """`failed-examples` stays nested under `compare`.

        Flat, it would sit one letter from `optimizations failing-examples` —
        a different concept (a program's datapoints failing across every one of
        its optimizations) that no user would tell apart by name.
        """
        parser = _build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["optimizations", "failed-examples"])


# An open GEPA run 28 minutes in, with a budget of 30 metric calls, as serve answers it
# once the heartbeat reports its iterations and candidates.
_OPEN_RUN = {
    "run_id": "op_OpenBBBBBBBB",
    "status": "running",
    "program_name": "headline-ranker",
    "optimizer_type": "gepa",
    "model_name": "openai/deepseek-4.1-flash",
    "reflection_model_name": "openai/deepseek-4.1-flash",
    "start_time": "2026-11-04T11:26:02Z",
    "total_metric_calls": 18,
    "current_metric_calls": 18,
    "max_metric_calls": 30,
    "total_candidates": 2,
    "candidates_accepted": 1,
    "candidates_rejected": 1,
    "best_score": 0.557,
}
_SETTLED_RUN = {
    "run_id": "op_SettledAAAAA",
    "status": "completed",
    "program_name": "headline-ranker",
    "optimizer_type": "gepa",
    "start_time": "2026-11-03T09:00:00Z",
    "total_metric_calls": 33,
    "max_metric_calls": 30,
    "total_candidates": 3,
    "best_score": 0.567,
}


def _text(argv: list[str]) -> argparse.Namespace:
    return _build_parser().parse_args(["optimizations", *argv])


class TestOptimizationsListText:
    def test_json_stays_the_default(self, mock_client):
        mock_client.post.return_value = {"optimization_runs": [_OPEN_RUN]}
        result = handle_list(mock_client, _text(["list"]))
        assert result == {"optimization_runs": [_OPEN_RUN]}

    def test_a_row_shows_its_status_and_an_open_runs_live_progress(self, mock_client, capsys):
        mock_client.post.return_value = {"optimization_runs": [_OPEN_RUN, _SETTLED_RUN], "total": 2}
        assert handle_list(mock_client, _text(["list", "--text"])) is None
        lines = capsys.readouterr().out.splitlines()
        header, open_row, settled_row = lines[0], lines[1], lines[2]
        for column in ("RUN", "STATUS", "PROGRAM", "METRIC CALLS", "ACCEPTED/REJECTED", "BEST"):
            assert column in header, header
        assert "op_OpenBBBBBBBB" in open_row and "running" in open_row
        assert "18/30" in open_row and "1/1" in open_row and "0.557" in open_row
        assert "op_SettledAAAAA" in settled_row and "completed" in settled_row
        assert "33/30" in settled_row and "0.567" in settled_row

    def test_a_counter_the_run_never_reported_reads_as_a_dash(self, mock_client, capsys):
        run = {k: v for k, v in _OPEN_RUN.items() if k not in ("candidates_accepted", "candidates_rejected")}
        mock_client.post.return_value = {"optimization_runs": [run]}
        handle_list(mock_client, _text(["list", "--text"]))
        row = capsys.readouterr().out.splitlines()[1]
        assert " - " in row and "0/0" not in row, row

    def test_a_best_score_the_run_has_not_recorded_reads_as_a_dash(self, mock_client, capsys):
        unrecorded = {**_OPEN_RUN, "best_score": 0, "best_score_recorded": False}
        measured_zero = {**_SETTLED_RUN, "best_score": 0, "best_score_recorded": True}
        mock_client.post.return_value = {"optimization_runs": [unrecorded, measured_zero]}
        handle_list(mock_client, _text(["list", "--text"]))
        lines = capsys.readouterr().out.splitlines()
        header, open_row, settled_row = lines[0], lines[1], lines[2]
        best = header.index("BEST")
        assert open_row[best:].split()[0] == "-", open_row
        assert settled_row[best:].split()[0] == "0.000", settled_row

    def test_an_older_serve_without_the_flag_keeps_showing_its_score(self, mock_client, capsys):
        older = {k: v for k, v in _OPEN_RUN.items() if k != "best_score_recorded"}
        mock_client.post.return_value = {"optimization_runs": [{**older, "best_score": 0}]}
        handle_list(mock_client, _text(["list", "--text"]))
        header, row = capsys.readouterr().out.splitlines()[:2]
        assert row[header.index("BEST") :].split()[0] == "0.000", row

    def test_a_run_shows_its_proposals_beside_its_metric_calls(self, mock_client, capsys):
        """A run with a proposal budget reads K/N, one that reported only its count reads
        K, and one that reported neither reads a dash."""
        budgeted = {**_OPEN_RUN, "max_proposals": 10, "current_proposals": 3}
        counted = {**_SETTLED_RUN, "max_proposals": None, "current_proposals": 7}
        mock_client.post.return_value = {"optimization_runs": [budgeted, counted, _SETTLED_RUN]}
        handle_list(mock_client, _text(["list", "--text"]))
        lines = capsys.readouterr().out.splitlines()
        header = lines[0]
        assert "PROPOSALS" in header, header
        column = header.index("PROPOSALS")
        assert [line[column:].split()[0] for line in lines[1:4]] == ["3/10", "7", "-"]

    def test_a_run_past_its_budget_says_why(self, mock_client, capsys):
        """The budget stops the search between iterations, so a settled run can count more
        metric calls than its budget. The table says so under the rows."""
        mock_client.post.return_value = {"optimization_runs": [_OPEN_RUN, _SETTLED_RUN], "total": 2}
        handle_list(mock_client, _text(["list", "--text"]))
        out = capsys.readouterr().out
        assert "finishes the iteration in flight" in out, out

    def test_runs_within_their_budget_print_no_budget_note(self, mock_client, capsys):
        mock_client.post.return_value = {"optimization_runs": [_OPEN_RUN], "total": 1}
        handle_list(mock_client, _text(["list", "--text"]))
        assert "iteration in flight" not in capsys.readouterr().out

    def test_the_budget_flag_says_the_count_can_pass_it(self, capsys):
        """`--max-metric-calls` counts the same metric calls the run reports, and its help
        says the iteration in flight can take the count past it. `cmpnd optimize`
        and `optimizations continue` share the text."""
        assert "iteration in flight" in top.MAX_METRIC_CALLS_HELP
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["optimizations", "continue", "-h"])
        assert "iteration in flight" in " ".join(capsys.readouterr().out.split())

    def test_queued_runs_render_in_line_order(self, mock_client, capsys):
        mock_client.get.return_value = {
            "optimizations": [
                {"optimization_id": "op_1", "status": "queued", "optimizer": "gepa", "position": 1},
            ]
        }
        handle_list(mock_client, _text(["list", "--status", "queued", "--text"]))
        out = capsys.readouterr().out
        assert "op_1" in out and "queued" in out and "gepa" in out


class TestOptimizationsIterationsText:
    _ITERATIONS = {
        "iterations": [
            # A point from a producer that reported only the score.
            {"idx": 1, "label": "Iter 1", "score": "0.560", "parent_minibatch_score": 0.56, "eval_trace_ids": []},
            {
                "idx": 2,
                "label": "Iter 2 · candidate 1",
                "score": "0.604",
                "candidate_idx": "1",
                "parent_candidate_idx": 1,
                "parent_minibatch_score": 0.6036,
                "proposal_minibatch_score": 0.3895,
                "accepted": False,
                "batch_size": "3",
                "duration": "6m 52s",
                "duration_ms": 412000,
                "eval_trace_ids": [],
            },
            {
                "idx": 3,
                "label": "Iter 3 · candidate 0",
                "score": "0.389",
                "candidate_idx": "0",
                "parent_candidate_idx": 0,
                "parent_minibatch_score": 0.389,
                "proposal_minibatch_score": 0.7,
                "accepted": True,
                "result_candidate_idx": 2,
                "validation_score": 0.567,
                "batch_size": "3",
                "duration": "5m 1s",
                "duration_ms": 301000,
                "eval_trace_ids": [],
            },
        ],
        "total": 3,
    }

    def test_json_stays_the_default(self, mock_client):
        mock_client.get.return_value = self._ITERATIONS
        assert handle_iterations(mock_client, _text(["iterations", "op_1"])) == self._ITERATIONS

    def test_each_iteration_says_what_it_did(self, mock_client, capsys):
        mock_client.get.return_value = self._ITERATIONS
        assert handle_iterations(mock_client, _text(["iterations", "op_1", "--text"])) is None
        lines = capsys.readouterr().out.splitlines()
        header = lines[0]
        for column in ("ITER", "PARENT", "BATCH", "PARENT SCORE", "PROPOSAL SCORE", "VERDICT", "CANDIDATE", "DURATION"):
            assert column in header, header
        rejected, accepted = lines[2], lines[3]
        assert "0.604" in rejected and "0.390" in rejected and "rejected" in rejected and "6m 52s" in rejected
        assert "accepted" in accepted and "0.700" in accepted and "5m 1s" in accepted
        # The accepted proposal became candidate 2, with its validation score.
        assert "2 (0.567)" in accepted, accepted

    def test_each_iteration_says_why_and_a_merge_names_both_parents(self, mock_client, capsys):
        payload = json.loads(json.dumps(self._ITERATIONS))
        payload["iterations"][1]["rejection_reason"] = "New subsample score 1.17 is not better than old score 1.81"
        payload["iterations"][2].update(parent_indices=[1, 2], merge=True)
        mock_client.get.return_value = payload
        handle_iterations(mock_client, _text(["iterations", "op_1", "--text"]))
        lines = capsys.readouterr().out.splitlines()
        merge = lines[3]
        assert merge.split()[1] == "1+2", merge
        assert "merge" in merge, merge
        assert "iteration 2: New subsample score 1.17 is not better than old score 1.81" in lines, lines

    def test_full_prints_each_proposals_first_line(self, mock_client, capsys):
        payload = json.loads(json.dumps(self._ITERATIONS))
        payload["iterations"][1]["parent_instructions"] = {"predict": "Spot trends."}
        payload["iterations"][1]["proposed_instructions"] = {"predict": "Spot rising trends.\nThen rank them."}
        payload["iterations"][0]["parent_instructions"] = None
        payload["iterations"][0]["proposed_instructions"] = None
        mock_client.get.return_value = payload
        handle_iterations(mock_client, _text(["iterations", "op_1", "--full", "--text"]))
        out = capsys.readouterr().out
        assert "Spot rising trends." in out
        assert "Then rank them." not in out, "text mode prints a first line; JSON carries the whole text"

    def test_full_json_carries_the_whole_texts(self, mock_client):
        payload = {"iterations": [{"idx": 1, "proposed_instructions": {"predict": "a\nb"}}]}
        mock_client.get.return_value = payload
        assert handle_iterations(mock_client, _text(["iterations", "op_1", "--full"])) == payload

    def test_what_serve_does_not_record_is_never_shown_as_zero(self, mock_client, capsys):
        mock_client.get.return_value = self._ITERATIONS
        handle_iterations(mock_client, _text(["iterations", "op_1", "--text"]))
        out = capsys.readouterr().out
        thin = out.splitlines()[1]
        assert "0µs" not in thin and " 0 " not in thin.replace("0.560", ""), thin
        assert "not recorded" in out


class TestOptimizationsCandidatesText:
    _CANDIDATES = {
        "candidates": [
            {
                "candidate_id": "ca_seedAAAAAAAA",
                "candidate_idx": 0,
                "idx": 0,
                "parent_candidate_id": "",
                "aggregate_score": 0.463,
                "generation": "0",
                "mutation_type": "seed",
                "is_pareto_member": False,
            },
            {
                "candidate_id": "ca_nextAAAAAAAA",
                "candidate_idx": 1,
                "idx": 1,
                "parent_candidate_id": "ca_seedAAAAAAAA",
                "parent_candidate_idx": 0,
                "aggregate_score": 0.557,
                "accepted": True,
                "generation": "1",
                "mutation_type": "reflective",
                "is_pareto_member": True,
            },
        ],
        "total": 2,
        "run_status": "running",
        "candidates_accepted": 1,
        "candidates_rejected": 1,
    }

    def test_json_stays_the_default(self, mock_client):
        mock_client.get.return_value = self._CANDIDATES
        assert handle_candidates(mock_client, _text(["candidates", "op_1"])) == self._CANDIDATES

    def test_an_open_run_says_its_verdict_counts_and_lists_its_candidates(self, mock_client, capsys):
        mock_client.get.return_value = self._CANDIDATES
        assert handle_candidates(mock_client, _text(["candidates", "op_1", "--text"])) is None
        lines = capsys.readouterr().out.splitlines()
        assert "running" in lines[0] and "1 accepted" in lines[0] and "1 rejected" in lines[0], lines[0]
        table = "\n".join(lines)
        seed = next(line for line in lines if "ca_seedAAAAAAAA" in line)
        child = next(line for line in lines if "ca_nextAAAAAAAA" in line)
        assert "seed" in seed and "rejected" not in seed, seed
        assert "0.557" in child and "accepted" in child, child
        assert "open" in table, "an open run's list says it grows"

    def test_each_candidate_names_its_version(self, mock_client, capsys):
        payload = json.loads(json.dumps(self._CANDIDATES))
        payload["candidates"][0]["deployment_id"] = None
        payload["candidates"][1]["deployment_id"] = "d_version"
        mock_client.get.return_value = payload
        handle_candidates(mock_client, _text(["candidates", "op_1", "--text"]))
        lines = capsys.readouterr().out.splitlines()
        assert "DEPLOYMENT" in next(line for line in lines if "CANDIDATE" in line)
        assert "d_version" in next(line for line in lines if "ca_nextAAAAAAAA" in line)
        assert "d_" not in next(line for line in lines if "ca_seedAAAAAAAA" in line)

    def test_full_prints_each_candidates_first_instruction_line(self, mock_client, capsys):
        payload = json.loads(json.dumps(self._CANDIDATES))
        payload["candidates"][1]["instructions"] = {"predict": "Spot rising trends.\nThen rank them."}
        mock_client.get.return_value = payload
        handle_candidates(mock_client, _text(["candidates", "op_1", "--full", "--text"]))
        assert "Spot rising trends." in capsys.readouterr().out


class TestOptimizationsCandidate:
    """`cmpnd optimizations candidate` prints one candidate as the candidate route answers it."""

    _CANDIDATE = {
        "optimization_run_id": "op_1",
        "candidate_id": "ca_mergeAAAAAAA",
        "idx": 3,
        "is_seed": False,
        "is_winner": False,
        "letter": "A",
        "picks": ["most_accurate"],
        "parents": [{"candidate_id": "ca_leftAAAAAAAA", "idx": 1}, {"candidate_id": "ca_rightAAAAAAA", "idx": 2}],
        "proposed_in_iteration": 6,
        "reflection_model_name": "openai/gpt-4o",
        "proposer": "InstructionProposer()",
        "accuracy": 80.0,
        "vs_seed": {"won": 3, "lost": 1, "verdict": "gain"},
        "usage": {"traced_examples": 5, "median_latency_ms": 812.0, "mean_cost_usd": 0.0004},
        "diff_base": {"kind": "winner", "kinds": ["parent", "winner"], "candidate_id": "ca_leftAAAAAAAA", "idx": 1},
        "diff_bases": [
            {"kind": "parent", "kinds": ["parent", "winner"], "candidate_id": "ca_leftAAAAAAAA", "idx": 1},
            {"kind": "seed", "kinds": ["seed"], "candidate_id": "ca_seedAAAAAAAA", "idx": 0},
        ],
        "diff": [
            {
                "component": "respond",
                "base": "Be terse.",
                "candidate": "Be terse and exact.",
                "changed": True,
                "is_code": False,
            },
            {"component": "rank", "base": "Rank them.", "candidate": "Rank them.", "changed": False, "is_code": False},
        ],
        "diff_recorded": True,
        "examples": [
            {"example_id": "2", "score": 1.0, "base_score": 0.0},
            {"example_id": "3", "score": 0.0, "base_score": 1.0},
        ],
    }

    def test_reads_the_candidate_route(self, mock_client):
        mock_client.get.return_value = self._CANDIDATE
        result = handle_candidate(mock_client, _text(["candidate", "op_1", "ca_mergeAAAAAAA"]))
        mock_client.get.assert_called_once_with("/api/v1/optimizations/op_1/candidates/ca_mergeAAAAAAA", params=None)
        assert result == self._CANDIDATE

    def test_diff_picks_the_base(self, mock_client):
        mock_client.get.return_value = self._CANDIDATE
        handle_candidate(mock_client, _text(["candidate", "op_1", "ca_mergeAAAAAAA", "--diff", "winner"]))
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/op_1/candidates/ca_mergeAAAAAAA", params={"diff": "winner"}
        )

    def test_diff_takes_only_the_three_bases(self, capsys):
        with pytest.raises(SystemExit):
            _text(["candidate", "op_1", "ca_mergeAAAAAAA", "--diff", "parent2"])
        assert "invalid choice" in capsys.readouterr().err

    def test_text_names_the_parents_the_base_and_what_changed(self, mock_client, capsys):
        mock_client.get.return_value = self._CANDIDATE
        assert handle_candidate(mock_client, _text(["candidate", "op_1", "ca_mergeAAAAAAA", "--text"])) is None
        out = capsys.readouterr().out
        for want in (
            "ca_mergeAAAAAAA",
            "candidate 3",
            "A",
            "ca_leftAAAAAAAA (1)",
            "ca_rightAAAAAAA (2)",
            "iteration 6",
            "openai/gpt-4o",
            "80.0%",
            "gain: better on 3, worse on 1",
            "against ca_leftAAAAAAAA (1), the parent and winner",
            "--diff seed",
            "Be terse and exact.",
            "better on 1, worse on 1",
        ):
            assert want in out, (want, out)
        assert "Rank them." not in out, "an unchanged component prints no text"


class TestOptimizationsIteration:
    """`cmpnd optimizations iteration` reads one iteration's reflective evidence."""

    _EVIDENCE = {
        "optimization_run_id": "op_1",
        "iteration": 4,
        "instructions": {
            "parent_score": "40%",
            "proposed_score": "60%",
            "delta": "+20.0%",
            "delta_direction": "up",
            "groups": [{"component": "respond", "base": "Be helpful.", "candidate": "Be terse.", "changed": True}],
        },
        "reflective": [
            {
                "component": "respond",
                "examples": [
                    {
                        "index": 0,
                        "inputs": [{"name": "q", "value": "two plus two"}],
                        "outputs": [{"name": "a", "value": "five"}],
                        "feedback": "The answer is four.",
                        "score": "0%",
                        "passed": False,
                        "has_score": True,
                    }
                ],
            }
        ],
    }

    def test_reads_the_iteration_route(self, mock_client):
        mock_client.get.return_value = self._EVIDENCE
        args = _build_parser().parse_args(["optimizations", "iteration", "op_1", "4"])
        assert args.func(mock_client, args) == self._EVIDENCE
        mock_client.get.assert_called_once_with("/api/v1/optimizations/op_1/iterations/4", params=None)

    def test_include_names_one_part(self, mock_client):
        mock_client.get.return_value = self._EVIDENCE
        args = _build_parser().parse_args(["optimizations", "iteration", "op_1", "4", "--include", "reflective"])
        args.func(mock_client, args)
        assert mock_client.get.call_args[1]["params"] == {"include": "reflective"}

    def test_text_prints_the_proposal_and_the_feedback(self, mock_client, capsys):
        mock_client.get.return_value = self._EVIDENCE
        args = _build_parser().parse_args(["optimizations", "iteration", "op_1", "4", "--text"])
        assert args.func(mock_client, args) is None
        out = capsys.readouterr().out
        assert "iteration 4 of op_1" in out
        assert "- Be helpful." in out and "+ Be terse." in out
        assert "40% -> 60% (+20.0%)" in out
        assert "The answer is four." in out


class TestOptimizationsDiff:
    """`cmpnd optimizations diff` diffs two candidates of a run."""

    _DIFF = {
        "optimization_run_id": "op_1",
        "candidate": {"candidate_id": "ca_twoAAAAAAAAA", "idx": 2},
        "base": {"candidate_id": "ca_oneAAAAAAAAA", "idx": 1},
        "groups": [
            {"component": "respond", "base": "Be terse.", "candidate": "Be exact.", "changed": True},
            {"component": "rank", "base": "Rank them.", "candidate": "Rank them.", "changed": False},
        ],
    }

    def test_reads_the_diff_route(self, mock_client):
        mock_client.get.return_value = self._DIFF
        args = _build_parser().parse_args(
            ["optimizations", "diff", "op_1", "ca_twoAAAAAAAAA", "--base", "ca_oneAAAAAAAAA"]
        )
        assert args.func(mock_client, args) == self._DIFF
        mock_client.get.assert_called_once_with(
            "/api/v1/optimizations/op_1/candidates/ca_twoAAAAAAAAA/diff", params={"base": "ca_oneAAAAAAAAA"}
        )

    def test_base_is_required(self):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["optimizations", "diff", "op_1", "ca_twoAAAAAAAAA"])

    def test_text_prints_each_changed_component(self, mock_client, capsys):
        mock_client.get.return_value = self._DIFF
        args = _build_parser().parse_args(
            ["optimizations", "diff", "op_1", "ca_twoAAAAAAAAA", "--base", "ca_oneAAAAAAAAA", "--text"]
        )
        args.func(mock_client, args)
        out = capsys.readouterr().out
        assert "ca_twoAAAAAAAAA (2) against ca_oneAAAAAAAAA (1)" in out
        assert "- Be terse." in out and "+ Be exact." in out
        assert "rank: unchanged" in out


class TestOptimizationsCompareGroups:
    """`cmpnd optimizations compare groups` lists the comparison groups."""

    _GROUPS = {
        "groups": [
            {
                "program_name": "Solver",
                "component_signature_hash": "c0ffee",
                "valset_identity_hash": "va15e7",
                "metric_hash": "m3tr1c",
                "model_names": ["openai/gpt-4o", "openai/gpt-4o-mini"],
                "run_count": 2,
                "best_score_pct": "80.0%",
                "worst_score_pct": "60.0%",
                "gain_pct": "+20.0%",
                "latest_run_relative": "3h ago",
                "latest_run_at": "2026-12-10T09:00:00Z",
            }
        ]
    }

    def test_reads_the_groups_route(self, mock_client):
        mock_client.get.return_value = self._GROUPS
        args = _build_parser().parse_args(["optimizations", "compare", "groups"])
        assert args.func(mock_client, args) == self._GROUPS
        mock_client.get.assert_called_once_with("/api/v1/optimizations/compare/groups", params={})

    def test_program_and_limit_narrow_the_list(self, mock_client):
        mock_client.get.return_value = self._GROUPS
        args = _build_parser().parse_args(["optimizations", "compare", "groups", "--program", "Solver", "--limit", "5"])
        args.func(mock_client, args)
        assert mock_client.get.call_args[1]["params"] == {"program_name": "Solver", "limit": 5}

    def test_a_program_id_narrows_by_id(self, mock_client):
        mock_client.get.return_value = self._GROUPS
        args = _build_parser().parse_args(["optimizations", "compare", "groups", "--program", "p_abc123def456"])
        args.func(mock_client, args)
        assert mock_client.get.call_args[1]["params"] == {"program_id": "p_abc123def456"}

    def test_text_names_the_compare_command(self, mock_client, capsys):
        mock_client.get.return_value = self._GROUPS
        args = _build_parser().parse_args(["optimizations", "compare", "groups", "--text"])
        args.func(mock_client, args)
        out = capsys.readouterr().out
        assert "Solver" in out and "80.0%" in out
        assert (
            "cmpnd optimizations compare --component-signature-hash c0ffee "
            "--valset-identity-hash va15e7 --metric-hash m3tr1c"
        ) in out

    def test_reaches_the_server_with_its_query(self, monkeypatch):
        """Through the real client: the request names the route and its query."""
        seen: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(200, json=self._GROUPS)

        real = _http.new_client
        monkeypatch.setattr(_http, "new_client", lambda **kw: real(transport=httpx.MockTransport(answer), **kw))
        client = ApiClient("ct_test_key", "http://serve.test")
        args = _build_parser().parse_args(["optimizations", "compare", "groups", "--program", "Solver"])
        assert args.func(client, args) == self._GROUPS
        assert seen[0].url.path == "/api/v1/optimizations/compare/groups"
        assert seen[0].url.params["program_name"] == "Solver"
