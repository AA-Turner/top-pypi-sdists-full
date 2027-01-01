"""Configuration module for the prompt-to-bot service."""

import os
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict

from rasa.cli.project_env import load_service_dotenv
from rasa.shared.utils.yaml import read_yaml

load_service_dotenv()

# OpenAI Configuration
# Commit message generation and the classifier send reasoning_effort, so
# OPENAI_MODEL and ORCHESTRATOR_MODEL must name OpenAI reasoning models.
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
OPENAI_TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0.7"))
# Fixed model for the /api/llm-call route; customers cannot pick one yet.
LLM_CALL_MODEL = os.getenv("LLM_CALL_MODEL", "gpt-6-luna")

# Orchestrator Configuration
# Off by default: the Copilot agent answers greetings, off-topic and similar
# messages itself, and the classifier's canned replies sent some real requests
# to a dead end. Set ORCHESTRATOR_ENABLED=true to turn the classifier back on.
ORCHESTRATOR_ENABLED = os.getenv("ORCHESTRATOR_ENABLED", "false").lower() == "true"
ORCHESTRATOR_MODEL = os.getenv("ORCHESTRATOR_MODEL", "gpt-6-luna")
MESSAGE_CLASSIFIER_CHAT_HISTORY_SIZE = int(
    os.getenv("MESSAGE_CLASSIFIER_CHAT_HISTORY_SIZE", "5")
)

# Document Retrieval Configuration
# The LOCAL_* settings are read only for the local retrieval to load and index docs
LOCAL_INDEX_CACHE_DIR = os.getenv("LOCAL_INDEX_CACHE_DIR", ".retrieval_cache_index")
# Embedding-model cache dir. Docker images bake the model here; anywhere else
# fastembed downloads it into this dir on first use.
LOCAL_EMBED_CACHE_DIR = os.getenv("LOCAL_EMBED_CACHE_DIR", ".embed_model_cache")
# The prebuilt Mantle docs index (`build_vector_index --corpus mantle-docs`), which
# the copilot's search_rasa_documentation tool ingests as precomputed vectors
# (pull-and-serve, no embedding). Release and CI wheels, and the Docker images built
# from them, bundle it in BUNDLED_VECTORS_DIR; LOCAL_MANTLE_VECTORS_PARQUET_PATH
# overrides the bundled file. Without either, doc search reports an error.
BUNDLED_VECTORS_DIR = Path(__file__).parent / "document_retrieval" / "local" / "data"
BUNDLED_MANTLE_VECTORS_PARQUET_PATH = (
    BUNDLED_VECTORS_DIR / "mantle_docs_vectors.parquet"
)


def resolve_vectors_parquet_path(env_var: str, bundled_path: Path) -> Optional[str]:
    """Return the docs index path: the env override, else the bundled file."""
    configured_path = os.getenv(env_var)
    if configured_path:
        return configured_path
    if bundled_path.is_file():
        return str(bundled_path)
    return None


LOCAL_MANTLE_VECTORS_PARQUET_PATH = resolve_vectors_parquet_path(
    "LOCAL_MANTLE_VECTORS_PARQUET_PATH", BUNDLED_MANTLE_VECTORS_PARQUET_PATH
)

# Copilot Agent Configuration
COPILOT_MAX_AGENT_STEPS = int(os.getenv("COPILOT_MAX_AGENT_STEPS", "50"))
# Maximum time (seconds) any single wait inside a Copilot v2 turn may take: one
# model read, one tool call, one MCP request, or the whole end-of-run hook.
DEFAULT_COPILOT_V2_STREAM_EVENT_TIMEOUT = "45.0"
COPILOT_V2_STREAM_EVENT_TIMEOUT = float(
    os.getenv(
        "COPILOT_V2_STREAM_EVENT_TIMEOUT", DEFAULT_COPILOT_V2_STREAM_EVENT_TIMEOUT
    )
)
# Copilot v2 SSE transport. The ping keeps proxies from idling the stream out
# and is what surfaces a vanished client while the agent is silent
COPILOT_V2_PING_INTERVAL = float(os.getenv("COPILOT_V2_PING_INTERVAL", "15.0"))
COPILOT_V2_SEND_TIMEOUT = float(os.getenv("COPILOT_V2_SEND_TIMEOUT", "10.0"))

