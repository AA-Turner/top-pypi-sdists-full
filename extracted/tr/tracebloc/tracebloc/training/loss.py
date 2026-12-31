"""LossFunctionConfig — the custom-loss subsystem extracted from LinkModelDataset.

Part of the LinkModelDataset decomposition. Pure verbatim move of:

- ``loss_function()`` — the standard/custom loss setter, including the
  custom-loss smoke-validation path,
- ``__materialize_custom_loss_file()`` — serializing a user callable (or
  copying a user ``loss.py``) into ``tmp_path/loss.py`` with import
  surgery so the file is self-contained on the training edge,
- ``__link_num_feature_points()`` — the feature-count read used by the
  link-time re-validation handlers,
- the five module-level import-surgery helpers (now in
  :mod:`tracebloc.training.loss_source`; the policy table is in
  :mod:`tracebloc.training.loss_policy`, RFC-0348 A.5).

Like :class:`~tracebloc.training.submitter.ExperimentSubmitter`, this is a
**coordinator**, not a state-owning sub-object (see docs/ARCHITECTURE.md):
it reads ~15 facade privates at call time through the read-through
:class:`~tracebloc.training.facade_coordinator._FacadePrivates` shim. The loss
state itself (``__loss_function``) stays on the facade — the submitter
payload, ``get_training_plan()`` and ``_repr_html_`` read it there — so
the single write this subsystem performs goes through
:meth:`LossFunctionConfig._set_loss_function` (the shim is read-only by
design).

Each ``self._f.print_error(<key>, ...)`` passes the reporting method's own
name as the key (``loss_function``, ``__materialize_custom_loss_file``, ...).
:meth:`_FacadeCoordinator._clear_errors` derives the keys it clears from this
class's method names, so a renamed method must rename its key too.
"""

from __future__ import annotations

import inspect
import logging
import os
import shutil
from typing import Any, cast

from tracebloc.console.logger import say
from tracebloc.training.facade_coordinator import _FacadeCoordinator  # pyright: ignore[reportPrivateUsage]
# utils/ is untyped.
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_loading import encode_method
from tracebloc.utils.constants import (
    STANDARD,
    CUSTOM,
    TYPE,
    VALUE,
    TRAINED_WEIGHTS_FILENAME,
    TABULAR_CLASSIFICATION,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
    TIME_TO_EVENT_PREDICTION,
    SKLEARN_FRAMEWORK,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)


from tracebloc.training.loss_source import (
    _referenced_names,
    _imports_tracebloc,
    _extract_top_level_imports,
    _imported_bindings,
)
from tracebloc.training.loss_policy import (
    PROBABILITIES_ERROR,
    _resolve_loss_policy,  # pyright: ignore[reportPrivateUsage]
)


