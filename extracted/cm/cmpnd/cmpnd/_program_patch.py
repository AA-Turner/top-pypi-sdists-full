"""Persist the compiled-from lineage tag across DSPy's state-only save/load.

GEPA tags a compiled program with ``result._optimization_run_id`` (see
``cmpnd/optimizers/gepa.py`` and ``cmpnd/_gepa_patch.py``); a subsequent
``compile()`` starting from that program reads the tag back in
``tracker.enrich_from_program`` and sends it as ``compiled_from_run_id``, which
is how the cross-run lineage chain (Go breadcrumb bar) is built.

That tag is a plain instance attribute. DSPy's state-only save path
(``module.save("p.json")`` / ``.pkl`` with ``save_program=False``) serializes
**only named parameters** — ``BaseModule.dump_state`` returns
``{name: param.dump_state()}`` and ``load_state`` iterates only parameter names
— so the tag is dropped on both ends of a disk round-trip and the lineage
silently vanishes across a save/load or process restart. (``save_program=True``
cloudpickles the whole instance and already preserves it; the gap is exclusively
the state-only path, which is the one DSPy steers users toward.)

DSPy exposes no extension point for out-of-band instance state (no
``get_extra_state`` / attribute allowlist; ``metadata`` is DSPy-owned). Rather
than change DSPy upstream, ``patch_program_state()`` wraps
``dump_state`` / ``load_state`` on the two classes that define them — the
composite ``Module`` path and the bare ``Predict`` path — to round-trip the tag
under a namespaced carrier key. Installed lazily from
``cmpnd.auto_instrument()`` alongside ``patch_gepa()``.

The carrier also names the version a program is: the ``d_`` id of the
deployment an optimization's result became. Serve writes it into the compiled
program it hands out (``GET /api/v1/optimizations/{id}/compiled-program``), so a
program loaded from that state carries ``_cmpnd_deployment_id`` and its traces
name the version they ran.

The carrier is a single reserved top-level key (the same shape DSPy itself uses
for its sibling ``metadata`` key). Stock ``Module.load_state`` ignores it (it
reads only parameter names); ``Predict.load_state`` ``setattr``s every key, so
the ``Predict`` wrapper strips the carrier after restoring the attribute so it
doesn't leak onto the instance.
"""

from __future__ import annotations

from typing import Any

# Reserved top-level key carrying cmpnd's out-of-band program state. Namespaced
# so it can't collide with a DSPy named-parameter path.
_LINEAGE_KEY = "_cmpnd"
_RUN_ID_FIELD = "optimization_run_id"
_VERSION_FIELD = "deployment_id"

_patched = False
# The original dump_state/load_state per patched class, stashed so de_instrument
# can restore each to pristine. A list of ``(class, name, method)`` or None.
_originals: list[tuple[Any, str, Any]] | None = None


def _inject(state: Any, module: Any) -> Any:
    """Add the lineage carrier to a dumped state dict when the module is tagged."""
    carrier: dict[str, str] = {}
    run_id = getattr(module, "_optimization_run_id", None)
    if run_id is not None:
        carrier[_RUN_ID_FIELD] = str(run_id)
    version = getattr(module, "_cmpnd_deployment_id", None)
    if version is not None:
        carrier[_VERSION_FIELD] = str(version)
    if carrier and isinstance(state, dict):
        state[_LINEAGE_KEY] = carrier
    return state


def _restore(state: Any, module: Any) -> None:
    """Re-attach the run and the version from a loaded state dict's carrier.

    The version follows the loaded state: a state that names none clears the one an
    earlier load attached, so the module's traces never claim a version it no
    longer is.
    """
    if not isinstance(state, dict):
        return
    carrier = state.get(_LINEAGE_KEY)
    if not isinstance(carrier, dict):
        carrier = {}
    if carrier.get(_RUN_ID_FIELD):
        module._optimization_run_id = str(carrier[_RUN_ID_FIELD])
    if carrier.get(_VERSION_FIELD):
        module._cmpnd_deployment_id = str(carrier[_VERSION_FIELD])
    elif "_cmpnd_deployment_id" in vars(module):
        del module._cmpnd_deployment_id


# The wrappers forward *args/**kwargs verbatim rather than naming dump_state's
# json_mode / load_state's allow_unsafe_lm_state: those signatures differ across
# DSPy versions (allow_unsafe_lm_state was added after 3.1.x), and the patch is
# installed process-wide, so it must be transparent to every caller and version.
def _wrap_dump(orig):
    def dump_state(self, *args, **kwargs):
        return _inject(orig(self, *args, **kwargs), self)

    return dump_state


def _wrap_load(orig, *, strip: bool):
    def load_state(self, state, *args, **kwargs):
        _restore(state, self)
        # Predict.load_state setattrs every non-excluded key; drop the carrier
        # so it doesn't land as a stray `_cmpnd` attribute. Module.load_state
        # reads only parameter names, so it needs no strip.
        if strip and isinstance(state, dict) and _LINEAGE_KEY in state:
            state = {k: v for k, v in state.items() if k != _LINEAGE_KEY}
        return orig(self, state, *args, **kwargs)

    return load_state


def patch_program_state() -> None:
    """Wrap dump_state/load_state so the lineage tag survives a disk reload.

    Idempotent (a module-level flag guards against double-patching); a no-op
    when dspy isn't installed.
    """
    global _patched, _originals
    if _patched:
        return

    try:
        import dspy
    except ImportError:
        return

    # Composite programs (dspy.Module subclasses, ChainOfThought, …) inherit
    # dump_state/load_state from BaseModule; patching on dspy.Module covers every
    # composite. A bare Predict program overrides both, so patch that path too.
    # The methods are swapped via getattr/setattr rather than direct attribute
    # assignment because dspy.*.load_state types as Unknown to basedpyright (its
    # body imports the untyped dspy.predict.predict) — reflection keeps the swap
    # off the type checker's attribute-access path across every DSPy version.
    _originals = []
    for cls, strip in ((dspy.Module, False), (dspy.Predict, True)):
        for name in ("dump_state", "load_state"):
            _originals.append((cls, name, getattr(cls, name)))
        setattr(cls, "dump_state", _wrap_dump(getattr(cls, "dump_state")))
        setattr(cls, "load_state", _wrap_load(getattr(cls, "load_state"), strip=strip))

    _patched = True


def unpatch_program_state() -> None:
    """Restore dump_state/load_state on the patched classes to pristine. Idempotent."""
    global _patched, _originals
    if _originals is not None:
        for cls, name, method in _originals:
            setattr(cls, name, method)
        _originals = None
    _patched = False
