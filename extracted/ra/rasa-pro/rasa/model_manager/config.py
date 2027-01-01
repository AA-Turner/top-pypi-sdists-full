import os
import sys
from typing import Optional

from rasa.cli.project_env import load_service_dotenv
from rasa.constants import RASA_REMOTE_STORAGE_ENV_VAR_NAME

load_service_dotenv()

DEFAULT_SERVER_BASE_WORKING_DIRECTORY = "working-data"

SERVER_BASE_WORKING_DIRECTORY = os.environ.get(
    "RASA_MODEL_SERVER_BASE_DIRECTORY", DEFAULT_SERVER_BASE_WORKING_DIRECTORY
)

SERVER_HOST = os.environ.get("RASA_MODEL_SERVER_HOST", "0.0.0.0")

SERVER_PORT = int(os.environ.get("RASA_MODEL_SERVER_PORT", 8000))

SERVER_BASE_URL = os.environ.get("RASA_MODEL_SERVER_BASE_URL")

# defaults to storing on the local hard drive
SERVER_MODEL_REMOTE_STORAGE = os.environ.get(RASA_REMOTE_STORAGE_ENV_VAR_NAME)

# The path to the python executable that is running this script
# we will use the same python to run training / bots
RASA_PYTHON_PATH = sys.executable

DEFAULT_MAX_PARALLEL_TRAININGS = 2

MAX_PARALLEL_TRAININGS = os.getenv(
    "MAX_PARALLEL_TRAININGS", DEFAULT_MAX_PARALLEL_TRAININGS
)
DEFAULT_MAX_PARALLEL_BOT_RUNS = 5

MAX_PARALLEL_BOT_RUNS = os.getenv(
    "MAX_PARALLEL_BOT_RUNS", DEFAULT_MAX_PARALLEL_BOT_RUNS
)

# the max number of requests forwarded to one running bot at the same time
DEFAULT_MAX_FORWARDED_REQUESTS_PER_BOT = 4

MAX_FORWARDED_REQUESTS_PER_BOT = os.getenv(
    "MAX_FORWARDED_REQUESTS_PER_BOT", DEFAULT_MAX_FORWARDED_REQUESTS_PER_BOT
)

DEFAULT_SERVER_PATH_PREFIX = "modelservice"

# Studio 1.x deployments set RASA_MODEL_SERVER_BASE_URL to a `/talk` path and
# expect the REST API at the root.
STUDIO_V1_PATH_PREFIX = "talk"

DEFAULT_MIN_REQUIRED_DISCSPACE_MB = 1

MIN_REQUIRED_DISCSPACE_MB = int(
    os.getenv("MIN_REQUIRED_DISCSPACE_MB", DEFAULT_MIN_REQUIRED_DISCSPACE_MB)
)

_cors_origins_env = os.getenv("CORS_ORIGINS", "")
CORS_ORIGINS = _cors_origins_env.split(",") if _cors_origins_env else []

KEYCLOAK_URL = os.environ.get("KEYCLOAK_URL")
STUDIO_AUTH_URL = os.environ.get("STUDIO_AUTH_URL")
STUDIO_EVENTS_URL = os.environ.get("STUDIO_EVENTS_URL")

STUDIO_EVENTS_PATH = "/api/events"
STUDIO_PREVIEW_CLIENT_ID = "studio-preview"
STUDIO_EVENTS_CLIENT_SECRET_ENV_VAR = "STUDIO_EVENTS_CLIENT_SECRET"


def studio_events_url() -> Optional[str]:
    """Return the Studio endpoint auto-deployed agents publish events to.

    ``STUDIO_EVENTS_URL`` wins; otherwise the URL is derived from
    ``STUDIO_AUTH_URL``. Returns ``None`` when neither is set.
    """
    if STUDIO_EVENTS_URL:
        return STUDIO_EVENTS_URL
    if STUDIO_AUTH_URL:
        return STUDIO_AUTH_URL.rstrip("/") + STUDIO_EVENTS_PATH
    return None


STUDIO_AUTH_PATH = "/api/auth"
MODEL_SERVICE_TOKEN_AUDIENCE = "urn:rasa:model-service"
STUDIO_RELAY_TOKEN_AUDIENCE = "urn:rasa:model-service:relay"


STUDIO_TOKEN_ISSUER = os.environ.get("STUDIO_TOKEN_ISSUER", None)


def studio_token_issuer() -> Optional[str]:
    """Return the issuer that Studio's access tokens must have.

    ``STUDIO_TOKEN_ISSUER`` wins; otherwise the issuer is derived from
    ``STUDIO_AUTH_URL``. Returns ``None`` when neither is set.
    """
    if STUDIO_TOKEN_ISSUER:
        return STUDIO_TOKEN_ISSUER
    if STUDIO_AUTH_URL:
        return STUDIO_AUTH_URL.rstrip("/") + STUDIO_AUTH_PATH
    return None


def studio_jwks_url() -> Optional[str]:
    """Return the URL of Studio's JWK Set, or ``None`` without ``STUDIO_AUTH_URL``."""
    if STUDIO_AUTH_URL:
        return STUDIO_AUTH_URL.rstrip("/") + STUDIO_AUTH_PATH + "/jwks"
    return None


DEFAULT_MODEL_INACTIVE_AFTER_MS = 300_000

MODEL_INACTIVE_AFTER_MS = int(
    os.getenv(
        "MODEL_INACTIVE_AFTER_MS",
        DEFAULT_MODEL_INACTIVE_AFTER_MS,
    )
)

# How long a Copilot lease on a deployment lasts after its last renewal, unless
# the deployment itself was active more recently.
DEFAULT_COPILOT_LEASE_TTL_MS = 30 * 60 * 1000

COPILOT_LEASE_TTL_MS = int(
    os.getenv("COPILOT_LEASE_TTL_MS", DEFAULT_COPILOT_LEASE_TTL_MS)
)
