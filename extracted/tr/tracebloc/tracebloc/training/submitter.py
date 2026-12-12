"""ExperimentSubmitter — HTTP submission orchestration extracted from LinkModelDataset.

Part of SDK.3 (god-class decomposition). Moves the experiment-
submission entry point (``start()``) and the two nearly-identical
payload builders (``__get_parameters`` / ``__get_params_training``)
into a single coordinator that reads across all five sub-objects +
the facade's scalar state. (The dead duplication check carried over
from the facade, ``check_training_plan``, was deleted in #266.)

The two payload builders collapse into one :py:meth:`build_payload`
parametrised by ``include_data_per_edge``, killing ~60 lines of
duplication.

Intentional coupling: this class takes the facade by reference and
is not reusable outside :class:`LinkModelDataset`. It's the
decomposition of *how* an experiment is submitted, not *what* goes
into it — the "what" lives on the five state-owning sub-objects
(plan, aug, callbacks, lora, features). Cleanly separating the two
is the point.

:class:`_FacadePrivates` is a tiny dotted-accessor shim that reads
the facade's private ``_<name>`` state. Without it the
submitter would read ``facade._dataset_id`` 25+
times. With it: ``f.dataset_id``. The shim is intentionally not a
public helper — it exists to make this one coupling readable.
"""

from __future__ import annotations

import json
import logging
from typing import Any, NamedTuple, cast

from termcolor import colored

from tracebloc.api.responses import (
    REUPLOAD_HINT,
    _extract_error_message,  # pyright: ignore[reportPrivateUsage] - the API layer's shared reader
    is_load_failed,
    own_message,
)
from tracebloc.console.logger import say
from tracebloc.exceptions import APIError
from tracebloc.inference import refusal_message
from tracebloc.training.plan_keys import unused_plan_keys
from tracebloc.utils.constants import CUSTOM, MULTICHANNEL, OBJECT_DETECTION, TYPE


#: The one create refusal worded as missing fields: the platform's
#: ``MANDATORY_FIELDS`` code, or this text from a platform that sends no code.
MISSING_FIELDS = "Mandatory Fields Missing."
MANDATORY_FIELDS_CODE = "MANDATORY_FIELDS"
#: What a refusal with an empty body says.
NO_REASON = "The platform refused the experiment and gave no reason."


class CreateRefusal(NamedTuple):
    """A refused ``POST experiments/``: the platform's reason as it wrote it
    (else the body as sent), its stable ``code`` (None when it names none),
    and whether the platform worded it (sent a ``message`` or a ``code``)."""

    message: str
    code: str | None
    worded: bool


def create_refusal(response: Any) -> CreateRefusal:
    """The :class:`CreateRefusal` a non-201 create answer carries. Never raises."""
    text = response.content.decode("utf-8", errors="replace")
    try:
        body = json.loads(text)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return CreateRefusal(text or NO_REASON, None, False)
    body = cast("dict[str, Any]", body)
    code, message = refusal_message(body, text or NO_REASON)
    code = code or None
    worded = code is not None or own_message(body)
    return CreateRefusal(message, code, worded)


def with_code(text: str, code: str | None) -> str:
    """``text``, naming the refusal's ``code`` when it has one."""
    return f"{text} (code: {code})" if code else text


def is_missing_fields(refusal: CreateRefusal) -> bool:
    """True for the missing-mandatory-field refusal, and no other."""
    if refusal.code is not None:
        return refusal.code == MANDATORY_FIELDS_CODE
    return refusal.message.strip().rstrip(".") == MISSING_FIELDS.rstrip(".")


#: The key of ``POST experiments/``'s 201 body that carries the budget warning
#: (backend#5361): a sentence, or null when the plan's estimate fits.
BUDGET_WARNING_FIELD = "budget_warning"


def budget_warning_from(content: Any) -> str | None:
    """The backend's budget warning from a create answer, else ``None``.

    An older backend sends no such key; anything but a non-empty string is
    no warning, so this never raises on a 201 the server already accepted.
    """
    if not isinstance(content, dict):
        return None
    warning: object = cast("dict[str, Any]", content).get(BUDGET_WARNING_FIELD)
    if isinstance(warning, str) and warning.strip():
        return warning.strip()
    return None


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