# Project generation
PROJECT_GENERATION_TIMEOUT = int(os.getenv("PROJECT_GENERATION_TIMEOUT", "1000"))
PROJECT_GENERATION_MAX_RETRIES = int(os.getenv("PROJECT_GENERATION_MAX_RETRIES", "5"))

# OpenAI Token Pricing Configuration (per 1,000 tokens)
COPILOT_INPUT_TOKEN_PRICE = float(os.getenv("COPILOT_INPUT_TOKEN_PRICE", "0.002"))
COPILOT_OUTPUT_TOKEN_PRICE = float(os.getenv("COPILOT_OUTPUT_TOKEN_PRICE", "0.0005"))
COPILOT_CACHED_TOKEN_PRICE = float(os.getenv("COPILOT_CACHED_TOKEN_PRICE", "0.002"))

# Server Configuration
BUILDER_SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
BUILDER_SERVER_PORT = int(os.getenv("SERVER_PORT", "5050"))
MAX_LOG_ENTRIES = int(os.getenv("MAX_LOG_ENTRIES", "30"))


def normalise_url_path(path: str) -> str:
    """Return `path` with exactly one leading slash and no trailing slash."""
    return "/" + path.strip("/")


def resolve_builder_internal_url(host: str, port: int) -> str:
    """Return the root address other processes use to call the builder.

    Args:
        host: The host the builder server listens on.
        port: The port the builder server listens on.

    Returns:
        `BUILDER_INTERNAL_URL` from the environment when set and not blank,
        else `http://<host>:<port>`; never with a trailing slash.
    """
    configured_url = os.getenv("BUILDER_INTERNAL_URL", "").strip()
    if configured_url:
        return configured_url.rstrip("/")
    return f"http://{host}:{port}"


DEFAULT_BUILDER_API_PATH = "/api"


def resolve_builder_api_path(configured: Optional[str], default: str) -> str:
    """Return the path the builder API is served under.

    The stand-alone builder and the combined builder service both use this
    rule, each with its own default.

    Args:
        configured: The path the operator set, if any.
        default: The path to use when `configured` is unset, blank or the root
            path: mounting the API at the root would make the tool URLs
            `http://host//internal/...`.

    Returns:
        `configured`, normalised, or `default`.
    """
    api_path = normalise_url_path((configured or "").strip())
    if api_path == "/":
        return default
    return api_path


# Root address (no path) the tool server uses to call back into the builder.
BUILDER_INTERNAL_URL = resolve_builder_internal_url(
    BUILDER_SERVER_HOST, BUILDER_SERVER_PORT
)
# Path the builder API routes are registered under.
BUILDER_API_PATH = resolve_builder_api_path(
    os.getenv("BUILDER_API_PATH"), DEFAULT_BUILDER_API_PATH
)
HELLO_RASA_PROJECT_ID = os.getenv("HELLO_RASA_PROJECT_ID")


# Folders of the project that a cleanup must never delete. Every cleanup (git clean,
# file sync, project cleanup) takes its exclusions from here.
EVAL_RESULTS_FOLDER = "eval/results/"
BUILDER_KEPT_FOLDERS = (".rasa/", EVAL_RESULTS_FOLDER)
# Entries the builder needs in the project's .gitignore: the kept folders, which
# must not be committed, plus the model (`models/`, `builds/`) and env files. Older
# backups carry a `.env` with the license, and restoring one must not commit it;
# `.env.local` and the like hold secrets too.
BUILDER_GITIGNORE_ENTRIES = (
    *BUILDER_KEPT_FOLDERS,
    "models/",
    "builds/",
    ".env",
    ".env.*",
)

# Copilot History Storage Configuration
# Relative path from project root to copilot database
COPILOT_DB_RELATIVE_PATH = ".rasa/copilot.db"


# Absolute path to copilot database: `COPILOT_HISTORY_SQLITE_PATH` from the
# environment wins; the default is `<cwd>/.rasa/copilot.db`.
# TODO: this shouldn't exist and should be removed. All data relevant to a project
# should be stored in the project folder. We can't do that at the moment, because
# we have a global llmservice singelton that is independent of the project folder.
# we should move away from that singleton (or at least extract the project specific
# data from the singleton to a separate service).
def resolve_copilot_history_sqlite_path() -> str:
    """Return the copilot database path: the env override, else under the cwd."""
    configured_path = os.getenv("COPILOT_HISTORY_SQLITE_PATH")
    if configured_path:
        return configured_path
    return os.path.join(os.getcwd(), COPILOT_DB_RELATIVE_PATH)


