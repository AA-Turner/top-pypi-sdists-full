import logging
import os

from rasa import version

# define the version before the other imports since these need it
__version__ = version.__version__

# LiteLLM downloads its model catalog from GitHub main during import and
# retries on the importing thread. The packaged catalog matches this release.
# Set the default before any later import loads LiteLLM. A value already in
# the process environment is kept, including "false".
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

logging.getLogger(__name__).addHandler(logging.NullHandler())
