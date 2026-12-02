"""Tests for the cmpnd.Client valset surface."""

from __future__ import annotations

from unittest import mock

import pytest

from cmpnd import _valsets
from cmpnd._http import ApiError


@pytest.fixture
def api():
    client = mock.Mock()
    with mock.patch.object(_valsets, "_client", return_value=client):
        yield client


class TestCreate:
    def test_name_auto_assigned_when_omitted(self, api):
        api.post.return_value = {"id": "vs_1"}
        _valsets.create("p_0123456789Ab")
        _, kwargs = api.post.call_args
        assert kwargs["json"]["program"] == "p_0123456789Ab"
        assert kwargs["json"]["name"].startswith("valset-")

    def test_explicit_name(self, api):
        api.post.return_value = {"id": "vs_1"}
        _valsets.create("p_0123456789Ab", name="gold")
        api.post.assert_called_once_with("/api/v1/valsets", json={"program": "p_0123456789Ab", "name": "gold"})


class TestEntries:
    def test_from_assessment_omits_inputs(self, api):
        api.post.return_value = {"id": "ve_1"}
        _valsets.create_entry("vs_1", expected_outputs={"committee": "X"}, from_assessment="as_1")
        api.post.assert_called_once_with(
            "/api/v1/valsets/vs_1/entries",
            json={"expected_outputs": {"committee": "X"}, "from_assessment": "as_1"},
        )

    def test_explicit_inputs(self, api):
        api.post.return_value = {"id": "ve_1"}
        _valsets.create_entry("vs_1", expected_outputs={"committee": "X"}, inputs={"email_body": "…"})
        api.post.assert_called_once_with(
            "/api/v1/valsets/vs_1/entries",
            json={"expected_outputs": {"committee": "X"}, "inputs": {"email_body": "…"}},
        )

    @pytest.mark.parametrize(
        "kw",
        [{}, {"inputs": {"email_body": "x"}, "from_assessment": "as_1"}],
        ids=["neither", "both"],
    )
    def test_requires_exactly_one_input_source(self, api, kw):
        with pytest.raises(ApiError, match="exactly one"):
            _valsets.create_entry("vs_1", expected_outputs={"committee": "X"}, **kw)
        api.post.assert_not_called()

    def test_list_entries(self, api):
        api.get.return_value = {"entries": [], "total": 0}
        _valsets.list_entries("vs_1")
        api.get.assert_called_once_with("/api/v1/valsets/vs_1/entries", params={"limit": "50", "offset": "0"})

    def test_list_entries_passes_limit_and_offset(self, api):
        api.get.return_value = {"entries": [], "total": 0}
        _valsets.list_entries("vs_1", limit=3, offset=6)
        api.get.assert_called_once_with("/api/v1/valsets/vs_1/entries", params={"limit": "3", "offset": "6"})

    def test_delete_entry_confirms(self, api):
        assert _valsets.delete_entry("ve_1") == {"deleted": "ve_1"}
        api.delete.assert_called_once_with("/api/v1/valsets/entries/ve_1")


class TestReads:
    def test_list_by_program(self, api):
        api.get.return_value = {"valsets": [], "total": 0}
        _valsets.list("p_0123456789Ab")
        api.get.assert_called_once_with(
            "/api/v1/valsets", params={"program": "p_0123456789Ab", "limit": "50", "offset": "0"}
        )

    def test_list_passes_limit_and_offset(self, api):
        api.get.return_value = {"valsets": [], "total": 0}
        _valsets.list("p_0123456789Ab", limit=7, offset=14)
        api.get.assert_called_once_with(
            "/api/v1/valsets", params={"program": "p_0123456789Ab", "limit": "7", "offset": "14"}
        )

    def test_get_by_id(self, api):
        api.get.return_value = {"id": "vs_9"}
        _valsets.get("vs_9")
        api.get.assert_called_once_with("/api/v1/valsets/vs_9")


class TestProgramResolution:
    """A valset's program is a name or a p_ id. A name is looked up, and nothing sends a signature hash."""

    def test_a_name_is_looked_up_and_its_id_sent(self, api):
        api.get.return_value = {"program_id": "p_0123456789Ab", "name": "triage"}
        api.post.return_value = {"id": "vs_1"}
        _valsets.create("triage", name="gold")
        api.get.assert_called_once_with("/api/v1/programs/by-name/triage")
        api.post.assert_called_once_with("/api/v1/valsets", json={"program": "p_0123456789Ab", "name": "gold"})

    def test_a_hex_string_is_a_name_not_a_hash(self, api):
        api.get.side_effect = [{"program_id": "p_0123456789Ab"}, {"valsets": [], "total": 0}]
        _valsets.list("f305d31e21066ef2")
        assert api.get.call_args_list[0] == mock.call("/api/v1/programs/by-name/f305d31e21066ef2")
        assert api.get.call_args_list[1].kwargs["params"]["program"] == "p_0123456789Ab"

    def test_an_unknown_name_says_so(self, api):
        api.get.side_effect = ApiError("not found", status_code=404)
        with pytest.raises(ApiError, match="no program in your organization is named 'nope'"):
            _valsets.list("nope")


def test_default_name_shape():
    import re

    # A human-readable date label; names need not be unique, so no random suffix.
    name = _valsets.default_name()
    assert re.fullmatch(r"valset-\d{8}-\d{6}", name), name
