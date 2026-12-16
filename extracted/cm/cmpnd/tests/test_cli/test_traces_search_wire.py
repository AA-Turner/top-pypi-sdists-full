"""The wire `cmpnd traces list` posts, and the window it reports back.

These are the CLI half of a two-sided contract. The other half is
`TestSearchIgnoredFieldsAbsentForTheCLIsBody` in
serve/internal/tracesapi/search_window_test.go, which posts this same key set
at the real handler and fails if any of it goes unread.

Why the pair exists rather than one test: Go's JSON decoder drops a key no
struct field claims, silently and with no error on either side, so a renamed
field is invisible until someone notices a flag doing nothing. `--per-page` did
nothing for as long as it did because the CLI posted `per_page` at a route
reading `page_size`. Asserting the current *values* would not have caught it;
these tests pin the *names*.
"""

from __future__ import annotations

import argparse
import datetime as dt
from typing import Any

import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import traces


def _build_parser() -> argparse.ArgumentParser:
    """A real argparse parser with the `traces` group registered — the same
    subparsers the CLI builds, so the deprecated verb/flag wiring is exercised
    through argparse, not just the handler."""
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    traces.register(sub)
    return parser


# Every key `cmpnd traces list` is capable of posting. Kept in step with
# traces.SearchBody in serve/internal/traces/search_body.go — a key added here that
# the API does not read is silently dropped, which is the whole failure mode.
POSTABLE_KEYS = {
    "page",
    "page_size",
    "cursor",
    "status",
    "q",
    "model",
    "metadata",
    "program_name",
    "module_class",
    "program_id",
    "deployment_id",
    "tags",
    "labels",
    "start_time_from",
    "start_time_to",
    "max_window",
    "order_by",
    "order_direction",
    "costs",
    "scan",
}


def _args(**over: object) -> argparse.Namespace:
    base: dict[str, object] = {
        "status": None,
        "q": None,
        "model": None,
        "metadata": None,
        "program_name": None,
        "module_class": None,
        "deployment_id": None,
        "tags": None,
        "labels": None,
        "start_time_from": None,
        "start_time_to": None,
        "max_window": False,
        "page": 1,
        "per_page": 50,
    }
    base.update(over)
    return argparse.Namespace(**base)


class TestPostedFieldNames:
    def test_page_size_not_per_page(self, mock_client):
        """The page-size key must be the one the API decodes."""
        mock_client.post.return_value = {"traces": [], "total": 0}
        traces.handle_list(mock_client, _args(per_page=7))
        body = mock_client.post.call_args[1]["json"]
        assert body["page_size"] == 7
        assert "per_page" not in body

    def test_every_posted_key_is_declared(self, mock_client):
        """No key escapes to the wire without appearing in POSTABLE_KEYS."""
        mock_client.post.return_value = {"traces": [], "labels": {"env": "prod"}}
        traces.handle_list(
            mock_client,
            _args(
                status="ok",
                q="timeout",
                model="openai/gpt-4o",
                metadata=[("external_id", "abc")],
                program_name="support-triage",
                module_class="RAG",
                deployment_id="d_0123456789ab",
                tags=["docs"],
                labels=[("env", "prod")],
                start_time_from="2026-01-02T03:04:05Z",
                start_time_to="2026-01-03T03:04:05Z",
                per_page=10,
                page=2,
                order_by="span_count",
                order="asc",
                costs=False,
            ),
        )
        body = mock_client.post.call_args[1]["json"]
        assert set(body) <= POSTABLE_KEYS, f"undeclared keys on the wire: {set(body) - POSTABLE_KEYS}"


