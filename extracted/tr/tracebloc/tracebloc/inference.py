"""Inference only: score a stored model on a use case's test set, no training.

An inference-only run is an experiment like any other (a submission
in My Submissions and on the Leaderboard, labelled "Inference only"), with
``run_kind = "inference"``. It scores one of the model sources the Run tab
offers:

* ``model=`` -- your own upload, the name it was checked under in the Run tab
  (as for :meth:`tracebloc.user.User.fetch_model`);
* ``template=`` -- a model-zoo pick; the platform copies the template's weight
  file when it ships a complete one.

THE CONTRACT is the platform's ``POST experiments/inference-only/``:

* the request names the model by its STORED, uuid-prefixed name
  (``model_name``), which only the dataset link answers with -- so
  ``User.run_inference`` links the model first (``link_model_dataset``),
  exactly as a training start does -- plus a run ``name`` (required), the
  model's ``framework`` (an sklearn-family model with no weights is refused
  on it) and, for a zoo pick, its ``template``. The rest of the experiment
  fields (``category``, ``model_type``, ``data_shape``, ``batch_size`` ...) are
  the linked plan's, as a training start sends them: the client reads them
  to run the model;
* the platform alone decides the weights: the upload's, the zoo pick's
  complete seed, or none -- the model as constructed, its **random
  initialisation**. There is no weights choice in the request;
* the 201 is the created experiment as ``experiments/`` answers it
  (``experiment_key``, ``run_kind``, ``pre_trained_weights`` ...) plus
  ``inference_id``;
* a refusal is ``{"message": "..."}`` (or a field-error object at 400) with
  no machine code: its message is shown as the platform wrote it.

A refused run does not use one of the daily inference runs you share with
your peers on this use case.

Pure helpers plus :func:`run_inference`; ``User.run_inference`` is the entry
point.
"""

from __future__ import annotations

import contextlib
import json
import logging
import sys
from collections.abc import Generator
from typing import TYPE_CHECKING, Any, Mapping, Protocol, TextIO, cast

from termcolor import colored

from .api.idempotent_create import post_create
from .api.responses import error_code, error_text, extract_error_message
from .console.logger import say
from .exceptions import APIError, InferenceRefusedError
from .utils.constants import IMAGE_DATA_TYPES

from .utils.class_order import class_order_text
from .utils.errors import format_exception

if TYPE_CHECKING:
    import requests

    from .client import TraceblocClient

#: The platform's inference-only start.
INFERENCE_START_PATH = "experiments/inference-only/"

#: What a 2xx without a readable run id means: the request was accepted, so the
#: run may well have started. Never "no run started" -- a retry on that word
#: spends another of the daily inference runs you share with your peers.
ACCEPTED_BUT_NO_ID = (
    "The platform accepted the inference request, but its answer did not "
    "name the run, so its id is unknown and the run may have started. Check "
    "My Submissions before starting another"
)

#: How the weights source reads. ``weights_source`` is read when
#: the platform sends it; otherwise ``pre_trained_weights`` says which side.
WEIGHTS_SOURCE_LABELS = {
    "upload": "your uploaded weights",
    "random_init": "random initialisation",
}


#: Fields of a training start that an inference-only start never sends: the
#: platform decides the weights and the run kind itself.
NOT_SENT = frozenset({"message", "pre_trained_weights", "run_kind"})

#: What a start the platform neither confirmed nor refused in time means.
MAY_EXIST = (
    "The platform did not answer the inference request, so the run may have "
    "started. Check My Submissions before starting another"
)

#: What a 5xx without the platform's own reason means: like a 2xx without an
#: id, the run may have started, so a retry could spend another daily run.
NO_ANSWER = (
    "The platform did not answer the inference request (HTTP {status}), so "
    "the run may have started. Check My Submissions before starting another."
)

#: The ``User`` that ``run_inference`` is bound to. It is read through its
#: name-mangled attributes (``self._User__model_id``), which no type declares.
InferenceUser = Any


class _Submitter(Protocol):
    def build_payload(self, *, include_data_per_edge: bool) -> Mapping[str, Any]: ...


class LinkedPlan(Protocol):
    """What :func:`experiment_fields` reads of the plan ``link_model_dataset`` returns."""

    _submitter: _Submitter


def default_run_name(model: str) -> str:
    """The run name sent when none is given: the platform requires one. A
    zoo template id (``task/framework/name``) reads as its last part."""
    return f"Inference only: {model.rsplit('/', 1)[-1]}"


