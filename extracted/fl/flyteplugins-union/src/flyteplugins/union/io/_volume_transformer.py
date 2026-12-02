"""TypeTransformer for :class:`Volume`, :class:`ROVolume`, :class:`RWVolume`.

Subclasses flyte's :class:`PydanticTransformer` so a returned
:class:`RWVolume` (or legacy :class:`Volume`) that's still mounted gets
auto-finalized — writeback drained, FUSE mount torn down, metadata
index uploaded — before the literal is sent across the wire (PRD
§Lifecycle: 'task return of RWVolume → implicit commit() → ROVolume').

:class:`ROVolume` is always immutable, so its transformer is a
pass-through; an explicitly-typed RO output cannot be mid-commit.

Provenance (``produced_by`` / ``parent_produced_by``, PRD §Lineage) is
stamped at *reseal* time (commit / fork / finalize) in ``_volume`` — not
here — so a Volume forwarded unchanged keeps the action that originally
produced it. The transformer's only provenance job is to fill in the
output slot name (e.g. ``"o0"``), which isn't knowable until the value is
serialized as an output. That name comes from flyte-sdk's
``current_output_name`` contextvar; if the running SDK predates it we
simply leave ``output_name`` unset.

Wired via the ``flyte.plugins.types`` entry point in ``pyproject.toml``;
importing :mod:`flyteplugins.union.io` is enough — no explicit
registration in user code.
"""

from __future__ import annotations

from typing import Optional, Type

from flyteidl2.core import literals_pb2, types_pb2

# Re-exported here for existing importers; the hash lives with the model now
# that seal-time artifact publishing (in ``_base_volume``) also uses it as the
# default artifact version.
from flyteplugins.union.io._base_volume import Volume, _coerce_class, _volume_identity_hash
from flyteplugins.union.io._block_volume import BlockVolume, ROBlockVolume
from flyteplugins.union.io._ro_volume import ROVolume
from flyteplugins.union.io._rw_volume import RWVolume

__all__ = ["VolumeTransformer", "_volume_identity_hash", "register_volume_type"]


def _current_output_name() -> Optional[str]:
    """Best-effort read of flyte-sdk's current output-name contextvar.

    Returns ``None`` when the installed flyte doesn't expose it yet — the
    plumb lives on a separate SDK branch — so this plugin keeps working
    against either SDK version.
    """
    try:
        from flyte._internal.runtime.convert import current_output_name  # ty: ignore[unresolved-import]

        return current_output_name()
    except Exception:
        return None


def _output_declares_artifact() -> bool:
    """Best-effort read of flyte-sdk's declares-artifact contextvar: ``True``
    only while serializing a top-level output that convert.py captured
    artifact metadata for (and so WILL declare on the Outputs envelope).
    ``False`` on an SDK that predates the contextvar — which also never
    declares duck-typed values, so the two stay consistent.
    """
    try:
        from flyte._internal.runtime.convert import (  # ty: ignore[unresolved-import]
            current_output_declares_artifact,
        )

        return current_output_declares_artifact()
    except Exception:
        return False


