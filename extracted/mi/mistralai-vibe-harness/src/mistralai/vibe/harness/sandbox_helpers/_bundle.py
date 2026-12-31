"""Build, verify, and encode the trusted sandbox-helper source bundle."""

import base64
import hashlib
import json
import re
import zlib
from collections.abc import Mapping
from pathlib import Path

_PACKAGE_PATH = "mistralai/vibe/harness/sandbox_helpers"
_DIGEST_SOURCE_PATH = f"{_PACKAGE_PATH}/__init__.py"
_SYNTHETIC_PACKAGE_PATHS = (
    "mistralai/__init__.py",
    "mistralai/vibe/__init__.py",
    "mistralai/vibe/harness/__init__.py",
    "mistralai/vibe/harness/runtime/__init__.py",
)
_BUNDLED_SOURCE_PATHS = (
    _DIGEST_SOURCE_PATH,
    f"{_PACKAGE_PATH}/__main__.py",
    f"{_PACKAGE_PATH}/_bundle.py",
    f"{_PACKAGE_PATH}/command_guard.py",
    f"{_PACKAGE_PATH}/filesystem.py",
    f"{_PACKAGE_PATH}/images.py",
    f"{_PACKAGE_PATH}/installed.py",
    f"{_PACKAGE_PATH}/line_endings.py",
    f"{_PACKAGE_PATH}/partial_result_frames.py",
    f"{_PACKAGE_PATH}/results.py",
    f"{_PACKAGE_PATH}/workspace.py",
    f"{_PACKAGE_PATH}/path_policy.py",
    f"{_PACKAGE_PATH}/process_tree.py",
    f"{_PACKAGE_PATH}/running_calls.py",
    f"{_PACKAGE_PATH}/shell.py",
    f"{_PACKAGE_PATH}/state_root.py",
    f"{_PACKAGE_PATH}/text_encodings.py",
    f"{_PACKAGE_PATH}/processes/__init__.py",
    f"{_PACKAGE_PATH}/processes/backend.py",
    f"{_PACKAGE_PATH}/processes/client.py",
    f"{_PACKAGE_PATH}/processes/posix.py",
    f"{_PACKAGE_PATH}/processes/protocol.py",
    f"{_PACKAGE_PATH}/processes/server.py",
    f"{_PACKAGE_PATH}/processes/store.py",
    f"{_PACKAGE_PATH}/processes/windows.py",
)
_DIGEST_ASSIGNMENT = re.compile(
    rb"""^BUNDLE_DIGEST\s*=\s*(['"])[^'"\r\n]*\1$""",
    re.MULTILINE,
)
_NORMALIZED_DIGEST_ASSIGNMENT = b'BUNDLE_DIGEST = ""'


def source_bundle() -> dict[str, bytes]:
    """Return the minimal importable source bundle for sandbox injection."""
    package_directory = Path(__file__).parent
    sources = {
        relative_path: (
            package_directory / relative_path.removeprefix(f"{_PACKAGE_PATH}/")
        ).read_bytes()
        for relative_path in _BUNDLED_SOURCE_PATHS
    }
    return _build_bundle(sources)


def compute_bundle_digest(bundle: Mapping[str, bytes] | None = None) -> str:
    """Hash normalized helper sources while excluding the declared digest value."""
    sources = source_bundle() if bundle is None else _normalize_sources(bundle)
    sources[_DIGEST_SOURCE_PATH] = _normalize_digest_declaration(sources[_DIGEST_SOURCE_PATH])

    digest = hashlib.sha256()
    for relative_path in sorted(sources):
        digest.update(relative_path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sources[relative_path])
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def encode_source_archive(bundle: Mapping[str, bytes]) -> str:
    """Encode helper sources, by their path under the package root, to install in a sandbox."""
    sources = {relative_path: content.decode("utf-8") for relative_path, content in bundle.items()}
    return base64.urlsafe_b64encode(
        zlib.compress(
            json.dumps(sources, ensure_ascii=True, separators=(",", ":")).encode(),
            level=9,
        )
    ).decode("ascii")


def build_digest_update(files: Mapping[str, bytes]) -> tuple[str, bytes] | None:
    """Return the digest declaration update for a wheel's packaged helper sources."""
    if _DIGEST_SOURCE_PATH not in files:
        return None

    bundle = _build_bundle(files)
    digest = compute_bundle_digest(bundle)
    normalized_source = _normalize_digest_declaration(files[_DIGEST_SOURCE_PATH])
    assignment = f'BUNDLE_DIGEST = "{digest}"'.encode()
    stamped_source = normalized_source.replace(
        _NORMALIZED_DIGEST_ASSIGNMENT,
        assignment,
        1,
    )
    return _DIGEST_SOURCE_PATH, stamped_source


def _build_bundle(sources: Mapping[str, bytes]) -> dict[str, bytes]:
    missing_paths = [path for path in _BUNDLED_SOURCE_PATHS if path not in sources]
    if missing_paths:
        missing = ", ".join(missing_paths)
        raise ValueError(f"sandbox helper bundle is missing source files: {missing}")

    bundle: dict[str, bytes] = dict.fromkeys(_SYNTHETIC_PACKAGE_PATHS, b"")
    bundle.update({path: sources[path] for path in _BUNDLED_SOURCE_PATHS})
    return _normalize_sources(bundle)


def _normalize_sources(sources: Mapping[str, bytes]) -> dict[str, bytes]:
    return {path: content.replace(b"\r\n", b"\n") for path, content in sources.items()}


def _normalize_digest_declaration(source: bytes) -> bytes:
    normalized_source, declarations = _DIGEST_ASSIGNMENT.subn(
        _NORMALIZED_DIGEST_ASSIGNMENT,
        source,
    )
    if declarations != 1:
        raise ValueError("sandbox helper source has no unique BUNDLE_DIGEST declaration")
    return normalized_source
