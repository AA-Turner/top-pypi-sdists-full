"""The artifact-name check at the queue's front doors (T2): a name Probe refuses (its 422) is never queued,
since every resend is refused the same way. The rule itself is the server's, generated (`probe.generated`)."""

from __future__ import annotations

#: Names already warned about by background capture (`warn_skipped_name`): once per name per process.
_WARNED_NAMES: set[str] = set()
#: Names warned about by name, at most: past it one last line says more were skipped, and the set stops growing (a
#: folder of such files in a long job is not a warning and a kept name per file).
_MAX_NAMED_WARNINGS = 20


def get_artifact_name(op: dict) -> str | None:
    """The artifact name a queued write sends: its upload's, or a `POST …/artifacts` body's. None for a write that
    names no artifact, and for a hosted dataset blob (`upload.hosted`): only the hosting door writes that reserved
    `.probe/datasets/` name, on purpose (`catalog.hosting`)."""
    upload = op.get("upload") if isinstance(op.get("upload"), dict) else {}
    if upload.get("hosted"):
        return None
    if "name" in upload:
        name = upload["name"]
    else:
        path = str(op.get("path") or "").split("?", 1)[0].rstrip("/")
        if str(op.get("method") or "").upper() != "POST" or not path.endswith("/artifacts"):
            return None
        body = op.get("body") if isinstance(op.get("body"), dict) else {}
        name = body.get("name")
    return name if isinstance(name, str) else None


def get_name_refusal(name: str | None) -> str | None:
    """Why Probe refuses ``name`` as an artifact name (`validate_artifact_name`'s message), or None."""
    if name is None:
        return None
    from probe.generated.artifact_names import validate_artifact_name

    try:
        validate_artifact_name(name)
    except ValueError as exc:
        return str(exc)
    return None


def get_canonical_name(name: str) -> str | None:
    """``name`` as Probe stores it (NFC: two encodings of one name are one artifact), or None when Probe refuses it."""
    from probe.generated.artifact_names import validate_artifact_name

    try:
        return validate_artifact_name(name)
    except ValueError:
        return None


def refuse_unsendable_name(op: dict) -> None:
    """Raise `errors.UnsendableName` (422, nothing queued) when ``op`` names an artifact Probe refuses."""
    name = get_artifact_name(op)
    problem = get_name_refusal(name)
    if problem is not None:
        from probe.sdk import errors

        raise errors.UnsendableName(str(name), problem)


def warn_skipped_name(name: str, problem: str) -> None:
    """Background capture's one warning per name per process: the file is skipped, never queued, and the job goes on."""
    if name in _WARNED_NAMES or len(_WARNED_NAMES) > _MAX_NAMED_WARNINGS:
        return
    _WARNED_NAMES.add(name)
    from probe.foundation.safe_warn import safe_warn

    if len(_WARNED_NAMES) > _MAX_NAMED_WARNINGS:
        safe_warn.warn("probe: skipped more files whose artifact names Probe refuses, not named one by one; log each "
                       "again under a relative name", stacklevel=3)
        return
    safe_warn.warn(f"probe: skipped {name[:200]!r}: Probe refuses that artifact name ({problem}), so it was not "
                   "stored; log it again under a relative name", stacklevel=3)
