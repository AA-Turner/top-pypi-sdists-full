"""``User.upload_model`` and the local model checks it runs (RFC-0348 D.5).

Composed by :class:`tracebloc.user.User`. The attributes are User's own,
so they are spelt with User's mangled prefix (``self._User__x``): the
names every other module reads stay the same."""

import gc
import logging
from typing import TYPE_CHECKING, Any, cast

from tqdm import tqdm
from termcolor import colored

from tracebloc.linking.conversion import dataset_task, for_upload
from tracebloc.upload.model_params import (
    category_upload_params,
    check_failure,
    model_shape,
    resolve_tokenizer_path,
)
from tracebloc.console.logger import say
from tracebloc.downloads.seed_weights import warn_if_seed_skipped
from tracebloc.exceptions import ModelValidationError
from tracebloc.utils.data_probes import get_paths, scope_weights_path_to_framework
from tracebloc.utils.errors import require_login
from tracebloc.utils.model_loading import remove_tmp_file
from tracebloc.utils.warnings_once import warnings_once
from tracebloc.utils.constants import (
    OBJECT_DETECTION,
    YOLO,
)

if TYPE_CHECKING:
    from tracebloc.client import TraceblocClient
    from tracebloc.convert.gate import ConversionOutcome

#: The task's upload handler: a ``Model`` and its framework's checks, as the
#: registry picks them for the (task, framework) pair.
TaskHandler = Any


