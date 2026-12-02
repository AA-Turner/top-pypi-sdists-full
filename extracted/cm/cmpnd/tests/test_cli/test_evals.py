"""Tests for cmpnd.cli.commands.evals."""

from __future__ import annotations

import argparse
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import evals
from cmpnd.cli.commands.evals import (
    handle_delete,
    handle_examples,
    handle_list,
    handle_show,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    evals.register(sub)
    return parser


class TestEvalRecordingIsNotACommand:
    """Starting and finishing an eval run stay out of the CLI.

    `POST /evals` and `PATCH /evals/{id}` are the two halves of one handshake
    the SDK runs around dspy's evaluate: the start mints the id and files a
    `running` header, the finish supersedes it with the whole record and its
    examples. The id lives in memory between them, so neither half stands
    alone — a start with no finish leaves a run `running` forever, and a finish
    from a terminal replaces what the SDK recorded, examples included.

    Pinned rather than left to the reader, because both are ordinary-looking
    routes with no command over them, which is exactly what invites someone to
    add one.
    """

    def test_neither_half_is_registered(self):
        wired = _eval_subcommands()
        for absent in ("create", "update", "complete", "start", "finish"):
            assert absent not in wired, (
                f"`cmpnd evals {absent}` was added. Recording an eval run belongs to the SDK — "
                "see the note in cmpnd/cli/commands/evals.py before reversing this."
            )

    def test_the_reads_are_still_there(self):
        assert {"list", "show", "delete", "examples"} <= _eval_subcommands()


class TestEvalsCompareWaitsForItsArgument:
    """`evals compare` stays out until an eval read returns a dataset hash.

    The route requires one and no eval read emits it — not the list projection,
    not the detail projection, not the compare response itself. The only
    surface that returns one is `programs evals`, so the command would ship
    with a required argument its own noun cannot produce.

    Contrast `optimizations compare`, which has the same shape of required hash
    and is not blocked: its values come from `optimizations failing-examples`,
    and the flag help says so. Discoverability of the argument is the whole
    difference.
    """

    def test_compare_is_not_registered(self):
        assert "compare" not in _eval_subcommands(), (
            "`cmpnd evals compare` was added. It needs a dataset hash that no eval read "
            "returns — check the projection carries one before reversing this."
        )


def _eval_subcommands() -> set[str]:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers()
    evals.register(sub)
    group = sub.choices["evals"]._subparsers._group_actions[0]  # pyright: ignore[reportOptionalMemberAccess]
    return set(group.choices)


class TestEvalsList:
    # These pin the API's field names, not the flags' — `--per-page` posts
    # page_size and `--metric` posts metric. A key the server has no field for
    # is dropped with no error on either side, so a test asserting the flag's
    # own spelling passes while the filter does nothing.
    def test_minimal_list(self, mock_client):
        mock_client.post.return_value = {"eval_runs": []}
        args = argparse.Namespace(
            program_name=None, module_class=None, metric_name=None, status=None, limit=50, offset=0
        )
        handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body == {"page": 1, "page_size": 50}

    def test_with_filters(self, mock_client):
        mock_client.post.return_value = {"eval_runs": []}
        args = argparse.Namespace(
            program_name="RAG", module_class=None, metric_name="accuracy", status="completed", limit=50, offset=0
        )
        handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["program_name"] == "RAG"
        assert body["metric"] == "accuracy"
        assert body["status"] == "completed"

    def test_program_names_the_program_and_module_names_the_class(self, mock_client):
        # --program is the program's name; --module is the evaluated module's
        # class, which the server matches exactly under module_class.
        mock_client.post.return_value = {"eval_runs": []}
        args = _build_parser().parse_args(["evals", "list", "--program", "capital-qa", "--module", "ReAct"])
        handle_list(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["program_name"] == "capital-qa"
        assert body["module_class"] == "ReAct"

    def test_deprecated_search_verb_dispatches_and_is_marked(self, mock_client):
        # The warning is the dispatcher's job (see test_main.py); the wiring is this one's.
        parser = _build_parser()
        args = parser.parse_args(["evals", "search"])
        assert args.func is handle_list
        assert args._deprecated_as == ("search", "list")
        mock_client.post.return_value = {"eval_runs": []}
        args.func(mock_client, args)

    def test_deprecated_paging_still_works_and_warns(self, mock_client, capsys):
        parser = _build_parser()
        args = parser.parse_args(["evals", "list", "--page", "2", "--per-page", "5"])
        mock_client.post.return_value = {"eval_runs": []}
        handle_list(mock_client, args)
        assert mock_client.post.call_args[1]["json"] == {"page": 2, "page_size": 5}
        assert "deprecated" in capsys.readouterr().err

    def test_non_multiple_offset_errors(self, mock_client):
        parser = _build_parser()
        args = parser.parse_args(["evals", "list", "--limit", "10", "--offset", "5"])
        with pytest.raises(CliError):
            handle_list(mock_client, args)


class TestEvalsShow:
    def test_calls_correct_endpoint(self, mock_client):
        mock_client.get.return_value = {"eval_run_id": "xyz"}
        args = argparse.Namespace(id="xyz")
        handle_show(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/evals/xyz")

    def test_text_prints_the_cost(self, mock_client, capsys):
        mock_client.get.return_value = {
            "eval_run_id": "ev_abc",
            "status": "completed",
            "program_name": "trend-finder",
            "score": "0.82",
            "derived_total_cost": {
                "amount": None,
                "resolved_amount": "0.5",
                "availability": "no_evidence",
                "coverage": {"unpriced_calls": 1, "traces_without_calls": 0},
            },
        }
        parser = argparse.ArgumentParser(prog="cmpnd")
        evals.register(parser.add_subparsers(dest="resource"))
        args = parser.parse_args(["evals", "show", "ev_abc", "--text"])
        assert handle_show(mock_client, args) is None
        out = capsys.readouterr().out
        assert "ev_abc  completed  trend-finder" in out
        assert "Cost: at least $0.5000 (1 call unpriced)" in out


class TestEvalsDelete:
    def test_deletes_and_confirms(self, mock_client):
        args = _build_parser().parse_args(["evals", "delete", "ev_1"])
        mock_client.delete.return_value = None
        assert handle_delete(mock_client, args) == {"deleted": "ev_1"}
        mock_client.delete.assert_called_once_with("/api/v1/evals/ev_1")


class TestEvalsExamples:
    def test_pages_by_limit_and_offset(self, mock_client):
        # The handler reads limit/offset off the query string; its published
        # annotation advertises page/per_page, which it never looks at. Pinning
        # the pair it does read is the point of this test.
        args = _build_parser().parse_args(["evals", "examples", "ev_1", "--limit", "10", "--offset", "20"])
        assert args.func is handle_examples
        mock_client.get.return_value = {"examples": [], "total": 0}
        handle_examples(mock_client, args)
        mock_client.get.assert_called_once_with("/api/v1/evals/ev_1/examples", params={"limit": "10", "offset": "20"})


_EVAL_FILE = """import dspy

devset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]


def arithmetic(example, pred):
    return float(example.answer == pred.answer)


evaluate = dspy.Evaluate(devset=devset, metric=arithmetic, display_progress=False)
"""


def _args(**kw):
    return argparse.Namespace(**kw)


def _client(mock_client):
    mock_client._api_key = "cmpnd_test"
    mock_client._endpoint = "http://serve.test"
    return mock_client


class TestEvalsPush:
    def test_push_stages_an_authored_eval_file(self, mock_client, tmp_path, monkeypatch, capsys):
        from cmpnd import program_evals

        file = tmp_path / "holdout.py"
        file.write_text(_EVAL_FILE)
        sent = {}

        def fake_publish(api, program_id, name, **kw):
            sent.update(program_id=program_id, name=name, **kw)
            return program_evals.ProgramEval(id="pe_1", name=name, example_count=kw["example_count"])

        monkeypatch.setattr(program_evals, "publish", fake_publish)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}
        args = _args(source=str(file), program_name="trend", name="holdout", source_root=None, include=[])

        out = evals.handle_push(_client(mock_client), args)

        assert sent["program_id"] == "p_0123456789ab" and sent["name"] == "holdout"
        assert sent["example_count"] == 1 and sent["input_fields"] == ["question"]
        assert out["id"] == "pe_1"

    def test_push_refuses_named_judges_for_a_kwargs_metric(self, mock_client, tmp_path):
        file = tmp_path / "holdout.py"
        file.write_text(
            _EVAL_FILE.replace("def arithmetic(example, pred):", "def arithmetic(example, pred, **kwargs):")
            + '\nlms = {"grader": dspy.LM("openai/gpt-6-luna")}\n'
        )
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}
        args = _args(source=str(file), program_name="trend", name="holdout", source_root=None, include=[])

        with pytest.raises(CliError, match="explicit `lms` parameter"):
            evals.handle_push(_client(mock_client), args)

        mock_client.post.assert_not_called()

    def test_push_refuses_a_file_with_no_evaluate(self, mock_client, tmp_path):
        file = tmp_path / "holdout.py"
        file.write_text("import dspy\n")
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}
        args = _args(source=str(file), program_name="trend", name="holdout", source_root=None, include=[])

        with pytest.raises(CliError, match="dspy.Evaluate"):
            evals.handle_push(_client(mock_client), args)

        mock_client.post.assert_not_called()


