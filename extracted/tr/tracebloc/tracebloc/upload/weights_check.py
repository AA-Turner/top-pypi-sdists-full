"""The upload's weights check (RFC-0348 D.4).
``Model`` inherits it.

``check_weights`` is the template: it opens the user's weights file and
hands it to the framework's load hook (``_load_torch_weights`` or
``_load_pickled_weights``), then re-emits PyTorch weights as SafeTensors
and a ``.joblib`` file as a pickle for the upload. ``copy_weights_if_enabled``
stages the same file as the pretrained weights for the local averaging round-trip.
``check_weights_without_upload`` runs the check for a model that is checked
but not uploaded (a stored link).
"""

import logging
import os
import shutil
import tempfile
from typing import IO, Any, cast

from termcolor import colored

from tracebloc.console.logger import say, show_rich
from tracebloc.exceptions import ModelValidationError
from tracebloc.raw_mode.declaration import declares_raw_mode
from tracebloc.upload.fitted_weights import weights_mismatch
from tracebloc.utils.errors import (
    format_exception,
    print_error,
)
from tracebloc.utils.pickled_weights import WeightsRefusedError, load_fitted_weights
from tracebloc.utils.safetensors_io import (
    FORMAT_SAFETENSORS,
    LAYOUT_NAMED,
    WEIGHTS_EXTENSION,
    bf16_keys,
    detect_format,
    emit_torch_state,
    load_torch_safetensors,
    read_weights_envelope,
)
from tracebloc.utils.weight_loaders import (
    load_seed_state_dict,
    load_torch_state_dict,
    seed_excluded_prefixes_for,
    stage_pretrained_weights,
)
from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    PRETRAINED_WEIGHTS_FILENAME,
)


