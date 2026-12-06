"""
Smoke test for an installed pycarlo: run with ``python -I`` after
``pip install . "marshmallow==4.3.0"`` in a clean environment without the dev requirements.

Imports every pycarlo module and round-trips a metadata filter container, proving pycarlo works
next to marshmallow 4 (which Airflow 3.3+ constraints pin).
"""

import importlib
import pkgutil
import sys

import pycarlo
from pycarlo.features.metadata import (
    FilterEffectType,
    MetadataAllowBlockList,
    MetadataFilter,
    MetadataFiltersContainer,
)


def main() -> None:
    for module in pkgutil.walk_packages(pycarlo.__path__, prefix="pycarlo."):
        importlib.import_module(module.name)

    container = MetadataFiltersContainer(
        metadata_filters=MetadataAllowBlockList(
            filters=[MetadataFilter(project="p", effect=FilterEffectType.ALLOW)]
        )
    )
    again = MetadataFiltersContainer.from_json(container.to_json())
    assert again.to_dict() == MetadataFiltersContainer.from_dict(container.to_dict()).to_dict()
    assert again.metadata_filters.filters[0].effect is FilterEffectType.ALLOW

    forbidden = [
        m
        for m in sys.modules
        if m.split(".")[0] in ("dataclasses_json", "marshmallow", "typing_inspect")
    ]
    assert not forbidden, forbidden
    print(f"pycarlo install smoke test passed (from {pycarlo.__file__})")


if __name__ == "__main__":
    main()
