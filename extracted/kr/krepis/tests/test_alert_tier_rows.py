"""Row-level routing, cache lifetime and muted-topic contracts for alert_tiers.

Every test here pins a rule whose removal leaves the rest of the tier suite
green: a wildcard row only covers names that START with its prefix, the
registry is re-read once CACHE_TTL_SEC has elapsed (and exactly at the
limit), malformed documents and missing fields fail upward to PAGE, and the
muted-topic block refuses anything that is not a non-empty string.
"""

from __future__ import annotations

import json

import pytest

from krepis import alert_tiers


@pytest.fixture(autouse=True)
def _clean_cache():
    alert_tiers.reset_cache()
    yield
    alert_tiers.reset_cache()


def _doc(entries, **extra):
    doc = {
        "schema_version": 1,
        "generated_at": "2026-09-09T00:00:00+00:00",
        "source_digest": "sha256:test",
        "colliding_sources": [],
        "entries": entries,
        "muted_topics": {},
    }
    doc.update(extra)
    return doc


def _write_registry(tmp_path, monkeypatch, doc):
    path = tmp_path / "alert_tier_registry.json"
    path.write_text(json.dumps(doc))
    monkeypatch.setenv(alert_tiers.REGISTRY_PATH_ENV, str(path))
    alert_tiers.reset_cache()
    return path


# ── Wildcard rows only cover their own prefix ──────────────────────────────


def test_wildcard_row_does_not_capture_an_unrelated_program(tmp_path, monkeypatch):
    """One quiet `runner:*` row must not silence every program without a row."""
    _write_registry(tmp_path, monkeypatch, _doc([
        {"class": "runners", "source": "runner:*", "tier": "tracked-only"},
    ]))
    covered = alert_tiers.resolve_tier("runner:a", "critical")
    assert covered.tier == alert_tiers.TIER_TRACKED_ONLY
    assert covered.registry_drift is False

    other = alert_tiers.resolve_tier("other", "critical")
    assert other.tier == alert_tiers.TIER_PAGE
    assert other.registry_drift is True


def test_exact_row_wins_over_wildcard_row(tmp_path, monkeypatch):
    _write_registry(tmp_path, monkeypatch, _doc([
        {"class": "wild", "source": "runner:*", "tier": "tracked-only"},
        {"class": "exact", "source": "runner:a", "tier": "page"},
    ]))
    d = alert_tiers.resolve_tier("runner:a", "info")
    assert d.alert_class == "exact"
    assert d.tier == alert_tiers.TIER_PAGE


def test_longer_wildcard_row_wins_over_shorter(tmp_path, monkeypatch):
    _write_registry(tmp_path, monkeypatch, _doc([
        {"class": "short", "source": "runner:*", "tier": "page"},
        {"class": "long", "source": "runner:gpu:*", "tier": "tracked-only"},
    ]))
    d = alert_tiers.resolve_tier("runner:gpu:1", "info")
    assert d.alert_class == "long"
    assert d.tier == alert_tiers.TIER_TRACKED_ONLY


# ── The registry is cached for CACHE_TTL_SEC, then read again ──────────────


def _prime_clock(monkeypatch, start=1000.0):
    now = [start]
    monkeypatch.setattr(alert_tiers.time, "monotonic", lambda: now[0])
    return now


def test_registry_is_read_once_within_ttl_and_again_after(tmp_path, monkeypatch):
    path = tmp_path / "alert_tier_registry.json"
    path.write_text(json.dumps(_doc([
        {"class": "first", "source": "s", "tier": "tracked-only"},
    ])))
    monkeypatch.setenv(alert_tiers.REGISTRY_PATH_ENV, str(path))
    alert_tiers.reset_cache()
    now = _prime_clock(monkeypatch)

    assert alert_tiers.resolve_tier("s", "info").alert_class == "first"

    # A corrected row lands on disk; inside the TTL the cached copy still wins.
    path.write_text(json.dumps(_doc([
        {"class": "second", "source": "s", "tier": "page"},
    ])))
    now[0] = 1000.0 + alert_tiers.CACHE_TTL_SEC - 1
    assert alert_tiers.resolve_tier("s", "info").alert_class == "first"

    # Past the TTL the corrected document is read again.
    now[0] = 1000.0 + alert_tiers.CACHE_TTL_SEC + 1
    assert alert_tiers.resolve_tier("s", "info").alert_class == "second"