def experiment_fields(plan: LinkedPlan) -> dict[str, Any]:
    """The linked plan's experiment fields, as a training start builds them
    (``ExperimentSubmitter.build_payload``), less :data:`NOT_SENT`."""
    # The plan's submitter is the one a training start uses; no public name reaches it.
    submitter = plan._submitter  # pyright: ignore[reportPrivateUsage]
    payload = submitter.build_payload(include_data_per_edge=False)
    return {k: v for k, v in payload.items() if k not in NOT_SENT}


def inference_request(
    dataset_id: str,
    *,
    model_name: str,
    name: str,
    framework: str | None = None,
    template: str | None = None,
    fields: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """The start request body.

    ``model_name`` is the stored, uuid-prefixed name the dataset link answered
    with; ``template`` the zoo pick it was checked from, if it was one;
    ``fields`` the linked plan's other experiment fields (:func:`experiment_fields`).

    A plan field whose value is ``None`` is left out, as the form-encoded
    training start leaves it out: this body is JSON, where it would arrive as
    ``null`` and read as a value the platform can refuse. ``0``, ``False`` and
    ``""`` are values and are sent.
    """
    # A caller's value is checked at run time, whatever its annotation says.
    if not isinstance(model_name, str) or not model_name:  # pyright: ignore[reportUnnecessaryIsInstance]
        raise ValueError("model_name must be the stored name the link answered with.")
    if not isinstance(name, str) or not name.strip():  # pyright: ignore[reportUnnecessaryIsInstance]
        raise ValueError("An inference-only run needs a name.")
    body: dict[str, Any] = {
        k: v for k, v in (fields or {}).items() if k not in NOT_SENT and v is not None
    }
    body.update(dataset_key=dataset_id, model_name=model_name, name=name.strip())
    if framework:
        body["framework"] = framework
    if template is not None:
        body["template"] = template
    return body


def _refusal_body(response: requests.Response) -> Mapping[str, Any]:
    """A refusal's JSON body, or ``{}``: a gateway's HTML refusal still reads
    as the platform's message through ``extract_error_message``."""
    try:
        body = response.json()
    except (ValueError, json.JSONDecodeError):
        return {}
    return cast("Mapping[str, Any]", body) if isinstance(body, Mapping) else {}


def _accepted_body(response: requests.Response) -> Mapping[str, Any]:
    """A 2xx answer's JSON object; an :class:`APIError` chained from the parse
    error when it cannot be read, never a silent ``{}``."""
    try:
        body = response.json()
    except (ValueError, json.JSONDecodeError) as error:
        raise APIError(
            response.status_code,
            f"{ACCEPTED_BUT_NO_ID} (unreadable answer: {format_exception(error)}).",
        ) from error
    if not isinstance(body, Mapping):
        raise APIError(
            response.status_code,
            f"{ACCEPTED_BUT_NO_ID} (the answer is not a JSON object).",
        )
    return cast("Mapping[str, Any]", body)  # a JSON object: str keys


def _field_errors(body: Mapping[str, Any]) -> str | None:
    """A 400's serializer errors (``{"cycles": ["..."]}``) as one line, or None."""
    parts: list[str] = []
    for field, errors in body.items():
        if isinstance(errors, list):
            items = cast("list[object]", errors)  # a JSON array: any JSON values
            texts = [str(e) for e in items if isinstance(e, (str, int, float))]
            if texts:
                parts.append(f"{field}: {' '.join(texts)}")
        elif isinstance(errors, str) and errors:
            parts.append(f"{field}: {errors}")
    return "; ".join(parts) or None


def refusal_message(body: Mapping[str, Any], fallback: str) -> tuple[str | None, str]:
    """``(code, message)`` for a refusal body: ``code`` is the platform's
    stable name for it, None when it sends none; the message is the platform's
    own text, as it wrote it, else its field errors (never ``code`` itself)."""
    code = error_code(body)
    text = error_text(body)
    if text:
        return code, text
    fields = {
        key: value
        for key, value in body.items()
        if key != "code" and not (key == "error" and value == code)
    }
    return code, _field_errors(fields) or fallback


def _platform_reason(body: Mapping[str, Any]) -> bool:
    """True when the body carries the platform's own reason."""
    return error_text(body) is not None


def weights_source_label(body: Mapping[str, Any]) -> str | None:
    """What the run is scored with, as a reader says it: ``weights_source``
    (``upload`` / ``zoo:<template>`` / ``random_init``) when the answer carries
    it, else ``pre_trained_weights`` (False is the random initialisation)."""
    source = body.get("weights_source")
    if isinstance(source, str) and source:
        if source.startswith("zoo:"):
            return f"the weights of the ready-made model {source[4:]}"
        return WEIGHTS_SOURCE_LABELS.get(source, source)
    weights = body.get("pre_trained_weights")
    if weights is False:
        return WEIGHTS_SOURCE_LABELS["random_init"]
    if weights is True:
        return "the model's weights"
    return None


def run_inference(client: TraceblocClient, dataset_id: str, **kwargs: Any) -> str:
    """Start an inference-only run; return its experiment key.

    ``kwargs`` are :func:`inference_request`'s. Raises
    :class:`InferenceRefusedError` on a refusal (printed first, in red),
    :class:`APIError` on a transport failure, a malformed 2xx answer, or no
    answer from the platform (:data:`MAY_EXIST`, :data:`NO_ANSWER`). An
    unanswered start is asked for again without starting a second run
    (:func:`~tracebloc.api.idempotent_create.post_create`).
    """
    request = inference_request(dataset_id, **kwargs)
    response = post_create(client, INFERENCE_START_PATH, may_exist=MAY_EXIST, json=request)
    if 200 <= response.status_code < 300:
        body = _accepted_body(response)
        key = body.get("experiment_key")
        if not isinstance(key, str) or not key:
            raise APIError(
                response.status_code, f"{ACCEPTED_BUT_NO_ID} (no experiment_key)."
            )
        _print_started(key, body)
        return key
    body = _refusal_body(response)
    if response.status_code >= 500 and not _platform_reason(body):
        raise APIError(
            response.status_code, NO_ANSWER.format(status=response.status_code)
        )
    code, message = refusal_message(body, extract_error_message(response))
    if response.status_code == 404 and code is None:
        message = f"This platform cannot start an inference-only run yet ({message})."
    say(colored(f"Inference not started: {message}", "red"), "\n", level=logging.ERROR)
    raise InferenceRefusedError(response.status_code, code, message)


def _print_started(key: str, body: Mapping[str, Any]) -> None:
    say(colored(f"Inference-only run created with id:{key}", "green"), "\n")
    source = weights_source_label(body)
    if source:
        say(f"Scored with: {source}")
    order_text = class_order_text(body.get("class_order"))
    if order_text is not None:
        say(order_text)


_TRAINING_PROMPT = "Please set a training plan."


#: What the link prints when the model's channels disagree with the plan's
#: default ``data_type="rgb"`` (``LinkModelDataset.__validate_image_channels``).
_RGB_DEFAULT_ERROR = "data_type='rgb' but the model expects"


class _DropLine:
    """A stdout wrapper that drops whole lines equal to ``_TRAINING_PROMPT``,
    and, when ``drop_rgb_default_error`` is set, the link's channel error
    against the default ``"rgb"`` (matched anywhere in the line: it is coloured).
    """

    def __init__(self, stream: TextIO, drop_rgb_default_error: bool = False) -> None:
        self._stream = stream
        self._drop_rgb_default_error = drop_rgb_default_error
        self._pending = ""

    def write(self, text: str) -> int:
        self._pending += text
        *lines, self._pending = self._pending.split("\n")
        for line in lines:
            if line == _TRAINING_PROMPT or (
                self._drop_rgb_default_error and _RGB_DEFAULT_ERROR in line
            ):
                continue
            self._stream.write(line + "\n")
        return len(text)

    def flush(self) -> None:
        self._stream.flush()

    def close(self) -> None:
        # Only a trailing partial line is left; it is never the prompt's line.
        if self._pending:
            self._stream.write(self._pending)
            self._pending = ""

    def __getattr__(self, name: str) -> Any:
        return getattr(self._stream, name)


@contextlib.contextmanager
def _without_training_prompt(data_type_given: bool = False) -> Generator[None, None, None]:
    """Link without the link's own "Please set a training plan." line: an
    inference start has no training plan to set. Its other output (warnings,
    the model summary) prints as usual.

    ``data_type_given``: the caller sets the image mode right after the link,
    which re-runs the channel check, so the link's check against the default
    ``"rgb"`` is not a finding: it would print a red error for a 1-channel
    model before ``data_type="grayscale"`` clears it."""
    wrapper = _DropLine(sys.stdout, drop_rgb_default_error=data_type_given)
    try:
        with contextlib.redirect_stdout(wrapper):
            yield
    finally:
        wrapper.close()


def user_run_inference(
    self,  # pyright: ignore[reportMissingParameterType, reportUnknownParameterType]
    dataset_id: str,
    *,
    model: str | None = None,
    template: str | None = None,
    name: str | None = None,
    data_type: str | None = None,
) -> str:
    """Score a model on the use case's test set without training it.

    ``User.run_inference``. An inference-only run is a submission like any
    other, ranked and labelled "Inference only". It counts as one of the daily
    inference runs you share with your peers on this use case, and its compute
    is charged to the compute budget you share with them.

    The model is linked to the dataset first (``link_model_dataset``, which
    fetches and checks it): the platform names the run's model by the stored
    name that link answers with. The platform decides the weights: your
    upload's, the zoo template's complete seed, or none -- the model's random
    initialisation, as a baseline.

    Args:
        dataset_id: The use case's dataset, as for ``link_model_dataset``.
        model: Your own upload, the name it was checked under in the Run tab
            (as for ``fetch_model``).
        template: A ready-made model for this dataset. Pass exactly one of
            ``model`` / ``template``.
        name: The run's name; ``"Inference only: <model>"`` when omitted.
        data_type: The dataset's image mode, ``"rgb"`` (the default),
            ``"grayscale"`` or, for image classification, ``"multichannel"``,
            as ``data_type()`` sets it on a training plan. A PyTorch image
            model must match it: ``"grayscale"`` for a 1-channel model,
            ``"rgb"`` for a 3-channel one, ``"multichannel"`` for any count
            the dataset's images have.

    Returns:
        The run's experiment key (pass it to ``get_experiment_status``).

    Raises:
        AuthenticationError: Not logged in.
        ValueError: Neither or both of ``model`` / ``template``, a
            ``data_type`` that is not one of ``IMAGE_DATA_TYPES``, or
            the link left the plan ineligible (the errors it printed say what
            to fix); nothing is sent.
        DatasetLinkingError: The model could not be linked to the dataset.
        InferenceRefusedError: The platform refused the run; ``message`` is
            its reason as it wrote it (the daily limit, backbone-only
            weights, an estimator with no weights, an offline test-set
            client, an ended use case, ...). A refused run uses none of the
            daily count.
        APIError: A network failure, a malformed answer, or no answer from
            the platform within about three minutes: the run may have
            started, so check My Submissions before retrying.
    """
    _check_run_arguments(model, template, name, data_type)
    user = cast(InferenceUser, self)  # the public signature keeps `self` unannotated (API snapshot)
    client = user._User__session_client()
    plan = _linked_plan(user, dataset_id, model, template, data_type)
    return run_inference(
        client,
        dataset_id,
        model_name=user._User__model_id,
        # Exactly one of model / template is a str: the first check refuses the rest.
        name=name if name is not None else default_run_name(cast(str, model or template)),
        framework=user._User__framework,
        template=template,
        fields=experiment_fields(plan),
    )


def _check_run_arguments(
    model: str | None, template: str | None, name: str | None, data_type: str | None
) -> None:
    """Refuse a run's arguments before anything is fetched or linked."""
    if (model is None) == (template is None):
        raise ValueError(
            "Pass exactly one of model= (your Run drawer upload) or template= "
            "(a ready-made model) to run_inference."
        )
    if name is not None and not name.strip():
        # Before the link: a blank name would otherwise fail only after the
        # model was fetched, checked and linked.
        raise ValueError("An inference-only run needs a name.")
    if data_type is not None and (
        # A caller's value is checked at run time, whatever its annotation says.
        not isinstance(data_type, str)  # pyright: ignore[reportUnnecessaryIsInstance]
        or data_type.lower() not in IMAGE_DATA_TYPES
    ):
        # Before the link, as the name: the plan's own setter would only print.
        raise ValueError(
            f"data_type must be one of {list(IMAGE_DATA_TYPES)}, not {data_type!r}."
        )


def _linked_plan(
    self: InferenceUser,
    dataset_id: str,
    model: str | None,
    template: str | None,
    data_type: str | None,
) -> LinkedPlan:
    """Link the model to the dataset and set its image mode; refuse an ineligible plan."""
    with _without_training_prompt(data_type_given=data_type is not None):
        plan = self.link_model_dataset(dataset_id, model=model, template=template)
    if data_type is not None:
        # The link checks the model's input channels against the plan's default
        # "rgb", and this plan is never handed back: the dataset's image mode is
        # set here or a 1-channel model can never start. It re-runs the channel
        # check, and the request carries it as a training start's does.
        plan.data_type(data_type)
    if not plan._eligibility_passed:
        # The same guard a training start has: the link prints what failed
        # (an image-channel mismatch, a size error) and returns the plan anyway.
        raise ValueError(
            "Not all training parameters are set properly. Fix the errors "
            "reported above before calling run_inference() (an image model's "
            "input channels are matched with data_type=)."
        )
    return plan