class TestEvalsPushLMProvider:
    _JUDGED = (
        _EVAL_FILE.replace("def arithmetic(example, pred):", "def arithmetic(example, pred, lms=None):")
        + '\nlms = {"judge": cmpnd.SystemOne("typesafe/jev-latest")}\n'
    )

    def _push(self, mock_client, tmp_path, monkeypatch, argv_tail):
        from cmpnd import program_evals

        file = tmp_path / "holdout.py"
        file.write_text("import cmpnd\n" + self._JUDGED)
        sent = {}

        def fake_publish(api, program_id, name, **kw):
            sent.update(kw)
            return program_evals.ProgramEval(id="pe_1", name=name, example_count=kw["example_count"])

        monkeypatch.setattr(program_evals, "publish", fake_publish)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}
        args = _build_parser().parse_args(["evals", "push", str(file), "trend", "--name", "holdout", *argv_tail])
        out = evals.handle_push(_client(mock_client), args)
        return out, sent

    def test_lm_provider_records_the_provider_a_judge_spends(self, mock_client, tmp_path, monkeypatch):
        typesafe = cmpnd.credentials._mint("typesafe", ("system_one",), "https://api.typesafe.ai/v1")
        with mock.patch("cmpnd.credentials._get", autospec=True, return_value=typesafe):
            out, sent = self._push(mock_client, tmp_path, monkeypatch, ["--lm-provider", "judge=typesafe"])

        assert sent["judges"]["judge"] == {
            "model": "typesafe/jev-latest",
            "protocol": "system_one",
            "credential": "typesafe",
        }
        assert out["id"] == "pe_1"

    def test_an_unknown_provider_is_refused_before_staging(self, mock_client, tmp_path, monkeypatch):
        missing = cmpnd.credentials.ProviderNotFound("typesaf", ["typesafe"], "typesafe")
        with (
            mock.patch("cmpnd.credentials._get", autospec=True, side_effect=missing),
            mock.patch("cmpnd.authored.prepare_eval_file", autospec=True) as m_prepare,
            pytest.raises(CliError, match="--lm-provider judge=typesaf"),
        ):
            self._push(mock_client, tmp_path, monkeypatch, ["--lm-provider", "judge=typesaf"])
        m_prepare.assert_not_called()

    def test_a_binding_the_file_does_not_declare_is_refused(self, mock_client, tmp_path, monkeypatch):
        typesafe = cmpnd.credentials._mint("typesafe", ("system_one",), "https://api.typesafe.ai/v1")
        with (
            mock.patch("cmpnd.credentials._get", autospec=True, return_value=typesafe),
            pytest.raises(CliError, match="grader"),
        ):
            self._push(mock_client, tmp_path, monkeypatch, ["--lm-provider", "grader=typesafe"])


