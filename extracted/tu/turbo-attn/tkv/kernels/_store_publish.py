# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Publish kernel-store objects, signed manifests, and prune plans."

from __future__ import annotations

import datetime as dt
import hashlib
import importlib
import importlib.util
import os
import re
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def _sibling(name: str):
    """``_store_s3`` / ``_store_manifest``, without importing the tkv package."""
    if __package__:
        return importlib.import_module(f"{__package__}.{name}")
    alias = f"_tkv_store_{name}"
    if alias in sys.modules:
        return sys.modules[alias]
    spec = importlib.util.spec_from_file_location(alias, Path(__file__).with_name(f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[alias] = mod
    spec.loader.exec_module(mod)
    return mod


s3 = _sibling("_store_s3")
sm = _sibling("_store_manifest")
# tkv.errors.TkvStoreError, also when loaded by path without the tkv package.
TkvStoreError = s3.TkvStoreError


class PublishError(TkvStoreError):
    """A publish that must not proceed: the message says why."""


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def upload(client, obj: str, meta: dict, *, acl: str | None, on_conflict: str = "error"):
    "Upload one object and return its outcome, stored SHA-256, and size."
    info = client.head(obj)
    if info is None:
        body = Path(meta["path"]).read_bytes()
        if client.put(obj, body, metadata={"sha256": meta["sha256"]}, acl=acl):
            return "uploaded", meta["sha256"], meta["size"]
        info = client.head(obj)  # lost a race to another publisher
        if info is None:
            raise PublishError(f"{obj}: the store refused the write and holds no object")
    have = info.metadata.get("sha256")
    if (have is None or have == meta["sha256"]) and info.size == meta["size"]:
        return "present", meta["sha256"], meta["size"]
    if on_conflict == "keep" and have:
        return "kept", have, info.size
    if on_conflict == "same-code" and have:
        try:
            stored = client.get(obj)
        except Exception as exc:
            raise PublishError(f"{obj}: could not re-read the stored object ({exc})") from exc
        new_bytes = Path(meta["path"]).read_bytes()
        stored_code = _fatbin_digest(stored)
        new_code = _fatbin_digest(new_bytes)
        if stored_code is not None and stored_code == new_code:
            return "present", have, info.size
        if stored_code is None or new_code is None:
            raise PublishError(
                f"{obj} exists with sha256 {(have or '?')[:16]} and {info.size} bytes, not "
                f"{meta['sha256'][:16]} and {meta['size']}; the machine code differs too "
                "(or one side carries none), so this is not rebuild wrapper noise — refusing "
                "to publish"
            )
        raise PublishError(
            f"{obj} exists with sha256 {(have or '?')[:16]} and {info.size} bytes, not "
            f"{meta['sha256'][:16]} and {meta['size']}; the machine code differs too, "
            "so this is not rebuild wrapper noise — refusing to publish"
        )
    raise PublishError(
        f"{obj} exists with sha256 {(have or '?')[:16]} and {info.size} bytes, not "
        f"{meta['sha256'][:16]} and {meta['size']}; objects are immutable and the same "
        "key must hold the same bytes"
    )


def _elf_section(data: bytes, section: str) -> bytes | None:
    "Return the named section bytes from an ELF file, or None."
    if data[:5] != b"\x7fELF\x02":
        return None
    (e_shoff,) = struct.unpack_from("<Q", data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 0x3A)

    def hdr(i):
        off = e_shoff + i * e_shentsize
        name, _t, _f, _a, s_off, s_size = struct.unpack_from("<IIQQQQ", data, off)
        return name, s_off, s_size

    try:
        _, stroff, _ = hdr(e_shstrndx)
        for i in range(e_shnum):
            nm, s_off, s_size = hdr(i)
            end = data.index(b"\0", stroff + nm)
            if data[stroff + nm : end].decode() == section:
                return data[s_off : s_off + s_size]
    except (struct.error, ValueError, IndexError, UnicodeDecodeError):
        return None
    return None


#: A bare fatbin (a device-only module) starts with the fatbin magic, 0xBA55ED50 little-endian.
_FATBIN_MAGIC = b"\x50\xed\x55\xba"

#: An anonymous namespace's mangled identifier, after its length prefix. nvcc names it from the
#: compile's absolute source path (``_GLOBAL__N__<path hash>_<len>_<file>_<hash>_<n>``), so two
#: builds of one key from different scratch directories differ in it and in nothing else.
_ANON_NS = re.compile(rb"(\d+)_GLOBAL__N__")


def _mask_anon_namespaces(code: bytes) -> bytes:
    """``code`` with every length-prefixed anonymous-namespace identifier replaced by a fixed
    token of the same length, so layout, offsets and every other byte still compare."""
    out = bytearray(code)
    for m in _ANON_NS.finditer(code):
        start = m.start() + len(m.group(1))
        length = int(m.group(1))
        if length > len(code) - start:
            continue
        out[start : start + length] = b"_GLOBAL__N__" + b"x" * (length - len(b"_GLOBAL__N__"))
    return bytes(out)


#: ``<len>_GLOBAL__N_<rest>`` inside a mangled name: the length covers the identifier.
_ANON_NAME = re.compile(r"(\d+)_GLOBAL__N_")
#: A fatbin entry's kind for an ELF cubin, and its flag for a compressed payload.
_ENTRY_ELF = 2
_ENTRY_COMPRESSED = 0x2000
#: Sections whose bytes are names or point into names: compared through the canonical names.
_NAME_SECTIONS = {".strtab", ".shstrtab", ".symtab"}


def _canonical_name(name: str) -> str:
    """``name`` with each length-prefixed anonymous-namespace identifier replaced by one token.
    nvcc's identifier carries a per-build counter whose digit count varies (``_1883`` vs
    ``_19703``), so its LENGTH differs between two builds of one key."""
    out, pos = [], 0
    for m in _ANON_NAME.finditer(name):
        if m.start() < pos:
            continue
        end = m.start(0) + len(m.group(1)) + int(m.group(1))
        out.append(name[pos : m.start()] + "12_GLOBAL__N_1")
        pos = end
    return "".join(out) + name[pos:]


def _cubin_code(elf: bytes) -> bytes | None:
    """A cubin's code and metadata with every name canonical: each section but the name tables,
    keyed by canonical name, and each symbol with its name, not its string-table offset."""
    try:
        (shoff,) = struct.unpack_from("<Q", elf, 0x28)
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", elf, 0x3A)
        hdrs = [struct.unpack_from("<IIQQQQIIQQ", elf, shoff + i * shentsize) for i in range(shnum)]

        def cstr(table: int, off: int) -> str:
            start = hdrs[table][4] + off
            return elf[start : elf.index(b"\0", start)].decode()

        parts: list[bytes] = []
        for nm, typ, _f, _a, off, size, link, _i, _al, entsize in hdrs:
            name = _canonical_name(cstr(shstrndx, nm))
            body = b"" if typ == 8 else elf[off : off + size]  # SHT_NOBITS holds no bytes
            if name == ".symtab":
                syms = []
                for k in range(0, size, entsize or 24):
                    st_name, rest = struct.unpack_from("<I", body, k)[0], body[k + 4 : k + 24]
                    syms.append(_canonical_name(cstr(link, st_name)).encode() + b"\0" + rest)
                body = b"\0".join(syms)
            elif name in _NAME_SECTIONS:
                continue
            parts.append(name.encode() + b"\0" + struct.pack("<I", typ) + body)
        return b"\0\0".join(sorted(parts))
    except (struct.error, ValueError, IndexError, UnicodeDecodeError):
        return None


def _fatbin_code(fatbin: bytes) -> bytes | None:
    """Every uncompressed ELF entry of the fatbin containers in ``fatbin``, canonical
    (:func:`_cubin_code`); ``None`` when any entry is not one, so the caller falls back."""
    parts, pos = [], 0
    try:
        while pos + 16 <= len(fatbin) and fatbin[pos : pos + 4] == _FATBIN_MAGIC:
            _magic, _ver, header, fat_size = struct.unpack_from("<IHHQ", fatbin, pos)
            entry, end = pos + header, pos + header + fat_size
            while entry < end:
                kind, _u, ehead, size = struct.unpack_from("<HHIQ", fatbin, entry)
                (flags,) = struct.unpack_from("<Q", fatbin, entry + 40)
                payload = fatbin[entry + ehead : entry + ehead + size]
                if kind != _ENTRY_ELF or flags & _ENTRY_COMPRESSED or payload[:4] != b"\x7fELF":
                    return None
                code = _cubin_code(payload)
                if code is None:
                    return None
                parts.append(code)
                entry += ehead + size
            pos = (end + 7) & ~7
    except struct.error:
        return None
    return b"\0\0\0".join(parts) if parts and pos >= len(fatbin.rstrip(b"\0")) else None


def _fatbin_digest(data: bytes) -> str | None:
    """sha256 of the machine code: an ELF's ``.nv_fatbin`` section, or a bare fatbin whole.
    Uncompressed cubins compare section by section under canonical names (:func:`_fatbin_code`),
    so a rebuild whose anonymous-namespace identifier changed length still matches; anything
    else compares as bytes with those identifiers masked (:func:`_mask_anon_namespaces`).
    ``None`` when there is no machine code."""
    section = data if data[:4] == _FATBIN_MAGIC else _elf_section(data, ".nv_fatbin")
    if not section:
        return None
    code = _fatbin_code(section)
    if code is not None:
        return hashlib.sha256(b"cubins\0" + code).hexdigest()
    return hashlib.sha256(_mask_anon_namespaces(section)).hexdigest()


def upload_all(client, objects: dict[str, dict], *, acl, jobs: int = 8, on_conflict="error"):
    """Upload every object; ``(counts, table)`` where ``table`` maps each key
    to the ``{sha256, size}`` the store now holds for it."""
    counts = {"uploaded": 0, "present": 0, "kept": 0}
    table: dict[str, dict] = {}

    def one(item):
        obj, meta = item
        return obj, upload(client, obj, meta, acl=acl, on_conflict=on_conflict)

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        for obj, (outcome, sha, size) in pool.map(one, sorted(objects.items())):
            counts[outcome] += 1
            table[obj] = {"sha256": sha, "size": size}
    return counts, table


def sign_checked(doc: bytes, signing_key: str, keys: dict[str, bytes]) -> bytes:
    """The ``.sig`` for ``doc``; ``PublishError`` unless ``keys`` trust it."""
    if not signing_key.strip():
        raise PublishError("the manifest signing key is unset; refusing to publish")
    sig = sm.sign(doc, signing_key)
    why = sm.verify(doc, sig, keys)
    if why is not None:
        raise PublishError(
            f"the signing key is not one this namespace trusts ({why}); embed its public "
            "half in the namespace's trusted keys first"
        )
    return sig


class ManifestConflict(PublishError):
    """The manifest key already holds a different object set."""


def put_manifest(client, mkey: str, doc: bytes, sig: bytes, *, prefix: str, acl) -> str:
    """Upload a manifest and its signature, never replacing another set.

    Returns ``written`` or ``unchanged`` (the same object set is already there)."""
    if client.head(mkey) is not None:
        old = sm.parse_manifest(client.get(mkey), prefix)
        new = sm.parse_manifest(doc, prefix)
        if old["objects"] != new["objects"]:
            raise ManifestConflict(
                f"{mkey} already exists and lists other objects; manifests are immutable, "
                "so publish this set under another name"
            )
        return "unchanged"
    client.put(mkey, doc, content_type="application/json", acl=acl)
    client.put(mkey + ".sig", sig, content_type="application/json", acl=acl)
    return "written"


def newest_index(client, arch_tag: str, keys: dict[str, bytes], *, prefix: str = sm.PREFIX):
    "Return the newest trusted key index and its objects, if any."
    base = sm.index_dir(arch_tag, prefix) + "/"
    for key in sorted((o.key for o in client.list(base) if o.key.endswith(".json")), reverse=True):
        try:
            doc, sig = client.get(key), client.get(key + ".sig")
        except s3.StoreError:
            continue
        if sm.verify(doc, sig, keys) is None:
            try:
                return key, sm.parse_manifest(doc, prefix)["objects"]
            except ValueError:
                continue
    return None, {}


def publish_index(
    client,
    objects: dict[str, dict],
    *,
    arch_tag: str,
    source: str,
    signing_key: str,
    keys: dict[str, bytes],
    generations: dict[str, dict] | None = None,
    merge_newest: bool = False,
    prefix: str = sm.PREFIX,
    acl=None,
    jobs: int = 8,
    on_conflict: str = "error",
    check_refs: bool = True,
):
    "Publish objects and write a signed key index; return upload counts, index key, and status."
    table = {k: {"sha256": v["sha256"], "size": v["size"]} for k, v in objects.items()}
    if merge_newest:
        _, old = newest_index(client, arch_tag, keys, prefix=prefix)
        table = {**old, **table}
    mkey = sm.index_key(arch_tag, table, prefix)
    doc = sm.build_manifest(source, f"index-{arch_tag}", table, generations, prefix=prefix)
    sig = sign_checked(doc, signing_key, keys)
    local = {k: v for k, v in objects.items() if v.get("path")}
    counts, stored = upload_all(client, local, acl=acl, jobs=jobs, on_conflict=on_conflict)
    by_ref = sorted(set(objects) - set(local)) if check_refs else []
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        absent = [
            o for o, info in zip(by_ref, pool.map(client.head, by_ref), strict=True) if info is None
        ]
    if absent:
        raise PublishError(
            f"{len(absent)} object(s) listed by reference are not in the store, e.g. {absent[0]}"
        )
    if stored != {k: table[k] for k in stored}:
        # on_conflict adopted the stored bytes for some key: index those.
        table.update(stored)
        mkey = sm.index_key(arch_tag, table, prefix)
        doc = sm.build_manifest(source, f"index-{arch_tag}", table, generations, prefix=prefix)
        sig = sign_checked(doc, signing_key, keys)
    suffix = "-" + sm.keyset_digest(table) + ".json"
    base = sm.index_dir(arch_tag, prefix) + "/"
    for o in client.list(base):
        if o.key.endswith(suffix):
            try:
                same = sm.parse_manifest(client.get(o.key), prefix)["objects"] == table
            except (s3.StoreError, ValueError):
                same = False
            if same:
                return counts, o.key, "unchanged"
    return counts, mkey, put_manifest(client, mkey, doc, sig, prefix=prefix, acl=acl)


def plan_prune(
    client,
    keys: dict[str, bytes],
    min_age_days: float,
    *,
    prefix: str = sm.PREFIX,
    keep_newest: int = 0,
    now: dt.datetime | None = None,
):
    """``(delete, kept, manifests, retired)``: objects to delete, how many are
    kept, the manifests read, and the manifest keys to retire (with ``.sig``).
    Raises ``SystemExit`` on any manifest doubt, before anything is deleted."""
    now = now or dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(days=min_age_days)
    mprefix = sm.manifest_prefix(prefix) + "/"
    listed = [o for o in client.list(mprefix) if o.key.endswith(".json")]
    if not listed:
        # No manifest says nothing is referenced, so every object would go: refuse. But a
        # namespace holding nothing at all has nothing to lose, and a prune of it is a no-op
        # (arbi-serve's weekly prune of a namespace never published to was red every week).
        if not any(True for _ in client.list(prefix + "/")):
            print(f"kernel_store: {prefix}/ is empty; nothing to prune")
            return [], 0, [], []
        raise SystemExit(f"kernel_store: no manifests under {mprefix}; refusing to prune")
    retired: list[str] = []
    if keep_newest > 0:
        by_dir: dict[str, list] = {}
        for o in listed:
            by_dir.setdefault(o.key.rsplit("/", 1)[0], []).append(o)
        for group in by_dir.values():
            group.sort(key=lambda o: o.key)
            for o in group[:-keep_newest]:
                if o.last_modified is not None and o.last_modified <= cutoff:
                    retired.append(o.key)
    referenced: set[str] = set()
    for o in listed:
        try:
            doc = client.get(o.key)
            sig = client.get(o.key + ".sig")
        except s3.StoreError as exc:
            raise SystemExit(
                f"kernel_store: {o.key} unreadable ({exc}); refusing to prune"
            ) from None
        why = sm.verify(doc, sig, keys)
        if why is None:
            try:
                parsed = sm.parse_manifest(doc, prefix)
            except ValueError as exc:
                why = str(exc)
        if why is not None:
            raise SystemExit(f"kernel_store: {o.key}: {why}; refusing to prune")
        if o.key not in retired:
            referenced.update(parsed["objects"])
    delete, kept = [], 0
    for o in client.list(prefix + "/"):
        if o.key.startswith(mprefix):
            continue
        if o.key in referenced or o.last_modified is None or o.last_modified > cutoff:
            kept += 1
            continue
        delete.append(o.key)
    return delete, kept, [o.key for o in listed], retired


def apply_prune(client, delete: list[str], retired: list[str], *, dry_run: bool) -> None:
    """Retire manifests first, then delete objects, printing each key."""
    for mkey in retired:
        for k in (mkey, mkey + ".sig"):
            print(("would retire " if dry_run else "retire ") + k)
            if not dry_run:
                client.delete(k)
    for k in delete:
        print(("would delete " if dry_run else "delete ") + k)
        if not dry_run:
            client.delete(k)


def write_client(env=os.environ, *, timeout: float = 120.0):
    """An S3 client with the CI write credentials, or ``None`` and the names
    of what is unset (``TKV_KERNEL_STORE_URL`` and the write key pair)."""
    url = env.get("TKV_KERNEL_STORE_URL", "").strip()
    key = env.get("TKV_KERNEL_STORE_WRITE_KEY", "").strip()
    secret = env.get("TKV_KERNEL_STORE_WRITE_SECRET", "").strip()
    missing = [
        n
        for n, v in (
            ("TKV_KERNEL_STORE_URL", url),
            ("TKV_KERNEL_STORE_WRITE_KEY", key),
            ("TKV_KERNEL_STORE_WRITE_SECRET", secret),
        )
        if not v
    ]
    if missing or url.lower() in ("off", "none", "0"):
        return None, missing or ["TKV_KERNEL_STORE_URL (off)"]
    client = s3.S3Client(
        url,
        creds=s3.Credentials(key, secret),
        region=env.get("TKV_KERNEL_STORE_REGION") or None,
        timeout=timeout,
        retries=3,
    )
    return client, []


def signing_key(env=os.environ) -> str:
    "Return the manifest signing key, or an empty string."
    return env.get("TKV_KERNEL_MANIFEST_SIGNING_KEY", "").strip()


def acl(env=os.environ) -> str | None:
    "Return the configured upload ACL, or None for the bucket default."
    return env.get("TKV_KERNEL_STORE_ACL", "public-read") or None
