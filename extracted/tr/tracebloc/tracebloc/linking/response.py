"""Pure helpers behind ``User.__check_model`` (dataset linking).

Extracted from ``tracebloc/user.py`` (#296) so the response→error
mapping, the mismatch-diagnostics rendering, and the success-state
computation are testable units instead of one 278-line method. The
split is behavior-preserving: every user-facing message and every
byte printed to stdout is identical to the pre-split inline code.

None of these helpers touch ``User`` instance state:

* :func:`_map_link_response` maps the check-model HTTP response to its
  parsed JSON body, raising :class:`DatasetLinkingError` for every
  failure shape.
* :func:`_render_mismatch_diagnostics` returns the expected-vs-actual
  parameter diff as a string — the backend runners consume this output
  via ``redirect_stdout``, so a string-returning renderer keeps their
  capture path clean.
* :func:`_apply_link_success` runs the success-path prints and
  hard-fail checks and returns a :class:`LinkSuccessState` for the
  caller to apply.
* :func:`regenerated_for_link` (``_link_regeneration``) rebuilds a converted
  package for the dataset's counts and class order before the link is retried.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from termcolor import colored

from ..api.responses import REUPLOAD_HINT, error_text, is_load_failed, with_session_hint
from ..api.retry_after import busy_message, is_busy_503
from ..client import BUSY_MESSAGE
from ..console.logger import say
from ..raw_mode.width_note import raw_width_note
from .answer import compared_keys
from .link_checks import (
    reject_non_averageable,
    check_bio_tag_head,
    check_class_head,
    check_single_output_head,
    warn_on_fit,
)
from .regeneration import regenerated_for_link as regenerated_for_link
from ..exceptions import APIError, DatasetLinkingError
from ..training.link_total import label_sum_allowed
from ..training.subdataset import dataset_record_total
from ..utils.class_order import class_order_text
from ..utils.data_probes import get_images_count
from ..validation.header_rules import NO_OUTPUT_CLASSES, SINGLE_OUTPUT
from tracebloc.utils.constants import (
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    KEYPOINT_DETECTION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)

if TYPE_CHECKING:
    import requests


def _parse_api_message(response: requests.Response) -> str | None:
    """Return the backend's explanation string from the JSON body, or ``None``.

    :func:`~tracebloc.api.responses.error_text`: ``message``, else ``detail``
    (a DRF permission denial on ``/check-model/``), else a prose ``error``.

    Never raises. Used to augment user-facing error messages with the
    backend's own explanation when it's available.
    """
    try:
        content = response.json()
    except (ValueError, json.JSONDecodeError):
        return None
    if isinstance(content, dict):
        return error_text(cast("dict[str, Any]", content))  # a JSON object
    return None


def _status_reason(response: requests.Response) -> str:
    """Return a human reason phrase for an HTTP status (e.g. 502 -> "Bad Gateway").

    Prefers the response's own ``reason`` (what the server actually sent),
    falling back to the standard phrase for the code so the message is
    still meaningful when the server omitted a reason line. Returns ``""``
    when neither is available so callers can format around it. Never
    raises.
    """
    reason = getattr(response, "reason", None)
    if isinstance(reason, str) and reason.strip():
        return reason.strip()
    try:
        return HTTPStatus(response.status_code).phrase
    except ValueError:
        return ""


#: Where the dashboard shows the key ``link_model_dataset`` takes. The backend's
#: 403 is the same for an unknown key and a key the caller may not use, on purpose,
#: so the refusal names the place to copy the right one from.
DATASET_KEY_HINT = (
    "The use case's dataset key is in the dashboard: open the use case; on its "
    'Overview, "On this page" shows it under "Start training".'
)


def _map_link_response(  # pyright: ignore[reportUnusedFunction] - called by user_methods
    response: requests.Response, dataset_id: str, load_failed_hint: str = REUPLOAD_HINT
) -> dict[str, Any]:
    """Map the check-model HTTP response to its parsed JSON body.

    Pure: reads only the response object; no I/O, no state. Raises
    :class:`DatasetLinkingError` for every failure shape: 400 (invalid /
    unknown dataset key; the backend's ``LOAD_FAILED`` for the model gets
    ``load_failed_hint`` instead, the re-upload hint by default), 403 (not
    permitted — leads with the backend's reason, ends with
    :data:`DATASET_KEY_HINT`), 409, 204, any other non-200/202 status, an
    unparseable body, or an ``error`` flag inside the body; returns the
    parsed body dict otherwise. HTTP-status failures other than the mapped
    codes chain an :class:`APIError` via ``raise ... from``; a 5xx
    additionally reads as a transient transport failure and names the HTTP
    status in the message rather than the generic "Linking Failed!".
    """
    _raise_for_mapped_status(response, dataset_id, load_failed_hint)

    _raise_for_unmapped_status(response)

    # status_code is 200 or 202: parse body and inspect content.
    try:
        content: dict[str, Any] = response.json()
    except (ValueError, json.JSONDecodeError) as exc:
        raise DatasetLinkingError(
            "Error Occurred. Linking Failed! (invalid response body)"
        ) from APIError(response.status_code, str(exc))

    if "error" in content and content.get("error") and "message" in content:
        raise DatasetLinkingError(
            f"Error Occurred. Linking Failed!\n{content['message']}"
        )

    return content


def _raise_for_mapped_status(
    response: requests.Response, dataset_id: str, load_failed_hint: str
) -> None:
    """Raise the dataset-linking error for a 400, 403, 409 or 204 answer."""
    if response.status_code == 400:
        body = _parse_api_message(response)
        if is_load_failed(body):
            # The model, not the dataset: its name has no upload of the
            # caller's behind it -- say so, not "no dataset".
            raise DatasetLinkingError(f"{body}\n{load_failed_hint}")
        error_message = (
            f"Please provide a valid dataset key.\n"
            f"There is no dataset with key {dataset_id}.\n"
        )
        if body:
            error_message += body
        raise DatasetLinkingError(error_message)

    if response.status_code == 403:
        # 403 is "not permitted", used both for no dataset access and for a
        # model that can't be used on this dataset (e.g. a non-federatable
        # KNN/GaussianProcess on a federated or third-party-owned dataset,
        # backend #923 follow-up). Lead with the backend's specific reason when
        # present, but keep the dataset key and a neutral frame around it so a
        # backend catch-all ("error occurred while linking as ...") or a DRF
        # permission ``detail`` doesn't surface as bare, contextless text.
        # Fall back to access/key guidance when the body is empty. Either way the
        # last line is DATASET_KEY_HINT.
        body = _parse_api_message(response)
        if body:
            raise DatasetLinkingError(
                f"Cannot link the dataset with key {dataset_id}.\n{body}\n"
                f"{DATASET_KEY_HINT}"
            )
        raise DatasetLinkingError(
            f"You are not permitted to link the dataset with key {dataset_id}.\n"
            f"{DATASET_KEY_HINT}"
        )

    if response.status_code == 409:
        error_message = "Model Type and Dataset Category mismatched"
        body = _parse_api_message(response)
        if body:
            error_message += f"\n{body}"
        raise DatasetLinkingError(error_message)

    if response.status_code == 204:
        error_message = "Error Occurred. Linking Failed!"
        body = _parse_api_message(response)
        if body:
            error_message += f"\n{body}"
        raise DatasetLinkingError(error_message)


def _raise_for_unmapped_status(response: requests.Response) -> None:
    """Raise for any other non-2xx status, naming it in the message."""
    if response.status_code not in (200, 202):
        # Everything reaching here is a non-2xx the specific handlers above
        # did not claim: 5xx (gateway/backend fell over) and any other
        # unmapped status. Surface the HTTP status in the *message* -- not
        # just the ``__cause__`` chain -- mirroring ``upload_model``'s
        # "server returned HTTP <code>" phrasing, so a transient 502/503
        # blip during linking is no longer indistinguishable from a real
        # model/dataset-pairing rejection.
        status = response.status_code
        if status == HTTPStatus.TOO_MANY_REQUESTS:
            # The wait budget ran out on a 429: say the service is busy, as
            # every other SDK call does, not a pairing rejection.
            raise DatasetLinkingError(BUSY_MESSAGE) from APIError(status, BUSY_MESSAGE)
        reason = _status_reason(response)
        status_text = f"HTTP {status} {reason}".rstrip()
        body = _parse_api_message(response)
        if is_busy_503(response):
            # The wait budget ran out on a 503 that says to come back later.
            error_message = busy_message(status)
        elif 500 <= status <= 599:
            # Transport-layer failure: the server did not reject this
            # pairing, it failed to answer. Read as transient and steer
            # the user to retry, visibly distinct from a validation error.
            error_message = (
                f"Linking failed: server returned {status_text}; "
                f"this is usually transient, please retry."
            )
        else:
            error_message = (
                f"Error Occurred. Linking Failed! (server returned {status_text})"
            )
        if body:
            error_message += f"\n{body}"
        error_message = with_session_hint(error_message, status)
        raise DatasetLinkingError(error_message) from APIError(
            status,
            body or reason or "Unknown error",
        )


def _render_mismatch_diagnostics(  # pyright: ignore[reportUnusedFunction] - called by check_model
    content: Mapping[str, Any],
    dataset_id: str,
    *,
    category: Any,
    features: Mapping[str, Any] | None,
    model_name: Any,
) -> str:
    """Render the expected-vs-actual parameter diff for a failed link.

    Pure: returns the diagnostics as a string, which the caller prints with
    ``end=""``, so the backend runners can capture it via ``redirect_stdout``.
    Shows only what the link compares: no ``output_classes`` for a category in
    ``NO_OUTPUT_CLASSES``, and a model's match point only when the answer's
    ``match_points`` carries it (``compared_keys``).
    """
    expected_msg = ""
    if category not in NO_OUTPUT_CLASSES:
        # A one-output head is 1-wide whatever the dataset's bucket count.
        width = 1 if category in SINGLE_OUTPUT else content.get("dataset_classes")
        expected_msg += f"  output_classes : {width}\n"
    keys_to_match = list(features.keys()) if features is not None else None
    if "match_points" in content and keys_to_match:
        match_points = content["match_points"]
        for key_to_match in keys_to_match:
            if key_to_match in match_points:
                expected = match_points[key_to_match].get("expected")
                if expected is not None and category in [
                    TABULAR_CLASSIFICATION,
                    TABULAR_REGRESSION,
                    KEYPOINT_DETECTION,
                    TIME_SERIES_FORECASTING,
                    TIME_SERIES_CLASSIFICATION,
                ]:
                    expected_msg += f"  num_feature_points : {expected}\n"
                elif expected is not None:
                    expected_msg += f"  {key_to_match} : {expected}\n"
    if not expected_msg.strip():
        expected_msg = f"  {content}\n"

    # compared_keys names a key only when ``features`` is not None.
    model_features: Mapping[str, Any] = features if features is not None else {}
    model_msg = ""
    if category not in NO_OUTPUT_CLASSES:
        model_msg += f"  output_classes : {content.get('output_class')}\n"
    for key_to_match in compared_keys(content, keys_to_match):
        if category in [
            TABULAR_CLASSIFICATION,
            TABULAR_REGRESSION,
            KEYPOINT_DETECTION,
            TIME_SERIES_FORECASTING,
            TIME_SERIES_CLASSIFICATION,
        ]:
            model_msg += f"  num_feature_points : {model_features[key_to_match]}\n"
        else:
            model_msg += f"  {key_to_match} : {model_features[key_to_match]}\n"

    return (
        f"Dataset '{dataset_id}' expected parameters:\n"
        f"{expected_msg}\n"
        f"'{model_name}' parameters:\n"
        f"{model_msg}\n"
        f"{raw_width_note(content, category, features)}"
    )


class LinkSuccessState(NamedTuple):
    """Dataset-side state computed from a passed check-model response.

    Returned by :func:`_apply_link_success`; ``User.__check_model``
    applies the fields to its private attributes.
    """

    total_images: object
    num_classes: object
    class_names: object
    total_dataset_size: object
    feature_modification: object
    table_name: object
    #: The dataset's per-run compute (``{"memory_gb", "gpu", "gpu_memory_gb",
    #: "cpu_cores"}``), or ``None`` when the backend sent none. ``start()``
    #: compares the run's peak-memory estimate with it (backend#5165).
    resources: object = None
    #: The dataset's reconciled image facts (``{"resolution": [h, w],
    #: "channels", "color_mode"}``), or ``None`` when the backend sent none.
    #: ``start()`` re-checks the model's size against them (#802).
    image_attributes: object = None
    #: The published class order the head must follow (``class_order[i]`` is
    #: output ``i``), or ``None`` when the backend sent none. The training plan
    #: prints it in place of ``allClasses`` (backend#5686).
    class_order: object = None


def _apply_link_success(  # pyright: ignore[reportUnusedFunction] - called by user_methods
    content: Mapping[str, Any],
    dataset_id: str,
    *,
    category: Any,
    classes: Any,
    model: Any,
    framework: Any,
    model_name: Any,
    data_shape: Any = None,
    input_contract: object = None,
) -> LinkSuccessState:
    """Handle a passed check-model response.

    Prints the success output, runs the link-time hard-fail checks and the
    warn-only soft checks, and returns a :class:`LinkSuccessState` with the
    dataset parameters for the caller to apply. Raises
    :class:`DatasetLinkingError` when a hard-fail check trips.
    """
    total_images = content["total_images"]
    num_classes = content["dataset_classes"]
    # A SINGLE_OUTPUT dataset has no classes: no key, and no label sum to fall back on.
    class_names = (
        content.get("class_names", {}) if category in SINGLE_OUTPUT else content["class_names"]
    )
    total_dataset_size = dataset_record_total(total_images)
    if total_dataset_size is None and label_sum_allowed(total_images, class_names, category):
        total_dataset_size = get_images_count(class_names)
    feature_modification = content["allow_feature_modification"]
    table_name = content["table_name"]

    reject_non_averageable(dataset_id, model, framework, total_images)

    text = colored("Assignment successful!", "green")
    say(text, "\n")
    # The dataset parameters print once, in the training plan
    # (``TrainingSummary.get_training_plan``), which ``start()`` prints too.
    if input_contract:  # raw mode's checked input contract (backend#5679)
        say(f"{input_contract}\n")

    check_bio_tag_head(category, classes, class_names)

    check_class_head(category, classes, class_names)

    check_single_output_head(category, classes)

    image_attributes = warn_on_fit(
        content, category, model, framework, model_name, data_shape
    )

    say("Please set a training plan.")
    resources = content.get("resources")
    class_order = content.get("class_order")
    return LinkSuccessState(
        total_images=total_images,
        num_classes=num_classes,
        class_names=class_names,
        total_dataset_size=total_dataset_size,
        feature_modification=feature_modification,
        table_name=table_name,
        resources=resources if isinstance(resources, dict) else None,
        image_attributes=image_attributes,
        class_order=class_order if class_order_text(class_order) is not None else None,
    )
