import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream.events import Stream, auth, protocol
from segmentstream.events._inspection import events_manifest, inspect_events


def test_declarations_are_deterministic_and_immutable() -> None:
    a = Stream(key="website", auth=auth.WriteKey(), protocol=protocol.Json())
    b = Stream(key="mobile", retention_days=30)
    assert events_manifest((a, b)) == events_manifest((b, a))
    with pytest.raises(ValidationError):
        a.key = "changed"
    with pytest.raises(ValueError, match="unique"):
        events_manifest((a, a))


@pytest.mark.parametrize("value", ["", "Website", "a-b", "a" * 64, "a\n"])
def test_invalid_stream_keys(value: str) -> None:
    with pytest.raises(ValidationError):
        Stream(key=value)


@pytest.mark.parametrize("value", [0, -1, 1048577, True, "65536"])
def test_invalid_request_limits(value: object) -> None:
    with pytest.raises(ValidationError):
        Stream.model_validate({"key": "website", "max_body_bytes": value})


def test_inspection_loads_events_tuple(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "events.py").write_text(
        'from segmentstream.events import Stream\nstreams = (Stream(key="website"),)\n'
    )
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "manifest.json"
    inspect_events(output)
    assert json.loads(output.read_text())["streams"][0]["key"] == "website"
    (tmp_path / "events.py").write_text("streams = []\n")
    with pytest.raises(TypeError, match="tuple"):
        inspect_events(output)


def test_manifest_fixture() -> None:
    actual = events_manifest(
        (
            Stream(key="website"),
            Stream(key="mobile", retention_days=30),
            Stream(
                key="web",
                auth=auth.Origin(("https://cloud.segmentstream.com",)),
                protocol=protocol.Json(batch=True),
            ),
            Stream(key="hybrid", auth=(auth.WriteKey(), auth.Origin(("https://*.example.com",)))),
        )
    )
    fixture = Path(__file__).parents[3] / "tests/fixtures/events-manifest.json"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        fixture.write_text(json.dumps(actual, indent=2, sort_keys=True) + "\n")
    expected = json.loads(fixture.read_text())
    actual.pop("sdkVersion")
    expected.pop("sdkVersion")
    assert actual == expected


def test_manifest_sorting_uses_ascii_codepoints() -> None:
    manifest = events_manifest((Stream(key="a_"), Stream(key="a0")))
    assert [item["key"] for item in manifest["streams"]] == ["a0", "a_"]
    assert (
        manifest["declarationHash"]
        == events_manifest(tuple(reversed((Stream(key="a_"), Stream(key="a0")))))["declarationHash"]
    )


def test_shared_collector_wire_fixtures_preserve_complete_json() -> None:
    fixtures = Path(__file__).parents[3] / "tests/fixtures"
    config = json.loads((fixtures / "event-collector-config.json").read_text())
    request = json.loads((fixtures / "event-json-request.json").read_text())
    row = json.loads((fixtures / "event-pubsub-row.json").read_text())
    assert config["schemaVersion"] == row["envelope_version"] == 1
    assert config["streamKey"] == row["stream_key"]
    assert config["protocol"] == row["protocol"] == "json"
    assert json.loads(row["body"]) == request
    assert json.loads(row["body"])["large_integer"] == 9007199254740993
    assert row["event_id"] == request["event_id"]
    assert row["event_time"] == request["event_time"]


def test_browser_auth_sets_are_normalized_and_derive_kind() -> None:
    origins = auth.Origin(("https://EXAMPLE.com:443", "https://*.example.com"))
    browser = Stream(key="web", auth=origins, protocol=protocol.Json(batch=True))
    hybrid = Stream(key="hybrid", auth=(auth.WriteKey(), origins))
    assert browser.kind == "browser"
    assert hybrid.kind == "hybrid"
    assert Stream(key="server").kind == "server"
    assert events_manifest((hybrid,)) == events_manifest(
        (Stream(key="hybrid", auth=(origins, auth.WriteKey())),)
    )
    manifest = events_manifest((browser,))
    assert manifest["streams"][0]["auth"] == [
        {"type": "origin", "origins": ["https://*.example.com", "https://example.com"]}
    ]
    assert manifest["streams"][0]["protocol"] == {"type": "json", "batch": True}
    assert Stream(key="default").auth == Stream(key="default", auth=auth.WriteKey()).auth


def test_workspace_origin_keeps_manifest_portable_and_auth_modes_distinct() -> None:
    own = auth.WorkspaceOrigin()
    site = auth.Origin(("https://external.example",))
    stream = Stream(key="app", auth=own)
    assert events_manifest((stream,))["streams"][0]["auth"] == [{"type": "workspace_origin"}]
    assert stream.kind == Stream(key="mixed", auth=(site, own)).kind == "browser"
    assert Stream(key="hybrid", auth=(site, auth.WriteKey(), own)).kind == "hybrid"
    with pytest.raises(ValidationError):
        Stream(key="app", auth=(own, own))
    with pytest.raises(ValidationError):
        Stream(
            key="app", auth=(own, auth.Origin(tuple(f"https://app{i}.example" for i in range(100))))
        )


@pytest.mark.parametrize(
    "value", [(), (auth.WriteKey(), auth.WriteKey()), ("unknown",), [], {"type": "write_key"}]
)
def test_invalid_auth_sets(value: object) -> None:
    with pytest.raises(ValidationError):
        Stream(key="web", auth=value)


def test_shared_origin_normalization_contract() -> None:
    fixtures = json.loads(
        (Path(__file__).parents[3] / "tests/fixtures/event-origins.json").read_text()
    )
    for case in fixtures["valid"]:
        assert auth.Origin((case["input"],)).origins == (case["normalized"],)
    for value in fixtures["invalid"]:
        with pytest.raises(ValueError):
            auth.Origin((value,))


def test_origin_and_protocol_bounds() -> None:
    for values in [
        (),
        tuple(f"https://host{i}.example" for i in range(101)),
        ("https://" + "a" * 250,),
    ]:
        with pytest.raises(ValidationError):
            auth.Origin(values)
    with pytest.raises(ValidationError):
        protocol.Json(batch="true")