class UserUploadMethods:
    """Upload half of the :class:`tracebloc.user.User` facade."""

    # User's state this half reads and writes, under its mangled names, which
    # no assignment in this class declares to a type checker. Annotations only.
    _User__client: "TraceblocClient"
    _User__conversion: "ConversionOutcome | None"
    _User__data_shape: Any
    _User__expected_category: str | None
    _User__model_upload_params: dict[str, Any] | None
    _User__tokenizer_arg: str | None
    _User__username: str | None

    if TYPE_CHECKING:  # defined by User, which composes this half

        def _reset_model_state(self) -> None: ...

    def _User__set_model_val_params(self) -> None:  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        """
        the function set the model validation parameters which will be used for the model file checks to
        validate if model is supported or not
        """
        # Capture the model's declared feature-point count (None for categories
        # that don't declare one) so link-time re-validation can build dummy
        # data with the right dimension without re-reaching into general_checks.
        self._User__num_feature_points = getattr(
            self._User__general_checks_obj, "num_feature_points", None
        )
        # Category-specific shape (tracebloc/upload/model_params.py): a name the
        # category does not declare keeps its current value.
        shape = model_shape(self._User__general_checks_obj)
        for name, value in shape.items():
            setattr(self, f"_User__{name}", value)

        self._User__batch_size = self._User__general_checks_obj.batch_size
        self._User__max_batch_size = getattr(
            self._User__general_checks_obj, "max_batch_size", None
        )
        self._User__model_type = self._User__general_checks_obj.model_type
        self._User__model_id_llm = self._User__general_checks_obj.model_id
        self._User__tokenizer_id = self._User__general_checks_obj.tokenizer_id
        self._User__classes = self._User__general_checks_obj.output_classes
        self._User__framework = self._User__general_checks_obj.framework
        self._User__category = self._User__general_checks_obj.category
        # SEC-03 Phase 1 covers only tensor frameworks: now that the
        # framework is known, drop a SafeTensors resolution for the
        # pickle-based frameworks (sklearn / lifelines / scikit-survival).
        self._User__weights_file_path = scope_weights_path_to_framework(
            self._User__weights_file_path, self._User__framework
        )
        # get parameters and update the model params
        self._User__model_upload_params = {
            "model_name": self._User__model_name,
            "model": self._User__general_checks_obj.model,
            "client": self._User__client,
            "category": self._User__category,
            "classes": self._User__classes,
            "framework": self._User__framework,
            "message": self._User__message,
            "progress_bar": self._User__general_checks_obj.progress_bar,
            "tmp_model_file_path": self._User__general_checks_obj.tmp_file,
            "tmp_dir_path": self._User__general_checks_obj.tmp_file_path,
            "model_type": self._User__general_checks_obj.model_type,
            "num_feature_points": self._User__general_checks_obj.num_feature_points,
            "data_shape": self._User__data_shape,
            "batch_size": self._User__batch_size,
            "weights": self._User__weights,
            "model_path": self._User__model_file_path,
            "weights_path": self._User__weights_file_path,
            "progress_bar_1": self._User__progress_bar,
        }
        category_upload_params(
            self._User__model_upload_params,
            self._User__general_checks_obj,
            self._User__category,
            model_id_llm=self._User__model_id_llm,
            tokenizer_id=self._User__tokenizer_id,
            tokenizer_path=self._User__resolve_tokenizer_path,
            # Read only by the time-series categories, which set them above.
            sequence_length=getattr(self, "_User__sequence_length", None),
            forecast_horizon=getattr(self, "_User__forecast_horizon", None),
        )
        gc.collect()

    def _User__resolve_tokenizer_path(self) -> str | None:  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        """The contributor tokenizer.json to upload, or ``None``: see
        :func:`tracebloc.upload.model_params.resolve_tokenizer_path`."""
        return resolve_tokenizer_path(
            getattr(self, "_User__tokenizer_arg", None), self._User__model_file_path
        )

    def _User__run_general_model_checks(self) -> None:  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        """Run the framework-agnostic model file checks.

        Populates ``self._User__model`` and ``self._User__general_checks_obj`` on
        success. The tqdm progress bar is closed on failure; on success
        ownership transfers to the downstream upload pipeline (see
        ``ModelUpload.validate_model_file`` in ``tracebloc/upload/model_upload.py``),
        which contributes the remaining updates and closes the bar itself.

        Raises:
            ModelValidationError: The model file failed one or more checks.
        """
        self._User__progress_bar = tqdm(total=8, desc="Model Checks Progress")
        try:
            from tracebloc.validation.checker import (
                ModelChecker,
            )

            model_checks_generic = ModelChecker(
                self._User__progress_bar,
                model_name=self._User__model_name,
                model_path=self._User__model_file_path,
                expected_category=getattr(self, "_User__expected_category", None),
            )
            (
                status,
                self._User__message,
                self._User__model_name,
                __progress_bar,
            ) = model_checks_generic.model_func_checks()

            if not status:
                remove_tmp_file(tmp_dir_path=model_checks_generic.tmp_file_path)
                text = colored(self._User__message, "red")
                say(text, "\n", level=logging.ERROR)
                raise ModelValidationError(self._User__message)
            self._User__model = model_checks_generic.model
            self._User__general_checks_obj = model_checks_generic
            gc.collect()
        except BaseException:
            # Only close on failure. The success path hands the bar to the
            # downstream upload pipeline (it owns 7 of the 8 updates and
            # the eventual close). Previously this lived in a ``finally``
            # that closed the bar on success too, stranding it at 1/8
            # (≈12%) before the framework-specific checks could run.
            self._User__progress_bar.close()
            raise

    @require_login
    def upload_model(
        self,
        model_name: object,
        weights: bool = False,
        tokenizer: str | None = None,
        *,
        dataset_id: str | None = None,
        licence_confirmed: bool | str = "ask",
    ) -> None:
        """Validate and upload a model to the tracebloc platform.

        Args:
            model_name: Model file name (without extension); or a Hugging Face
                folder, a checkpoint, your own code or a live model object,
                converted and checked to behave the same (tracebloc.convert).
                A trained scikit-learn, lifelines or scikit-survival model may
                hold only the libraries' own classes, never a function or class
                its file defines (README, "Your own classes").
            weights: Whether to also upload a companion weights file.
                Defaults to ``False``.
            tokenizer: Optional path to a contributor-supplied
                ``tokenizer.json`` (a HuggingFace ``tokenizers`` file) to ship
                with the model as an artifact. Used by masked-language-modeling
                models so a custom (non-HF) tokenizer is distributed to every
                client with the weights — the federation shares one tokenizer
                by construction (issue #748). When omitted, a ``tokenizer.json``
                next to the model file is auto-detected. Validated at upload:
                must contain ``[MASK]``/``[PAD]`` and fit the model embedding.
            dataset_id: The use case's training dataset: it names a converted
                model's task. Without it, the head the model declares.
            licence_confirmed: ``True`` when you may use a converted model's
                weights in a data owner's environment; ``"ask"`` asks in a notebook.

        Raises:
            ModelRefusedError: The platform refused the model; the message
                is the platform's. A subclass of ``ModelValidationError``.
            ModelValidationError: The model file failed validation, no
                upload handler exists for the (task, framework) pair, or
                the upload completed without returning a model id. Also when
                the file imports an ML framework that is not installed; the
                message includes the matching ``pip install`` command.
            FrameworkNotInstalledError: The model file loads, but the SDK's
                own checks need a framework that is not installed.
        """
        task = dataset_task(self._User__client, dataset_id) if dataset_id else None
        given = for_upload(
            model_name,
            weights,
            tokenizer,
            task=task,
            licence_confirmed=licence_confirmed,
            confirmed_by=self._User__username or None,
        )
        # The dataset's category, held for this upload only: the header rules
        # compare the model's declared category with it before anything else.
        self._User__expected_category = task.category.value if task else None
        try:
            self._User__validate_model_file(
                *given.arguments, upload=True, conversion=given.conversion
            )
        finally:
            self._User__expected_category = None

    @warnings_once()
    def _User__validate_model_file(  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        self,
        model_name: str,
        weights: bool,
        tokenizer: str | None,
        upload: bool,
        conversion: "ConversionOutcome | None" = None,
    ) -> None:
        """``upload_model``'s checks, then (``upload``) its upload; without it
        the model id stays empty until the stored link names it. ``conversion``
        is the converter's outcome for a generated ``model_name``."""
        try:
            model_check_obj = self._prepare_model_check(model_name, weights, tokenizer)
            model_check_obj.conversion = self._User__conversion = conversion

            model_check_obj.validate_model_file(upload=upload)
            self._User__model_id = model_check_obj.received_model_name if upload else ""
            self._User__utilisation_category = model_check_obj.utilisation_category
            if (
                self._User__category == OBJECT_DETECTION
                and model_check_obj.model_type == YOLO
            ):
                self._User__loss = model_check_obj.loss
            else:
                self._User__loss = None

            error = check_failure(
                model_check_obj,
                upload=upload,
                model_id=self._User__model_id,
                model_name=self._User__model_name,
            )
            if error is not None:
                self._User__weights = False
                raise error

            if upload:
                say(
                    colored(
                        f"\n'{self._User__model_name}' upload successful.\n", "green"
                    ),
                    "\n",
                )
                warn_if_seed_skipped(
                    self._User__client, self._User__model_file_path, self._User__weights
                )
        finally:
            # Defensive: the progress bar's lifetime spans general checks
            # (owned here) → upload pipeline (owned by ModelUpload, which
            # closes it on every path it controls). An exception in the
            # handoff window — ``__set_model_val_params``, ``get_task_class``,
            # the no-handler raise, or the ``task_cls(**params)`` constructor
            # — would otherwise leak a still-open tqdm. ``tqdm.close()`` is
            # idempotent, so closing here after a downstream close is a
            # no-op.
            bar = getattr(self, "_User__progress_bar", None)
            if bar is not None:
                bar.close()
            # The checks staged the model into a temporary folder, and any step
            # after them can raise. Unset when the checks failed: they removed it.
            staged = getattr(self._User__general_checks_obj, "tmp_file_path", "")
            remove_tmp_file(tmp_dir_path=staged)
            gc.collect()

    def _prepare_model_check(
        self, model_name: object, weights: bool, tokenizer: str | None
    ) -> TaskHandler:
        """Resolve a model file and build its task-specific handler.

        Everything ``upload_model`` does before ``validate_model_file``: the
        path resolution, the framework-agnostic checks, the validation
        params and the handler lookup. ``tracebloc.checks.trains`` calls
        this too, so the Run tab's Trains check builds the model exactly as
        the upload does.

        Raises:
            ModelValidationError: ``model_name`` is not a non-empty string,
                the model file failed the general checks, or no handler
                exists for its (task, framework) pair.
        """
        # Validate the argument up front, here so ``upload_model`` and
        # ``tracebloc.checks.trains`` share it. Without this, ``None`` reached
        # ``get_paths`` and raised ``ValueError: EmptyPathError`` (an
        # internal token), and a non-string like ``123`` raised
        # ``TypeError: argument of type 'int' is not iterable`` — neither
        # tells the user what to pass.
        if not isinstance(model_name, str) or not model_name.strip():
            raise ModelValidationError(
                "model_name must be a non-empty string path to your model "
                "file (without the .py extension), e.g. "
                "user.upload_model('my_model')."
            )

        # Reset per-model validation state to its __init__ defaults
        # before resolving the new model (issues #232 / #805) — see
        # _reset_model_state for the full rationale.
        self._reset_model_state()

        self._User__weights = bool(weights)
        self._User__model_name = model_name
        # Stash the explicit tokenizer arg; resolved (with sibling
        # auto-detect) in __set_model_val_params once the category is known.
        self._User__tokenizer_arg = tokenizer

        # Resolve file paths.
        (
            self._User__model_name,
            self._User__model_file_path,
            self._User__weights_file_path,
            self._User__ext,
        ) = get_paths(path=self._User__model_name, weights_available=weights)

        # Run framework-agnostic model file checks. Raises
        # ModelValidationError on failure.
        self._User__run_general_model_checks()
        self._User__set_model_val_params()

        # Validate and upload via the task-specific handler.
        from tracebloc.utils.registry import get_task_class

        task_cls = get_task_class(
            self._User__category, self._User__general_checks_obj.framework
        )
        if task_cls is None:
            raise ModelValidationError(
                f"No upload handler is registered for task "
                f"{self._User__category!r} with framework "
                f"{self._User__general_checks_obj.framework!r}."
            )
        # Set by __set_model_val_params above.
        return task_cls(**cast("dict[str, Any]", self._User__model_upload_params))
