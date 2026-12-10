"""The one rule for an artifact name: the server's 422 and the CLI's refusal before a write is queued.
Stdlib only; the SDK gets a generated copy (`probe.generated.artifact_names`).
Relaxing it needs a CLI release first: older CLIs refuse what it no longer does, locally, before the server sees it."""

from __future__ import annotations

import unicodedata

# `name` IS the file's relative posix path ("outputs/plots/fig.png"). The server pins the canonical
# form instead of normalizing quietly: "a/b.txt" and "./a//b.txt" must not land as two rows for one
# file, and `..` must never let a name climb out of its own scope.
ARTIFACT_NAME_MAX_BYTES = 1024
#: The per-component limit on ext4/APFS/NTFS: a longer segment cannot be materialized by `probe clone`.
ARTIFACT_SEGMENT_MAX_BYTES = 255
#: Cc (C0 and C1 controls), Cf (format and bidi: U+202E spoofs "report<RLO>gnp.exe"), Cs (lone surrogates).
REJECTED_UNICODE_CATEGORIES = frozenset({"Cc", "Cf", "Cs"})
#: Hosted dataset blobs (`.probe/datasets/<content_hash>`) are named by the catalog door only (F32);
#: `.probe/config.json` and every other name under `.probe/` stay legal.
HOSTED_DATASET_PREFIX = ".probe/datasets/"


def validate_artifact_name(name: str) -> str:
    """Canonical relative posix path, or raise ValueError (a 422 on the server).

    Returns the NFC form, so two encodings of one name (U+00E9 vs 'e'+U+0301) are one identity, not two rows.
    """
    if not name:
        raise ValueError("name must not be empty")
    name = unicodedata.normalize("NFC", name)
    if len(name.encode("utf-8")) > ARTIFACT_NAME_MAX_BYTES:
        raise ValueError(f"name must be at most {ARTIFACT_NAME_MAX_BYTES} bytes")
    bad = next((c for c in name if unicodedata.category(c) in REJECTED_UNICODE_CATEGORIES), None)
    if bad is not None:
        raise ValueError(f"name must not contain control, format, or bidi characters (U+{ord(bad):04X})")
    if "\\" in name:
        raise ValueError("name must use '/' as the path separator, not '\\'")
    if name.startswith("/"):
        raise ValueError("name must be a relative path (no leading '/')")
    if name.endswith("/"):
        raise ValueError("name must not end with '/' (it names a file, not a folder)")
    segments = name.split("/")
    if any(segment == "" for segment in segments):
        raise ValueError("name must not contain empty path segments ('//')")
    if any(segment in (".", "..") for segment in segments):
        raise ValueError("name must not contain '.' or '..' path segments")
    if any(segment != segment.strip() for segment in segments):
        raise ValueError("name path segments must not be padded with whitespace")
    if any(len(segment.encode("utf-8")) > ARTIFACT_SEGMENT_MAX_BYTES for segment in segments):
        raise ValueError(f"name parts between '/' must each be at most {ARTIFACT_SEGMENT_MAX_BYTES} bytes")
    if name.startswith(HOSTED_DATASET_PREFIX):
        raise ValueError(f"names under {HOSTED_DATASET_PREFIX} are reserved for hosted catalog data")
    return name
