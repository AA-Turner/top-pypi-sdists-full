"""FeatureConfig — feature-metadata + interaction-registry state.

Part of SDK.3 (god-class decomposition). Holds the feature list,
feature-interaction dict, table name, and the two user-facing
methods ``get_features()`` / ``feature_interaction()``, plus the
private ``load()`` that populates ``_feature_list`` from
``DATASET_FEATURE_MAPPING`` or the dataset-schema API as a fallback.

:class:`LinkModelDataset` composes one of these as ``self.__features``
and delegates the two public methods. The facade owns the "print
orientation hint" block in ``__init__`` (user-facing) and decides
whether to call ``self.__features.load()`` (driven by the
``feature_modification`` kwarg).

Intentional bug fix in this extraction: the pre-refactor
``feature_interaction(self, dict)`` shadowed the ``dict`` builtin
with a parameter of the same name, then called
``isinstance(dict, dict)`` — the second arg is the parameter value,
not the class, so Python raises ``TypeError`` on every call. The
method was effectively dead (no tests; no known caller). Parameter
renamed to ``spec`` and the check uses ``type({})`` so the method
now works. Called out in the PR body rather than silently.

"""

from __future__ import annotations

import logging
import pprint
from typing import Any, Callable, TypeGuard, cast

from tracebloc.console.logger import say
from tracebloc.exceptions import APIError
from tracebloc.raw_mode.schema import EXCLUDED_COLUMNS
from tracebloc.utils.errors import format_exception
from tracebloc.utils.feature_dict import (
    DATASET_FEATURE_MAPPING,
    METHOD_EXAMPLES,
    METHOD_LIST,
    TWO_FEATURE_METHODS,
)


