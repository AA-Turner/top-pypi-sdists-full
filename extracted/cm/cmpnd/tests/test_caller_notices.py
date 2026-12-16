"""Tests for cmpnd.caller_notices: what the platform asks of the caller without refusing a call."""

from __future__ import annotations

import json
import os
import sys
import warnings
from unittest import mock

import httpx
import pytest

from cmpnd import _http, caller_notices
from cmpnd.caller_notices import HEADER, CallerNotice, CallerNoticeWarning
from cmpnd.cli import main

EP = "https://cmpnd.example"

TERMS_NOTICE = {
    "notice": "You have not accepted version 2 of the Cmpnd Terms of Service. "
    "Read them at https://cmpnd.example/legal/terms, then accept them with `cmpnd auth terms accept`.",
    "notice_code": "terms_not_accepted",
    "version": "2",
    "terms_url": "https://cmpnd.example/legal/terms",
    "remedy": {
        "steps": [
            {"kind": "link", "url": "https://cmpnd.example/legal/terms"},
            {"kind": "command", "command": "cmpnd auth terms accept"},
            {
                "kind": "request",
                "method": "POST",
                "path": "/api/v1/auth/terms",
                "body": '{"accepted": true, "version": "2"}',
            },
        ]
    },
}


@pytest.fixture(autouse=True)
def _fresh_reporting():
    """Each test starts with nothing reported and the library's reporter."""
    caller_notices._reported.clear()
    caller_notices.report_with(caller_notices.warn)
    yield
    caller_notices._reported.clear()
    caller_notices.report_with(caller_notices.warn)


def _answer(*notices: object, status: int = 200, body: object = None) -> httpx.Response:
    headers = [(HEADER, n if isinstance(n, str) else json.dumps(n, separators=(",", ":"))) for n in notices]
    return httpx.Response(status, headers=headers, json=body if body is not None else {})


class TestReadingNotices:
    def test_reads_the_notice_its_message_values_and_remedy(self):
        [notice] = caller_notices.from_response(_answer(TERMS_NOTICE))
        assert notice.code == "terms_not_accepted"
        assert notice.values == {"version": "2", "terms_url": "https://cmpnd.example/legal/terms"}
        assert notice.remedy is not None
        assert notice.remedy.as_json() == TERMS_NOTICE["remedy"]

    def test_skips_a_value_it_cannot_read_and_keeps_the_rest(self):
        notices = caller_notices.from_response(_answer("not json", {"notice": "x"}, TERMS_NOTICE))
        assert [n.code for n in notices] == ["terms_not_accepted"]

    def test_the_lines_name_the_link_and_the_command_and_leave_the_request_out(self):
        notice = CallerNotice.from_json(TERMS_NOTICE)
        assert notice is not None
        lines = notice.lines()
        assert lines[0] == TERMS_NOTICE["notice"]
        assert "  Open: https://cmpnd.example/legal/terms" in lines
        assert any(line.strip() == "Run:  cmpnd auth terms accept".strip() for line in lines)
        assert not any("/api/v1/auth/terms" in line for line in lines)


