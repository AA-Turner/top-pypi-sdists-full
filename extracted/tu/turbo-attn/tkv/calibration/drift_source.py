# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Pluggable drift backends for the calibration solver."

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class DriftBackend(Protocol):
    """The drift source the solver calls. See module docstring."""

    n_chunks: int

    def measure_full(self, alloc: dict[str, tuple[int, int]], *, capture: bool = False) -> float:
        "Measure drift for an allocation, optionally capturing activations."
        ...

    def probe(self, alloc: dict[str, tuple[int, int]], changed_layers: list[int]) -> float:
        """Cheap per-candidate screen → aggregated drift."""
        ...

    def promote(self, alloc: dict[str, tuple[int, int]], changed_layers: list[int]) -> float:
        """Promote the accepted winner to the incumbent → its drift."""
        ...

    def reprime(self, alloc: dict[str, tuple[int, int]]) -> None:
        """Restore the resume cache to ``alloc`` after a reject."""
        ...

    def measure_components(
        self, alloc: dict[str, tuple[int, int]] | None
    ) -> list[tuple[float, float, int]]:
        "Return per-prompt drift, jitter, and token-count components."
        ...

    def invalidate_codecs(self) -> None:
        "Invalidate cached codecs."
        ...


class HFDriftBackend:
    "Drift backend using a Transformers model forward pass."

    supports_resume = True

    def __init__(
        self,
        *,
        model,
        cm,
        ac,
        ref_cache,
        input_ids,
        decode_start: int,
        batch_size: int,
        device: str,
        objective: str,
        timing: dict[str, float] | None = None,
    ) -> None:
        self.model = model
        self.cm = cm
        self.ac = ac
        self.ref_cache = ref_cache
        self.input_ids = input_ids
        self.decode_start = decode_start
        self.batch_size = batch_size
        self.device = device
        self.objective = objective
        self.timing = timing if timing is not None else {}
        N = int(input_ids.shape[0])
        self.n_chunks = (N + batch_size - 1) // batch_size

    # -- core ops ----------------------------------------------------------

    def measure_full(self, alloc: dict[str, tuple[int, int]], *, capture: bool = False) -> float:
        from tkv.calibration.bit_allocation_solver import _measure_drift_full

        self.cm.apply(alloc)
        return _measure_drift_full(
            model=self.model,
            input_ids=self.input_ids,
            ref_cache=self.ref_cache,
            decode_start=self.decode_start,
            batch_size=self.batch_size,
            device=self.device,
            activation_cache=self.ac if capture else None,
            objective=self.objective,
        )

    def probe(self, alloc: dict[str, tuple[int, int]], changed_layers: list[int]) -> float:
        from tkv.calibration.bit_allocation_solver import _measure_drift_resume

        from_layer = min(changed_layers)
        old_kvs: list[tuple[str, tuple[int, int]]] = []
        for cl_int in changed_layers:
            lid_str = str(cl_int)
            old_kv = self.cm.swap_layer(lid_str, *alloc[lid_str])
            old_kvs.append((lid_str, old_kv))
        try:
            return _measure_drift_resume(
                activation_cache=self.ac,
                from_layer=from_layer,
                ref_cache=self.ref_cache,
                decode_start=self.decode_start,
                n_chunks=self.n_chunks,
                device=self.device,
                objective=self.objective,
            )
        finally:
            for lid_str, old_kv in reversed(old_kvs):
                self.cm.swap_layer(lid_str, *old_kv)

    def promote(self, alloc: dict[str, tuple[int, int]], changed_layers: list[int]) -> float:
        "Capture activations for the promoted allocation and return its drift."
        from tkv.calibration.bit_allocation_solver import _measure_drift_resume

        from_layer = min(changed_layers)
        for cl_int in changed_layers:
            self.cm.swap_layer(str(cl_int), *alloc[str(cl_int)])
        return _measure_drift_resume(
            activation_cache=self.ac,
            from_layer=from_layer,
            ref_cache=self.ref_cache,
            decode_start=self.decode_start,
            n_chunks=self.n_chunks,
            device=self.device,
            objective=self.objective,
            capture=True,
        )

    def reprime(self, alloc: dict[str, tuple[int, int]]) -> None:
        # Re-run a full capturing forward so the cache reflects ``alloc``.
        self.measure_full(alloc, capture=True)

    # -- measure-abs -------------------------------------------------------

    def measure_components(
        self, alloc: dict[str, tuple[int, int]] | None
    ) -> list[tuple[float, float, int]]:
        from tkv.calibration.bit_allocation_solver import _measure_drift_full

        if alloc is None:
            self.cm.apply_fp8()
        else:
            self.cm.apply(alloc)
        return _measure_drift_full(
            model=self.model,
            input_ids=self.input_ids,
            ref_cache=self.ref_cache,
            decode_start=self.decode_start,
            batch_size=self.batch_size,
            device=self.device,
            activation_cache=None,
            return_components=True,
        )

    def invalidate_codecs(self) -> None:
        # Rebuild the installed hooks' codecs from the (mutated) bundle;
        # ``apply`` skips an unchanged alloc, so a centroid-only edit needs this.
        self.cm.invalidate_codecs()

    def clear(self) -> None:
        self.cm.clear()