class FeatureConfig:
    """Feature metadata + interaction-registry for :class:`LinkModelDataset`."""

    def __init__(
        self,
        *,
        client: Any,
        dataset_id: str,
        table_name: str,
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
        on_unsupported: Callable[[str, str], None],
    ) -> None:
        self._client = client
        self._dataset_id = dataset_id
        self._table_name = table_name
        self._on_valid = on_valid
        self._on_invalid = on_invalid
        self._on_unsupported = on_unsupported

        self._feature_list: list[str] | None = None
        #: ``{method: [feature names, or {"feature1": ..., "feature2": ...}]}``.
        self._feature_interaction: dict[str, list[Any]] = {}

    def reset(self) -> None:
        """Reset the interaction registry. ``_feature_list`` is
        dataset-level metadata and survives a plan reset (same as
        pre-refactor)."""
        self._feature_interaction = {}

    def load(self) -> None:
        """Populate ``_feature_list`` from mapping or API fallback.

        Two paths:
        - Mapping hit (table in ``DATASET_FEATURE_MAPPING``): use the
          predefined list directly. No API call.
        - Mapping miss: fetch from ``dataset/global_meta_data/``, drop
          internal columns (``EXCLUDED_COLUMNS``), and store the result.
          Failure modes (non-200 response, exception) leave
          ``_feature_list`` as ``[]`` so downstream "no features
          available" checks work correctly.
        """
        feature_list = DATASET_FEATURE_MAPPING.get(self._table_name)

        if feature_list is not None:
            # Shallow copy: the mapping value is a module-level list, and
            # `welds_data` / `welds_inspections` alias the same list object.
            # Storing the reference directly would let any future mutation
            # of self._feature_list silently corrupt the global constant
            # for every other instance. Symmetry with the API-fallback
            # path, which already produces a fresh list via comprehension.
            self._feature_list = list(feature_list)
            return

        try:
            response = self._client.get(
                "dataset/global_meta_data/",
                params={"dataset_id": self._dataset_id},
                raise_on_error=False,
            )

            if response.status_code == 200:
                content = response.json()
                feature_list = list(content.get("schema", {}).keys())
                if not feature_list:
                    say(
                        f"Warning: No features found for dataset = '{self._dataset_id}'",
                        level=logging.WARNING,
                    )
                feature_list = [
                    col for col in feature_list if col not in EXCLUDED_COLUMNS
                ]
                self._feature_list = feature_list
            else:
                say(
                    "Warning: Failed to fetch schema from API. "
                    f"Status code: {response.status_code}",
                    level=logging.WARNING,
                )
                self._feature_list = []
        # The client's APIError, a body that is not JSON, JSON that is not a dict.
        except (APIError, ValueError, AttributeError) as e:
            # A 426 (SDK below the API's floor) is the one status raise_on_error=False
            # lets through; its upgrade message must reach the user, not a warning.
            if isinstance(e, APIError) and e.status_code != 0:
                raise
            say(
                f"Warning: Error fetching schema from API: {format_exception(e)}",
                level=logging.WARNING,
            )
            self._feature_list = []

    # --- Public methods (names mirror the facade's public methods) ---

    def get_features(self) -> None:  # pragma: no cover
        if not self._feature_list:
            say(
                f"Warning: No features available for dataset '{self._dataset_id}'",
                level=logging.WARNING,
            )
        else:
            say(
                pprint.pformat(
                    f"The feature list for {self._dataset_id} is {self._feature_list}"
                )
            )
        say(pprint.pformat(f"The method options are: {METHOD_LIST}"))
        say(pprint.pformat(f"The example for each method use are: {METHOD_EXAMPLES}"))

    def feature_interaction(self, spec: object) -> None:
        """
        Create new feature and provide both feature name and its interaction method
        Examples:
        - For basic interactions: {'feature1': feature1, 'feature2': feature2, 'method': method}
        - For single feature methods: {'feature1': feature1, 'method': 'outlier simulation'}
        - For include/exclude lists: {'feature_list': [feature1, feature2, ...], 'method': 'include'/'exclude'}
        """
        if not self._check_spec(spec):
            return

        method = spec["method"]

        if method in ["include", "exclude"]:
            if not self._add_feature_list(spec, method):
                return

        else:
            if not self._add_feature_pair(spec, method):
                return

        self._on_valid("feature_interaction")

    def _check_spec(self, spec: object) -> TypeGuard[dict[str, Any]]:
        """Check the spec's shape and method; False once it reported why not."""
        # First: no spec is valid without a feature list, so an error filed here
        # could never be cleared. Warn, and leave start() open.
        if not self._feature_list:
            self._on_unsupported(
                "feature_interaction",
                f"feature_interaction: not supported for dataset '{self._dataset_id}': "
                "it has no feature list, so this call is ignored\n",
            )
            return False

        if not isinstance(spec, dict):
            self._on_invalid("feature_interaction", "feature_interaction: Input must be a dictionary\n")
            return False

        if not spec:
            self._on_invalid("feature_interaction", "feature_interaction: Input dictionary cannot be empty\n")
            return False

        if "method" not in spec:
            self._on_invalid("feature_interaction", "feature_interaction: 'method' key is required\n")
            return False

        if not isinstance(spec["method"], str):
            self._on_invalid("feature_interaction", "feature_interaction: 'method' must be a string\n")
            return False

        if not spec["method"].strip():
            self._on_invalid("feature_interaction", "feature_interaction: 'method' cannot be empty\n")
            return False

        if spec["method"] not in METHOD_LIST:
            self._on_invalid("feature_interaction", "feature_interaction: Invalid method name provided\n")
            return False
        return True

    def _add_feature_list(self, spec: dict[str, Any], method: str) -> bool:
        """Record an include/exclude feature list; False once it reported an error."""
        if "feature_list" not in spec:
            self._on_invalid("feature_interaction", 
                "feature_interaction: feature_list is required for include/exclude methods\n"
            )
            return False

        if not isinstance(spec["feature_list"], list):
            self._on_invalid("feature_interaction", 
                "feature_interaction: feature_list must be a list\n"
            )
            return False

        if not spec["feature_list"]:
            self._on_invalid("feature_interaction", 
                "feature_interaction: feature_list cannot be empty\n"
            )
            return False
        names = cast("list[Any]", spec["feature_list"])
        known = self._feature_list or []  # _check_spec found features

        for i, feature in enumerate(names):
            if not isinstance(feature, str):
                self._on_invalid("feature_interaction", 
                    f"feature_interaction: feature_list[{i}] must be a string\n"
                )
                return False
            if not feature.strip():
                self._on_invalid("feature_interaction", 
                    f"feature_interaction: feature_list[{i}] cannot be empty\n"
                )
                return False

        invalid_features = [f for f in names if f not in known]
        if invalid_features:
            self._on_invalid("feature_interaction", 
                f"feature_interaction: Invalid feature names provided: {invalid_features}\n"
            )
            return False

        if method not in self._feature_interaction:
            self._feature_interaction[method] = []

        for feature in names:
            if feature not in self._feature_interaction[method]:
                self._feature_interaction[method].append(feature)
        return True

    def _add_feature_pair(self, spec: dict[str, Any], method: str) -> bool:
        """Record a one- or two-feature interaction; False once it reported an error."""
        known = self._feature_list or []  # _check_spec found features
        if "feature1" not in spec:
            self._on_invalid("feature_interaction", "feature_interaction: 'feature1' key is required\n")
            return False

        if not isinstance(spec["feature1"], str):
            self._on_invalid("feature_interaction", "feature_interaction: 'feature1' must be a string\n")
            return False

        if not spec["feature1"].strip():
            self._on_invalid("feature_interaction", "feature_interaction: 'feature1' cannot be empty\n")
            return False

        if spec["feature1"] not in known:
            self._on_invalid("feature_interaction", 
                "feature_interaction: Invalid feature name provided for 'feature1'\n"
            )
            return False

        needs_pair = method in TWO_FEATURE_METHODS
        if needs_pair and "feature2" not in spec:
            self._on_invalid(
                "feature_interaction",
                "feature_interaction: 'feature2' key is required\n",
            )
            return False

        if needs_pair or spec.get("feature2") is not None:
            if not isinstance(spec["feature2"], str):
                self._on_invalid("feature_interaction", 
                    "feature_interaction: 'feature2' must be a string\n"
                )
                return False

            if not spec["feature2"].strip():
                self._on_invalid("feature_interaction", 
                    "feature_interaction: 'feature2' cannot be empty\n"
                )
                return False

            if spec["feature2"] not in known:
                self._on_invalid("feature_interaction", 
                    "feature_interaction: Invalid feature name provided for 'feature2'\n"
                )
                return False

        if method not in self._feature_interaction:
            self._feature_interaction[method] = []

        new_interaction = {"feature1": spec["feature1"]}

        if "feature2" in spec and spec["feature2"] is not None:
            new_interaction["feature2"] = spec["feature2"]

        if new_interaction not in self._feature_interaction[method]:
            self._feature_interaction[method].append(new_interaction)
        return True