class TestEvalsRun:
    def _run_args(self, **kw):
        base = dict(program_name="trend", eval_name="holdout", deployment=None, tag=None)
        return _args(**{**base, **kw})

    def test_run_takes_a_deployment_or_a_tag_never_both(self):
        parser = _build_parser()
        for argv in (
            ["evals", "run", "trend", "holdout"],
            ["evals", "run", "trend", "holdout", "--deployment", "d_0123456789ab", "--tag", "main"],
        ):
            with pytest.raises(SystemExit):
                parser.parse_args(argv)
        ok = parser.parse_args(["evals", "run", "trend", "holdout", "--tag", "main"])
        assert ok.tag == "main" and ok.deployment is None

    def test_run_with_a_tag_resolves_it_before_starting(self, mock_client, monkeypatch):
        from cmpnd import program_evals, versions

        order = []

        def resolve(api, address):
            order.append(("resolve", address.name, address.tag))
            return "d_0123456789ab"

        def start(api, deployment_id, name, program_id, program):
            order.append(("start", deployment_id, name))
            return program_evals.EvalRun(id="er_1", status="running", deployment_id=deployment_id)

        monkeypatch.setattr(versions, "resolve_version", resolve)
        monkeypatch.setattr(program_evals, "run", start)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        out = evals.handle_run(_client(mock_client), self._run_args(tag="main"))

        assert order == [("resolve", "trend", "main"), ("start", "d_0123456789ab", "holdout")]
        assert out["eval_run_id"] == "er_1"

    def test_run_states_the_program_and_refuses_serves_refusal_of_another_programs_deployment(
        self, mock_client, monkeypatch
    ):
        from cmpnd import _http

        sent = []

        def post(api, path, json=None):
            sent.append((path, json))
            raise _http.ApiError(
                "deployment d_0123456789ab is not a version of program p_0123456789ab",
                status_code=409,
                error_code="eval_of_another_program",
            )

        monkeypatch.setattr(_http.ApiClient, "post", post)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        with pytest.raises(CliError, match="not a version of trend"):
            evals.handle_run(_client(mock_client), self._run_args(deployment="d_0123456789ab"))

        start = "/api/v1/deployments/d_0123456789ab/program-evals/holdout/runs"
        assert sent == [(start, {"program_id": "p_0123456789ab"})]
        assert [c.args[0] for c in mock_client.get.call_args_list] == ["/api/v1/programs/by-name/trend"]

    def test_run_passes_a_tag_named_like_a_deployment_to_resolution(self, mock_client, monkeypatch):
        from cmpnd import program_evals, versions

        seen = []

        def resolve(api, address):
            seen.append(address)
            return "d_0123456789ab"

        monkeypatch.setattr(versions, "resolve_version", resolve)

        def start(api, deployment_id, name, program_id, program):
            return program_evals.EvalRun(id="er_1", status="running")

        monkeypatch.setattr(program_evals, "run", start)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        evals.handle_run(_client(mock_client), self._run_args(tag="d_canary"))

        assert (seen[0].tag, seen[0].version) == ("d_canary", None)


