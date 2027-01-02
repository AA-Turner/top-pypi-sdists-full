"""What data is, where it is kept, and how sure we are of its version."""

from __future__ import annotations

from ...compat import StrEnum


class SourceKind(StrEnum):
    """What an external source IS (`external_sources.kind`)."""

    DATASET = "dataset"
    MODEL = "model"
    OTHER = "other"
    #: An RL environment (tasks + scorer), registered by `POST /v1/environments` (0518, D9).
    ENVIRONMENT = "environment"
    #: An eval (harness + prompt + dataset), registered by `POST /v1/evals` (run-config-inputs D3).
    EVAL = "eval"


class SourceProvider(StrEnum):
    """Where an external source lives, derived by the server from the uri's form."""

    # `external_sources.provider`, from `app.catalog.sources.canonicalize`.

    HUGGINGFACE = "huggingface"
    S3 = "s3"
    GCS = "gcs"
    AZURE = "azure"
    HTTP = "http"
    GIT = "git"
    DATABASE = "database"
    LOCAL = "local"
    OTHER = "other"
    # An environment's providers (0518): stated by its register, never derived from a uri.
    PRIME_HUB = "prime_hub"
    VERIFIERS = "verifiers"
    HARBOR = "harbor"
    #: A trainer's own environment names (D9): verl's `data_source`, a SkyRL Gym env class.
    VERL = "verl"
    SKYRL = "skyrl"


class IdentityStrength(StrEnum):
    """How strong a dataset version's identity is (`meta.identity`, C3/C5):
    every byte hashed, some files fingerprinted, or a pointer Probe never read."""

    BYTES = "bytes"
    PARTIAL = "partial"
    POINTER = "pointer"


class EvalColumn(StrEnum):
    """Sortable columns of an evaluation list."""

    NAME = "name"
    VERSION = "version"
    DATASET = "dataset"
    RUNS = "runs"
    UPDATED = "updated"
