"""Tests for the cmpnd.Client assessment surface."""

from __future__ import annotations

from unittest import mock

import pytest

from cmpnd import _assessments


@pytest.fixture
def api():
    client = mock.Mock()
    with mock.patch.object(_assessments, "_client", return_value=client):
        yield client


class TestCreate:
    def test_minimal_defaults_to_neutral(self, api):
        api.post.return_value = {"id": "as_1"}
        out = _assessments.create("t-1")
        api.post.assert_called_once_with("/api/v1/assessments", json={"trace_id": "t-1", "conclusion": "neutral"})
        assert out == {"id": "as_1"}

    def test_body_and_typed_annotations(self, api):
        api.post.return_value = {"id": "as_1"}
        _assessments.create(
            "t-1",
            conclusion="down",
            body="wrong",
            annotations=[
                ("span", "s1", "n1"),
                ("output", "/trends/2", "n2"),
            ],
        )
        api.post.assert_called_once_with(
            "/api/v1/assessments",
            json={
                "trace_id": "t-1",
                "conclusion": "down",
                "body": "wrong",
                "annotations": [
                    {"kind": "span", "ref": "s1", "note": "n1"},
                    {"kind": "output", "ref": "/trends/2", "note": "n2"},
                ],
            },
        )


class TestReads:
    def test_list_by_program_with_default_page(self, api):
        api.get.return_value = {"assessments": [], "total": 0}
        _assessments.list("p_0123456789Ab")
        api.get.assert_called_once_with(
            "/api/v1/assessments", params={"program": "p_0123456789Ab", "limit": "50", "offset": "0"}
        )

    def test_list_passes_limit_and_offset(self, api):
        api.get.return_value = {"assessments": [], "total": 0}
        _assessments.list("p_0123456789Ab", limit=5, offset=10)
        api.get.assert_called_once_with(
            "/api/v1/assessments", params={"program": "p_0123456789Ab", "limit": "5", "offset": "10"}
        )

    def test_list_by_program_name_sends_its_id(self, api):
        api.get.side_effect = [{"program_id": "p_0123456789Ab"}, {"assessments": [], "total": 0}]
        _assessments.list("triage")
        assert api.get.call_args_list == [
            mock.call("/api/v1/programs/by-name/triage"),
            mock.call("/api/v1/assessments", params={"program": "p_0123456789Ab", "limit": "50", "offset": "0"}),
        ]

    def test_list_by_trace(self, api):
        api.get.return_value = {"assessments": [], "total": 0}
        _assessments.list(trace_id="t-42")
        api.get.assert_called_once_with(
            "/api/v1/assessments", params={"trace_id": "t-42", "limit": "50", "offset": "0"}
        )

    def test_list_rejects_both_program_and_trace(self, api):
        with pytest.raises(ValueError):
            _assessments.list("p_0123456789Ab", trace_id="t-42")

    def test_list_rejects_neither_program_nor_trace(self, api):
        with pytest.raises(ValueError):
            _assessments.list()

    def test_get_by_id(self, api):
        api.get.return_value = {"id": "as_9"}
        _assessments.get("as_9")
        api.get.assert_called_once_with("/api/v1/assessments/as_9")


class TestDelete:
    def test_delete_by_id(self, api):
        api.delete.return_value = None
        assert _assessments.delete("as_9") is None
        api.delete.assert_called_once_with("/api/v1/assessments/as_9")
