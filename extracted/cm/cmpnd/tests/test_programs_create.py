"""``cmpnd programs create`` over a real HTTP client.

The property under test is the request that leaves the process, so each test
drives a real ``httpx.Client`` over a capturing ``MockTransport`` and asserts on
the bytes sent (python-sdk/AGENTS.md, "assert wire shape over a real client").
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
from unittest import mock

import httpx
import pytest

from cmpnd import configuration
from cmpnd.cli import api_client
from cmpnd.cli.commands import programs as programs_cli

ANSWER = {"program_id": "p_0123456789Ab", "name": "triage", "created": True}


@pytest.fixture(autouse=True)
def _clean_configuration(monkeypatch):
    configuration._config = None
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.delenv("CMPND_ENDPOINT", raising=False)
    yield
    configuration._config = None


@contextmanager
def _over_the_wire(answer: httpx.Response) -> Iterator[list[httpx.Request]]:
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return answer

    real = httpx.Client
    with mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle))):
        yield sent


class TestCliCreate:
    def _parse(self, argv: list[str]) -> argparse.Namespace:
        parser = argparse.ArgumentParser(prog="cmpnd")
        programs_cli.register(parser.add_subparsers(dest="resource"))
        return parser.parse_args(argv)

    def test_prints_the_bare_id_on_stdout(self, capsys):
        args = self._parse(["programs", "create", "triage"])
        client = api_client.ApiClient("ck_test", "http://serve.test")
        with _over_the_wire(httpx.Response(201, json=ANSWER)) as sent:
            result = args.func(client, args)

        assert result is None
        out, err = capsys.readouterr()
        assert out == "p_0123456789Ab\n"
        assert "triage" in err
        (request,) = sent
        assert request.method == "PUT"
        assert request.url.path == "/api/v1/programs/by-name/triage"

    def test_json_returns_the_answer(self, capsys):
        args = self._parse(["programs", "create", "triage", "--json"])
        client = api_client.ApiClient("ck_test", "http://serve.test")
        with _over_the_wire(httpx.Response(201, json=ANSWER)):
            result = args.func(client, args)

        assert result == ANSWER
        assert capsys.readouterr().out == ""

    @pytest.mark.parametrize(
        ("argv", "source"),
        [
            (["programs", "create"], "`cmpnd programs create` without a program name"),
            (["programs", "create", "--name", "triage"], "`cmpnd programs create --name`"),
            (["programs", "create", "triage", "--name", "older"], "`cmpnd programs create --name`"),
        ],
    )
    def test_only_the_program_name_form_is_accepted(self, argv, source):
        args = self._parse(argv)
        client = api_client.ApiClient("ck_test", "http://serve.test")
        with (
            _over_the_wire(httpx.Response(201, json=ANSWER)) as sent,
            pytest.raises(api_client.CliError) as refused,
        ):
            args.func(client, args)

        assert str(refused.value).startswith(f"{source} is deprecated and no longer accepted")
        assert "`cmpnd programs create capital-qa`" in str(refused.value)
        assert sent == []