class ExperimentSubmitter:
    """HTTP submission orchestrator for :class:`LinkModelDataset`."""

    def __init__(self, facade: Any) -> None:
        self._facade = facade
        self._f = _FacadePrivates(facade)
        # Guards against accidental double-submission: a second start() on the
        # same plan would dispatch a duplicate experiment to the edge.
        self._started = False

    # --- Payload assembly ----------------------------------------------

    def build_payload(self, *, include_data_per_edge: bool) -> dict[str, Any]:
        """Assemble the experiment payload.

        ``include_data_per_edge=True`` matches the legacy
        ``__get_parameters`` shape (used by ``start()``);
        ``include_data_per_edge=False`` matches
        ``__get_params_training`` (used by the duplication check).
        """
        f = self._f
        payload = {
            "message": "training",
            "dataset_key": f.dataset_id,
            "epochs": f.plan._epochs,
            "cycles": f.plan._cycles,
            "model_name": f.model_id,
            "optimizer": f.plan._optimizer,
            "loss_function": json.dumps(f.loss_function),
            "learning_rate": json.dumps(f.plan._learning_rate),
            "batch_size": f.batch_size,
            "seed": f.plan._seed,
            "featurewise_center": f.aug._featurewise_center,
            "samplewise_center": f.aug._samplewise_center,
            "featurewise_std_normalization": f.aug._featurewise_std_normalization,
            "samplewise_std_normalization": f.aug._samplewise_std_normalization,
            "zca_whitening": f.aug._zca_whitening,
            "rotation_range": f.aug._rotation_range,
            "width_shift_range": f.aug._width_shift_range,
            "height_shift_range": f.aug._height_shift_range,
            "brightness_range": f.aug._brightness_range,
            "shear_range": f.aug._shear_range,
            "zoom_range": f.aug._zoom_range,
            "channel_shift_range": f.aug._channel_shift_range,
            "fill_mode": f.aug._fill_mode,
            "cval": f.aug._cval,
            "horizontal_flip": f.aug._horizontal_flip,
            "vertical_flip": f.aug._vertical_flip,
            "rescale": f.aug._rescale,
            "validation_split": f.plan._validation_split,
            "shuffle": f.aug._shuffle,
        }
        payload.update(self._model_and_run_fields(f))
        # A multichannel run's channel count; no other run sends one.
        if f.data_type == MULTICHANNEL and f.channels is not None:
            payload["channels"] = f.channels
        # A converted image model's own normalisation (RFC-0309 G11).
        payload.update(f.converted.plan_fields(f.data_type))
        if include_data_per_edge:
            payload["data_per_edge"] = json.dumps(f.data_per_edge)
            payload["data_per_class"] = f.data_per_class
        for key in unused_plan_keys(f.category, f.framework, f.loss_function):
            del payload[key]
        if f.category == OBJECT_DETECTION:
            # Scored on mAP, so the plan names that, not ``accuracy`` (#1708).
            payload["metrics"] = str(["mAP@50"])
        return payload

    def _model_and_run_fields(self, f: _FacadePrivates) -> dict[str, Any]:
        """The model, LLM, LoRA, shape and preprocessing fields, in send order."""
        return {
            "layers_freeze": f.layers_non_trainable,
            "metrics": f.metrics,
            "objective": f.plan._objective,
            "name": f.plan._name,
            "model_type": f.model_type,
            "aggregation_strategy": f.plan._aggregation_strategy,
            # JSON-encode like learning_rate/loss_function: start() posts as form
            # data, where a raw nested dict would be mangled/dropped.
            "aggregation_hyperparameters": json.dumps(
                f.plan._aggregation_hyperparameters
            ),
            "category": f.category,
            "upperbound_time": f.upperbound_time,
            "callbacks": f.callbacks_cfg._callbacks,
            "pre_trained_weights": f.weights,
            "subdataset": f.subdataset,
            "data_shape": f.shape_cfg._data_shape,
            "data_type": f.data_type,
            "framework": f.framework,
            "model_id": f.model_id_llm,
            # No ``hf_token`` here: Hugging Face support is removed. The backend
            # dropped ``Experiment.hf_token`` and ignores the key from older SDKs;
            # this SDK no longer sends it.
            "tokenizer_id": f.tokenizer_id,
            "lora_enabled": f.lora._lora_enable,
            "lora_r": f.lora._lora_r,
            "lora_alpha": f.lora._lora_alpha,
            "lora_dropout": f.lora._lora_dropout,
            "q_lora": f.lora._q_lora,
            "model_parameters": f.model_params,
            "utilisation_category": f.utilisation_category,
            "feature_interaction": json.dumps(f.features._feature_interaction),
            "sequence_length": f.shape_cfg._time_series_sequence_length,
            "forecast_horizon": f.shape_cfg._forecast_horizon,
            "scaler": f.shape_cfg._scaler,
            # Per-experiment preprocessing knobs.
            "handle_missing_values": f.preprocess_cfg._handle_missing_values,
            "imputation_strategy": f.preprocess_cfg._imputation_strategy,
            "encoding_strategy": f.preprocess_cfg._encoding_strategy,
            "normalize_features": f.preprocess_cfg._normalize_features,
            # Dedicated tabular scaler key (L1b/D2): distinct from the TS `scaler`
            # above so the engine's tabular path defaults to StandardScaler and
            # legacy experiments can't flip.
            "tabular_scaler": f.preprocess_cfg._scaler,
            # L3b (D6): opt-in TSC missingness-indicator channels.
            "missingness_indicators": f.preprocess_cfg._missingness_indicators,
        }

    # --- Memory fit (backend#5165) -------------------------------------

    def memory_check(self) -> dict[str, Any] | None:
        """The plan's peak-memory estimate against the client's per-run limit.

        See :func:`tracebloc.training.memory_estimate.check_training_memory`.
        Never raises: an estimate that cannot be taken is ``None``, because a
        warning must never be what stops a run.
        """
        f = self._f
        try:
            from tracebloc.training.memory_estimate import check_training_memory

            return check_training_memory(
                model=f.model,
                framework=f.framework,
                category=f.category,
                batch_size=f.batch_size,
                input_size=f.shape_cfg._data_shape,
                lora_enabled=f.lora._lora_enable,
                lora_r=f.lora._lora_r,
                q_lora=f.lora._q_lora,
                optimizer=f.plan._optimizer,
                resources=f.resources,
            )
        except Exception:  # noqa: BLE001 - the estimate walks the user's model; a warning never stops a run
            return None

    # --- Image size vs dataset resolution (#802) ------------------------

    def image_size_check(self) -> str | None:
        """The warning ``start()`` prints when the plan's ``data_shape``
        differs from the dataset's reconciled resolution, else ``None``.
        Never raises."""
        f = self._f
        try:
            from tracebloc.training.image_size import image_size_warning

            return image_size_warning(
                f.category,
                f.shape_cfg._data_shape,
                f.image_attributes,
                f.model_name,
            )
        except AttributeError:  # a facade without the link answer's image fields
            return None

    # --- Main entry point ----------------------------------------------

    def start(self) -> str | None:
        """Submit the experiment; return its key on HTTP 201.

        Prints exactly what it always printed, for notebook users. Any other
        response raises :class:`APIError` carrying the status and the
        server's message (never the raw body) AFTER the printout and the
        ``reset_training_plan()`` it always ran. A repeat call
        on an already-started plan prints its refusal and returns ``None``.
        """
        f = self._f
        facade = self._facade
        if self._started:
            say(
                colored(
                    "start() has already been called for this training plan — an "
                    "experiment was already submitted. Re-link the dataset "
                    "(link_model_dataset) to start another run.",
                    "red",
                ),
                "\n",
                level=logging.ERROR,
            )
            return
        from tracebloc.training.memory_sizing import fit_at_start

        fit_at_start(facade)
        if not f.eligibility_passed:
            raise ValueError(
                "Not all training parameters are set properly. Fix the "
                "errors reported above before calling start()."
            )

        self._prepare_submission(f, facade)

        re = f.client.post(
            "experiments/",
            data=self.build_payload(include_data_per_edge=True),
            raise_on_error=False,
        )

        if re.status_code == 201:
            # The server already accepted the experiment — flip ``_started``
            # immediately so a later raise in this branch (missing
            # experiment key, JSON parse, ``get_training_plan`` failure)
            # can't let a second ``start()`` submit a duplicate. Letting the
            # user retry on a confusing local-side failure (#213's original
            # concern) is the lesser evil: ``reset_training_plan()`` still
            # exists, and submitting two experiments for one plan is
            # silent and irreversible. Bugbot HIGH on #208.
            self._started = True
            experiment_key = self._report_created(f, facade, re)
            return experiment_key
        error = self._refusal_error(f, re)
        facade.reset_training_plan()
        raise error

    def _prepare_submission(self, f: _FacadePrivates, facade: Any) -> None:
        """Name a custom learning rate, build the callbacks, warn on image size."""
        # CUSTOM lr was stored as a callable earlier; resolve to its
        # name now so the HTTP payload serializes cleanly.
        if f.plan._learning_rate[TYPE] == CUSTOM:
            f.plan._learning_rate["original"]["name"] = facade.get_function_name(
                f.plan._learning_rate["original"]["name"]
            )

        # Assemble the `callbacks` string from the populated slots.
        f.callbacks_cfg.build()

        # Warn, never block: the model trains at a different size from the
        # dataset's images (#802). Inert until the link answer carries them.
        size_warning = self.image_size_check()
        if size_warning:
            say(colored(size_warning, "yellow"), "\n", level=logging.WARNING)

    def _report_created(self, f: _FacadePrivates, facade: Any, re: Any) -> Any:
        """Print the created run and its plan, reset the plan; return the key."""
        body_unicode = re.content.decode("utf-8")
        content = json.loads(body_unicode)
        experiment_key = content["experiment_key"]
        say(
            colored(f"Experiment created with id:{experiment_key}", "green"),
            "\n",
        )
        # Warn, never block (backend#5361): the backend names the plan's
        # estimated cost and the compute budget left when the run will
        # outgrow it. The run has already started either way.
        budget_warning = budget_warning_from(content)
        if budget_warning:
            say(colored(f"Warning: {budget_warning}", "yellow"), "\n", level=logging.WARNING)
        say("Training request sent....")
        say("Updated weights will be available to download once training completed")
        say("\n")
        # No frontend URL means this session cannot name the host that
        # serves the API it just posted to, so there is no link to
        # print — and printing the stage default instead is what sent
        # a peer on dev to an ai.tracebloc.io URL where their
        # experiment does not exist (#533). The id above is what they
        # need either way.
        # The run itself has no URL the SDK can build (#985): the web app
        # opens a use case only by its slug or id (frontend-app
        # src/app/my-use-cases/[competitionId]/page.tsx), which neither the
        # link answer nor this 201 carries, and the
        # /experiments/<dataset>/<experiment>/ link printed before has no
        # route there (a 404). So: the use-case list, whose Training tab
        # lists the run. No trailing slash: the web app's own path, which
        # its middleware moves on to /use-cases where that list now lives.
        if f.use_cases_url:
            say(
                " Follow the experiment in the use case's Training tab : "
                + f.use_cases_url
            )
        say(" Training Plan Information for Experiment is :")
        facade.get_training_plan()
        facade.reset_training_plan()
        return experiment_key

    def _refusal_error(self, f: _FacadePrivates, re: Any) -> APIError:
        """Print why the server refused the run; return the APIError to raise."""
        refusal = create_refusal(re)
        if re.status_code == 403:
            text = with_code(refusal.message, refusal.code)
            say(colored(f"Error (403 Forbidden): {text}", "red"), "\n", level=logging.ERROR)
            error = APIError(403, refusal.message, code=refusal.code)
        elif re.status_code == 400:
            api_message = refusal.message
            if is_load_failed(api_message):
                # The model has no upload of the caller's: say what to do.
                error_text = f"Error: {with_code(api_message, refusal.code)}"
                error_text += f"\n{REUPLOAD_HINT}"
                api_message = f"{api_message}\n{REUPLOAD_HINT}"
            elif is_missing_fields(refusal):
                error_text = with_code(f"Error: {MISSING_FIELDS}", refusal.code)
                api_message = MISSING_FIELDS
            else:
                error_text = f"Error: {with_code(api_message, refusal.code)}"
            say(colored(error_text, "red"), "\n", level=logging.ERROR)
            error = APIError(400, api_message, code=refusal.code)
        elif refusal.worded:
            # The platform said why: a 409 (no edge online), a 500 it worded.
            if f.client.config.verbose_errors:
                say(re.content, "\n", level=logging.ERROR)
            text = with_code(refusal.message, refusal.code)
            say(colored(f"Error: {text}", "red"), "\n", level=logging.ERROR)
            error = APIError(re.status_code, refusal.message, code=refusal.code)
        else:
            # The deployment's verbosity, never the stage name's (#534).
            if f.client.config.verbose_errors:
                say(re.content, "\n", level=logging.ERROR)
            say(
                colored(
                    "Error:Experiment creation Failed. Please ensure you have entered correct parameters.",
                    "red",
                ),
                "\n",
                level=logging.ERROR,
            )
            # The extracted message/detail/error, not the raw body a 5xx
            # page may carry — the body is printed only where verbose.
            error = APIError(re.status_code, _extract_error_message(re))
        return error
