# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Object keys, manifests, and signing utilities for the kernel store."

from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import json
import re

PREFIX = "tkv/v1"
MANIFEST_PREFIX = f"{PREFIX}/manifests"
SCHEMA = "tkv-kernel-store-manifest/1"

#: ed25519 public keys trusted to sign release manifests, by key id
#: (:func:`key_id`), as base64 of the 32 raw bytes. Rotation adds a key here
#: one release before the CI secret changes.
TRUSTED_KEYS: dict[str, str] = {
    # The CI signing key: secrets.TKV_KERNEL_MANIFEST_SIGNING_KEY.
    "5c244d6657b77f04": "THREd9Zy3RH1bz8VgBNsajTg/wh4/9gehPM4arBnuR0=",
}

#: Trusted keys per namespace prefix. A namespace that is not listed has no
#: embedded key here: its project passes its own (``embedded=``), so its key
#: ships and rotates with that project rather than with this wheel.
NAMESPACE_KEYS: dict[str, dict[str, str]] = {PREFIX: TRUSTED_KEYS}

_NAMESPACE_RE = re.compile(r"^[a-z][a-z0-9-]*/v[0-9]+$")
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_+=-][A-Za-z0-9._+=-]*$")

_OBJECT_RE = re.compile(
    r"^tkv/v1/(?P<gen>[^/]+)/(?P<arch>[^/]+)/(?P<name>.+)-(?P<key>[0-9a-f]{16})\.(?P<ext>[a-z]+)$"
)


def object_key(generation: str, arch_tag: str, module_name: str, key: str, ext: str) -> str:
    return f"{PREFIX}/{generation}/{arch_tag}/{module_name}-{key}.{ext.lstrip('.')}"


def parse_object_key(obj: str) -> dict[str, str] | None:
    """The parts of an object key, or ``None`` when it is not one."""
    m = _OBJECT_RE.match(obj)
    return m.groupdict() if m else None


def check_prefix(prefix: str) -> str:
    "Validate a store namespace prefix, raising ValueError if invalid."
    if not _NAMESPACE_RE.match(prefix or ""):
        raise ValueError(f"not a store namespace: {prefix!r} (want <project>/v<N>)")
    return prefix


def manifest_prefix(prefix: str = PREFIX) -> str:
    return f"{check_prefix(prefix)}/manifests"


def is_object_key(obj: str, prefix: str = PREFIX) -> bool:
    "Check whether an object key belongs to a namespace."
    if prefix == PREFIX:
        return parse_object_key(obj) is not None
    check_prefix(prefix)
    if not isinstance(obj, str) or not obj.startswith(prefix + "/"):
        return False
    segments = obj[len(prefix) + 1 :].split("/")
    if len(segments) < 2 or segments[0] == "manifests":
        return False
    return all(_SEGMENT_RE.match(seg) for seg in segments)


def manifest_key(release: str, name: str, prefix: str = PREFIX) -> str:
    return f"{manifest_prefix(prefix)}/{release}/{name}.json"


#: The directory under ``<prefix>/manifests`` that holds the key indexes.
INDEX_DIR = "index"


def keyset_digest(objects) -> str:
    "Return a digest identifying a set of object keys."
    blob = "\n".join(sorted(objects)).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


def index_dir(arch_tag: str, prefix: str = PREFIX) -> str:
    """``<prefix>/manifests/index/<arch tag>``: the key indexes of one device arch."""
    if parse_arch_tag(arch_tag) is None or arch_tag == "noarch":
        raise ValueError(f"not a device arch tag: {arch_tag!r}")
    return f"{manifest_prefix(prefix)}/{INDEX_DIR}/{arch_tag}"


def index_key(arch_tag: str, objects, prefix: str = PREFIX, now=None) -> str:
    "Return the key index path for an object set and architecture."
    when = now or _dt.datetime.now(_dt.timezone.utc)
    stamp = when.strftime("%Y%m%dT%H%M%SZ")
    return f"{index_dir(arch_tag, prefix)}/{stamp}-{keyset_digest(objects)}.json"


