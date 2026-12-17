"""`Media`: one logged audio clip or image (`probe.Audio`, `probe.Image`), its Probe name `media/<key>/<step>.<ext>`
(the W&B import's naming, D7) and its `meta`; `send_media` uploads a `run.log` call's media at its step."""

from __future__ import annotations

import contextlib
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from ....foundation.safe_warn import safe_warn as _diagnostics

if TYPE_CHECKING:
    from ..run import Run

#: The folder every logged media value lands under on its run.
MEDIA_FOLDER = "media"


def to_media_name(key: str, step: int, ext: str, *, tail: str = "") -> str:
    """`media/<key>/<step>.<ext>`, or `media/<key>/<step>_<tail>.<ext>` when several values share a key and step.
    The one naming rule for media `probe.log` writes and the W&B import copies, so both read alike (D7)."""
    suffix = f"_{tail}" if tail else ""
    return f"{MEDIA_FOLDER}/{key}/{step}{suffix}.{ext.lstrip('.')}"


class Media:
    """A media value: a file on disk, or data encoded to a temp file when it is uploaded. Subclasses set `MEDIA`
    (`audio`/`image`, the file's `meta.media`) and fill `_path`/`_ext` or `_encode`."""

    MEDIA: ClassVar[str]

    def __init__(self, *, caption: str | None = None) -> None:
        self.caption = None if caption is None else str(caption)
        self._path: str | None = None
        self._ext = ""

    @property
    def ext(self) -> str:
        """The file's extension without the dot: the given file's own, else the encoding's (`wav`, `png`)."""
        return self._ext

    def get_meta(self) -> dict[str, Any]:
        """The file's `meta`: `media`, `caption` and the kind's own facts; None values left out."""
        found = {"media": self.MEDIA, "caption": self.caption, **self._get_facts()}
        return {key: value for key, value in found.items() if value is not None}

    def to_file(self) -> tuple[str, bool]:
        """A path holding the bytes, and whether it is a temp file the caller deletes once uploaded."""
        if self._path is not None:
            return self._path, False
        handle, temp = tempfile.mkstemp(prefix="probe-media-", suffix=f".{self._ext}")
        try:
            with os.fdopen(handle, "wb") as out:
                out.write(self._encode())
        except BaseException:
            Path(temp).unlink(missing_ok=True)
            raise
        return temp, True

    def _get_facts(self) -> dict[str, Any]:
        return {}

    def _encode(self) -> bytes:
        raise NotImplementedError

    def _set_path(self, path: str | os.PathLike) -> None:
        """A file the caller already has: uploaded as is, its extension kept."""
        local = os.fspath(path)
        if not os.path.isfile(local):
            raise FileNotFoundError(f"probe.{type(self).__name__}: no such file {local!r}")
        self._path = local
        self._ext = Path(local).suffix.lstrip(".").lower() or self._ext


def split_media(metrics: Mapping[Any, Any]) -> tuple[dict[str, Media], dict[Any, Any]]:
    """A `log` call's media values apart from the rest (a flat map: nested dicts were flattened first)."""
    media = {str(key): value for key, value in metrics.items() if isinstance(value, Media)}
    if not media:
        return {}, dict(metrics)
    return media, {key: value for key, value in metrics.items() if not isinstance(value, Media)}


def send_media(run: Run, media: Mapping[str, Media], step: int | None) -> None:
    """Upload each value as `media/<key>/<step>.<ext>` at `step`, its meta on the file. Never raises into the loop: a
    value that fails is warned about once per key. A call with `step=None` has no step to name the file by."""
    if step is None:
        _warn_once(run, "no-step", f"probe.log: dropped media {sorted(media)}: a media file is named by its step, and "
                                   "step=None was passed. Omit step= to auto-increment, or pass one.")  # fmt: skip
        return
    for key, value in media.items():
        temp: str | None = None
        try:
            path, is_temp = value.to_file()
            temp = path if is_temp else None
            run.log_artifact(to_media_name(key, step, value.ext), path=path, step_index=step, meta=value.get_meta(),
                             strict=False)  # fmt: skip
        except Exception as exc:  # noqa: BLE001 -- fail open: a clip never stops training
            _warn_once(run, f"failed:{key}", f"probe.log: media {key!r} at step {step} was not uploaded "
                                             f"({type(exc).__name__}: {_diagnostics.describe(exc)}). Later failures "
                                             "of this key are not shown.")  # fmt: skip
        finally:
            if temp is not None:  # the upload stored the bytes or copied them into the outbox
                with contextlib.suppress(OSError):  # a temp file left behind never costs the row's metrics
                    Path(temp).unlink(missing_ok=True)


def _warn_once(run: Run, token: str, message: str) -> None:
    warned = run.__dict__.setdefault("_media_warned", set())
    if token in warned:
        return
    warned.add(token)
    _diagnostics.warn(message, stacklevel=_diagnostics.get_user_stacklevel())