class TestProgramFilter:
    """`--program` takes a program name or a p_ id, and each has its own key. No
    name starts with `p_`. No flag takes a signature hash, which names no program."""

    def test_a_program_id_goes_in_program_id(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--program", "p_0123456789Ab"])
        args.func(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["program_id"] == "p_0123456789Ab"
        assert "program_name" not in body

    def test_a_name_goes_in_program_name(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--program", "support-triage"])
        args.func(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body["program_name"] == "support-triage"
        assert "program_id" not in body

    def test_a_hash_is_only_a_name(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", "--program", "f0e1d2c3b4a59687"])
        args.func(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body == {"page_size": 50, "program_name": "f0e1d2c3b4a59687"}

    def test_a_cursor_reads_the_page_after(self, mock_client):
        mock_client.post.return_value = {"traces": [], "next_cursor": None}
        args = _build_parser().parse_args(["traces", "list", "--limit", "5", "--cursor", "2026-08-01T00:00:00Z~abc"])
        args.func(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert body == {"page_size": 5, "cursor": "2026-08-01T00:00:00Z~abc"}

    def test_no_flag_takes_a_hash(self):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["traces", "list", "--hash", "f0e1d2c3b4a59687"])

    def test_the_sdk_search_splits_the_same_way(self):
        from unittest import mock

        from cmpnd import _http, _traces

        client = mock.create_autospec(_http.ApiClient, instance=True)
        with mock.patch.object(_traces, "_client", autospec=True, return_value=client):
            _traces.list(program="p_0123456789Ab", api_key="k", endpoint="http://x")
            by_id = client.post.call_args.kwargs["json"]
            _traces.list(program="support-triage", api_key="k", endpoint="http://x")
            by_name = client.post.call_args.kwargs["json"]
            with pytest.raises(TypeError):
                _traces.list(hash="-42", api_key="k", endpoint="http://x")  # pyright: ignore[reportCallIssue]
        assert by_id["program_id"] == "p_0123456789Ab" and "program_name" not in by_id
        assert by_name["program_name"] == "support-triage" and "program_id" not in by_name
        assert all("program_signature_hash" not in body for body in (by_id, by_name))


class TestContentSearch:
    """`--query`, `--model` and `--metadata` reach the keys the route reads.

    The route has accepted all three since before any of them had a flag: `q`
    becomes an indexed tsvector match over every span's text, `metadata` a
    jsonb containment. Until these flags existed the only way to search a
    trace's contents was the browser.
    """

    def test_query_posts_q(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        parser = _build_parser()
        args = parser.parse_args(["traces", "list", "--program", "support-triage", "--query", "rate limit"])
        args.func(mock_client, args)
        assert mock_client.post.call_args[1]["json"]["q"] == "rate limit"

    def test_dash_q_is_the_same_flag(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        parser = _build_parser()
        args = parser.parse_args(["traces", "list", "--program", "support-triage", "-q", "timeout"])
        args.func(mock_client, args)
        assert mock_client.post.call_args[1]["json"]["q"] == "timeout"

    def test_model_posts_model(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        parser = _build_parser()
        args = parser.parse_args(["traces", "list", "--model", "openai/gpt-4o"])
        args.func(mock_client, args)
        assert mock_client.post.call_args[1]["json"]["model"] == "openai/gpt-4o"

    def test_a_label_value_may_contain_equals(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        parser = _build_parser()
        args = parser.parse_args(["traces", "list", "--label", "url=https://x/?a=b"])
        args.func(mock_client, args)
        assert mock_client.post.call_args[1]["json"]["labels"] == {"url": "https://x/?a=b"}

    def test_a_label_without_a_value_is_refused_at_the_edge(self, capsys):
        parser = _build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["traces", "list", "--label", "external_id"])
        assert "must be KEY=VALUE, got 'external_id'" in capsys.readouterr().err

    def test_metadata_is_not_a_list_flag(self, capsys):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["traces", "list", "--metadata", "external_id=order-99"])
        assert "unrecognized arguments: --metadata" in capsys.readouterr().err

    def test_label_pairs_fold_into_one_object(self, mock_client):
        """Several keys are all-of. A key given once posts its value, and a key given
        again posts the list of values, any of which matches."""
        mock_client.post.return_value = {"traces": []}
        parser = _build_parser()
        args = parser.parse_args(
            [
                "traces",
                "list",
                "--label",
                "env=prod",
                "--label",
                "dspy.module_class=ReAct",
                "--label",
                "env=staging",
                "--label",
                "url=https://x/?a=b",
            ]
        )
        args.func(mock_client, args)
        assert mock_client.post.call_args[1]["json"]["labels"] == {
            "env": ["prod", "staging"],
            "dspy.module_class": "ReAct",
            "url": "https://x/?a=b",
        }

    @pytest.mark.parametrize("value", ["env", "=prod", "a\nb=c"])
    def test_a_label_that_names_no_key_is_refused_at_the_edge(self, capsys, value: str):
        parser = _build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["traces", "list", "--label", value])
        assert "--label" in capsys.readouterr().err

    def test_a_label_filter_past_the_caps_is_refused_before_sending(self, mock_client):
        parser = _build_parser()
        argv = ["traces", "list"]
        for i in range(33):
            argv += ["--label", f"env=v{i:03d}"]
        args = parser.parse_args(argv)
        with pytest.raises(SystemExit, match="32 values"):
            args.func(mock_client, args)
        mock_client.post.assert_not_called()

    def test_absent_filters_stay_off_the_wire(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        parser = _build_parser()
        args = parser.parse_args(["traces", "list"])
        args.func(mock_client, args)
        body = mock_client.post.call_args[1]["json"]
        assert "q" not in body
        assert "model" not in body
        assert "metadata" not in body
        assert "labels" not in body


class TestIgnoredFields:
    def test_server_reported_ignored_fields_warn(self, mock_client, capsys):
        """A key the server did not read is surfaced, not swallowed.

        The route reports what it could not decode; a CLI that ignores that
        report reintroduces exactly the invisible failure the report exists for.
        """
        mock_client.post.return_value = {"traces": [], "total": 0, "ignored_fields": ["per_page"]}
        traces.handle_list(mock_client, _args())
        assert "per_page" in capsys.readouterr().err


class TestWindowVisibility:
    def test_default_window_is_reported(self, mock_client, capsys):
        """A server-applied window must be visible, or a truncated total reads as the real one."""
        mock_client.post.return_value = {
            "traces": [],
            "total": 3,
            "start_time_from": "2026-08-03T12:00:00Z",
            "default_window_applied": True,
        }
        traces.handle_list(mock_client, _args())
        err = capsys.readouterr().err
        assert "2026-08-03T12:00:00Z" in err
        assert "--all" in err

    def test_caller_supplied_window_is_not_announced(self, mock_client, capsys):
        """Nothing to warn about when the caller chose the window itself."""
        mock_client.post.return_value = {
            "traces": [],
            "total": 3,
            "start_time_from": "2026-01-02T03:04:05Z",
            "default_window_applied": False,
        }
        traces.handle_list(mock_client, _args(start_time_from="2026-01-02T03:04:05Z"))
        assert capsys.readouterr().err == ""


class TestRelativeWindowFlags:
    @pytest.mark.parametrize(
        ("given", "delta"),
        [
            ("30d", dt.timedelta(days=30)),
            ("2w", dt.timedelta(weeks=2)),
            ("12h", dt.timedelta(hours=12)),
            ("90m", dt.timedelta(minutes=90)),
        ],
    )
    def test_relative_from_resolves_to_a_timestamp(self, mock_client, given: str, delta: dt.timedelta):
        """`--from 30d` is sugar the CLI resolves; the API stays timestamp-only."""
        mock_client.post.return_value = {"traces": []}
        before = dt.datetime.now(dt.timezone.utc)
        traces.handle_list(mock_client, _args(start_time_from=given))
        after = dt.datetime.now(dt.timezone.utc)
        emitted = mock_client.post.call_args[1]["json"]["start_time_from"]
        # The wire form is Z-suffixed UTC, which is what the route's parser
        # accepts.
        assert emitted.endswith("Z"), f"expected a Z-suffixed UTC timestamp, got {emitted!r}"
        sent = dt.datetime.fromisoformat(emitted)
        assert before - delta - dt.timedelta(seconds=2) <= sent <= after - delta + dt.timedelta(seconds=2)

    def test_absolute_from_passes_through(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        traces.handle_list(mock_client, _args(start_time_from="2026-01-02T03:04:05Z"))
        assert mock_client.post.call_args[1]["json"]["start_time_from"] == "2026-01-02T03:04:05Z"

    def test_all_posts_the_opt_out(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        traces.handle_list(mock_client, _args(max_window=True))
        assert mock_client.post.call_args[1]["json"]["max_window"] is True

    def test_all_with_an_explicit_bound_is_refused_locally(self, mock_client):
        """The contradiction is caught before the round trip, with a usable message."""
        with pytest.raises(api_client.CliError):
            traces.handle_list(mock_client, _args(max_window=True, start_time_from="7d"))
        mock_client.post.assert_not_called()

    def test_a_scan_without_costs_is_refused_locally(self, mock_client):
        """A scan totals costs with its rows, so the route refuses costs false."""
        with pytest.raises(api_client.CliError, match="--no-costs"):
            traces.handle_list(mock_client, _args(scan="1h", start_time_from="7d", costs=False))
        mock_client.post.assert_not_called()

    def test_to_without_from_is_refused_locally(self, mock_client):
        """An upper bound alone is a 422 at the route; say so in the user's own flags.

        The message has to name --since and --all, because those are the two ways
        out; a relayed server error talks about start_time_from, a field name the
        user never typed.
        """
        with pytest.raises(api_client.CliError) as excinfo:
            traces.handle_list(mock_client, _args(start_time_to="2026-01-03T03:04:05Z"))
        assert "--since" in str(excinfo.value)
        assert "--all" in str(excinfo.value)
        mock_client.post.assert_not_called()

    def test_to_with_from_is_posted(self, mock_client):
        """Both bounds together are a normal search — the refusal is about the pair."""
        mock_client.post.return_value = {"traces": []}
        traces.handle_list(
            mock_client, _args(start_time_from="2026-01-02T03:04:05Z", start_time_to="2026-01-03T03:04:05Z")
        )
        body = mock_client.post.call_args[1]["json"]
        assert body["start_time_from"] == "2026-01-02T03:04:05Z"
        assert body["start_time_to"] == "2026-01-03T03:04:05Z"


class TestBareDateBounds:
    def test_lower_bound_resolves_to_start_of_day(self, mock_client):
        mock_client.post.return_value = {"traces": []}
        traces.handle_list(mock_client, _args(start_time_from="2026-07-15"))
        assert mock_client.post.call_args[1]["json"]["start_time_from"] == "2026-07-15T00:00:00Z"

    def test_upper_bound_resolves_to_end_of_day(self, mock_client):
        """`--until 2026-07-15` includes all of the 15th, so it resolves to 23:59:59Z."""
        mock_client.post.return_value = {"traces": []}
        traces.handle_list(
            mock_client,
            _args(start_time_from="2026-07-15", start_time_to="2026-07-15"),
        )
        body = mock_client.post.call_args[1]["json"]
        assert body["start_time_from"] == "2026-07-15T00:00:00Z"
        assert body["start_time_to"] == "2026-07-15T23:59:59Z"


class TestDeprecatedNames:
    def test_deprecated_from_flag_still_maps_and_warns(self, capsys):
        """`--from 30d` still populates start_time_from, and warns naming --since."""
        parser = _build_parser()
        args = parser.parse_args(["traces", "list", "--from", "30d"])
        assert args.start_time_from == "30d"
        assert "--since" in capsys.readouterr().err

    def test_deprecated_to_flag_still_maps_and_warns(self, capsys):
        parser = _build_parser()
        args = parser.parse_args(["traces", "list", "--to", "30d"])
        assert args.start_time_to == "30d"
        assert "--until" in capsys.readouterr().err

    def test_deprecated_search_verb_dispatches_and_is_marked(self, mock_client):
        """`traces search` still runs handle_list, tagged as the old spelling.

        The warning itself is printed by the dispatcher, not the handler — see
        `test_main.py` — so what this pins is the wiring: same handler, and the
        `_deprecated_as` marker the dispatcher reads."""
        parser = _build_parser()
        args = parser.parse_args(["traces", "search", "--limit", "2"])
        assert args.func is traces.handle_list
        assert args._deprecated_as == ("search", "list")
        mock_client.post.return_value = {"traces": [], "total": 0}
        args.func(mock_client, args)


class TestOrderCostsAndScan:
    """`--order-by`, `--order`, `--no-costs` and `--scan` reach the keys the
    search reads, and a combination the search refuses exits before sending."""

    def _post(self, mock_client: Any, argv: list[str]) -> dict[str, Any]:
        mock_client.post.return_value = {"traces": []}
        args = _build_parser().parse_args(["traces", "list", *argv])
        args.func(mock_client, args)
        return mock_client.post.call_args[1]["json"]

    def test_order_and_no_costs(self, mock_client):
        body = self._post(mock_client, ["--order-by", "duration_ns", "--order", "asc", "--no-costs"])
        assert body["order_by"] == "duration_ns"
        assert body["order_direction"] == "asc"
        assert body["costs"] is False

    def test_defaults_send_none_of_them(self, mock_client):
        body = self._post(mock_client, [])
        assert not {"order_by", "order_direction", "costs", "scan"} & set(body)

    def test_an_order_the_search_does_not_take_exits(self):
        with pytest.raises(SystemExit):
            _build_parser().parse_args(["traces", "list", "--order-by", "cost"])

    def test_first_slice_of_a_scan(self, mock_client):
        body = self._post(
            mock_client, ["--since", "2026-12-01T00:00:00Z", "--until", "2026-12-01T01:00:00Z", "--scan", "1h"]
        )
        assert body["scan"] == {"interval": "1h"}
        assert body["start_time_from"] == "2026-12-01T00:00:00Z"

    def test_next_slice_carries_the_cursor(self, mock_client):
        body = self._post(
            mock_client, ["--since", "2026-11-30T23:00:00Z", "--scan", "1h", "--scan-cursor", "eyJnIjoiZzEifQ"]
        )
        assert body["scan"] == {"interval": "1h", "cursor": "eyJnIjoiZzEifQ"}

    @pytest.mark.parametrize(
        ("argv", "names"),
        [
            (["--scan-cursor", "abc"], "--scan INTERVAL"),
            (["--scan", "1h"], "--since"),
            (["--since", "1d", "--scan", "1h", "--order-by", "span_count"], "--order-by"),
        ],
    )
    def test_a_scan_the_search_refuses_exits_before_sending(self, mock_client, argv, names):
        args = _build_parser().parse_args(["traces", "list", *argv])
        with pytest.raises(api_client.CliError, match=names):
            args.func(mock_client, args)
        mock_client.post.assert_not_called()