class TestEvalsCancel:
    def test_cancel_posts_cancel(self, mock_client):
        mock_client.post.return_value = {"eval_run_id": "er_1", "status": "cancelled"}

        out = evals.handle_cancel(mock_client, _args(id="er_1"))

        mock_client.post.assert_called_once_with("/api/v1/eval-runs/er_1/cancel")
        assert out["status"] == "cancelled"


_PUSHED_BODY = {
    "program_evals": [
        {
            "id": "pev_0123456789ab",
            "name": "trend-holdout",
            "example_count": 40,
            "input_fields": ["topic"],
            "label_fields": ["trend"],
            "judges": {
                "judge-lm": {"protocol": "chat_completions", "model": "openai/gpt-6-luna"},
                "grader": {"protocol": "system_one", "model": "jev", "credential": "typesafe"},
            },
            "failure_score": 0.0,
            "created_at": "2026-11-20T12:00:00Z",
        }
    ]
}


def _subcommand_help(name: str) -> str:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers()
    evals.register(sub)
    group = sub.choices["evals"]._subparsers._group_actions[0]  # pyright: ignore[reportOptionalMemberAccess]
    return group.choices[name].format_help()


class TestEvalsPushed:
    def _serve(self, monkeypatch, body):
        """Answer the SDK's requests through a real httpx.Client, and keep each one sent."""
        sent: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json=body)

        real = httpx.Client
        monkeypatch.setattr(
            httpx, "Client", lambda **kwargs: real(**{**kwargs, "transport": httpx.MockTransport(handle)})
        )
        return sent

    def test_pushed_parses_a_program(self):
        args = _build_parser().parse_args(["evals", "pushed", "trend"])
        assert args.func is evals.handle_pushed
        assert args.program_name == "trend"
        assert args.text is False

    def test_run_help_names_the_command_that_lists_eval_names(self):
        assert "cmpnd evals pushed" in " ".join(_subcommand_help("run").split())

    def test_pushed_prints_the_rows_client_list_evals_returns(self, mock_client, monkeypatch):
        import dataclasses

        from cmpnd import _http, program_evals

        sent = self._serve(monkeypatch, _PUSHED_BODY)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        out = evals.handle_pushed(_client(mock_client), _args(program_name="trend", text=False))

        expected = program_evals.list_evals(_http.ApiClient("cmpnd_test", "http://serve.test"), "p_0123456789ab")
        assert out == [dataclasses.asdict(each) for each in expected]
        assert out[0]["name"] == "trend-holdout" and out[0]["example_count"] == 40
        request = sent[0]
        assert request.method == "GET"
        assert request.url == "http://serve.test/api/v1/programs/p_0123456789ab/program-evals"
        assert request.headers["X-API-Key"] == "cmpnd_test"

    def test_pushed_text_shows_name_id_examples_and_judges(self, mock_client, monkeypatch, capsys):
        self._serve(monkeypatch, _PUSHED_BODY)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        out = evals.handle_pushed(_client(mock_client), _args(program_name="trend", text=True))

        assert out is None
        printed = capsys.readouterr().out
        for part in ("trend-holdout", "pev_0123456789ab", "40", "judge-lm", "openai/gpt-6-luna", "grader", "jev"):
            assert part in printed
        assert "`cmpnd evals run trend EVAL --tag TAG`" in printed

    def test_pushed_by_program_id_suggests_a_run_by_deployment(self, mock_client, monkeypatch, capsys):
        # `evals run` resolves a tag only under a program name, so the hint a user
        # follows from an id names a deployment.
        self._serve(monkeypatch, _PUSHED_BODY)
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        evals.handle_pushed(_client(mock_client), _args(program_name="p_0123456789ab", text=True))

        printed = capsys.readouterr().out
        assert "`cmpnd evals run p_0123456789ab EVAL --deployment D_ID`" in printed
        assert "--tag" not in printed

    def test_pushed_says_when_a_program_has_no_evals(self, mock_client, monkeypatch, capsys):
        self._serve(monkeypatch, {"program_evals": []})
        mock_client.get.return_value = {"program_id": "p_0123456789ab"}

        assert evals.handle_pushed(_client(mock_client), _args(program_name="trend", text=False)) == []
        assert evals.handle_pushed(_client(mock_client), _args(program_name="trend", text=True)) is None
        assert "trend has no pushed evals. Push one with `cmpnd evals push FILE trend --name NAME`." in (
            capsys.readouterr().out
        )
