"""Supply the PyPI long description from the repository's single README.

``server/pyproject.toml`` used to say ``readme = "../README.md"``. hatchling
>1.29 refuses that outright — ``ValueError: Readme path must be within the
project directory`` — so every isolated build (which is what ``pip install``
and CI do by default, fetching the newest hatchling) failed at metadata
generation. The build succeeded only with an older *installed* hatchling, so
it looked fine locally right up until it wasn't.

Pinning ``hatchling<1.30`` would have hidden it for exactly as long as nobody
needed a newer hatchling. This is the fix instead: the readme becomes
``dynamic`` and its CONTENT is handed to the backend directly, so no path
crosses the project boundary and the restriction has nothing to object to.

Deliberately NOT a second copy of the README under ``server/``. The root
``README.md`` is the GitHub landing page and the PyPI description; two files
would drift, and the one that drifts is always the one nobody reads.

The root-first lookup exists so the sdist — which ships its own copy of the
README (see ``force-include`` in pyproject) — produces the same description as
the repository build. That is about the sdist's own PKG-INFO, NOT about
building a wheel from it: that path fails for an unrelated, pre-existing
reason (the wheel force-includes five paths from outside the project), as
noted in pyproject.
"""

from __future__ import annotations

from pathlib import Path

from hatchling.metadata.plugin.interface import MetadataHookInterface


class CustomMetadataHook(MetadataHookInterface):
    """Fill in ``project.readme`` at build time."""

    def update(self, metadata: dict) -> None:
        root = Path(self.root)
        for candidate in (root / "README.md", root.parent / "README.md"):
            try:
                text = candidate.read_text(encoding="utf-8")
            except OSError:
                continue
            metadata["readme"] = {
                "content-type": "text/markdown",
                "text": text,
            }
            return
        # Degrade to the one-line summary rather than failing the build. A
        # missing README must not be able to stop a release; the description
        # field is already required and always present.
        metadata["readme"] = {
            "content-type": "text/markdown",
            "text": metadata.get("description", "AgntSpace"),
        }