class TestReportingOncePerProcess:
    def test_the_library_warns_once_per_notice(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            caller_notices.check_caller_notices(_answer(TERMS_NOTICE))
            caller_notices.check_caller_notices(_answer(TERMS_NOTICE))
        notices = [w for w in caught if issubclass(w.category, CallerNoticeWarning)]
        assert len(notices) == 1
        assert "cmpnd auth terms accept" in str(notices[0].message)

    def test_an_answer_without_the_header_reports_nothing(self):
        reporter = mock.create_autospec(caller_notices.warn)
        caller_notices.report_with(reporter)
        caller_notices.check_caller_notices(_answer())
        reporter.assert_not_called()

    def test_reporting_none_silences(self):
        caller_notices.report_with(None)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            caller_notices.check_caller_notices(_answer(TERMS_NOTICE))
        assert caught == []

    def test_every_client_the_sdk_builds_checks_answers(self):
        reporter = mock.create_autospec(caller_notices.warn)
        caller_notices.report_with(reporter)
        transport = httpx.MockTransport(lambda _request: _answer(TERMS_NOTICE))
        with _http.new_client(transport=transport) as client:
            client.get(f"{EP}/api/v1/programs")
            client.get(f"{EP}/api/v1/programs")
        reporter.assert_called_once()

    def test_the_warning_names_the_callers_line(self):
        transport = httpx.MockTransport(lambda _request: _answer(TERMS_NOTICE))
        with _http.new_client(transport=transport) as client:
            with pytest.warns(CallerNoticeWarning) as caught:
                call_line = sys._getframe().f_lineno + 1
                client.get(f"{EP}/api/v1/programs")
        assert (caught[0].filename, caught[0].lineno) == (__file__, call_line)


def _run_cli(argv: list[str], capsys, handler) -> tuple[str, str, list[str]]:
    """Run the CLI over a real ApiClient whose answers come from ``handler``."""
    paths: list[str] = []

    def record(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return handler(request)

    transport = httpx.MockTransport(record)
    real = _http.network.client_kwargs

    def routed(*, asynchronous: bool, **_: object) -> dict[str, object]:
        return real(asynchronous=asynchronous, transport=transport)

    with (
        mock.patch("sys.argv", ["cmpnd", *argv]),
        mock.patch.dict(os.environ, {"CMPND_API_KEY": "ck_test", "CMPND_ENDPOINT": EP}),
        mock.patch.object(_http.network, "client_kwargs", routed),
    ):
        main()
    out, err = capsys.readouterr()
    return out, err, paths


class TestTheCli:
    def test_prints_the_notice_on_stderr_and_keeps_json_on_stdout(self, capsys):
        out, err, _ = _run_cli(
            ["auth", "notifications", "list", "--json"],
            capsys,
            lambda _r: _answer(TERMS_NOTICE, body={"settings": []}),
        )
        assert json.loads(out) == {"settings": []}
        assert err.count("Notice: ") == 1
        assert TERMS_NOTICE["notice"] in err
        assert "Run:  cmpnd auth terms accept" in err
        assert "https://cmpnd.example/legal/terms" in err

    def test_prints_the_notice_once_per_command(self, capsys):
        # The second command runs in the same process, as a command's further
        # requests do, and reports nothing again.
        _run_cli(["auth", "notifications", "list"], capsys, lambda _r: _answer(TERMS_NOTICE, body={"settings": []}))
        _, err, _ = _run_cli(
            ["auth", "notifications", "list"], capsys, lambda _r: _answer(TERMS_NOTICE, body={"settings": []})
        )
        assert "Notice: " not in err

    @pytest.mark.parametrize("argv", [["auth", "terms"], ["auth", "terms", "show"]])
    def test_the_terms_commands_print_no_notice(self, capsys, argv):
        terms = {"version": "2", "path": "/legal/terms", "accepted": False, "accepted_version": "1"}
        out, err, _ = _run_cli(argv, capsys, lambda _r: _answer(TERMS_NOTICE, body=terms))
        assert json.loads(out)["version"] == "2"
        assert "Notice: " not in err

    def test_accepting_the_terms_prints_no_notice(self, capsys):
        terms = {"version": "2", "path": "/legal/terms", "accepted": False, "accepted_version": "1"}

        def answer(request: httpx.Request) -> httpx.Response:
            if request.method == "POST":
                return _answer(body={**terms, "accepted": True, "accepted_version": "2"})
            return _answer(TERMS_NOTICE, body=terms)

        out, err, paths = _run_cli(["auth", "terms", "accept", "--yes"], capsys, answer)
        assert paths == ["/api/v1/auth/terms", "/api/v1/auth/terms"]
        assert json.loads(out)["accepted"] is True
        assert "Notice: " not in err
