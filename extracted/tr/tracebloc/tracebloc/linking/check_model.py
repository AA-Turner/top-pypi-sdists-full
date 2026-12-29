"""The check-model call behind ``User.link_model_dataset`` (RFC-0348 D.2).

Moved, unchanged, out of ``User.__link_answer`` and ``User.__check_model``
(``tracebloc/user.py``). ``User`` keeps its state and passes what these need;
nothing here reads or writes a ``User``.

* :func:`link_request` builds the check-model payload.
* :func:`post_link_check` sends it and maps a network failure to
  :class:`DatasetLinkingError`.
* :func:`raise_link_failure` prints the expected-vs-actual diff of a
  ``"failed"`` answer and raises.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, NoReturn, cast

from termcolor import colored

from tracebloc.console.logger import say
from tracebloc.exceptions import APIError, DatasetLinkingError
from tracebloc.linking.answer import compared_keys
from tracebloc.linking.response import (
    _render_mismatch_diagnostics,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.linking.stored import stored_link_request
from tracebloc.raw_mode.width_note import ONE_HOT_EXPECTED
from tracebloc.utils.constants import (
    KEYPOINT_DETECTION,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_SERIES_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_TO_EVENT_PREDICTION,
)
from tracebloc.validation.header_rules import NO_OUTPUT_CLASSES, SINGLE_OUTPUT

if TYPE_CHECKING:
    import requests

    from tracebloc.client import TraceblocClient


def link_request(
    dataset_id: str,
    stored: Mapping[str, Any] | None,
    *,
    model_id: Any,
    ext: Any,
    framework: Any,
    category: Any,
    classes: Any,
    features: Any,
) -> dict[str, Any]:
    """The check-model payload: the stored model's reference, else the upload's."""
    if stored:
        return stored_link_request(dataset_id, stored)
    return {
        "dataset_key": dataset_id,
        "model_name": model_id,
        "file_type": ext,
        "type": "linking_dataset",
        "framework": framework,
        "category": category,
        "classes": classes,
        "match_point": json.dumps(features),
    }


def post_link_check(
    client: TraceblocClient, data: Mapping[str, Any], api_base_url: str
) -> requests.Response:
    """POST ``data`` to check-model; a network failure is a :class:`DatasetLinkingError`.

    A 503 with ``Retry-After`` is waited out: the backend answers it when its model
    checks cannot run right now, and sending a link again repeats nothing."""
    try:
        return client.post(
            "check-model/",
            data=data,
            raise_on_error=False,
            retry_on_429=True,
            retry_on_busy_503=True,
        )
    except APIError as api_error:
        # raise_on_error=False suppresses HTTP-status raises except a
        # 426 (this SDK is below the supported floor), which carries its
        # own upgrade message and is no network failure: let it through.
        if api_error.status_code != 0:
            raise
        raise DatasetLinkingError(
            f"Failed to reach tracebloc API at "
            f"{api_base_url}: {api_error.message}"
        ) from api_error


_FEATURE_POINT_CATEGORIES = (
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
    KEYPOINT_DETECTION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)


def _expected_value(point: Any) -> Any:
    """The dataset's value from one match point, or None when it carries none."""
    if isinstance(point, Mapping):
        return cast("Mapping[str, Any]", point).get("expected")
    return None


def _mismatch_hint(
    content: Mapping[str, Any],
    *,
    category: Any,
    features: Mapping[str, Any] | None,
) -> str:
    """Name each compared value that differs, with both sides, e.g.
    ``output_classes is 99, but the dataset has 2 classes: set output_classes = 2.``
    Empty when the answer carries nothing to compare."""
    lines: list[str] = []
    if category not in NO_OUTPUT_CLASSES:
        width = 1 if category in SINGLE_OUTPUT else content.get("dataset_classes")
        have = content.get("output_class")
        if width is not None and have is not None and have != width:
            lines.append(
                f"output_classes is {have}, but the dataset has {width} "
                f"{'class' if width == 1 else 'classes'}: "
                f"set output_classes = {width}."
            )
    raw_points: Any = content.get("match_points")
    if isinstance(raw_points, Mapping) and features is not None:
        match_points: Mapping[str, Any] = cast("Mapping[str, Any]", raw_points)
        for key in compared_keys(content, list(features.keys())):
            point: Any = match_points[key]
            expected: Any = _expected_value(point)
            have = features[key]
            if expected is None or have is None or have == expected:
                continue
            # A tabular width the dataset links under one-hot encoding matches.
            if isinstance(point, Mapping) and have == cast(
                "Mapping[str, Any]", point
            ).get(ONE_HOT_EXPECTED):
                continue
            name = (
                "num_feature_points" if category in _FEATURE_POINT_CATEGORIES else key
            )
            lines.append(
                f"{name} is {have}, but the dataset has {expected}: "
                f"set {name} = {expected}."
            )
    return " ".join(lines)


def raise_link_failure(
    content: Mapping[str, Any],
    dataset_id: str,
    *,
    category: Any,
    features: Mapping[str, Any] | None,
    model_name: Any,
) -> NoReturn:
    """Print a ``"failed"`` answer's parameter diff, then raise :class:`DatasetLinkingError`."""
    # Preserve the diagnostic print output before raising so users
    # still see the expected-vs-actual parameter diff. The renderer
    # returns the exact bytes the pre-#296 inline prints emitted.
    diagnostics = _render_mismatch_diagnostics(
        content,
        dataset_id,
        category=category,
        features=features,
        model_name=model_name,
    )
    say(colored("Assignment failed!", "red"), "\n", level=logging.ERROR)
    say(diagnostics, end="", level=logging.ERROR)
    say(
        "Please change your model parameters to match the datasets parameters.",
        level=logging.ERROR,
    )
    message = "Assignment failed: model parameters do not match the dataset."
    hint = _mismatch_hint(content, category=category, features=features)
    raise DatasetLinkingError(f"{message} {hint}" if hint else message)
