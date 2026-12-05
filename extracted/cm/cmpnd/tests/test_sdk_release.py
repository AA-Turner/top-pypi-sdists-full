"""A source tree reports ``0.0.0+source``, and no reader takes it for a release.

``0.0.0`` is never published (docs/plans/2026-12-02-sdk-releases-tracked-by-tags.md,
"Unreleased versions"), so a version whose release segment is ``0.0.0`` names a tree
that no release built. The upgrade warning skips it. The trace label states it as it
is, so a trace says which source produced it.
"""

from __future__ import annotations

import importlib.metadata
import warnings

import httpx
import pytest

from cmpnd import _http, labels
from cmpnd_ingest import client_floor, sdk_release


@pytest.mark.parametrize(
    ("version", "released"),
    [
        ("0.124.1", True),
        ("1.0.0", True),
        ("0.0.1", True),
        ("0.0.0", False),
        ("0.0.0+source", False),
        ("0.0.0+source.3f2a9c41b07e5d16", False),
        ("0.0.0+local", False),
        ("0+unknown", False),
        ("", False),
    ],
)
def test_a_release_segment_of_zero_is_never_a_release(version: str, released: bool) -> None:
    assert sdk_release.is_release(version) is released


def test_a_source_tree_is_never_told_to_upgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_floor, "_warned", set())
    monkeypatch.setattr(client_floor, "_installed_version", lambda: "0.0.0+source")
    transport = httpx.MockTransport(lambda _r: httpx.Response(200, headers={client_floor.HEADER: "0.122.3"}))
    with _http.new_client(transport=transport) as client:
        with warnings.catch_warnings():
            warnings.simplefilter("error", client_floor.UpgradeRequiredWarning)
            client.get("https://platform.cmpnd.ai/api/v1/deployments")


@pytest.mark.parametrize("version", ["0.0.0+source", "0.0.0+source.3f2a9c41b07e5d16"])
def test_a_source_tree_labels_its_source_version(monkeypatch: pytest.MonkeyPatch, version: str) -> None:
    real_version = importlib.metadata.version
    monkeypatch.setattr(importlib.metadata, "version", lambda name: version if name == "cmpnd" else real_version(name))
    monkeypatch.setattr(labels, "_versions", {})
    assert labels.sdk_version() == version


def test_a_copy_with_no_version_labels_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    # cmpnd/__init__.py falls back to 0.0.0 when no metadata names a version.
    real_version = importlib.metadata.version
    monkeypatch.setattr(importlib.metadata, "version", lambda name: "0.0.0" if name == "cmpnd" else real_version(name))
    monkeypatch.setattr(labels, "_versions", {})
    assert labels.sdk_version() is None


def test_a_release_labels_its_version(monkeypatch: pytest.MonkeyPatch) -> None:
    real_version = importlib.metadata.version
    monkeypatch.setattr(
        importlib.metadata, "version", lambda name: "0.124.1" if name == "cmpnd" else real_version(name)
    )
    monkeypatch.setattr(labels, "_versions", {})
    assert labels.sdk_version() == "0.124.1"
