"""The keys ``lazaret init`` makes, so a first run can be promoted.

Two secrets: the run state key, which goes in the env file, and the key that signs
promoted models. The signing key is kept in the user's home folder, not beside the
config, so it is not committed with it and every project signs as the same signer. A key
that is already there is used as it is, never overwritten.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import dotenv_values

from lazaret_ml.runs import STATE_KEY_NAME

SIGNING_KEY = Path(".lazaret") / "signing.pem"
ENV_HEADER = """\
# Secrets for Lazaret. Keep this file out of git.
# HF_TOKEN=               for gated or private models
# REVIEW_MODEL_API_KEY=   for the review of a model's Python code
# DIGITALOCEAN_TOKEN=     for a rented sandbox or GPU machine
"""


def _write_new(path: Path, data: bytes, mode: int) -> None:
    """Write a file that must not exist. ``mode`` applies from the start, so a private key
    is never readable by others, even for a moment."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), mode)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


def add_state_key(env_file: Path) -> bool:
    """Put a new state key in ``env_file``. False if there already is one, there or in the
    environment. The rest of an existing file is kept."""
    if os.environ.get(STATE_KEY_NAME):
        return False
    line = f"{STATE_KEY_NAME}={secrets.token_hex(32)}\n"
    try:
        _write_new(env_file, (ENV_HEADER + line).encode(), 0o600)
        return True
    except FileExistsError:
        pass
    if dotenv_values(env_file).get(STATE_KEY_NAME):
        return False
    # An empty line for the key, as in .env.example, can stay: the last one counts.
    before = env_file.read_bytes()
    with env_file.open("ab") as handle:
        handle.write((b"" if before.endswith(b"\n") or not before else b"\n") + line.encode())
    return True


def make_signing_key() -> tuple[Path, bool]:
    """The signing key's path, and whether it is new. The public key goes beside a new one."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    path = Path.home() / SIGNING_KEY
    if path.is_file():
        return path, False
    path.parent.mkdir(mode=0o700, exist_ok=True)
    key = ec.generate_private_key(ec.SECP256R1())
    private = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    _write_new(path, private, 0o600)
    public_key(path).write_bytes(public)
    return path, True


def public_key(path: Path) -> Path:
    return path.with_name("signing.pub.pem")