class LossFunctionConfig(_FacadeCoordinator):
    """Link-time loss-function coordinator for :class:`LinkModelDataset`.

    Stateless: holds only the facade reference (via
    :class:`~tracebloc.training.facade_coordinator._FacadeCoordinator`). Every read
    goes through the facade at call time, so the facade can construct it
    lazily (see ``LinkModelDataset.__loss_config``).
    """

    def _set_loss_function(self, value: dict[str, Any]) -> None:
        """Rebind the facade's ``_loss_function``.

        :class:`_FacadePrivates` is read-through only, so the one write in
        this subsystem goes to the facade itself.
        """
        self._facade._loss_function = value

    def __link_num_feature_points(self) -> Any:
        """The model's ``num_feature_points`` for a link-time re-validation
        handler (LoRA / custom-loss smoke-train).

        For the two tabular categories (``TABULAR_CLASSIFICATION`` /
        ``TIME_TO_EVENT_PREDICTION``) the column count is user-settable *after*
        link via ``feature_points()``, which writes ``shape_cfg._data_shape``.
        There ``_data_shape`` IS the feature count, so we read it live — the
        validation dummy-data builder then matches the *current* plan, not the
        stale upload-time count. (If a tabular model somehow has no
        ``_data_shape`` yet, fall back to the threaded upload value.)

        For every other category ``_data_shape`` is NOT a feature count
        (image size for keypoint/image, sequence length for text/time-series),
        so we return the value threaded from upload
        (``general_checks.num_feature_points``) — the same number the real
        upload handler received. Categories that don't declare it (NLP / image)
        get ``None``, which their handlers ignore.
        """
        if self._f.category in (TABULAR_CLASSIFICATION, TIME_TO_EVENT_PREDICTION):
            return (
                self._f.shape_cfg._data_shape
                if self._f.shape_cfg._data_shape is not None
                else self._f.num_feature_points
            )
        return self._f.num_feature_points

    def __materialize_custom_loss_file(self, value: object) -> str | None:
        """Write the user's custom loss to ``tmp_path/loss.py`` as ``Custom_loss``.

        ``value`` may be either a **callable** (function or ``nn.Module``
        subclass) — the documented form — or a **path** to an existing
        ``loss.py`` file that already defines ``Custom_loss``. Returns the
        loss.py path on success, or ``None`` after printing a clear error.

        The client loads the loss via ``from loss import Custom_loss``, so a
        callable is serialized to source with a ``Custom_loss`` alias and a
        small torch-import header (covers the common ``nn``/``F`` losses).
        """
        loss_py = os.path.join(self._facade.tmp_path, "loss.py")
        if callable(value):
            name = getattr(value, "__name__", "")
            if not name or not name.isidentifier():
                self._f.print_error("__materialize_custom_loss_file", 
                    "loss_function: a custom loss must be a named function or "
                    "class (lambdas are not supported), or a path to a loss.py "
                    "file defining `Custom_loss`.\n"
                )
                return None
            import textwrap

            try:
                source = textwrap.dedent(inspect.getsource(value))
            except (OSError, TypeError):
                self._f.print_error("__materialize_custom_loss_file", 
                    "loss_function: could not read the source of the custom "
                    "loss. Define it as a top-level function or class (not a "
                    "lambda or REPL object), or pass a path to a loss.py file "
                    "defining `Custom_loss`.\n"
                )
                return None
            # Hard-fail a loss that depends on the SDK: it runs on the edge
            # (client), where ``tracebloc`` is absent, so an ``import tracebloc``
            # anywhere in the loss body would abort training with
            # ``ModuleNotFoundError`` mid-run. Reject it at upload — top-level
            # import filtering can't strip a body-level import.
            if _imports_tracebloc(source):
                self._f.print_error("__materialize_custom_loss_file", 
                    "loss_function: the custom loss imports `tracebloc`, which "
                    "is not available on the training edge (it runs the "
                    "tracebloc client, not the SDK). A loss must depend only on "
                    "the ML framework (torch). Remove the tracebloc "
                    "import/usage from your loss.\n"
                )
                return None
            module_imports = self._recovered_imports(value, source)
            self._write_loss_py(loss_py, name, source, module_imports)
            return loss_py
        path = cast("str | os.PathLike[str]", value)  # read only once it is one
        if isinstance(value, (str, os.PathLike)) and os.path.isfile(path):
            return self._copy_loss_file(path, loss_py)
        self._f.print_error("__materialize_custom_loss_file", 
            "loss_function: custom loss `value` must be a callable "
            "(function/class) or a path to an existing loss.py file defining "
            "`Custom_loss`.\n"
        )
        return None

    def _recovered_imports(self, value: Any, source: str) -> str:
        """The defining module's top-level imports the loss body references."""
        # Carry over the defining module's top-level imports so the
        # serialized loss.py is self-contained. ``inspect.getsource``
        # captures only the function/class body, so a module-level
        # ``import torch`` it relies on would
        # be lost and raise ``NameError`` when the client loads loss.py.
        module_imports = ""
        module_src = ""
        try:
            src_file = inspect.getsourcefile(value)
            if src_file and os.path.isfile(src_file):
                with open(src_file, encoding="utf-8-sig") as mod_fh:
                    module_src = mod_fh.read()
        except (OSError, TypeError):
            module_src = ""
        if module_src:
            # Keep only the imports the loss body actually references, so a
            # ``from tracebloc import User`` (or ``import os``) sitting at the
            # top of the user's upload script is not copied into loss.py and
            # cannot break loading on the edge, where tracebloc is absent.
            module_imports = _extract_top_level_imports(
                module_src, used_names=_referenced_names(source)
            )
        return module_imports

    def _write_loss_py(self, loss_py: str, name: str, source: str, module_imports: str) -> None:
        """Write the loss source to loss.py under the framework imports it needs."""
        # Build the loss.py header. The recovered module imports are the
        # base, but they must NOT suppress the framework fallback: a header
        # that legitimately kept only an unrelated import (e.g.
        # ``import math``) while the loss body also uses ``torch`` would
        # otherwise raise ``NameError`` at link validation / on the edge.
        # So append every framework name the loss references that the
        # recovered header doesn't already bind. When nothing was recovered
        # and no framework name is referenced (e.g. a REPL-defined loss),
        # emit the full default framework header so common nn/F losses
        # still resolve.
        referenced = _referenced_names(source)
        bound = _imported_bindings(module_imports)
        framework_imports = [
            ("torch", "import torch"),
            ("nn", "import torch.nn as nn"),
            ("F", "import torch.nn.functional as F"),
        ]
        default_header = (
            "import torch\nimport torch.nn as nn\nimport torch.nn.functional as F"
        )
        header_parts = [module_imports] if module_imports else []
        for fname, fimport in framework_imports:
            if fname in referenced and fname not in bound:
                header_parts.append(fimport)
        if not header_parts:
            header_parts.append(default_header)
        header = "\n".join(part for part in header_parts if part).strip()
        alias = "" if name == "Custom_loss" else f"\n\n\nCustom_loss = {name}\n"
        with open(loss_py, "w", encoding="utf-8") as fh:
            fh.write(
                header.rstrip() + "\n\n\n" + source.rstrip() + (alias or "\n")
            )

    def _copy_loss_file(self, value: str | os.PathLike[str], loss_py: str) -> str | None:
        """Copy a supplied loss.py into the staging folder; None after printing why not."""
        # A supplied loss.py is copied verbatim to the edge, so it must be
        # self-contained there too — apply the same tracebloc guard as the
        # callable path (the edge runs the client, not the SDK).
        try:
            with open(value, encoding="utf-8-sig") as loss_fh:
                file_src = loss_fh.read()
        except OSError as exc:
            self._f.print_error("__materialize_custom_loss_file", 
                f"loss_function: could not read loss file '{value}': {format_exception(exc)}\n"
            )
            return None
        if _imports_tracebloc(file_src):
            self._f.print_error("__materialize_custom_loss_file", 
                "loss_function: the supplied loss file imports `tracebloc`, "
                "which is not available on the training edge (it runs the "
                "tracebloc client, not the SDK). A loss must depend only on "
                "the ML framework (torch). Remove the tracebloc "
                "import/usage from your loss file.\n"
            )
            return None
        shutil.copy(value, loss_py)
        return loss_py

    def _build_revalidation_handler_kwargs(self) -> dict[str, Any]:
        """Category-varying kwargs for a link-time re-validation handler.

        The custom-loss smoke-train (both frameworks) threads the same
        category-specific extras into the task handler; building them in one
        place guards against the #282-class stale-shape bugs that came from
        keeping hand-copied versions in sync.
        """
        handler_kwargs: dict[str, Any] = {}
        if self._f.category in (
            TEXT_CLASSIFICATION,
            TOKEN_CLASSIFICATION,
            SENTENCE_PAIR_CLASSIFICATION,
            MULTI_LABEL_TEXT_CLASSIFICATION,
            TEXT_REGRESSION,
            MASKED_LANGUAGE_MODELING,
            CAUSAL_LANGUAGE_MODELING,
            SEQ2SEQ,
            EMBEDDINGS,
        ):
            # NLP handlers require model_id_llm (same conditional as user.py's
            # upload params and the LoRA validation). Without it, custom-loss
            # validation failed at handler construction.
            handler_kwargs["model_id_llm"] = self._f.model_id_llm
            # Thread the contributor tokenizer_id so the smoke-train dummy data
            # tokenizes with the right HF vocab (mirrors the LoRA path);
            # model_id_llm may differ.
            handler_kwargs["tokenizer_id"] = self._f.tokenizer_id
            # Custom-loss validation re-runs the smoke-train at link time; the
            # contributor tokenizer was already validated at upload and isn't
            # re-supplied here, so skip the mandatory tokenizer check (mirrors
            # the LoRA validation path).
            handler_kwargs["skip_tokenizer_validation"] = True
        if self._f.category in (
            TIME_SERIES_FORECASTING,
            TIME_SERIES_CLASSIFICATION,
        ):
            # The declared lookback lives in the shape config's
            # _time_series_sequence_length (the sequence_length() setter
            # maintains it for both time-series categories), while _data_shape
            # can go stale after a link-time .sequence_length() call. Thread it
            # explicitly rather than lean on the ctor's data_shape derivation,
            # which would smoke-train at the stale value (#282; TSC shares this
            # — see #281). None keeps the ctor's 24 last resort.
            handler_kwargs["sequence_length"] = (
                self._f.shape_cfg._time_series_sequence_length
            )
        if self._f.category == TIME_SERIES_FORECASTING:
            # Forecast horizon has no carrier in data_shape and is TSF-only
            # (classification predicts a label per window). None keeps the
            # ctor's 12.
            handler_kwargs["forecast_horizon"] = self._f.shape_cfg._forecast_horizon
        return handler_kwargs

    def _smoke_validate_custom_loss(self, loss_function: dict[str, Any]) -> None:
        """Materialize the user's custom loss and smoke-train the model with it.

        Materializes ``loss.py``, builds the category's task handler via
        :meth:`_build_revalidation_handler_kwargs`, runs a one-step smoke-train
        with the custom loss, and on success stores the encoded loss. The
        framework-specific error-message variants are preserved verbatim
        (byte-for-byte behavior, ARCHITECTURE.md rule 5).
        """
        loss_py = self.__materialize_custom_loss_file(loss_function[VALUE])
        if loss_py is None:
            return
        if not os.path.exists(loss_py):
            error_msg = (
                "loss.py file missing in the zip.\n "
                "Please refer docs for more information."
            )
            self._f.print_error("_smoke_validate_custom_loss", error_msg)
            return
        try:
            from tracebloc.utils.registry import (
                get_task_class,
            )

            task_class = get_task_class(self._f.category, self._f.framework)

            if not task_class:  # pragma: no cover
                error_msg = (
                    f"loss_function: No task class found for category "
                    f"{self._f.category} and framework {self._f.framework}\n"
                )
                self._f.print_error("_smoke_validate_custom_loss", error_msg)
                return

            task_instance = task_class(
                **self._build_revalidation_handler_kwargs(),
                model=self._f.model,
                model_name=self._f.model_name,
                model_type=self._f.model_type,
                category=self._f.category,
                classes=self._f.num_classes,
                progress_bar=None,
                message="",
                tmp_dir_path=self._facade.tmp_path,
                client=self._f.client,
                weights=self._f.weights,
                model_path=self._facade.model_path,
                tmp_model_file_path=self._facade.tmp_path,
                progress_bar_1=None,
                weights_path=self._facade.tmp_path,
                framework=self._f.framework,
                data_shape=self._f.shape_cfg._data_shape,
                batch_size=self._f.batch_size,
                num_feature_points=self.__link_num_feature_points(),
            )

            # Validate model with custom loss
            task_instance.small_training_loop(
                weight_filename=TRAINED_WEIGHTS_FILENAME,
                custom_loss=True,
            )

            encoded_data = encode_method(loss_py)
            self._set_loss_function({TYPE: CUSTOM, VALUE: encoded_data})
            self._clear_errors()
        except Exception as e:  # noqa: BLE001 - trains with the user's loss; its error is the answer
            error_msg = (
                f"loss_function:custom loss provided give error as \n"
                f"{format_exception(e)}\n"
            )
            self._f.print_error("_smoke_validate_custom_loss", error_msg)
            return

    def _keep_custom_loss(self, given: dict[str, Any]) -> bool:
        """Whether the plan has a custom loss that ``given`` leaves in place: only
        the task's own default does, so a loss a person changed is never ignored."""
        default, _ = _resolve_loss_policy(self._f.framework, self._f.category)
        asked = (given.get(TYPE), str(given.get(VALUE)).lower())
        if self._f.loss_function.get(TYPE) != CUSTOM or asked != (STANDARD, default):
            return False
        say(
            f"The training keeps your custom loss. To use {default}, take "
            "keep_custom=True out of loss_function().",
            level=logging.INFO,
        )
        self._clear_errors()
        return True

    def loss_function(self, loss_function: object, keep_custom: bool = False) -> None:
        # Guard the type before any key access. A bare string (e.g.
        # ``loss_function('crossentropy')``) is a common mistake; without this
        # it fell through to the generic except below and surfaced the raw
        # Python error "'str' object has no attribute 'keys'", which doesn't
        # tell the user the expected shape.
        if not isinstance(loss_function, dict):
            self._f.print_error("loss_function", 
                "loss_function:must be a dict like "
                "{'type': 'standard', 'value': 'crossentropy'}\n"
            )
            return
        loss_function = cast("dict[str, Any]", loss_function)
        if keep_custom and self._keep_custom_loss(loss_function):
            return
        try:
            # Allowlist comes from the single source of truth (#129) — the same
            # table the __init__ default is read from, so the two can't diverge.
            _, allowed = _resolve_loss_policy(self._f.framework, self._f.category)
            is_standard = (
                TYPE in loss_function.keys()
                and VALUE in loss_function.keys()
                and loss_function[TYPE] == STANDARD
            )
            if self._f.framework == SKLEARN_FRAMEWORK:
                # sklearn accepts standard losses only — a custom loss is not
                # supported on the worker side, so anything not standard is
                # rejected here rather than smoke-validated.
                if is_standard:
                    if str(loss_function[VALUE]).lower() in allowed:
                        self._set_loss_function(loss_function)
                        self._clear_errors()
                    else:
                        self._f.print_error("loss_function", 
                            f"loss_function:Please provide sklearn supported "
                            f"default loss functions losses: \n{list(allowed)}\n"
                        )
                else:
                    self._f.print_error("loss_function", 
                        f"loss_function:only standard loss function supported "
                        f"in sklearn \n{list(allowed)}\n"
                    )
            else:
                if is_standard:
                    value = str(loss_function[VALUE]).lower()
                    if value == "crossentropy" and getattr(
                        self._facade, "_probability_outputs", False
                    ):
                        self._f.print_error("loss_function", PROBABILITIES_ERROR)
                    elif value in allowed:
                        self._set_loss_function(loss_function)
                        self._clear_errors()
                    else:
                        self._f.print_error("loss_function", 
                            f"loss_function:Please provide pytorch supported "
                            f"default loss functions losses: \n{list(allowed)}\n"
                        )
                elif loss_function[TYPE] == CUSTOM:
                    self._smoke_validate_custom_loss(loss_function)
                else:
                    self._f.print_error(
                        "loss_function",
                        "loss_function:must be {'type': 'standard', 'value': <name>} "
                        f"with a name from {list(allowed)}, or "
                        "{'type': 'custom', 'value': <your loss>}\n",
                    )
        except Exception as e:  # noqa: BLE001 - a custom loss parses and copies the user's own source
            error_msg = f"loss_function:Input not as per given convention for loss_function as got error {format_exception(e)}\n"
            self._f.print_error("loss_function", error_msg)
