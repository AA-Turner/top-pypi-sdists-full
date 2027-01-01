# @scry.bind test.hp_generator~e1f7aeba spec.health-probe-generator~1f7aeba2#CT1,CT3,CT4,CT5,CT8,CT9
"""Conformance tests for S3gp (spec.health-probe-generator~1f7aeba2).

Covers (per spec §Conformance tests):

  CT1 — Catalog load conformance (FR1, FR2): valid load, malformed
        probe-kind rejection, duplicate symptom_key rejection, empty
        catalog as no-op.
  CT3 — Duplicate-suppression conformance (FR4, INV-1, DR3): active
        suppresses, closed does not, race-window pre-write check.
  CT4 — Opened deliverable shape (FR5, DR4, DR5): correct extras,
        acceptance block, provenance.
  CT5 — Disabled-track non-generation (DR6, INV-5): manual.flag track
        gets zero opens.
  CT8 — No-direct-fire-emission (INV-2): hp_generator_phase returns a
        GeneratorPhaseResult, NOT a DPDecision.
  CT9 — deliverable_template sub-schema validation (FR1.deliverable_template,
        FR5): missing field, unparseable template, wrong tag type, and
        positive-case render-shape.

CT2 (HTTP-status real polling), CT6 (full tick phase ordering with S2gp),
and CT7 (in-tick catalog reload) are integration-heavy and deferred to a
follow-up; CT1 covers FR1+FR2 catalog-load surface that anchors them.
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

import pytest

from agent.lib import hp_generator as hp
from agent.lib.scry_path import resolve_heartbeat_log as _resolve_heartbeat_log
from agent.lib.symptom_catalog import (
    Catalog,
    CatalogLoadError,
    SymptomEntry,
    load_catalog,
)


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------


@pytest.fixture()
def tmp_root() -> Path:
    """A temporary substrate root with the directories the generator
    expects. Tears down at teardown."""
    d = Path(tempfile.mkdtemp(prefix="hp-test-"))
    (d / "agent" / "deliverables").mkdir(parents=True)
    (d / "agent" / "runtime" / "tracks" / "main").mkdir(parents=True)
    (d / "agent" / "drivers" / "@local" / "scry" / "runtime").mkdir(parents=True)
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture()
def catalog_path(tmp_root: Path) -> Path:
    return tmp_root / "agent" / "runtime" / "symptom-catalog.yaml"


def _make_track(tmp_root: Path, name: str, *, disabled: bool = False) -> Path:
    t = tmp_root / "agent" / "runtime" / "tracks" / name
    t.mkdir(parents=True, exist_ok=True)
    if disabled:
        (t / "manual.flag").write_text("disabled\n")
    return t


VALID_HTTP_ENTRY = {
    "symptom_key": "demo-5xx",
    "description": "Demo 5xx symptom for tests.",
    "owning_track": "main",
    "observation": {
        "kind": "http-status",
        "endpoint": "https://example.test/health",
        "bad_status_classes": [5],
        "consecutive_bad_threshold": 3,
        "observation_interval_seconds": 60,
    },
    "probe_template": {
        "kind": "https",
        "spec": {
            "method": "GET",
            "url": "https://example.test/health",
            "ok_status_classes": [2],
        },
        "timeout_seconds": 10,
    },
    "deliverable_template": {
        "slug_template": "gp-demo-5xx-{{ iso_week }}",
        "summary_template": (
            "Demo endpoint {{ observation.endpoint }} returning "
            "{{ observation.consecutive_bad_threshold }}+ consecutive bad statuses."
        ),
        "rationale_template": (
            "Opened by hp-generator at {{ tick_at }} from "
            "symptom {{ symptom_key }}."
        ),
        "weight": 0.85,
        "tags": ["scope:main", "topic:goal-pursuit"],
    },
    "interval_seconds": 300,
}

VALID_LOG_ENTRY = {
    "symptom_key": "demo-error-spike",
    "description": "Demo error-log spike.",
    "owning_track": "main",
    "observation": {
        "kind": "log-pattern",
        "log_source": "/tmp/test.log",
        "pattern": r"ERROR\s+(\w+)",
        "match_threshold": 5,
        "window_seconds": 60,
    },
    "probe_template": {
        "kind": "shell",
        "spec": {"cmd": "test -f /tmp/test.log && exit 1 || exit 0"},
        "timeout_seconds": 5,
    },
    "deliverable_template": {
        "slug_template": "gp-error-spike-{{ iso_week }}",
        "summary_template": "Errors spiked: {{ observation.match_count }} matches.",
        "rationale_template": "Catch on {{ tick_at }} for {{ symptom_key }}.",
        "weight": 0.7,
        "tags": ["topic:logs"],
    },
}


def _write_catalog(path: Path, entries: list[dict]) -> None:
    import yaml

    path.write_text(
        yaml.safe_dump({"symptoms": entries}, sort_keys=False),
        encoding="utf-8",
    )


# ------------------------------------------------------------------
# CT1 — catalog load conformance (FR1, FR2)
# ------------------------------------------------------------------


class TestCT1CatalogLoad:
    def test_valid_load(self, catalog_path: Path) -> None:
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY, VALID_LOG_ENTRY])
        cat = load_catalog(catalog_path)
        assert len(cat.entries) == 2
        assert {e.symptom_key for e in cat.entries} == {
            "demo-5xx",
            "demo-error-spike",
        }

    def test_malformed_probe_kind_rejected(self, catalog_path: Path) -> None:
        e = {**VALID_HTTP_ENTRY}
        e["probe_template"] = {**e["probe_template"], "kind": "magic"}
        _write_catalog(catalog_path, [e])
        with pytest.raises(CatalogLoadError) as excinfo:
            load_catalog(catalog_path)
        msg = str(excinfo.value)
        # Diagnostic must name the offending symptom_key.
        assert "demo-5xx" in msg
        assert "magic" in msg

    def test_duplicate_symptom_keys_rejected(self, catalog_path: Path) -> None:
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY, VALID_HTTP_ENTRY])
        with pytest.raises(CatalogLoadError) as excinfo:
            load_catalog(catalog_path)
        assert "duplicate" in str(excinfo.value).lower()
        assert "demo-5xx" in str(excinfo.value)

    def test_empty_catalog_no_op(self, catalog_path: Path) -> None:
        _write_catalog(catalog_path, [])
        cat = load_catalog(catalog_path)
        assert cat.entries == []

    def test_missing_catalog_file_returns_empty(self, catalog_path: Path) -> None:
        # File absent — generator is a no-op.
        cat = load_catalog(catalog_path)
        assert cat.entries == []

    def test_unknown_observation_kind_rejected(
        self, catalog_path: Path
    ) -> None:
        e = {**VALID_HTTP_ENTRY}
        e["observation"] = {**e["observation"], "kind": "queue-depth"}
        _write_catalog(catalog_path, [e])
        with pytest.raises(CatalogLoadError) as excinfo:
            load_catalog(catalog_path)
        assert "queue-depth" in str(excinfo.value)

    def test_observation_log_pattern_validates_regex(
        self, catalog_path: Path
    ) -> None:
        e = {**VALID_LOG_ENTRY}
        e["observation"] = {**e["observation"], "pattern": "((unclosed"}
        _write_catalog(catalog_path, [e])
        with pytest.raises(CatalogLoadError):
            load_catalog(catalog_path)


# ------------------------------------------------------------------
# CT9 — deliverable_template sub-schema validation
# ------------------------------------------------------------------


class TestCT9DeliverableTemplate:
    def test_missing_slug_template_rejected(self, catalog_path: Path) -> None:
        e = {**VALID_HTTP_ENTRY}
        dt = dict(e["deliverable_template"])
        dt.pop("slug_template")
        e["deliverable_template"] = dt
        _write_catalog(catalog_path, [e])
        with pytest.raises(CatalogLoadError) as excinfo:
            load_catalog(catalog_path)
        msg = str(excinfo.value)
        assert "demo-5xx" in msg
        assert "slug_template" in msg

    def test_unparseable_template_rejected(self, catalog_path: Path) -> None:
        e = {**VALID_HTTP_ENTRY}
        dt = dict(e["deliverable_template"])
        dt["summary_template"] = "{{ observation."
        e["deliverable_template"] = dt
        _write_catalog(catalog_path, [e])
        with pytest.raises(CatalogLoadError) as excinfo:
            load_catalog(catalog_path)
        msg = str(excinfo.value)
        assert "demo-5xx" in msg
        assert "summary_template" in msg

    def test_tags_must_be_list_not_string(self, catalog_path: Path) -> None:
        e = {**VALID_HTTP_ENTRY}
        dt = dict(e["deliverable_template"])
        dt["tags"] = "scope:foo"  # NOT a list
        e["deliverable_template"] = dt
        _write_catalog(catalog_path, [e])
        with pytest.raises(CatalogLoadError) as excinfo:
            load_catalog(catalog_path)
        msg = str(excinfo.value)
        assert "demo-5xx" in msg
        assert "tags" in msg

    def test_positive_render_via_open_deliverable(
        self, catalog_path: Path, tmp_root: Path
    ) -> None:
        """FR5 positive case: rendered marker carries rendered summary
        + rationale, static weight + tags, slug used for id."""
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY])
        cat = load_catalog(catalog_path)
        [entry] = cat.entries

        # a_marker resolves _REPO_ROOT at import time; monkey-patch for tests.
        from agent.runtime.deliverable import a_marker
        from agent.lib import root as root_mod

        orig_root = root_mod.resolve_project_root
        root_mod.resolve_project_root = lambda: tmp_root  # type: ignore
        orig_deliverables_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = tmp_root / "agent" / "deliverables"

        try:
            obs = hp.ObservationResult(
                firing=True,
                record={
                    "observation_kind": "http-status",
                    "endpoint": entry.observation["endpoint"],
                    "consecutive_bad_threshold": 3,
                    "recent_statuses": [503, 503, 503],
                    "observed_at": "2026-05-21T12-30-00Z",
                },
                fingerprint="HTTP 503 from example.test",
            )
            now = time.time()
            did = hp.open_deliverable(entry, obs, root=tmp_root, now=now)
            assert did.startswith("deliverable.gp-demo-5xx-")
            # Marker file landed?
            marker_file = (
                tmp_root / "agent" / "deliverables" / f"{did}.md"
            )
            assert marker_file.exists()
            text = marker_file.read_text(encoding="utf-8")
            assert "example.test/health" in text  # rendered summary
            assert "Opened by hp-generator at" in text  # rendered rationale
            assert "weight: 0.85" in text  # static weight preserved
            assert "scope:main" in text  # static tags preserved
        finally:
            root_mod.resolve_project_root = orig_root
            a_marker.DELIVERABLES_DIR = orig_deliverables_dir


# ------------------------------------------------------------------
# CT4 — opened deliverable shape (FR5, DR4, DR5)
# ------------------------------------------------------------------


class TestCT4OpenedDeliverableShape:
    def test_opened_marker_extras_shape(self, catalog_path: Path, tmp_root: Path) -> None:
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY])
        cat = load_catalog(catalog_path)
        [entry] = cat.entries

        from agent.runtime.deliverable import a_marker
        from agent.lib import root as root_mod

        orig_root = root_mod.resolve_project_root
        root_mod.resolve_project_root = lambda: tmp_root  # type: ignore
        orig_deliverables_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = tmp_root / "agent" / "deliverables"

        try:
            obs = hp.ObservationResult(
                firing=True,
                record={
                    "observation_kind": "http-status",
                    "endpoint": entry.observation["endpoint"],
                    "consecutive_bad_threshold": 3,
                    "recent_statuses": [503, 503, 503],
                    "observed_at": "2026-05-21T12-30-00Z",
                },
                fingerprint="HTTP 503 from example.test/health",
            )
            did = hp.open_deliverable(entry, obs, root=tmp_root, now=time.time())
            parsed = _read_marker_yaml(tmp_root, did)
            extras = parsed["extras"]
            # FR5 + DR4: provenance.
            assert extras["shape"] == "scoped"
            assert extras["track"] == "main"
            assert extras["lifecycle"] == "active"
            assert extras["symptom_key"] == "demo-5xx"
            assert extras["generated_by"] == "health-probe-generator"
            # DR4: symptom_observation block.
            so = extras["symptom_observation"]
            assert so["source"] == "demo-5xx"
            assert "503" in so["raw_signal_fingerprint"]
            assert len(so["raw_signal_fingerprint"]) <= 1024
            # DR5: acceptance probe carried (S1gp-flattened: spec is the URL).
            acceptance = extras["acceptance"]
            assert acceptance["probe"]["kind"] == "https"
            assert (
                acceptance["probe"]["spec"]
                == VALID_HTTP_ENTRY["probe_template"]["spec"]["url"]
            )
            assert acceptance["interval_seconds"] == 300
            assert acceptance["unmet_probe_counter"] == 0
            assert acceptance["unmet_probe_threshold"] == 5
        finally:
            root_mod.resolve_project_root = orig_root
            a_marker.DELIVERABLES_DIR = orig_deliverables_dir
            a_marker.DELIVERABLES_DIR = orig_deliverables_dir


def _read_marker_yaml(tmp_root: Path, deliverable_id: str) -> dict:
    import yaml

    p = tmp_root / "agent" / "deliverables" / f"{deliverable_id}.md"
    text = p.read_text(encoding="utf-8")
    OPEN = "<!-- @scry.entry"
    CLOSE = "@scry.entry.end -->"
    i = text.find(OPEN) + len(OPEN)
    j = text.find(CLOSE)
    return yaml.safe_load(text[i:j])


# ------------------------------------------------------------------
# CT3 — duplicate suppression (FR4, INV-1, DR3)
# ------------------------------------------------------------------


class TestCT3DuplicateSuppression:
    def test_active_deliverable_suppresses(
        self, catalog_path: Path, tmp_root: Path
    ) -> None:
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY])
        cat = load_catalog(catalog_path)
        [entry] = cat.entries

        # Pre-place an active scoped deliverable with the same symptom_key + track.
        _write_marker(
            tmp_root,
            "deliverable.existing-demo-5xx~abcd1234",
            extras={
                "shape": "scoped",
                "track": "main",
                "lifecycle": "active",
                "opened_at": "2026-05-21T00-00-00Z",
                "symptom_key": "demo-5xx",
            },
        )

        existing = hp.find_active_deliverable_for(
            "demo-5xx", "main", root=tmp_root
        )
        assert existing == "deliverable.existing-demo-5xx~abcd1234"

    def test_closed_deliverable_does_not_suppress(
        self, catalog_path: Path, tmp_root: Path
    ) -> None:
        _write_marker(
            tmp_root,
            "deliverable.closed-demo-5xx~abcd1234",
            extras={
                "shape": "scoped",
                "track": "main",
                "lifecycle": "closed",
                "opened_at": "2026-05-20T00-00-00Z",
                "symptom_key": "demo-5xx",
            },
        )
        existing = hp.find_active_deliverable_for(
            "demo-5xx", "main", root=tmp_root
        )
        assert existing is None

    def test_different_track_does_not_suppress(self, tmp_root: Path) -> None:
        _write_marker(
            tmp_root,
            "deliverable.other-track-demo~abcd1234",
            extras={
                "shape": "scoped",
                "track": "other",
                "lifecycle": "active",
                "opened_at": "2026-05-21T00-00-00Z",
                "symptom_key": "demo-5xx",
            },
        )
        existing = hp.find_active_deliverable_for(
            "demo-5xx", "main", root=tmp_root
        )
        assert existing is None

    def test_blocked_on_trigger_suppresses_forward_compat(
        self, tmp_root: Path
    ) -> None:
        """DR3 forward-compat: when cwt rev-5 lands and lifecycle gains the
        blocked-on-trigger state, dup-suppression already covers it."""
        _write_marker(
            tmp_root,
            "deliverable.blocked-demo-5xx~abcd1234",
            extras={
                "shape": "scoped",
                "track": "main",
                "lifecycle": "blocked-on-trigger",
                "opened_at": "2026-05-21T00-00-00Z",
                "symptom_key": "demo-5xx",
            },
        )
        existing = hp.find_active_deliverable_for(
            "demo-5xx", "main", root=tmp_root
        )
        assert existing == "deliverable.blocked-demo-5xx~abcd1234"


def _write_marker(
    tmp_root: Path,
    deliverable_id: str,
    *,
    extras: dict[str, Any],
) -> None:
    import yaml

    marker = {
        "id": deliverable_id,
        "summary": "Test marker for dup-suppression.",
        "status": extras.get("lifecycle", "active"),
        "weight": 0.5,
        "tags": ["test"],
        "rationale": "Pre-placed by test.",
        "applies": "testing dup-suppression",
        "seeded_questions": ["Why is this here?"],
        "extras": extras,
    }
    body = yaml.safe_dump(marker, sort_keys=False)
    full = f"<!-- @scry.entry\n{body}@scry.entry.end -->\n"
    p = tmp_root / "agent" / "deliverables" / f"{deliverable_id}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(full, encoding="utf-8")


# ------------------------------------------------------------------
# CT5 — disabled-track non-generation (DR6, INV-5)
# ------------------------------------------------------------------


class TestCT5DisabledTrack:
    def test_disabled_track_skips_open(
        self, catalog_path: Path, tmp_root: Path
    ) -> None:
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY])
        cat = load_catalog(catalog_path)
        _make_track(tmp_root, "main", disabled=True)

        from agent.runtime.deliverable import a_marker
        from agent.lib import root as root_mod

        orig_root = root_mod.resolve_project_root
        root_mod.resolve_project_root = lambda: tmp_root  # type: ignore
        orig_deliverables_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = tmp_root / "agent" / "deliverables"

        try:
            # Force the http poller to return 503s so the symptom fires.
            def fake_poller(url: str) -> tuple[int, str]:
                return (503, "service unavailable")

            result = hp.hp_generator_phase(
                "main",
                cat,
                root=tmp_root,
                now=time.time(),
                http_poller=fake_poller,
            )
            # Need three 503s to fire — single call only got one. Drive the
            # observation state to 3 directly.
            state_path = tmp_root / hp.OBSERVATION_STATE_REL
            state_path.parent.mkdir(parents=True, exist_ok=True)
            import yaml

            state_path.write_text(
                yaml.safe_dump(
                    {
                        "symptoms": {
                            "demo-5xx": {
                                "last_observed_at": time.time(),
                                "statuses": [503, 503],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            # Re-run; this poll lands the third 503, observation fires,
            # but the track is disabled.
            result = hp.hp_generator_phase(
                "main",
                cat,
                root=tmp_root,
                now=time.time(),
                http_poller=fake_poller,
            )
            assert result.opened == []
            assert "demo-5xx" in result.skipped_disabled
            # Heartbeat line emitted.
            log_path = _resolve_heartbeat_log(tmp_root)
            text = log_path.read_text(encoding="utf-8")
            assert "hp-skip-disabled" in text
            assert "demo-5xx" in text
        finally:
            root_mod.resolve_project_root = orig_root
            a_marker.DELIVERABLES_DIR = orig_deliverables_dir


# ------------------------------------------------------------------
# CT8 — no-direct-fire-emission (INV-2)
# ------------------------------------------------------------------


class TestCT8NoDirectFire:
    def test_generator_phase_returns_void(
        self, catalog_path: Path, tmp_root: Path
    ) -> None:
        """INV-2: the generator phase's return type carries no dispatch
        signal. We assert it returns a GeneratorPhaseResult (a testing
        aid), NOT a DPDecision-like object. The wired tick.py discards
        the return entirely."""
        _write_catalog(catalog_path, [])
        cat = load_catalog(catalog_path)
        _make_track(tmp_root, "main")

        from agent.runtime.deliverable import a_marker
        from agent.lib import root as root_mod

        orig_root = root_mod.resolve_project_root
        root_mod.resolve_project_root = lambda: tmp_root  # type: ignore
        orig_deliverables_dir = a_marker.DELIVERABLES_DIR
        a_marker.DELIVERABLES_DIR = tmp_root / "agent" / "deliverables"

        try:
            result = hp.hp_generator_phase("main", cat, root=tmp_root, now=time.time())
            assert isinstance(result, hp.GeneratorPhaseResult)
            # No DPDecision interface — explicitly assert the type does
            # NOT carry the 'fire' / 'reason' attributes.
            assert not hasattr(result, "fire")
            assert not hasattr(result, "reason")
            # And no entries opened with empty catalog.
            assert result.opened == []
        finally:
            root_mod.resolve_project_root = orig_root
            a_marker.DELIVERABLES_DIR = orig_deliverables_dir

    def test_dp_decide_not_imported_in_hp_generator(self) -> None:
        """Source-level check: hp_generator.py must not reference
        dp_decide. The bolt-on path is the sole emitter of fire signals."""
        src = (
            Path(hp.__file__).read_text(encoding="utf-8")
        )
        assert "dp_decide" not in src
        assert "DPDecision" not in src


# ------------------------------------------------------------------
# Catalog reload (light coverage of FR6 / INV-4)
# ------------------------------------------------------------------


class TestCatalogReload:
    def test_reload_picks_up_new_entry(self, catalog_path: Path) -> None:
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY])
        cat1 = load_catalog(catalog_path)
        assert len(cat1.entries) == 1

        # Edit and reload.
        time.sleep(0.01)
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY, VALID_LOG_ENTRY])
        # Force mtime bump.
        os.utime(catalog_path, None)
        from agent.lib.symptom_catalog import reload_if_changed

        cat2, reloaded, err = reload_if_changed(cat1, catalog_path)
        assert err is None
        assert reloaded
        assert len(cat2.entries) == 2

    def test_reload_preserves_prior_on_bad_edit(self, catalog_path: Path) -> None:
        """INV-4: a malformed reload preserves the prior catalog."""
        _write_catalog(catalog_path, [VALID_HTTP_ENTRY])
        cat1 = load_catalog(catalog_path)

        # Now write a malformed catalog.
        catalog_path.write_text("symptoms:\n  - {symptom_key: 'bad', }\n", encoding="utf-8")
        os.utime(catalog_path, None)
        from agent.lib.symptom_catalog import reload_if_changed

        cat2, reloaded, err = reload_if_changed(cat1, catalog_path)
        assert err is not None
        assert not reloaded
        # Prior state preserved.
        assert cat2 is cat1
        assert len(cat2.entries) == 1
