"""CMP-444: persist the compiled-from lineage tag across a disk reload.

GEPA stamps a compiled program with ``_optimization_run_id`` (``gepa.py`` /
``_gepa_patch.py``); a later ``compile()`` reads it back in
``enrich_from_program`` and sends it as ``compiled_from_run_id``, which is how
the cross-run lineage chain is built. That tag is a plain instance attribute,
and DSPy's state-only save/load (``.json`` / ``.pkl`` with ``save_program=False``)
serializes only named parameters — so the tag is dropped across ``save()`` /
``load()`` or a process restart, and the lineage silently vanishes.

``_program_patch.patch_program_state()`` wraps ``dump_state`` / ``load_state``
on both the composite-``Module`` and bare-``Predict`` paths so the tag
round-trips. See the CMP-444 gap comment for the full analysis.
"""

from __future__ import annotations

import json

import pytest

pytest.importorskip("dspy")

import dspy  # noqa: E402

from cmpnd import _program_patch  # noqa: E402
from cmpnd.optimizers import tracker  # noqa: E402


@pytest.fixture(autouse=True)
def _patched():
    _program_patch.patch_program_state()


class _Tiny(dspy.Module):
    def __init__(self):
        super().__init__()
        self.predict = dspy.Predict("q -> a")

    def forward(self, q):
        return self.predict(q=q)


def test_composite_module_roundtrips_tag_json(tmp_path):
    prog = _Tiny()
    prog._optimization_run_id = "op_PARENT00001"
    path = tmp_path / "p.json"
    prog.save(str(path))

    loaded = _Tiny()
    loaded.load(str(path))
    assert loaded._optimization_run_id == "op_PARENT00001"


def test_composite_module_roundtrips_tag_pkl(tmp_path):
    prog = _Tiny()
    prog._optimization_run_id = "op_PARENT00002"
    path = tmp_path / "p.pkl"
    prog.save(str(path))

    loaded = _Tiny()
    loaded.load(str(path), allow_pickle=True)
    assert loaded._optimization_run_id == "op_PARENT00002"


def test_bare_predict_roundtrips_tag_json(tmp_path):
    prog = dspy.Predict("q -> a")
    prog._optimization_run_id = "op_BARE000001"
    path = tmp_path / "p.json"
    prog.save(str(path))

    loaded = dspy.Predict("q -> a")
    loaded.load(str(path))
    assert loaded._optimization_run_id == "op_BARE000001"
    # The strip keeps the internal carrier key off the instance.
    assert not hasattr(loaded, _program_patch._LINEAGE_KEY)


def test_a_downloaded_result_restores_its_version_and_keeps_it(tmp_path):
    """Serve names the result's version, a d_ id, in the carrier of the compiled
    program it hands out. Loading restores it, and a later save keeps it."""
    downloaded = _Tiny().dump_state()
    downloaded[_program_patch._LINEAGE_KEY] = {
        "optimization_run_id": "op_RESULT00001",
        "deployment_id": "d_RESULT00001",
    }
    prog = _Tiny()
    prog.load_state(downloaded)
    assert prog._optimization_run_id == "op_RESULT00001"
    assert prog._cmpnd_deployment_id == "d_RESULT00001"

    path = tmp_path / "p.json"
    prog.save(str(path))
    reloaded = _Tiny()
    reloaded.load(str(path))
    assert reloaded._cmpnd_deployment_id == "d_RESULT00001"


def test_loading_a_state_without_a_version_clears_the_earlier_one(tmp_path):
    """A module that loads a downloaded result, then an older state that names no
    version, is no longer that version: its traces and its next save drop the d_ id."""
    downloaded = _Tiny().dump_state()
    downloaded[_program_patch._LINEAGE_KEY] = {"deployment_id": "d_RESULT00001"}
    prog = _Tiny()
    prog.load_state(downloaded)
    assert prog._cmpnd_deployment_id == "d_RESULT00001"

    prog.load_state(_Tiny().dump_state())
    assert not hasattr(prog, "_cmpnd_deployment_id")
    path = tmp_path / "p.json"
    prog.save(str(path))
    assert _program_patch._LINEAGE_KEY not in json.loads(path.read_bytes())


def test_untagged_program_writes_no_carrier(tmp_path):
    prog = _Tiny()
    path = tmp_path / "p.json"
    prog.save(str(path))

    state = json.loads(path.read_bytes())
    assert _program_patch._LINEAGE_KEY not in state

    loaded = _Tiny()
    loaded.load(str(path))
    assert not hasattr(loaded, "_optimization_run_id")


def test_loaded_tag_feeds_compiled_from(tmp_path):
    # The end goal: a reloaded program's tag becomes the next run's lineage.
    prog = _Tiny()
    prog._optimization_run_id = "op_PRIOR00001"
    path = tmp_path / "p.json"
    prog.save(str(path))

    loaded = _Tiny()
    loaded.load(str(path))

    trk = tracker.OptimizationTracker(optimizer_type="GEPA", program_name="X")
    tracker.enrich_from_program(trk, student=loaded, trainset=[])
    assert trk.compiled_from_run_id == "op_PRIOR00001"


def test_wrappers_forward_only_callers_args():
    # The patch is installed process-wide, so the wrappers must forward only what
    # the caller passed, whatever dump_state/load_state signature the installed
    # DSPy has: a bare positional round-trip must not raise from an injected
    # keyword such as allow_unsafe_lm_state.
    prog = _Tiny()
    state = prog.dump_state()  # no json_mode kwarg
    _Tiny().load_state(state)  # no allow_unsafe_lm_state kwarg


def test_patch_is_idempotent():
    # The autouse fixture already patched; a second call must be a no-op.
    before = dspy.Module.dump_state
    _program_patch.patch_program_state()
    assert dspy.Module.dump_state is before
