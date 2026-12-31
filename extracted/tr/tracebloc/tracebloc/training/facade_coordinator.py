"""What the facade coordinators share (docs/ARCHITECTURE.md): the
shim that reads the facade's private ``_<name>`` state, and the base the stateless
coordinators subclass.

Without the shim the submitter would read ``facade._dataset_id`` throughout. With
it: ``f.dataset_id``. It is intentionally not a public helper: it exists to make
this one coupling readable.
"""

from __future__ import annotations

from typing import Any


class _FacadePrivates:
    """Dotted accessor for :class:`LinkModelDataset`'s private attrs.

    Attribute lookups on this proxy are rewritten to the facade's
    ``_<name>`` form at access time (no name mangling since RFC-0348
    D.3). This avoids scattering private names across
    :class:`ExperimentSubmitter`.
    Assignment is not supported — this is read-through only.
    """

    __slots__ = ("_facade",)
    _facade: Any

    def __init__(self, facade: Any) -> None:
        object.__setattr__(self, "_facade", facade)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._facade, f"_{name}")


class _FacadeCoordinator:  # pyright: ignore[reportUnusedClass] - loss, lora_validation and summary subclass it
    """Base for stateless facade coordinators (see docs/ARCHITECTURE.md).

    A coordinator is intentionally coupled to :class:`LinkModelDataset`: it
    holds only the facade reference plus a read-through :class:`_FacadePrivates`
    shim and reads every private live at call time, so the facade can construct
    it lazily. Subclasses (``LossFunctionConfig``, ``TrainingSummary``,
    ``LoraValidator``) add methods but share this two-line constructor rather
    than copying it — the duplication tripwire (scripts/check_duplication.py)
    would otherwise flag the identical ``__init__`` bodies.
    """

    def __init__(self, facade: Any) -> None:
        self._facade = facade
        self._f = _FacadePrivates(facade)

    def _clear_errors(self) -> None:
        """Clear every accumulator key THIS coordinator's methods can record.

        Each method reports under its own name as the key, so a coordinator's
        helper (``__materialize_custom_loss_file``, ...) records its own key,
        which the public setter's ``remove_error_method`` -- keyed by the
        setter's name -- never cleared: a rejected custom loss then a valid one
        left ``start()`` blocked on a valid plan.
        Every method of the class is one setter's machinery, so a success
        clears them all and nothing another setter recorded. Derived from the
        class, so a new reporting helper needs no list kept in sync.
        """
        mine = {
            v.__code__.co_name
            for v in vars(type(self)).values()
            if hasattr(v, "__code__")
        }
        errors = self._f.error_method
        errors[:] = [key for key in errors if key not in mine]
        if not errors:
            self._facade._eligibility_passed = True
