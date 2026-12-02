"""Tests for JiraClient's HTTP helpers — PUT error logging (METH-128)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock

import pytest
import requests

from methodology_framework.jira_client import JiraClient

OVERSIZE_BODY = (
    b'{"errorMessages":["The entered text is too long. It exceeds the allowed '
    b'limit of 32,767 characters."],"errors":{}}'
)


def _response(status_code: int, content: bytes, reason: str) -> requests.Response:
    resp = requests.Response()
    resp.status_code = status_code
    resp._content = content
    resp.reason = reason
    resp.url = "https://example.invalid/rest/api/3/issue/METH-1"
    return resp


def _client(response: requests.Response) -> JiraClient:
    client = JiraClient("https://example.invalid", "METH", "token")
    client.session.put = MagicMock(return_value=response)  # type: ignore[method-assign]
    return client


class TestPutErrorLogging:
    def test_failed_put_logs_status_body_and_payload(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        client = _client(_response(400, OVERSIZE_BODY, "Bad Request"))

        with caplog.at_level(logging.ERROR, logger="methodology_framework.jira_client"):
            with pytest.raises(requests.HTTPError):
                client.update_issue("METH-1", {"summary": "x"})

        records = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert len(records) == 1
        message = records[0].getMessage()
        assert "PUT" in message
        assert "/issue/METH-1" in message
        assert "400" in message
        assert "32,767" in message
        assert '"summary"' in message or "'summary'" in message

    def test_failed_put_log_never_contains_a_credential(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        client = _client(_response(400, OVERSIZE_BODY, "Bad Request"))

        with caplog.at_level(logging.ERROR, logger="methodology_framework.jira_client"):
            with pytest.raises(requests.HTTPError):
                client.update_issue("METH-1", {"summary": "x"})

        assert "Bearer" not in caplog.text

    def test_successful_put_logs_nothing_at_error(self, caplog: pytest.LogCaptureFixture) -> None:
        client = _client(_response(200, b"", "OK"))

        with caplog.at_level(logging.ERROR, logger="methodology_framework.jira_client"):
            empty: dict[str, Any] = client._put("/issue/METH-1", {"fields": {"summary": "x"}})

        assert empty == {}
        assert [r for r in caplog.records if r.levelno == logging.ERROR] == []

        client = _client(_response(200, b'{"key":"METH-1"}', "OK"))
        with caplog.at_level(logging.ERROR, logger="methodology_framework.jira_client"):
            parsed = client._put("/issue/METH-1", {"fields": {"summary": "x"}})

        assert parsed == {"key": "METH-1"}
        assert [r for r in caplog.records if r.levelno == logging.ERROR] == []


# ---------------------------------------------------------------------------
# status_entered_at — the changelog read behind ready_to_merge_hours
# ---------------------------------------------------------------------------


def _json_response(payload: dict[str, Any]) -> requests.Response:
    import json

    return _response(200, json.dumps(payload).encode(), "OK")


def _status_entry(created: str, to: str, frm: str = "Backlog") -> dict[str, Any]:
    return {
        "created": created,
        "items": [
            {"field": "assignee", "toString": to},
            {"field": "status", "fromString": frm, "toString": to},
        ],
    }


def _changelog_client(pages: list[dict[str, Any]]) -> tuple[JiraClient, MagicMock]:
    client = JiraClient("https://example.invalid", "METH", "token")
    get = MagicMock(side_effect=[_json_response(page) for page in pages])
    client.session.get = get  # type: ignore[method-assign]
    return client, get


class TestStatusEnteredAt:
    def test_follows_changelog_pagination(self) -> None:
        client, get = _changelog_client(
            [
                {
                    "startAt": 0,
                    "maxResults": 1,
                    "total": 2,
                    "isLast": False,
                    "values": [_status_entry("2026-10-01T09:00:00.000+0000", "In Progress")],
                },
                {
                    "startAt": 1,
                    "maxResults": 1,
                    "total": 2,
                    "isLast": True,
                    "values": [
                        _status_entry("2026-10-02T09:00:00.000+0000", "Ready for AI agent")
                    ],
                },
            ]
        )

        entered = client.status_entered_at("METH-7", "Ready for AI agent")

        assert entered == datetime(2026, 10, 2, 9, tzinfo=UTC)
        assert get.call_count == 2
        first, second = (call.kwargs["params"] for call in get.call_args_list)
        assert get.call_args_list[0].args[0].endswith("/rest/api/3/issue/METH-7/changelog")
        assert first["startAt"] == "0"
        assert second["startAt"] == "1"

    def test_selects_the_earliest_entry_into_the_status(self) -> None:
        client, _ = _changelog_client(
            [
                {
                    "startAt": 0,
                    "total": 3,
                    "isLast": True,
                    "values": [
                        _status_entry(
                            "2026-10-05T12:00:00.000-0500", "Ready for AI agent", "Waiting"
                        ),
                        _status_entry("2026-10-01T08:30:00.000+0000", "Ready for AI agent"),
                        _status_entry("2026-10-03T08:30:00.000+0000", "Waiting"),
                    ],
                }
            ]
        )

        assert client.status_entered_at("METH-7", "Ready for AI agent") == datetime(
            2026, 10, 1, 8, 30, tzinfo=UTC
        )

    def test_is_none_when_the_issue_never_entered_the_status(self) -> None:
        client, _ = _changelog_client(
            [
                {
                    "startAt": 0,
                    "total": 1,
                    "values": [_status_entry("2026-10-01T08:30:00.000+0000", "In Progress")],
                }
            ]
        )

        assert client.status_entered_at("METH-7", "Ready for AI agent") is None


class TestSearchProjectIssueStatesFields:
    """METH-170: the bulk status read can carry the projected fields in the same search."""

    def _client(self) -> JiraClient:
        from methodology_framework.jira_discovery import JiraShape

        client = JiraClient("https://example.invalid", "METH", "token")
        client.shape = MagicMock(spec=JiraShape, cf_story_file="customfield_10100")
        return client

    def test_requested_fields_ride_the_status_search(self) -> None:
        client = self._client()
        client._post = MagicMock(return_value={"issues": [], "isLast": True})  # type: ignore[method-assign]

        assert client.search_project_issue_states(fields=["summary", "labels"]) == []

        path, body = client._post.call_args.args
        assert path == "/search/jql"
        assert body["fields"] == ["status", "customfield_10100", "summary", "labels"]

    def test_fields_rows_carry_raw_values_across_pages(self) -> None:
        client = self._client()
        page1 = {
            "issues": [
                {
                    "key": "METH-1",
                    "fields": {
                        "status": {"id": "10000"},
                        "customfield_10100": "https://x/a.md",
                        "summary": "One",
                        "labels": ["a"],
                    },
                }
            ],
            "nextPageToken": "tok",
            "isLast": False,
        }
        page2 = {
            "issues": [{"key": "METH-2", "fields": {"status": {"id": "10003"}, "summary": "Two"}}],
            "isLast": True,
        }
        client._post = MagicMock(side_effect=[page1, page2])  # type: ignore[method-assign]

        rows = client.search_project_issue_states(page_size=1, fields=["summary", "labels"])

        assert rows == [
            ("METH-1", "10000", "https://x/a.md", {"summary": "One", "labels": ["a"]}),
            ("METH-2", "10003", None, {"summary": "Two", "labels": None}),
        ]
        assert client._post.call_args_list[1].args[1]["nextPageToken"] == "tok"
        assert client._post.call_args_list[1].args[1]["fields"] == [
            "status",
            "customfield_10100",
            "summary",
            "labels",
        ]

    def test_without_fields_rows_stay_triples(self) -> None:
        client = self._client()
        page = {"issues": [{"key": "METH-1", "fields": {"status": {"id": "1"}}}], "isLast": True}
        client._post = MagicMock(return_value=page)  # type: ignore[method-assign]

        assert client.search_project_issue_states() == [("METH-1", "1", None)]

    def test_error_mid_pagination_propagates(self) -> None:
        client = self._client()
        page1 = {
            "issues": [{"key": "METH-1", "fields": {"status": {"id": "1"}}}],
            "nextPageToken": "tok",
            "isLast": False,
        }
        client._post = MagicMock(side_effect=[page1, requests.HTTPError("429")])  # type: ignore[method-assign]

        with pytest.raises(requests.HTTPError):
            client.search_project_issue_states(fields=["summary"])
