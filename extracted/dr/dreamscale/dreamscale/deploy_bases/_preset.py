"""Compatibility import for the preset units base, ``dreamscale.deploy_bases.preset``.

Deployment bases' code imports this name, so it stays until SDK 0.2.
"""

import sys

from dreamscale.deploy_bases import preset

sys.modules[__name__] = preset
