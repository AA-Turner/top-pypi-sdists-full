"""river-client's compiled extension, ``river_client._ext``.

The extension ships in the same wheel as this package, so the two never come
from different releases. ``PROTOCOL`` only catches an editable checkout whose
extension was built from older sources: it fails at import, with how to
rebuild, not later inside a save or a request.
"""

from __future__ import annotations

import importlib

# The river_client._ext contract this Python code speaks: the extension's
# PROTOCOL, bumped whenever either side of any binding changes.
PROTOCOL = 5
_MODULE = "river_client._ext"
_BUILD = (
    "build it with `uv sync --reinstall-package river-client` (or `maturin "
    "develop` in python/river-client), or install a river-client wheel"
)


def load():
    """``river_client._ext``, once it is checked to speak this client's
    protocol."""
    try:
        module = importlib.import_module(_MODULE)
    except ImportError as error:
        raise ImportError(
            f"river-client's compiled extension ({_MODULE}) is not built for "
            f"this checkout or platform ({error}); {_BUILD}"
        ) from error
    if getattr(module, "PROTOCOL", None) != PROTOCOL:
        raise ImportError(
            f"river-client's compiled extension speaks protocol "
            f"{getattr(module, 'PROTOCOL', None)}, not {PROTOCOL}: it was built "
            f"from other sources; {_BUILD}"
        )
    return module
