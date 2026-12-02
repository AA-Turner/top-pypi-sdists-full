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
from typing import TYPE_CHECKING, Any, NoReturn

from termcolor import colored

from tracebloc.console.logger import say
from tracebloc.exceptions import APIError, DatasetLinkingError
from tracebloc.linking.response import (
    _render_mismatch_diagnostics,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.linking.stored import stored_link_request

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
    """POST ``data`` to check-model; a network failure is a :class:`DatasetLinkingError`."""
    try:
        return client.post(
            "check-model/", data=data, raise_on_error=False, retry_on_429=True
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
    raise DatasetLinkingError(
        "Assignment failed: model parameters do not match the dataset."
    )