def _build_transformer(
    model_class: Type[Volume],
    name: str,
    auto_finalize: bool,
    wire_class: Optional[Type[Volume]] = None,
):
    """Construct a PydanticTransformer subclass bound to ``model_class``.

    Lazy because :mod:`flyte.types._type_engine` is not import-safe
    before flyte's TypeEngine bootstrapping has completed; we delay the
    import until the first time the registry asks for a transformer.

    ``wire_class`` is the class a value of ``model_class`` always is once
    serialized. A writable volume is finalized when a task returns it, so
    what crosses the wire is its read-only form, and the declared literal
    type describes that form. ``None`` means the same as ``model_class``.
    """
    schema_class = wire_class or model_class
    from flyte.types._type_engine import PydanticTransformer

    class _Transformer(PydanticTransformer):
        def __init__(self) -> None:
            super().__init__()
            # Route the registry directly at this specific model class
            # (more specific than the generic ``BaseModel`` handler).
            self._t = model_class
            self._name = name

        async def to_literal(  # ty: ignore[invalid-method-override]
            self,
            python_val: Volume,
            python_type: Type[Volume],
            expected: types_pb2.LiteralType,
        ) -> literals_pb2.Literal:
            # Only RWVolume / legacy Volume need the live-mount auto-
            # finalize: an explicitly-typed ROVolume is always already
            # immutable, so the mount-state check would be meaningless
            # (and on the consumer side it just deserializes).
            if auto_finalize and python_val._active_mount_path is not None and python_val._active_meta_dir is not None:
                if isinstance(python_val, RWVolume):
                    # finalize() operates on the mount it recorded at mount()
                    # time (the _active_* we just checked) — no need to pass it.
                    python_val = await python_val.finalize()
                else:
                    # Legacy Volume path — keeps the original behavior for
                    # callers that haven't migrated to RWVolume yet. Call the
                    # private drain+unmount directly so the framework doesn't
                    # trip the DeprecationWarning on Volume.commit() (that
                    # warning is for *user* calls, nudging migration).
                    python_val = await python_val._commit_unmount(
                        mount_path=python_val._active_mount_path,
                        meta_dir=python_val._active_meta_dir,
                    )

            # Fill the output slot name onto freshly-resealed provenance.
            # ``produced_by`` is stamped at reseal time but can't know which
            # output the value is returned as until now. Only fill when it's
            # missing, so a Volume passed straight through keeps the op-name
            # from where it was actually produced (never rewrites history).
            produced_by = python_val.produced_by
            if produced_by is not None and produced_by.output_name is None:
                op = _current_output_name()
                if op is not None:
                    python_val = python_val.model_copy(
                        update={"produced_by": produced_by.model_copy(update={"output_name": op})}
                    )

            # Declarative artifact publish: convert.py captured this value's
            # artifact metadata and will emit a ProducedArtifact whose version
            # is the literal's content hash (the identity hash below). The
            # backend registers that version on task success, so stamp it into
            # the serialized value itself — consumers of the output then know
            # which registry entry this seal IS (no re-declaration when passed
            # straight through) and chain their own publishes' parent edges
            # off it. Guarded by the declares-artifact contextvar so a volume
            # nested inside a container output (which is never declared) is
            # not falsely marked published.
            if (
                python_val.artifact is not None
                and python_val.published_artifact_version is None
                and _output_declares_artifact()
            ):
                h = _volume_identity_hash(python_val)
                python_val = python_val.model_copy(
                    update={
                        "published_artifact_version": h,
                        "last_published_artifact_name": python_val.artifact.name,
                        "last_published_artifact_version": h,
                    }
                )

            lit = await super().to_literal(python_val, python_type, expected)
            # Stamp an identity hash so the cache / trace-memo key ignores the
            # volatile provenance we just stamped above (output_name differs
            # between the live value and one restored from a recorded output).
            # Only set it when absent so we never clobber a hash a nested
            # transformer may have set. See _volume_identity_hash for the why.
            if not lit.hash:
                lit.hash = _volume_identity_hash(python_val)
            return lit

        async def to_python_value(  # ty: ignore[invalid-method-override]
            self, lv: literals_pb2.Literal, expected_python_type: Type[Volume]
        ) -> Volume:
            v = await super().to_python_value(lv, expected_python_type)
            # An input declared ROVolume receives either kind; hand a block
            # volume over as ROBlockVolume so fork()/mount() behave as typed.
            if model_class is ROVolume and isinstance(v, Volume) and v.block_size is not None:
                v = _coerce_class(v, ROBlockVolume)
            return v

        def get_literal_type(self, t: Type[Volume]) -> types_pb2.LiteralType:
            # The JSON schema in the literal type's metadata is what UIs read to label the
            # value (its title names the class). Describe the committed, read-only form for
            # a writable class, so a returned RWVolume is labelled ROVolume, as it is once
            # finalized and as a consumer declares it. The structure tag keeps naming this
            # transformer, so union matching and guess_python_type are unchanged.
            return super().get_literal_type(schema_class if t is model_class else t)

        def guess_python_type(self, literal_type: types_pb2.LiteralType) -> Type[Volume]:
            # The parent's guess synthesizes a dynamic model from the JSON-schema
            # metadata — meant for when the original class isn't importable. Here
            # it is, and the stand-in breaks ``Volume | None``: UnionTransformer
            # matches the stored union tag against ``get_transformer(variant).name``,
            # and the dynamic model resolves to the generic "Pydantic Transformer",
            # so no variant matches and fetching remote action IO fails.
            if literal_type.HasField("structure") and literal_type.structure.tag == self.name:
                return model_class
            raise ValueError(f"{self.name} cannot reverse {literal_type}")

    return _Transformer()