COPILOT_HISTORY_SQLITE_PATH = resolve_copilot_history_sqlite_path()

# Hosts the builder pushes agents to. Requests name the repository, so only these
# hosts are reachable, to prevent SSRF.
GIT_PUSH_ALLOWED_HOSTS = frozenset(
    host.strip().lower()
    for host in os.getenv(
        "BUILDER_GIT_PUSH_ALLOWED_HOSTS", "github.com,gitlab.com,bitbucket.org"
    ).split(",")
    if host.strip()
)

# CORS Configuration
_cors_origins_env = os.getenv("CORS_ORIGINS", "*")
CORS_ORIGINS = _cors_origins_env.split(",") if _cors_origins_env != "*" else ["*"]

# Validation Configuration
VALIDATION_FAIL_ON_WARNINGS = (
    os.getenv("VALIDATION_FAIL_ON_WARNINGS", "false").lower() == "true"
)
VALIDATION_MAX_HISTORY = None  # Could be configured if needed

# Copilot Response Handler Configuration
COPILOT_CONTROLLED_RESPONSE_MAX_TOKENS = 20
COPILOT_ASSISTANT_TRACKER_MAX_TURNS = 10
# Seconds a Copilot turn waits for the user's preview conversation before it
# runs without it.
COPILOT_TRACKER_CONTEXT_TIMEOUT_S = 5.0

# Guardrail Configuration
ENABLE_GUARDRAILS_RAW = os.getenv("ENABLE_GUARDRAILS", "false")
ENABLE_GUARDRAILS = ENABLE_GUARDRAILS_RAW.strip().lower() == "true"

# TODO: Replace with Open Source guardrails implementation once it's ready
LAKERA_BASE_URL = os.getenv("LAKERA_BASE_URL", "https://api.lakera.ai/v2").rstrip("/")
LAKERA_ASSISTANT_HISTORY_GUARDRAIL_PROJECT_ID = "project-5442154580"
LAKERA_COPILOT_HISTORY_GUARDRAIL_PROJECT_ID = "project-4637497223"

# Guardrails blocking configuration
GUARDRAILS_ENABLE_BLOCKING_RAW = os.getenv("GUARDRAILS_ENABLE_BLOCKING", "false")
GUARDRAILS_ENABLE_BLOCKING = GUARDRAILS_ENABLE_BLOCKING_RAW.strip().lower() == "true"
GUARDRAILS_USER_MAX_STRIKES = int(os.getenv("GUARDRAILS_USER_MAX_STRIKES", "3"))
GUARDRAILS_PROJECT_MAX_STRIKES = int(os.getenv("GUARDRAILS_PROJECT_MAX_STRIKES", "5"))
GUARDRAILS_BLOCK_DURATION_SECONDS = int(
    os.getenv("GUARDRAILS_BLOCK_DURATION_SECONDS", "0")
)  # 0 means indefinite

# LLM Proxy Configuration
#
# PROXY_URL is the value all components read for proxy-based access to
# Lakera and Langfuse.  It starts as None and is set only by
# `rasa tools run` (rasa/cli/tools/run.py), which calls
# apply_proxy_url(TOOLS_PROXY_URL).
PROXY_URL: str | None = None

# Base URL of the Rasa model service that trains and serves Studio agents,
# including its path prefix: the same value as the model service's own
# RASA_MODEL_SERVER_BASE_URL (e.g. https://studio.example.com/modelservice).
# When set, and Studio sends a deployment id and relay token, the Copilot can
# run `evaluate_agent` against that deployment through the model service.
MODEL_SERVICE_URL = os.getenv("MODEL_SERVICE_URL")


class BuilderSettings(BaseModel):
    """The builder settings a service that runs the builder decides on.

    The stand-alone builder reads them from the environment when this module is
    imported. A service that adds the builder to its own app, such as the
    combined builder service, passes its own to `add_builder_to_app`, which
    applies them with `apply_builder_settings`.
    """

    model_config = ConfigDict(frozen=True)

    api_path: str
    internal_url: str
    model_service_url: Optional[str]
    copilot_history_sqlite_path: str
    stream_event_timeout: float


