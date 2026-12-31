"""One smoke-training template for the PyTorch upload handlers.

``small_training_loop`` proves an uploaded model can train: build synthetic
batches, run forward → loss → backward → step on each, then dump the trained
weights for the averaging check. The template lives here once; each handler
supplies only its hooks:

- ``_unguarded_smoke_setup(custom_loss, criterion)``: runs before the guarded
  block, so a failure there leaves ``self.message`` unset. Returns the criterion.
- ``_smoke_data(custom_loss, criterion)``: returns ``(batches, criterion)``.
- ``_smoke_step(batch, criterion, custom_loss)``: forward + loss for one batch.
- ``_smoke_optimizer()``: ``model.train()``, ``model.to(self.device)`` when
  ``_smoke_to_device`` is set, the light-validation setup, Adam.

A handler whose training differs in kind overrides ``_smoke_train`` and can
still run its batches through ``_smoke_epoch``.
"""

import warnings
from collections.abc import Callable, Iterable
from typing import Any

import torch
from torch import optim

from tracebloc.utils.constants import PYTORCH_FRAMEWORK, TRAINED_WEIGHTS_FILENAME
from tracebloc.utils.device import light_validation_setup
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_params import get_model_parameters
from tracebloc.utils.warnings_once import warnings_once
from tracebloc.validation.pytorch_checks import smoke_batches

NOT_SUPPORTED_TEMPLATE = (
    "\nModel not support training on {category} dataset as there is error {error} "
)
DOES_NOT_SUPPORT_TEMPLATE = (
    "\nModel does not support training on {category} dataset. Error: {error}"
)


class TorchSmokeLoop:
    """The PyTorch handlers' ``small_training_loop`` template."""

    # Set by ``Model`` / ``TorchChecks`` on the concrete handler.
    model: Any
    tmp_dir_path: str
    progress_bar: Any
    category: Any
    message: str | None
    device: Any
    data_shape: Any
    model_type: str
    batch_size: int
    classes: Any
    loss: Any
    num_feature_points: Any

    #: Stored on ``self.message`` when the guarded block raises.
    _smoke_failure_template = NOT_SUPPORTED_TEMPLATE
    #: ``_smoke_optimizer`` moves the model to ``self.device`` before setup.
    _smoke_to_device = False

    @warnings_once()
    def small_training_loop(
        self, weight_filename: str, custom_loss: bool = False, criterion: Any = None
    ) -> None:
        criterion = self._unguarded_smoke_setup(custom_loss, criterion)
        try:
            self._smoke_train(custom_loss, criterion)
            # dump weights from trained model will be used in averaging check
            get_model_parameters(
                model=self.model,
                weight_file_path=self.tmp_dir_path,
                weights_file_name=TRAINED_WEIGHTS_FILENAME,
                framework=PYTORCH_FRAMEWORK,
                preweights=False,
            )
            if self.progress_bar is not None:
                self.progress_bar.update(1)
        except Exception as e:  # pragma: no cover
            self.message = self._smoke_failure_template.format(
                category=self.category, error=format_exception(e)
            )
            raise

    # --- hooks ---

    def _unguarded_smoke_setup(self, custom_loss: bool, criterion: Any) -> Any:
        return criterion

    def _smoke_data(
        self, custom_loss: bool, criterion: Any
    ) -> tuple[Iterable[Any], Any]:  # pragma: no cover
        raise NotImplementedError(
            self.__class__.__name__ + " must override _smoke_data"
        )

    def _smoke_step(
        self, batch: Any, criterion: Any, custom_loss: bool
    ) -> torch.Tensor:  # pragma: no cover
        raise NotImplementedError(
            self.__class__.__name__ + " must override _smoke_step"
        )

    def _smoke_optimizer(self) -> optim.Optimizer:
        self.model.train()
        if self._smoke_to_device:
            self.model.to(self.device)
        light_optimizer: optim.Optimizer | None
        self.model, light_optimizer = light_validation_setup(
            self.model, getattr(self, "lora_enable", False), use_bf16=False
        )
        return light_optimizer or optim.Adam(self.model.parameters(), lr=0.001)

    # --- template ---

    def _smoke_train(self, custom_loss: bool, criterion: Any) -> None:
        batches, criterion = self._smoke_data(custom_loss, criterion)
        optimizer = self._smoke_optimizer()
        self._smoke_epoch(
            batches,
            optimizer,
            lambda batch: self._smoke_step(batch, criterion, custom_loss),
        )

    @staticmethod
    def _smoke_epoch(
        batches: Iterable[Any],
        optimizer: Any,
        step: Callable[[Any], Any],
    ) -> None:
        """``zero_grad`` → ``step(batch)`` (forward + loss) → ``backward`` →
        ``optimizer.step`` per batch, for at most ``smoke_batches``' few."""
        for batch in smoke_batches(batches):
            optimizer.zero_grad()
            loss = step(batch)
            loss.backward()
            optimizer.step()