class WeightsCheckMixin:
    """``Model``'s weights-file check and staging; reads ``Model``'s state."""

    # Set by ``Model``.
    framework: str
    model: Any
    model_name: str
    weights: Any
    weights_path: str
    tmp_dir_path: str
    progress_bar: Any
    num_feature_points: Any
    failure_reason: str | None
    _bf16_keys: frozenset[str]
    _safetensors_emit_dir: str | None

    def check_weights(self) -> None:
        """Validate that the weights file exists and is loadable.

        Returns ``None`` on success. Raises ``ModelValidationError`` with
        a user-facing message on any failure (missing file, incompatible
        shape, corrupt pickle, unsupported framework, or any other load
        error).
        """
        # Exists check: open-then-close surfaces FileNotFoundError cleanly.
        try:
            weights_file = open(self.weights_path, "rb")
        except FileNotFoundError as error:
            weights_file_name = self._weights_display_name()
            text = colored(
                f"Weights Upload failed. No weights file found with the name "
                f"'{weights_file_name}'\n in path '{os.getcwd()}'.",
                "red",
            )
            say(text, "\n", level=logging.ERROR)
            show_rich(
                "For more information check the [link=https://docs.tracebloc.io/user-uploadModel]docs[/link]",
                level=logging.ERROR,
            )
            raise ModelValidationError(
                f"Weights file '{weights_file_name}' not found in '{os.getcwd()}'."
            ) from error

        # Framework-specific load (the hooks below). Each owns its error handling
        # and raises ModelValidationError on failure; the outer finally
        # always closes weights_file.
        try:
            if self.framework == PYTORCH_FRAMEWORK:
                self._load_torch_weights(weights_file)
            elif self.framework in (
                SKLEARN_FRAMEWORK,
                LIFELINES_FRAMEWORK,
                SCIKIT_SURVIVAL_FRAMEWORK,
            ):
                self._load_pickled_weights()
            else:
                raise ModelValidationError(
                    f"Framework {self.framework!r} is not supported for "
                    f"weights loading."
                )

            # SEC-03 Phase 1 (RFC 0004 §8 step 5): only SafeTensors may cross the
            # wire for the tensor frameworks. The user's weights are now
            # validated onto ``self.model``; re-emit them as SafeTensors and
            # upload THAT — converting a legacy pickle/.pth input and normalizing
            # the keyed layout. (sklearn / survival keep pickle until Phase 2.)
            if self.framework == PYTORCH_FRAMEWORK:
                try:
                    self.weights_path = self._emit_safetensors_for_upload()
                except Exception as error:
                    raise ModelValidationError(
                        f"Failed to convert weights to SafeTensors: "
                        f"{format_exception(error)}"
                    ) from error
            elif os.path.splitext(self.weights_path)[1].lower() == ".joblib":
                # Training reads these frameworks' weights as a plain pickle.
                try:
                    self.weights_path = self._emit_pickle_for_upload()
                except Exception as error:
                    raise ModelValidationError(
                        f"Failed to convert .joblib weights to a pickle: "
                        f"{format_exception(error)}"
                    ) from error
        finally:
            try:
                weights_file.close()
            except OSError:
                # Closing is best-effort.
                pass

    # Template hooks: the per-framework weight loads. Each raises
    # ModelValidationError, with the same printed text, on a failed load.

    def _load_torch_weights(self, weights_file: IO[bytes]) -> None:
        """PyTorch: a SafeTensors file or a legacy .pth onto ``self.model``."""
        try:
            # Accept a user-provided SafeTensors file OR a legacy .pth
            # (SEC-03 Phase 1, flexible-in). SafeTensors is keyed by the
            # state_dict param names.
            state: dict[str, Any]
            if detect_format(weights_file.read(9)) == FORMAT_SAFETENSORS:
                self._assert_safetensors_layout(
                    expected_layout=LAYOUT_NAMED,
                    framework_name="PyTorch",
                )
                state = load_torch_safetensors(self.weights_path)
            else:
                # Flexible-in (#315): bare state_dict / checkpoint / .bin.
                state = cast(
                    dict[str, Any],
                    load_torch_state_dict(
                        self.weights_path, reference_keys=self.model.state_dict().keys()
                    ),
                )
            load_seed_state_dict(self.model, state, seed_excluded_prefixes_for(self))
            self._bf16_keys = bf16_keys(state, self.model)
        except ModelValidationError:
            raise
        except Exception as error:
            text = colored(
                f"\nWeights upload failed with message: \n{format_exception(error)}",
                "red",
            )
            say(text, "\n", level=logging.ERROR)
            raise ModelValidationError(
                f"PyTorch weights load failed: {format_exception(error)}"
            ) from error

    def _pickled_weights_mismatch(self) -> str | None:
        """Unpickle the weights file and say why it is not the declared model,
        fitted; ``None`` when it is. Raises what the unpickle raises."""
        fitted = load_fitted_weights(self.weights_path)
        if declares_raw_mode(getattr(self, "_Model__model_path", "")):
            return None  # its fitted weights are what runs: the link checks them
        return weights_mismatch(
            fitted, self.model, self.framework, getattr(self, "num_feature_points", None)
        )

    def _load_pickled_weights(self) -> None:
        """sklearn / lifelines / scikit-survival: the pickled model loads and is
        the declared model, fitted."""
        try:
            mismatch = self._pickled_weights_mismatch()
        except Exception as error:
            text = colored(
                f"\nWeights upload failed with message: \n{format_exception(error)}",
                "red",
            )
            say(text, "\n", level=logging.ERROR)
            raise ModelValidationError(
                f"{self.framework} weights load failed: {format_exception(error)}"
            ) from error
        if mismatch:
            say(colored(f"\nWeights upload failed: {mismatch}", "red"), "\n", level=logging.ERROR)
            raise ModelValidationError(
                f"{self.framework} weights do not match the model: {mismatch}"
            )

    def _assert_safetensors_layout(self, *, expected_layout: str, framework_name: str) -> None:
        """Reject a SafeTensors input whose RFC 0004 envelope declares a
        different layout — e.g. a positional-indexed export fed to a PyTorch
        model, which expects the named layout, would otherwise fail with a
        generic "provide compatible weights" message. The envelope is advisory:
        foreign files without one pass through, and shape/key mismatches are
        still caught by the actual load."""
        envelope = read_weights_envelope(self.weights_path)
        layout = envelope.get("layout")
        if not layout or layout == expected_layout:
            return
        exported_for = envelope.get("framework")
        hint = f" (exported for {exported_for})" if exported_for else ""
        message = (
            f"SafeTensors layout mismatch: the weights file declares "
            f"layout={layout!r}{hint}, but {framework_name} weights use "
            f"layout={expected_layout!r}."
        )
        text = colored(f"\nWeights upload failed. {message}", "red")
        say(text, "\n", level=logging.ERROR)
        raise ModelValidationError(message)

    def _emit_safetensors_for_upload(self) -> str:
        """Serialize the validated model weights as SafeTensors and return the
        path to upload (SEC-03 Phase 1). PyTorch is keyed by the state_dict param
        names. Written to a
        private temp dir (removed after the upload attempt), NOT beside the
        user's weights file: a leftover copy there would shadow a later-updated
        legacy ``.pkl`` / ``.pth`` in ``get_paths``, and a SafeTensors input
        would be overwritten in place while ``check_weights`` still holds it
        open. This becomes ``self.weights_path``."""
        base_name = os.path.splitext(os.path.basename(self.weights_path))[0]
        self._safetensors_emit_dir = tempfile.mkdtemp(prefix="tracebloc_weights_")
        st_path = os.path.join(
            self._safetensors_emit_dir, f"{base_name}.{WEIGHTS_EXTENSION}"
        )
        blob = emit_torch_state(
            self.model.state_dict(), getattr(self, "_bf16_keys", frozenset())
        )
        with open(st_path, "wb") as f:
            f.write(blob)
        return st_path

    def _emit_pickle_for_upload(self) -> str:
        """Write the checked ``.joblib`` weights as the pickle the local check
        stages, and return the path to upload. Same temp dir, for the same
        reasons, as ``_emit_safetensors_for_upload``."""
        base_name = os.path.splitext(os.path.basename(self.weights_path))[0]
        self._safetensors_emit_dir = tempfile.mkdtemp(prefix="tracebloc_weights_")
        pickle_path = os.path.join(self._safetensors_emit_dir, f"{base_name}.pkl")
        stage_pretrained_weights(self.weights_path, pickle_path, self.framework)
        return pickle_path

    def _weights_display_name(self) -> str:
        """User-facing weights filename for error messages — the basename of the
        path the user gave, or a framework-correct default when none was given.
        Shared by ``check_weights`` and ``copy_weights_if_enabled`` so the two
        error messages can't drift (`.pth` for PyTorch, `.pkl` otherwise)."""
        if self.weights_path:
            return os.path.basename(self.weights_path)
        extension = ".pth" if self.framework == PYTORCH_FRAMEWORK else ".pkl"
        return f"{self.model_name}_weights{extension}"

    def copy_weights_if_enabled(self) -> bool:
        """
        Stage the user's weights file as ``pretrained_weights.<ext>`` when the
        'weights' attribute is True.

        The staged file must land in ``self.tmp_dir_path`` — the directory the
        per-framework handlers and the averaging simulation read it back from.
        ``self.tmp_model_file_path`` is the model .py file itself, not a
        directory.

        Returns:
            bool: True when staging succeeded (or weights are disabled),
            False when it failed and the upload must abort.
        """
        if not self.weights:
            return True

        # Define the file extension based on the framework
        extension = ".pth" if self.framework == PYTORCH_FRAMEWORK else ".pkl"
        destination_path = os.path.join(
            self.tmp_dir_path, PRETRAINED_WEIGHTS_FILENAME + extension
        )

        try:
            # Produce the canonical staged artifact the local averaging sim loads
            # (SafeTensors + flexible-in #315 converted; legacy byte-copied).
            stage_pretrained_weights(
                self.weights_path, destination_path, self.framework
            )
            return True
        except FileNotFoundError:
            # Get the actual weights file name from the path
            weights_file_name = self._weights_display_name()
            self.failure_reason = (
                f"pretrained weights file not found: {self.weights_path!r}"
            )
            print_error(
                text=f"\nUpload failed. There is no weights with the name '{weights_file_name}' "
                f"in your folder '{os.getcwd()}'.",
                docs_print=True,
                docs="For more information check the [link=https://docs.tracebloc.io/user-uploadModel]docs[/link]",
            )
        except Exception as e:  # noqa: BLE001 - reads and converts the user's weights file
            step = f"staging pretrained weights to {destination_path!r} raised: "
            if isinstance(e, WeightsRefusedError):
                step = ""  # the reason is the file's, not the staging's
            self.failure_reason = step + format_exception(e)
            print_error(
                text=f"\nUpload failed. Could not stage pretrained weights file "
                f"'{self.weights_path}': {format_exception(e)}",
                docs_print=True,
                docs="For more information check the [link=https://docs.tracebloc.io/user-uploadModel]docs[/link]",
            )
        self.progress_bar.close()
        return False


def check_weights_without_upload(model: Any) -> bool:
    """The weights check ``Model.upload_model`` runs before its POST, for a
    model that is checked but not uploaded (``validate_model_file(upload=False)``).

    True when there are no weights or they load; False -- with the reason on
    ``model.failure_reason`` -- when they do not. The file
    ``check_weights`` may re-emit for an upload is not needed, so its temp dir
    is removed on every path.
    """
    if not model.weights:
        return True
    try:
        model.check_weights()
        return True
    except ModelValidationError as error:
        # The type too, as the rest of validate_model_file reports: a blank or
        # argument-less error would otherwise be an empty reason.
        model.failure_reason = f"weights check failed: {format_exception(error)}"
        return False
    finally:
        emit_dir = getattr(model, "_safetensors_emit_dir", None)
        if emit_dir is not None:
            shutil.rmtree(emit_dir, ignore_errors=True)
            model._safetensors_emit_dir = None
