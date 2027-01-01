"""Explicit observability configuration and local instance identity."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
import re
import time
from secrets import token_hex
from urllib.parse import urlsplit
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from model_proxy.artifacts import CallArchive
    from model_proxy.telemetry_run import _RunRequest


class ExportState(StrEnum):
    PENDING = 'pending'
    SENDING = 'sending'
    ACKNOWLEDGED = 'acknowledged'
    RETRY_WAIT = 'retry_wait'
    UNKNOWN = 'unknown'
    REJECTED = 'rejected'


class LangfuseExportError(StrEnum):
    PROJECT_LOOKUP_FAILED = "project_lookup_failed"
    EXPORT_FAILED = "export_failed"


def new_instance_id(name: str = "proxy") -> str:
    validate_instance_name(name)
    return f"{name}-{token_hex(3)}"


def validate_instance_name(name: str) -> None:
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", name):
        raise ValueError("Instance name must contain 1-64 safe ASCII characters.")


@dataclass(frozen=True)
class LangfuseConfig:
    base_url: str
    public_key: str = field(repr=False)
    secret_key: str = field(repr=False)
    environment: str = "default"

    def validate(self) -> None:
        try:
            parsed = urlsplit(self.base_url)
            valid = (parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username
                     and not parsed.password and not parsed.query and not parsed.fragment)
            _ = parsed.port
        except (ValueError, TypeError):
            valid = False
        if not valid or any(char.isspace() for char in self.base_url):
            raise ValueError("Langfuse base URL must be an HTTP(S) URL without credentials, query or fragment.")
        if any(not isinstance(value, str) or not value or not value.isascii()
               or any(ord(char) < 33 or ord(char) > 126 for char in value)
               for value in (self.public_key, self.secret_key)) or ":" in self.public_key:
            raise ValueError("Langfuse requires both public and secret keys.")
        if not re.fullmatch(r"[a-z0-9_-]{1,40}", self.environment):
            raise ValueError("Langfuse environment must contain 1-40 lowercase letters, digits, underscores or hyphens")


@dataclass
class RequestCaptures:
    """Capture handles and observations owned by one request."""

    diagnostic: dict = field(default_factory=dict, repr=False)
    started_at: float = field(default_factory=time.monotonic, repr=False)
    diagnostic_secrets: set[str] = field(default_factory=set, repr=False)
    audit_event: Any = field(default=None, repr=False)
    log: CallArchive | None = None
    telemetry: _RunRequest | None = None
    usage: Any = field(default=None, repr=False)
    preceding_interrupted_request_id: str | None = None
