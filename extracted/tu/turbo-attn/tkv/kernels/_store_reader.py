# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Read trusted manifests and verified objects from a store namespace."

from __future__ import annotations

import hashlib
import logging
import os
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from tkv.kernels import _store_manifest as sm
from tkv.kernels import _store_s3 as s3

logger = logging.getLogger(__name__)

#: Consecutive transport failures, after the manifests loaded, at which the
#: store counts as down.
DOWN_AFTER = 3

#: Values of the store URL that mean "no store".
OFF_VALUES = frozenset({"", "off", "none", "0", "false", "no"})


def effective_url(raw: str | None) -> str:
    """The store URL to use, or ``""`` when ``raw`` switches the store off."""
    url = (raw or "").strip()
    return "" if url.lower() in OFF_VALUES else url.rstrip("/")


class StoreReader:
    """A read-only view of one namespace of one bucket."""

    def __init__(
        self,
        url: str,
        prefix: str,
        *,
        directory: str = "",
        manifests: str | list[str] = "",
        newest: int = 0,
        index_archs: list[str] | tuple[str, ...] = (),
        index_newest: int = 0,
        keys: dict[str, bytes] | None = None,
        timeout: float = 10.0,
        creds: s3.Credentials | None = None,
        region: str | None = None,
        label: str = "kernel store",
    ):
        self.url = effective_url(url)
        self.prefix = sm.check_prefix(prefix)
        self.directory = directory.strip("/")
        if isinstance(manifests, str):
            manifests = [m.strip() for m in manifests.split(",") if m.strip()]
        self.explicit = list(manifests)
        self.newest = newest
        self.index_archs = [a for a in index_archs if a]
        self.index_newest = index_newest
        self.keys = keys if keys is not None else sm.trusted_keys(prefix=prefix)
        self.timeout = timeout
        self.label = label
        self._client = (
            s3.S3Client(self.url, creds=creds, region=region, timeout=timeout, retries=1)
            if self.url
            else None
        )
        self._lock = threading.Lock()
        self._objects: dict[str, tuple[str, int]] | None = None
        #: Every ``(sha256, size)`` a trusted manifest lists per object, in load order: the bytes are
        #: accepted when any validly signed manifest vouches for them (:meth:`download`).
        self._vouched: dict[str, list[tuple[str, int]]] = {}
        self._docs: list[dict] = []
        self._sources: list[str] = []
        self._notes: list[str] = []
        self._failures = 0
        self._down: str | None = None

    # -- state ---------------------------------------------------------------

    @property
    def configured(self) -> bool:
        return self._client is not None

    @property
    def down(self) -> str | None:
        with self._lock:
            return self._down

    def describe(self) -> str:
        "Describe loaded manifests and problems for a miss message."
        self.objects()
        with self._lock:
            sources = ", ".join(self._sources) or "none"
            notes = "; ".join(self._notes) or "none"
        return f"manifests: {sources}; problems: {notes}"

    def _mark_down(self, exc: Exception) -> None:
        with self._lock:
            if self._down is None:
                self._down = str(exc)
                logger.warning(
                    "%s: %s is unreachable (%s). For the rest of this process it is "
                    "not asked again; modules come from local tiers or are compiled.",
                    self.label,
                    self.url,
                    exc,
                )

    def transport_failure(self, exc: Exception) -> None:
        """Count a transport failure; past :data:`DOWN_AFTER` the store is down."""
        with self._lock:
            self._failures += 1
            n = self._failures
        if n >= DOWN_AFTER:
            self._mark_down(exc)

    def transport_ok(self) -> None:
        with self._lock:
            self._failures = 0

    # -- manifests -----------------------------------------------------------

    def _read(self, src: str) -> bytes:
        if src.startswith(("https://", "http://")):
            with urllib.request.urlopen(src, timeout=self.timeout) as r:  # noqa: S310
                return r.read()
        if os.path.isfile(src):
            with open(src, "rb") as fh:
                return fh.read()
        return self._client.get(src)

    def _sources_to_load(self) -> list[str]:
        if self.explicit:
            found = list(self.explicit)
        else:
            base = sm.manifest_prefix(self.prefix) + "/"
            if self.directory:
                base += self.directory + "/"
            index_root = f"{sm.manifest_prefix(self.prefix)}/{sm.INDEX_DIR}/"
            found = sorted(
                o.key
                for o in self._client.list(base)
                if o.key.endswith(".json") and not o.key.startswith(index_root)
            )
            found = found[-self.newest :] if self.newest > 0 else found
        return found + self._index_sources()

    def _index_sources(self) -> list[str]:
        "List key-index manifest sources for configured architectures."
        if self.index_newest <= 0 or self._client is None:
            return []
        found: list[str] = []
        for tag in self.index_archs:
            base = sm.index_dir(tag, self.prefix) + "/"
            names = sorted(o.key for o in self._client.list(base) if o.key.endswith(".json"))
            found += names[-self.index_newest :]
        return found

    def objects(self) -> dict[str, tuple[str, int]]:
        """``{object key: (sha256, size)}`` from every trusted manifest; loaded once."""
        with self._lock:
            if self._objects is not None:
                return self._objects
        objects: dict[str, tuple[str, int]] = {}
        vouched: dict[str, list[tuple[str, int]]] = {}
        docs: list[dict] = []
        notes: list[str] = []
        sources: list[str] = []
        if self._client is None:
            notes.append("the store is off")
        elif self.down is not None:
            notes.append(f"the store is unreachable ({self.down})")
        else:
            try:
                sources = self._sources_to_load()
            except Exception as exc:  # noqa: BLE001 -- no manifest is a miss, never an outage
                notes.append(f"could not list manifests ({exc})")
                if isinstance(exc, s3.StoreError) and exc.status is None:
                    self._mark_down(exc)

            def load(src: str):
                try:
                    return src, self._read(src), self._read(src + ".sig"), None
                except Exception as exc:  # noqa: BLE001
                    return src, None, None, exc

            with ThreadPoolExecutor(max_workers=max(1, min(8, len(sources)))) as pool:
                loaded = list(pool.map(load, sources))
            for src, data, sig, exc in loaded:
                if exc is not None:
                    notes.append(f"{src}: unreadable ({exc})")
                    if (isinstance(exc, s3.StoreError) and exc.status is None) or (
                        isinstance(exc, (urllib.error.URLError, OSError))
                        and not isinstance(exc, urllib.error.HTTPError)
                        and src.startswith(("https://", "http://"))
                    ):
                        self._mark_down(exc)
                    continue
                why = sm.verify(data, sig, self.keys)
                doc = None
                if why is None:
                    try:
                        doc = sm.parse_manifest(data, self.prefix)
                    except ValueError as err:
                        why = str(err)
                if why is not None:
                    logger.warning("%s: IGNORING manifest %s: %s", self.label, src, why)
                    notes.append(f"{src}: {why}")
                    continue
                docs.append(doc)
                for obj, meta in doc["objects"].items():
                    objects[obj] = (meta["sha256"], meta["size"])
                    pair = (meta["sha256"], meta["size"])
                    if pair not in vouched.setdefault(obj, []):
                        vouched[obj].append(pair)
                logger.info(
                    "%s: manifest %s (from %s) serves %d objects",
                    self.label,
                    src,
                    doc.get("release"),
                    len(doc["objects"]),
                )
            if not sources and not notes:
                where = sm.manifest_prefix(self.prefix) + "/" + self.directory
                notes.append(f"no manifest under {where.rstrip('/')}/")
        with self._lock:
            if self._objects is None:
                self._objects = objects
                self._vouched = vouched
                self._docs = docs
                self._sources = sources
                self._notes = notes
            return self._objects

    def manifests(self) -> list[dict]:
        "Return the trusted manifest documents loaded by this reader."
        self.objects()
        with self._lock:
            return list(self._docs)

    def lookup(self, obj: str) -> tuple[str, int] | None:
        "Look up an object's hash and size in trusted manifests."
        try:
            return self.objects().get(obj)
        except Exception:  # noqa: BLE001 -- a broken index is a miss
            return None

    # -- objects -------------------------------------------------------------

    def download(self, obj: str, dest: str, sha: str, size: int) -> str | None:
        "Download an object and verify its size and SHA-256; return None on success or a reason on failure."
        if self._client is None:
            return "the store is off"
        if self.down is not None:
            return f"the store is unreachable ({self.down})"
        digest = hashlib.sha256()
        got = 0
        why = None
        # Every (sha256, size) a trusted manifest lists for this object: one signed manifest that names
        # other bytes for it (a publish that recorded a rebuild's hash) never shadows those that vouch
        # for the stored ones. Bytes no signed manifest vouches for are still refused.
        with self._lock:
            vouched = list(self._vouched.get(obj, ()))
        if (sha, size) not in vouched:
            vouched.insert(0, (sha, size))
        cap = max(n for _s, n in vouched)
        try:
            resp = self._client.open(obj)
            with resp, open(dest, "wb") as fh:
                while True:
                    block = resp.read(1 << 20)
                    if not block:
                        break
                    got += len(block)
                    if got > cap:
                        why = f"it is larger than the {cap} bytes any manifest records"
                        break
                    digest.update(block)
                    fh.write(block)
        except s3.StoreError as exc:
            if exc.status is None or exc.status >= 500:
                self.transport_failure(exc)
            why = f"{obj} could not be fetched ({exc})"
        except OSError as exc:
            self.transport_failure(exc)
            why = f"{obj} could not be fetched ({exc})"
        else:
            self.transport_ok()
            if why is None and (digest.hexdigest(), got) not in vouched:
                why = (
                    f"it is {got} bytes hashing to {digest.hexdigest()[:16]}, which no trusted "
                    f"manifest vouches for (they list {', '.join(f'{h[:16]}/{n}' for h, n in vouched)})"
                )
            if why is not None:
                logger.warning(
                    "%s: REFUSING %s: %s. The signed manifest is the authority on "
                    "these bytes; nothing was installed.",
                    self.label,
                    obj,
                    why,
                )
        if why is not None:
            try:
                os.unlink(dest)
            except OSError:
                pass
        return why
