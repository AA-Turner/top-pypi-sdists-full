"""The secret-check override on the wire: a byte copy of contracts/probe_contracts/keep_secrets.py."""

from probe.foundation.keep_secrets.keep_secrets import (
    KEEP_SECRETS_FEATURE,
    KEEP_SECRETS_HEADER,
    KEPT_HEADER,
    MAX_REASON_CHARS,
    REDACTED_HEADER,
    SCAN_FAILED_RULE,
    KeepReasonError,
    Notice,
    NoticeField,
    format_field,
    format_keep_reason,
    format_notice,
    parse_keep_reason,
    parse_notice,
)

__all__ = [
    "KEEP_SECRETS_FEATURE",
    "KEEP_SECRETS_HEADER",
    "KEPT_HEADER",
    "MAX_REASON_CHARS",
    "REDACTED_HEADER",
    "SCAN_FAILED_RULE",
    "KeepReasonError",
    "Notice",
    "NoticeField",
    "format_field",
    "format_keep_reason",
    "format_notice",
    "parse_keep_reason",
    "parse_notice",
]