def device_arch_tags(archs) -> list[str]:
    """The index arch tags a process on ``archs`` reads: each arch's own, plus
    the arch whose plain cubins it runs (:data:`RUNS_PLAIN_CUBINS_OF`)."""
    tags: list[str] = []
    for a in archs:
        for x in (int(a), RUNS_PLAIN_CUBINS_OF.get(int(a))):
            if x is not None and f"sm{x}" not in tags:
                tags.append(f"sm{x}")
    return tags


def parse_arch_tag(tag: str) -> frozenset[int] | None:
    """The archs an arch tag (``sm89``, ``sm86_89``, ``noarch``) covers."""
    if tag == "noarch":
        return frozenset()
    if not tag.startswith("sm"):
        return None
    try:
        return frozenset(int(a) for a in tag[2:].split("_"))
    except ValueError:
        return None


#: A device arch -> the arch whose PLAIN cubins it runs with the same feature
#: set, so a build for the latter serves it. CUDA runs an ``sm_X.y`` cubin on
#: any ``X.z >= y``, but across e.g. 8.6 -> 8.9 a build compiles the newer
#: arch's ``__CUDA_ARCH__`` paths (fp8) to nothing, so the rule is opted into
#: per pair rather than applied by major. GB10 (12.1) and consumer Blackwell
#: (12.0) share one ISA; tkv emits no arch-specific (``sm_120a``) cubin, so
#: every ``sm120`` build is a plain one.
RUNS_PLAIN_CUBINS_OF: dict[int, int] = {121: 120}


def arch_set_covers(have, want) -> bool:
    """Whether a build for the archs ``have`` runs on every arch in ``want``."""
    have = set(have)
    return all(w in have or RUNS_PLAIN_CUBINS_OF.get(w) in have for w in want)


def coverage_rank(have, want) -> tuple[int, int]:
    "Rank builds that cover the requested architectures."
    return (0 if set(want) <= set(have) else 1, len(have))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def key_id(public_raw: bytes) -> str:
    return hashlib.sha256(public_raw).hexdigest()[:16]


def build_manifest(
    release: str,
    name: str,
    objects: dict[str, dict],
    generations: dict[str, dict] | None = None,
    created: str | None = None,
    prefix: str = PREFIX,
    provenance: dict[str, str] | None = None,
) -> bytes:
    "Serialize a manifest as deterministic JSON bytes."
    for obj, meta in objects.items():
        if not is_object_key(obj, prefix):
            raise ValueError(f"not an object key of {prefix}: {obj}")
        if not re.fullmatch(r"[0-9a-f]{64}", str(meta.get("sha256", ""))):
            raise ValueError(f"{obj}: sha256 must be 64 hex digits")
        if not isinstance(meta.get("size"), int) or meta["size"] < 0:
            raise ValueError(f"{obj}: size must be a non-negative int")
    doc = {
        "schema": SCHEMA,
        "release": release,
        "name": name,
        "created": created or _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "generations": generations or {},
        "objects": {k: {"sha256": v["sha256"], "size": v["size"]} for k, v in objects.items()},
    }
    if provenance:
        doc["provenance"] = {str(k): str(v) for k, v in provenance.items()}
    return (json.dumps(doc, sort_keys=True, indent=1) + "\n").encode()


def parse_manifest(data: bytes, prefix: str = PREFIX) -> dict:
    "Parse and validate a manifest document; raise ValueError if invalid."
    try:
        doc = json.loads(data)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError(f"not JSON ({exc})") from None
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise ValueError(f"schema is not {SCHEMA}")
    objects = doc.get("objects")
    if not isinstance(objects, dict):
        raise ValueError("no objects table")
    for obj, meta in objects.items():
        if not is_object_key(obj, prefix) or not isinstance(meta, dict):
            raise ValueError(f"bad object entry {obj!r} (not an object of {prefix})")
        if not re.fullmatch(r"[0-9a-f]{64}", str(meta.get("sha256", ""))):
            raise ValueError(f"{obj}: bad sha256")
        if not isinstance(meta.get("size"), int):
            raise ValueError(f"{obj}: bad size")
    return doc