# Cache delegates so re-registration (e.g. in tests) doesn't churn.
_DELEGATES: dict[Type[Volume], object] = {}


def _delegate_for(
    model_class: Type[Volume],
    name: str,
    auto_finalize: bool,
    wire_class: Optional[Type[Volume]] = None,
):
    if model_class not in _DELEGATES:
        _DELEGATES[model_class] = _build_transformer(
            model_class, name, auto_finalize=auto_finalize, wire_class=wire_class
        )
    return _DELEGATES[model_class]


def register_volume_type() -> None:
    """Register transformers for the Volume family with flyte's TypeEngine.

    Called from the ``flyte.plugins.types`` entry point. Three types
    registered:

    * :class:`Volume` — legacy generic shape; auto-finalizes if mounted.
    * :class:`RWVolume` — PRD-typed writable; auto-finalizes if mounted.
      Its literal type describes :class:`ROVolume`, the form it takes once
      finalized; :class:`BlockVolume` likewise describes :class:`ROBlockVolume`.
    * :class:`ROVolume` — PRD-typed immutable; pass-through.
    """
    from flyte.types import TypeEngine

    TypeEngine.register_additional_type(
        _delegate_for(Volume, "Union Volume Transformer", auto_finalize=True),
        Volume,
        override=True,
    )
    TypeEngine.register_additional_type(
        _delegate_for(RWVolume, "Union RWVolume Transformer", auto_finalize=True, wire_class=ROVolume),
        RWVolume,
        override=True,
    )
    TypeEngine.register_additional_type(
        _delegate_for(ROVolume, "Union ROVolume Transformer", auto_finalize=False),
        ROVolume,
        override=True,
    )
    TypeEngine.register_additional_type(
        _delegate_for(BlockVolume, "Union BlockVolume Transformer", auto_finalize=True, wire_class=ROBlockVolume),
        BlockVolume,
        override=True,
    )
    TypeEngine.register_additional_type(
        _delegate_for(ROBlockVolume, "Union ROBlockVolume Transformer", auto_finalize=False),
        ROBlockVolume,
        override=True,
    )
    from flyteplugins.union.io._sandbox_volume import SandboxSnapshot, SandboxVolume

    TypeEngine.register_additional_type(
        _delegate_for(SandboxVolume, "Union SandboxVolume Transformer", auto_finalize=False),
        SandboxVolume,
        override=True,
    )
    TypeEngine.register_additional_type(
        _delegate_for(SandboxSnapshot, "Union SandboxSnapshot Transformer", auto_finalize=False),
        SandboxSnapshot,
        override=True,
    )


# Kept for back-compat: prior tests imported ``VolumeTransformer._delegate``
# directly. Forwarding to the new helper preserves the call signature.
class VolumeTransformer:
    @classmethod
    def _delegate(cls):
        return _delegate_for(Volume, "Union Volume Transformer", auto_finalize=True)