def probe_flat_input(model: Any, num_feature_points: int, task: str, tip: str = "") -> None:
    """One no-grad forward on a ``(1, num_feature_points)`` input; a model that
    cannot take it, or answers 0-D or over 2-D, fails as a ``ValueError``.

    The forward runs in eval mode, because ``BatchNorm1d`` refuses one row in
    train mode, and every module gets its own mode back.

    ``task`` names the prediction in the messages; ``tip`` closes the
    hard-coded-input-size message.
    """
    dummy_input = torch.randn(1, num_feature_points)
    generic = (
        f"Model cannot process input shape (batch, {num_feature_points}). "
        f"Error: {{error}}. Please ensure your model accepts input of shape "
        f"(batch_size, num_feature_points)."
    )
    modes = {module: module.training for module in model.modules()}
    try:
        model.eval()
        with torch.no_grad():
            dummy_output: torch.Tensor = model(dummy_input)
        # Validate output shape - should be (1, output_dim) or (1,)
        if dummy_output.dim() == 0:
            raise ValueError(
                f"Model output is scalar (0D tensor). Expected 1D or 2D tensor for {task}. "
                f"Model should output shape (batch, output_dim) or (batch,)."
            )
        if dummy_output.dim() > 2:
            raise ValueError(
                f"Model output has {dummy_output.dim()} dimensions. Expected 1D or 2D tensor for {task}. "
                f"Got output shape: {dummy_output.shape}"
            )
    except RuntimeError as e:
        # A shape mismatch is the common case: input sizes hardcoded in the model.
        error_msg = str(e).lower()
        if any(k in error_msg for k in ("shape", "size", "mat", "cannot be multiplied")):
            raise ValueError(
                f"Model architecture mismatch: Model cannot process input shape (batch, {num_feature_points}). "
                f"The model's architecture appears to be hardcoded for a different input size. "
                f"Error: {format_exception(e)}. "
                f"Please ensure your model accepts input of shape (batch_size, {num_feature_points}). "
                f"If your model has hardcoded input dimensions (e.g., in Linear layers), "
                f"they must match the number of features ({num_feature_points}).{tip}"
            ) from e
        raise ValueError(generic.format(error=format_exception(e))) from e
    except Exception as e:
        raise ValueError(generic.format(error=format_exception(e))) from e
    finally:
        for module, training in modes.items():
            module.training = training


def check_flat_batch(inputs: torch.Tensor, num_feature_points: int) -> None:
    """A synthetic ``(batch, features)`` batch must carry ``num_feature_points``."""
    if inputs.shape[1] != num_feature_points:
        raise ValueError(
            f"Input shape mismatch: expected (batch, {num_feature_points}), "
            f"got (batch, {inputs.shape[1]})"
        )


def check_flat_output(outputs: torch.Tensor, models: str, task: str) -> None:
    """A ``(batch,)`` or ``(batch, output_dim)`` output; ``models`` and ``task``
    name the family in the messages."""
    if outputs.dim() == 0:
        raise ValueError(
            f"Model output is scalar (0D tensor). {models} should output "
            "1D tensor (batch,) or 2D tensor (batch, output_dim)."
        )
    if outputs.dim() > 2:
        raise ValueError(
            f"Model output has {outputs.dim()} dimensions. Expected 1D or 2D for {task}. "
            f"Got shape: {outputs.shape}"
        )


def check_class_width(outputs: Any, classes: Any, *, binary_one_output: bool = False) -> None:
    """Refuse class scores ``(batch, width, ...)`` narrower than the declared
    ``output_classes``: the rule the engine applies when it trains. It trains a
    wider head too, so that one passes with a warning.

    ``binary_one_output`` accepts one output for two classes. An output with no
    class axis, or a model with no declared count, is left to the loss.
    """
    if not classes or not torch.is_tensor(outputs) or outputs.dim() < 2:
        return
    width, declared = outputs.shape[1], int(classes)
    if binary_one_output and declared == 2 and width == 1:
        return
    if width < declared:
        raise ValueError(
            f"The model has {width} output(s) per prediction but declares "
            f"output_classes={declared}. Give the head one output per class, "
            f"or correct output_classes."
        )
    if width > declared:
        warnings.warn(
            f"The model has {width} outputs per prediction but declares "
            f"output_classes={declared}. It is accepted and trains as it is. "
            f"If you did not mean this, give the head one output per class, "
            f"or correct output_classes.",
            UserWarning,
            stacklevel=2,
        )