def apply_builder_settings(settings: BuilderSettings) -> None:
    """Make the builder use `settings` for the rest of the process.

    Builder code reads these values from this module when it runs, so they must
    be applied before the server starts and before the tool server thread
    starts.

    Args:
        settings: The settings to apply.
    """
    global BUILDER_API_PATH, BUILDER_INTERNAL_URL, MODEL_SERVICE_URL
    global COPILOT_HISTORY_SQLITE_PATH, COPILOT_V2_STREAM_EVENT_TIMEOUT
    BUILDER_API_PATH = settings.api_path
    BUILDER_INTERNAL_URL = settings.internal_url
    MODEL_SERVICE_URL = settings.model_service_url
    COPILOT_HISTORY_SQLITE_PATH = settings.copilot_history_sqlite_path
    COPILOT_V2_STREAM_EVENT_TIMEOUT = settings.stream_event_timeout


TOOLS_PROXY_URL = "https://copilot-llm-proxy.rasa-e2e.workers.dev"
RASA_PRO_LICENSE = os.getenv("RASA_LICENSE") or os.getenv("RASA_PRO_LICENSE")

# Langfuse Configuration
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
LANGFUSE_DEFAULT_ENVIRONMENT = "default"
DEPLOYMENT_STACK = os.getenv("DEPLOYMENT_STACK", "local")
DEPLOYMENT_STACK_HEADER_NAME = "deployment-stack"

# Maximum characters/tokens for commit messages
CHARS_PER_TOKEN_ESTIMATE = 4
# Desired length for commit messages in prompting
COMMIT_MESSAGE_DESIRED_LENGTH = int(
    os.getenv("COMMIT_MESSAGE_LENGTH_WARNING_THRESHOLD", "42")
)
# Recommended max characters for commit messages
COMMIT_MESSAGE_MAX_CHARACTERS = int(os.getenv("COMMIT_MESSAGE_MAX_CHARACTERS", "72"))
# Calculate max tokens based on max characters
COMMIT_MESSAGE_MAX_TOKENS = int(
    os.getenv(
        "COMMIT_MESSAGE_MAX_TOKENS",
        COMMIT_MESSAGE_MAX_CHARACTERS // CHARS_PER_TOKEN_ESTIMATE,
    )
)

# Maximum tokens for welcome messages
WELCOME_MESSAGE_MAX_TOKENS = int(os.getenv("WELCOME_MESSAGE_MAX_TOKENS", "50"))

# Agent SDK Configuration


# MCP Server Configuration
MCP_SERVER_PROTOCOL = os.getenv("MCP_SERVER_PROTOCOL", "http")
MCP_SERVER_HOST = os.getenv("MCP_SERVER_HOST", "127.0.0.1")
MCP_SERVER_PORT = int(os.getenv("MCP_SERVER_PORT", "5051"))
# Timeout for the MCP client session (in seconds)
# Whether to cache the MCP tools list
# Timeout for waiting for MCP server to start accepting connections (in seconds)
MCP_SERVER_STARTUP_TIMEOUT = int(os.getenv("MCP_SERVER_STARTUP_TIMEOUT", "30"))


def get_default_credentials() -> Dict[str, Any]:
    """Get default credentials configuration."""
    default_credentials_yaml = """
    inspector:
      user_message_evt: "user_message"
      bot_message_evt: "bot_message"
      session_persistence: true
      server_url: "localhost"
      interruptions:
        enabled: true
        min_words: 3
      asr:
        provider: "deepgram"
      tts:
        provider: "deepgram"
    """
    return read_yaml(default_credentials_yaml)


def apply_proxy_url(url: str | None) -> None:
    """Set the proxy URL and recompute all derived service URLs.

    Only ``rasa tools run`` calls this, with ``TOOLS_PROXY_URL``.
    """
    global PROXY_URL, LAKERA_BASE_URL
    global LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY

    PROXY_URL = url
    if not url:
        return

    _proxy = url.rstrip("/")
    LAKERA_BASE_URL = f"{_proxy}/guardrails"
    LANGFUSE_HOST = f"{_proxy}/langfuse"
    LANGFUSE_PUBLIC_KEY = LANGFUSE_PUBLIC_KEY or RASA_PRO_LICENSE
    LANGFUSE_SECRET_KEY = LANGFUSE_SECRET_KEY or RASA_PRO_LICENSE
