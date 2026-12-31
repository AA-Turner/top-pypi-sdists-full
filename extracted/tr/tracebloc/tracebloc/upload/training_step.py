"""The upload's local training step and its result (RFC-0348 D.4).
``Model`` inherits it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tracebloc.compat.frameworks import missing_extra_hint
from tracebloc.exceptions import UnsupportedModelTypeError
from tracebloc.raw_mode.frame_recording import raw_upload_failure
from tracebloc.upload.weights_averaging import WeightsAveragingMixin
from tracebloc.utils.constants import TRAINED_WEIGHTS_FILENAME
from tracebloc.utils.errors import format_exception


class TrainingStepMixin(WeightsAveragingMixin):
    """``Model``'s structure checks, smoke training loop and averaging, in order."""

    # Set by ``Model``.
    message: str | None
    model_name: str

    if TYPE_CHECKING:  # provided by the framework checks mixin each handler composes

        def is_model_supported(self) -> None: ...

        def small_training_loop(self, weight_filename: str, custom_loss: bool = False) -> None: ...

    # ------------------------------------------------------------------
    # model_func_checks — template method (#267, WS-U step 0)
    #
    # The eligible/message/progress_bar scaffold below was duplicated
    # across every upload modeler (16 of the 22 bodies AST-identical, in
    # three per-framework clusters). It now lives here once; the steps
    # that genuinely differ hang off three hooks:
    #
    #   _structure_checks()         — pre-training structural validation
    #   _post_training_checks()     — post-fit validation (default no-op)
    #   _stage_pretrained_weights() — ensure a pretrained-weights file
    #                                 exists for the averaging round-trip
    #
    # The per-framework variants of _structure_checks and
    # _stage_pretrained_weights (upload/weights_averaging.py) are dispatched
    # on ``self.framework`` rather than overridden per modeler: the checks mixins
    # (TorchChecks & co.) come AFTER Model in every modeler's MRO, so a
    # mixin-defined hook could never override a Model-defined default.
    # The planned family bases (WS-U steps 1-2) are the right future
    # home for these variants.
    # ------------------------------------------------------------------

    # Success message for the golden result tuple. The time-series
    # modelers historically say "all checks passed" (plural) and their
    # tests + user-facing output pin that, so it is a class attribute
    # rather than a literal in the template.
    _success_message = "all check passed"

    def run_training_step(self) -> tuple[str, Exception] | None:
        """Run the local training step: ``None`` if it passed, else
        ``(phase, error)`` -- phase ``"training"`` (structure checks, smoke
        loop, post-training checks), ``"weights"`` (loading the user's weights
        file onto the model), ``"averaging"`` (the weights round-trip), or
        ``"model_type"`` for any ``UnsupportedModelTypeError``. Callers go
        through ``raw_upload_failure``, which decides whether it runs at all."""
        phase = "training"
        try:
            self._structure_checks()
            self.small_training_loop(TRAINED_WEIGHTS_FILENAME)
            self._post_training_checks()
            phase = "weights" if getattr(self, "weights", False) else "averaging"
            self._stage_pretrained_weights()
            phase = "averaging"
            self.average_weights()
            self.load_averaged_weights()
        except UnsupportedModelTypeError as e:
            return "model_type", e
        except Exception as e:  # noqa: BLE001 - trains the user's model; its error is the answer
            return phase, e
        return None

    def model_func_checks(self) -> tuple[bool, str, str | None, Any]:
        """Validate the model end-to-end for upload.

        Golden tuple contract (pinned by the characterization corpus):
        returns ``(eligible, message, model_name, progress_bar)`` —
        ``model_name`` is ``None`` when any step fails.
        """
        failure = raw_upload_failure(self)
        if failure is not None:
            self.message = f"\nModel checks failed with error:\n {format_exception(failure[1])}{missing_extra_hint(failure[1])}"
            return False, self.message, None, self.progress_bar
        self.message = self._success_message
        return True, self.message, self.model_name, self.progress_bar

    def _structure_checks(self) -> None:
        """Structural validation before the smoke training loop runs.

        Every framework starts with ``is_model_supported`` (provided by
        the framework checks mixin).
        """
        self.is_model_supported()

    def _post_training_checks(self) -> None:
        """Validation that needs the fitted model — default: nothing.

        LifelinesTimeToEvent overrides this to verify the fitted model
        exposes a prediction method (some lifelines methods only exist
        post-fit).
        """