def test_registry_is_reread_exactly_at_the_ttl_boundary(tmp_path, monkeypatch):
    path = tmp_path / "alert_tier_registry.json"
    path.write_text(json.dumps(_doc([
        {"class": "first", "source": "s", "tier": "tracked-only"},
    ])))
    monkeypatch.setenv(alert_tiers.REGISTRY_PATH_ENV, str(path))
    alert_tiers.reset_cache()
    now = _prime_clock(monkeypatch)

    assert alert_tiers.resolve_tier("s", "info").alert_class == "first"
    path.write_text(json.dumps(_doc([
        {"class": "second", "source": "s", "tier": "page"},
    ])))
    now[0] = 1000.0 + alert_tiers.CACHE_TTL_SEC
    assert alert_tiers.resolve_tier("s", "info").alert_class == "second"


# ── Malformed registry / missing fields fail upward to PAGE ────────────────


def test_valid_json_that_is_not_an_object_pages(tmp_path, monkeypatch):
    path = tmp_path / "alert_tier_registry.json"
    path.write_text(json.dumps(["not", "an", "object"]))
    monkeypatch.setenv(alert_tiers.REGISTRY_PATH_ENV, str(path))
    alert_tiers.reset_cache()

    d = alert_tiers.resolve_tier("s", "info")
    assert d.tier == alert_tiers.TIER_PAGE
    assert d.registry_drift is True
    assert d.registry_unreadable is True


@pytest.mark.parametrize("empty", [None, ""])
def test_empty_source_pages_even_against_a_catchall_wildcard(
    tmp_path, monkeypatch, empty
):
    _write_registry(tmp_path, monkeypatch, _doc([
        {"class": "catchall", "source": "*", "tier": "tracked-only"},
    ]))
    d = alert_tiers.resolve_tier(empty, "info")
    assert d.tier == alert_tiers.TIER_PAGE
    assert d.registry_drift is True


@pytest.mark.parametrize("row", [
    {"class": "no-tier", "source": "s"},
    {"class": "unknown-tier", "source": "s", "tier": "traked-only"},
])
def test_row_with_missing_or_unknown_tier_pages(tmp_path, monkeypatch, row):
    _write_registry(tmp_path, monkeypatch, _doc([row]))
    assert alert_tiers.resolve_tier("s", "info").tier == alert_tiers.TIER_PAGE


# ── An episode override with an empty `when` never applies ────────────────


def test_episode_override_with_empty_when_never_applies(tmp_path, monkeypatch):
    _write_registry(tmp_path, monkeypatch, _doc([
        {"class": "recon", "source": "eod-recon", "tier": "page",
         "episode_overrides": [{"when": {}, "tier": "tracked-only"}]},
    ]))
    assert alert_tiers.resolve_tier("eod-recon", "warning").tier == alert_tiers.TIER_PAGE
    assert alert_tiers.resolve_tier(
        "eod-recon", "warning", {"anything": "else"}
    ).tier == alert_tiers.TIER_PAGE


# ── The muted-topic map refuses non-map and non-string entries ─────────────


def test_muted_topic_is_none_when_muted_topics_is_missing_or_not_a_map(
    tmp_path, monkeypatch
):
    doc = _doc([])
    del doc["muted_topics"]
    _write_registry(tmp_path, monkeypatch, doc)
    assert alert_tiers.muted_sibling_topic_name("topic-a") is None

    for bad in ([], "topic-a-quiet", 3):
        _write_registry(tmp_path, monkeypatch, _doc([], muted_topics=bad))
        assert alert_tiers.muted_sibling_topic_name("topic-a") is None


def test_muted_topic_entry_must_be_a_non_empty_string(tmp_path, monkeypatch):
    _write_registry(tmp_path, monkeypatch, _doc([], muted_topics={
        "null-entry": None,
        "number-entry": 42,
        "empty-entry": "",
    }))
    assert alert_tiers.muted_sibling_topic_name("null-entry") is None
    assert alert_tiers.muted_sibling_topic_name("number-entry") is None
    assert alert_tiers.muted_sibling_topic_name("empty-entry") is None
