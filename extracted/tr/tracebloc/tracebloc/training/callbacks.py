"""CallbackConfig — training-callback state extracted from LinkModelDataset.

Part of SDK.3 (god-class decomposition). Holds the four callback
slots (``early_stop_callback``, ``reduce_lr_callback``,
``model_checkpoint_callback``, ``terminate_on_nan_callback``) and
the assembled ``_callbacks`` string that gets shipped in the HTTP
payload.

:class:`LinkModelDataset` composes one of these as ``self.__callbacks_cfg``
and delegates the four public callback methods. Each reports through
the ``on_valid`` / ``on_invalid`` callbacks with its public name as the
error key (RFC-0348 D.1).

``terminate_on_nan_callback()`` deliberately does not call the error
callbacks — it matches the facade's original no-validation behavior.
"""

from __future__ import annotations

import math
from typing import Any, Callable


_MONITOR_VALUES = ["accuracy", "loss", "val_loss", "val_accuracy"]

#: One callback's slot: ``{wire name: [its arguments]}``, empty while unset.
_Slot = dict[str, list[Any]]


class CallbackConfig:
    """Callback-parameter state + validators for :class:`LinkModelDataset`."""

    def __init__(
        self,
        *,
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
    ) -> None:
        self._on_valid = on_valid
        self._on_invalid = on_invalid

        self._early_stop_callback: _Slot = {}
        self._reduce_lr_callback: _Slot = {}
        self._model_checkpoint_callback: _Slot = {}
        self._terminate_on_nan_callback: _Slot = {}
        self._callbacks: str = ""

    def reset(self) -> None:
        """Reset every callback slot to empty."""
        self._early_stop_callback = {}
        self._reduce_lr_callback = {}
        self._model_checkpoint_callback = {}
        self._terminate_on_nan_callback = {}
        self._callbacks = ""

    # --- Validators / setters (names mirror the facade's public methods) ---

    def terminate_on_nan_callback(self) -> None:
        """No-arg, no-validation setter — matches pre-refactor behavior."""
        self._terminate_on_nan_callback["terminate_on_nan"] = [""]

    def model_checkpoint_callback(self, monitor: str, save_best_only: bool) -> None:
        try:
            monitor = monitor.lower()  # sent as it is checked
            _MONITOR_VALUES.index(monitor)
            if type(save_best_only) == bool:
                self._model_checkpoint_callback["model_checkpoint"] = [
                    monitor,
                    save_best_only,
                ]
                self._on_valid("model_checkpoint_callback")
            else:
                self._on_invalid("model_checkpoint_callback", 
                    "model_checkpoint_callback:Invalid datatype for arguments given for save_best_only\n"
                )
        except (AttributeError, ValueError):  # monitor is not a str, or not a supported one
            self._on_invalid("model_checkpoint_callback", 
                f"model_checkpoint_callback:Please provide supported monitor values: {_MONITOR_VALUES}\n"
            )

    def early_stop_callback(self, monitor: str, patience: int) -> None:
        try:
            monitor = monitor.lower()  # sent as it is checked
            _MONITOR_VALUES.index(monitor)
            if type(patience) != int:
                self._on_invalid("early_stop_callback", 
                    "early_stop_callback:Invalid datatype for arguments given for patience\n"
                )
            elif patience < 0:
                self._on_invalid("early_stop_callback", 
                    "early_stop_callback:patience must be 0 or more\n"
                )
            else:
                self._early_stop_callback["earlystopping"] = [monitor, patience]
                self._on_valid("early_stop_callback")
        except (AttributeError, ValueError):  # monitor is not a str, or not a supported one
            self._on_invalid("early_stop_callback", 
                f"early_stop_callback:Please provide supported monitor values: {_MONITOR_VALUES}\n"
            )

    def reduce_lr_callback(
        self,
        monitor: str,
        factor: float,
        patience: int,
        min_delta: float = 1e-4,
    ) -> None:
        try:
            monitor = monitor.lower()  # sent as it is checked
            _MONITOR_VALUES.index(monitor)
            if not (
                type(factor) == float
                and type(patience) == int
                and type(min_delta) == float
            ):
                self._on_invalid("reduce_lr_callback", 
                    "reduce_lr_callback:Invalid datatype for arguments given for "
                    "reduce_lr_callback\n"
                )
            elif not (0 < factor < 1 and patience >= 0 and 0 <= min_delta < math.inf):
                self._on_invalid("reduce_lr_callback", 
                    "reduce_lr_callback:factor must be between 0 and 1 (both excluded), "
                    "patience 0 or more, and min_delta a finite number of 0 or more\n"
                )
            else:
                self._reduce_lr_callback["reducelr"] = [
                    monitor,
                    factor,
                    patience,
                    min_delta,
                ]
                self._on_valid("reduce_lr_callback")
        except (AttributeError, ValueError):  # monitor is not a str, or not a supported one
            self._on_invalid("reduce_lr_callback", 
                f"reduce_lr_callback:Please provide supported monitor values: {_MONITOR_VALUES}\n"
            )

    def build(self) -> None:
        """Assemble the populated callbacks into ``_callbacks`` string.

        Called from the facade's ``start()`` just before submitting the
        experiment. Preserves the original append order:
        reduce_lr, early_stop, model_checkpoint, terminate_on_nan.
        """
        c: list[_Slot] = []
        if len(self._reduce_lr_callback) != 0:
            c.append(self._reduce_lr_callback)
        if len(self._early_stop_callback) != 0:
            c.append(self._early_stop_callback)
        if len(self._model_checkpoint_callback) != 0:
            c.append(self._model_checkpoint_callback)
        if len(self._terminate_on_nan_callback) != 0:
            c.append(self._terminate_on_nan_callback)
        self._callbacks = str(c)