def _ed25519():
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric import ed25519
    except ImportError as exc:  # pragma: no cover -- depends on the install
        raise RuntimeError(
            "the kernel store verifies signed manifests with ed25519 from the "
            "'cryptography' package; install turbo-attn[store]"
        ) from exc
    return ed25519, InvalidSignature


def generate_keypair() -> tuple[str, str]:
    "Generate a key pair encoded as base64 strings."
    ed25519, _ = _ed25519()
    from cryptography.hazmat.primitives import serialization as ser

    priv = ed25519.Ed25519PrivateKey.generate()
    raw_priv = priv.private_bytes(ser.Encoding.Raw, ser.PrivateFormat.Raw, ser.NoEncryption())
    raw_pub = priv.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
    return base64.b64encode(raw_priv).decode(), base64.b64encode(raw_pub).decode()


def sign(manifest: bytes, private_b64: str) -> bytes:
    """The detached ``.sig`` document for ``manifest``."""
    ed25519, _ = _ed25519()
    from cryptography.hazmat.primitives import serialization as ser

    priv = ed25519.Ed25519PrivateKey.from_private_bytes(base64.b64decode(private_b64.strip()))
    raw_pub = priv.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
    sig = priv.sign(manifest)
    doc = {"alg": "ed25519", "key_id": key_id(raw_pub), "sig": base64.b64encode(sig).decode()}
    return (json.dumps(doc, sort_keys=True) + "\n").encode()


def trusted_keys(
    extra: str = "", prefix: str = PREFIX, embedded: dict[str, str] | None = None
) -> dict[str, bytes]:
    """The keys trusted for namespace ``prefix``: its embedded keys
    (``embedded``, else :data:`NAMESPACE_KEYS`), plus ``extra``
    (comma-separated base64 public keys, the operator's own trust decision)."""
    if embedded is None:
        embedded = NAMESPACE_KEYS.get(prefix, {})
    keys: dict[str, bytes] = {}
    for b64 in [*embedded.values(), *(p for p in extra.split(",") if p.strip())]:
        try:
            raw = base64.b64decode(b64.strip(), validate=True)
        except ValueError:
            continue
        if len(raw) == 32:
            keys[key_id(raw)] = raw
    return keys


def verify(manifest: bytes, sig_doc: bytes, keys: dict[str, bytes]) -> str | None:
    """``None`` when ``sig_doc`` is a valid signature of ``manifest`` by one of
    ``keys``, else why not."""
    if not keys:
        return (
            "no trusted manifest signing key: none is embedded for this namespace "
            "(TRUSTED_KEYS of the project that reads it) and TKV_KERNEL_STORE_PUBKEY is unset"
        )
    try:
        sig = json.loads(sig_doc)
        if sig.get("alg") != "ed25519":
            return f"unsupported signature algorithm {sig.get('alg')!r}"
        kid = str(sig.get("key_id", ""))
        raw_sig = base64.b64decode(str(sig.get("sig", "")), validate=True)
    except (ValueError, AttributeError) as exc:
        return f"malformed signature file ({exc})"
    pub = keys.get(kid)
    if pub is None:
        return f"signed by key {kid}, which is not trusted here"
    ed25519, InvalidSignature = _ed25519()
    try:
        ed25519.Ed25519PublicKey.from_public_bytes(pub).verify(raw_sig, manifest)
    except InvalidSignature:
        return f"the signature by key {kid} does not verify (the manifest was altered)"
    return None
