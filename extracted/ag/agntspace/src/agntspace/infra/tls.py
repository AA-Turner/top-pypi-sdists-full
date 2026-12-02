"""Local HTTPS for the Outlook add-in.

**Why this module has to exist.** Microsoft: *"Outlook add-ins require all
content to be delivered by SSL. Developers must specify in the
``<SourceLocation>`` element of the add-in manifest a URL that uses HTTPS."*
AgntSpace serves plain HTTP on 127.0.0.1:8000, so without a TLS listener there
is no way to install an Outlook add-in against a local server at all.

**Why the whole app rather than just the static files.** A task pane served over
HTTPS that POSTs to ``http://127.0.0.1:8000`` is mixed content. Chromium exempts
loopback as "potentially trustworthy" and lets it through; WebKit does not — so
that shape works in new Outlook / Outlook on the web and silently fails in
Outlook for Mac. Serving the API on the same HTTPS origin sidesteps the question
entirely, and has the second benefit of keeping the POST same-origin, which is
what lets it past ``OriginGuard`` without widening any CSRF gate.

**Trust model, stated plainly.** This generates a private CA and installs it
into the CURRENT USER's trust store (no elevation on Windows or macOS), then
issues a leaf for localhost from it. That is a real capability being added to
the user's machine and it is not done silently or automatically: the cert is
generated on demand, the trust step is a separate explicit command, and
``describe_trust_step`` returns the exact command so the user can read it before
running it. This is the same mechanism Microsoft's own
``office-addin-dev-certs`` and mkcert use, for the same reason.

The CA private key never leaves ``~/.agntspace/tls/`` and is written 0600.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import ipaddress
import logging
import os
import platform
import re
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = [
    "DEFAULT_HTTPS_PORT",
    "TlsPaths",
    "certificate_info",
    "describe_trust_step",
    "ensure_certificate",
    "fingerprint_sha256",
    "https_url_for",
    "install_trust",
    "is_trusted",
    "leaf_names",
    "tls_paths",
    "validate_names",
]

DEFAULT_HTTPS_PORT = 8443

# 397 days is the maximum lifetime browsers accept for a publicly-trusted leaf
# (CA/Browser Forum ballot SC-42). Nothing enforces it for a privately-trusted
# cert, but matching it means the add-in never outlives what a browser would
# accept if the same cert were ever reused, and it forces a periodic refresh
# rather than a decade-long key sitting on disk.
_LEAF_DAYS = 397
_CA_DAYS = 3650

_HOSTNAMES = ("localhost",)
_IP_ADDRESSES = ("127.0.0.1", "::1")
_LOOPBACK_NAMES = frozenset(_HOSTNAMES) | frozenset(_IP_ADDRESSES)

# RFC 1123 hostname label: 1-63 chars of [a-z0-9-], no leading/trailing hyphen.
# arch:deterministic — a syntax rule from the RFC, not a content judgment.
_LABEL_RE = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


def validate_names(names: Sequence[str] | None) -> list[str]:
    """Normalize the extra names a certificate should carry (D8.1): lowercase,
    trimmed, de-duplicated, in the order given; loopback names are implicit
    and dropped. Every name must be an RFC 1123 hostname or an IP literal.
    A wildcard is refused — the CA is private and a wildcard leaf is a broader
    key than the node needs. Raises ``ValueError`` naming the bad entry."""
    out: list[str] = []
    for raw_name in names or ():
        name = str(raw_name or "").strip().lower().rstrip(".")
        if not name or name in _LOOPBACK_NAMES or name in out:
            continue
        if "*" in name:
            raise ValueError(f"'{name}': a wildcard name is not allowed — list each name the node is reached by")
        try:
            ipaddress.ip_address(name)
            out.append(name)
            continue
        except ValueError:
            pass
        if len(name) > 253 or not all(_LABEL_RE.match(label) for label in name.split(".")):
            raise ValueError(f"'{name}' is not a valid hostname or IP address (letters, digits, hyphens and dots only)")
        out.append(name)
    return out


def _is_ip(name: str) -> bool:
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return False


def https_url_for(names: Sequence[str] | None, port: int) -> str:
    """The address to give people: the first hostname, else the first IP
    (IPv6 bracketed), else empty — never a guess."""
    clean = validate_names(names)
    if not clean:
        return ""
    host = next((n for n in clean if not _is_ip(n)), clean[0])
    if ":" in host and _is_ip(host):
        host = f"[{host}]"
    return f"https://{host}:{int(port)}"


def fingerprint_sha256(pem: bytes) -> str:
    """``AB:CD:…`` over the DER encoding — the value every OS trust dialog shows."""
    cert = x509.load_pem_x509_certificate(pem)
    digest = hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest().upper()
    return ":".join(digest[i : i + 2] for i in range(0, len(digest), 2))


@dataclass(frozen=True)
class TlsPaths:
    root: Path
    ca_cert: Path
    ca_key: Path
    cert: Path
    key: Path


def tls_paths(app_dir: Path | None = None) -> TlsPaths:
    """Where the local CA + leaf live. Under the fixed app dir, never the vault:
    a certificate is machine state, not user data, and must not travel when a
    vault folder is copied to another machine."""
    from agntspace.infra.config import app_home

    root = (app_dir or app_home()) / "tls"
    return TlsPaths(
        root=root,
        ca_cert=root / "agntspace-local-ca.crt",
        ca_key=root / "agntspace-local-ca.key",
        cert=root / "localhost.crt",
        key=root / "localhost.key",
    )


def _write_private(path: Path, data: bytes) -> None:
    """Write a private key owner-readable only.

    ``chmod`` is a no-op on Windows for ACL purposes, so the mode is set where
    it means something and the file simply inherits the (already user-scoped)
    ``~/.agntspace`` ACL elsewhere. Same posture as the credential store.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.UTC)


def _generate_ca(paths: TlsPaths) -> tuple[x509.Certificate, rsa.RSAPrivateKey]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "AgntSpace Local CA"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "AgntSpace"),
    ])
    now = _now()
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - _dt.timedelta(minutes=5))  # clock-skew slack
        .not_valid_after(now + _dt.timedelta(days=_CA_DAYS))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, key_cert_sign=True, crl_sign=True,
                content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        # RFC 5280 §4.2.1.2: a CA certificate carries a Subject Key Identifier.
        # Python 3.13+ verifies with VERIFY_X509_STRICT and refuses a chain
        # through a CA without one (measured 2026-11-21 on 3.14 / OpenSSL 3.0).
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )

    _write_private(
        paths.ca_key,
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ),
    )
    paths.ca_cert.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert, key


def _load_ca(paths: TlsPaths) -> tuple[x509.Certificate, rsa.RSAPrivateKey] | None:
    if not (paths.ca_cert.is_file() and paths.ca_key.is_file()):
        return None
    try:
        cert = x509.load_pem_x509_certificate(paths.ca_cert.read_bytes())
        key = serialization.load_pem_private_key(paths.ca_key.read_bytes(), password=None)
    except Exception:
        log.warning("tls: existing local CA is unreadable; regenerating", exc_info=True)
        return None
    if cert.not_valid_after_utc <= _now():
        log.info("tls: local CA expired; regenerating")
        return None
    return cert, key  # type: ignore[return-value]


def _generate_leaf(paths: TlsPaths, ca_cert: x509.Certificate, ca_key: rsa.RSAPrivateKey, names: Sequence[str] = ()) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = _now()

    # SAN carries the identity; CN has been ignored by every modern TLS client
    # since RFC 2818 was superseded. Both are set anyway — CN because some
    # older tooling still displays it.
    san = [x509.DNSName(h) for h in _HOSTNAMES]
    san += [x509.IPAddress(ipaddress.ip_address(a)) for a in _IP_ADDRESSES]
    # D8.1: the configured remote names ride on the same leaf, after the loopback set.
    for extra in validate_names(names):
        san.append(x509.IPAddress(ipaddress.ip_address(extra)) if _is_ip(extra) else x509.DNSName(extra))

    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - _dt.timedelta(minutes=5))
        .not_valid_after(now + _dt.timedelta(days=_LEAF_DAYS))
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([x509.ObjectIdentifier("1.3.6.1.5.5.7.3.1")]),  # serverAuth
            critical=False,
        )
        # RFC 5280 §4.2.1.1: the Authority Key Identifier names the key that
        # signed this leaf; Python 3.13+ refuses a leaf without one. Derived
        # from the CA's public key, so it matches a CA issued before the CA
        # itself carried a Subject Key Identifier.
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    _write_private(
        paths.key,
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ),
    )
    paths.cert.write_bytes(cert.public_bytes(serialization.Encoding.PEM))


def leaf_names(paths: TlsPaths) -> frozenset[str] | None:
    """Every name on the leaf currently on disk (lowercase), or ``None`` when
    there is no readable leaf. Loopback names included."""
    if not paths.cert.is_file():
        return None
    try:
        cert = x509.load_pem_x509_certificate(paths.cert.read_bytes())
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except Exception:
        return None
    out: set[str] = set()
    for dns in san.get_values_for_type(x509.DNSName):
        out.add(str(dns).lower())
    for ip in san.get_values_for_type(x509.IPAddress):
        out.add(str(ip).lower())
    return frozenset(out)


def _leaf_is_valid(paths: TlsPaths, names: Sequence[str] | None = None) -> bool:
    if not (paths.cert.is_file() and paths.key.is_file()):
        return False
    try:
        cert = x509.load_pem_x509_certificate(paths.cert.read_bytes())
    except Exception:
        return False
    if names is not None:
        # The wanted SAN set must match exactly — a name added OR removed
        # re-issues; order and case never do (compared as sets).
        wanted = _LOOPBACK_NAMES | set(validate_names(names))
        if leaf_names(paths) != wanted:
            return False
    # A leaf issued before 2026-11-21 has no Authority Key Identifier, which
    # Python 3.13+ clients refuse. Re-issue it; the leaf is never pinned (the
    # CA is), so this changes nothing a paired device compares.
    try:
        cert.extensions.get_extension_for_class(x509.AuthorityKeyIdentifier)
    except x509.ExtensionNotFound:
        return False
    # Renew a month early rather than on the day: a cert that expires while the
    # user is mid-week produces an add-in that silently stops loading.
    return cert.not_valid_after_utc > _now() + _dt.timedelta(days=30)


def ensure_certificate(app_dir: Path | None = None, names: Sequence[str] | None = None) -> TlsPaths:
    """Generate the local CA + leaf if missing or near expiry.

    ``names`` (D8.1) is the set of EXTRA names the leaf must carry: an explicit
    list (empty = loopback only) re-issues whenever the leaf's names differ;
    ``None`` means "do not care about names" — only expiry is checked and a
    leaf carrying remote names is left alone (the add-in's trust command must
    never clobber the remote certificate).

    Idempotent and cheap after the first call — the common path is two
    ``is_file()`` checks and one certificate parse.
    """
    paths = tls_paths(app_dir)
    paths.root.mkdir(parents=True, exist_ok=True)

    loaded = _load_ca(paths)
    if loaded is None:
        log.info("tls: generating local CA at %s", paths.ca_cert)
        ca_cert, ca_key = _generate_ca(paths)
        # A new CA invalidates any existing leaf — it was signed by the old one.
        for stale in (paths.cert, paths.key):
            stale.unlink(missing_ok=True)
    else:
        ca_cert, ca_key = loaded

    if not _leaf_is_valid(paths, names):
        wanted = validate_names(names) if names is not None else []
        log.info("tls: issuing certificate at %s for %s", paths.cert, ", ".join(sorted(_LOOPBACK_NAMES | set(wanted))))
        keep = wanted if names is not None else sorted((leaf_names(paths) or frozenset()) - _LOOPBACK_NAMES)
        _generate_leaf(paths, ca_cert, ca_key, keep)

    return paths


def certificate_info(app_dir: Path | None = None) -> dict:
    """What the status surfaces show (route, Settings block, CLI): the names
    on the leaf, its expiry, and the CA's fingerprint — the value a person
    compares before trusting it on another machine (D8.5). Never raises;
    ``issued`` is False when there is no readable leaf."""
    paths = tls_paths(app_dir)
    info: dict = {
        "issued": False, "names": [], "all_names": [], "not_valid_after": None,
        "cert_path": str(paths.cert), "ca_path": str(paths.ca_cert), "ca_fingerprint_sha256": "",
    }
    try:
        if paths.ca_cert.is_file():
            info["ca_fingerprint_sha256"] = fingerprint_sha256(paths.ca_cert.read_bytes())
        found = leaf_names(paths)
        if found is None:
            return info
        cert = x509.load_pem_x509_certificate(paths.cert.read_bytes())
        info.update({
            "issued": True,
            "names": sorted(found - _LOOPBACK_NAMES),
            "all_names": sorted(found),
            "not_valid_after": cert.not_valid_after_utc.isoformat(),
        })
    except Exception:  # noqa: BLE001
        log.debug("tls: certificate_info could not read the leaf", exc_info=True)
    return info


# ── trust store ────────────────────────────────────────────────────────────


def describe_trust_step(app_dir: Path | None = None) -> str:
    """The exact command that would be run to trust the CA, as a string.

    Returned rather than executed so a user can read what is about to touch
    their trust store before agreeing to it. Adding a CA is the single most
    security-relevant thing this feature does; it does not happen behind a
    progress bar.
    """
    paths = tls_paths(app_dir)
    system = platform.system()
    if system == "Windows":
        return f'certutil -user -addstore Root "{paths.ca_cert}"'
    if system == "Darwin":
        return (
            "security add-trusted-cert -d -r trustRoot "
            f'-k ~/Library/Keychains/login.keychain-db "{paths.ca_cert}"'
        )
    return (
        f'sudo cp "{paths.ca_cert}" /usr/local/share/ca-certificates/agntspace-local-ca.crt '
        "&& sudo update-ca-certificates"
    )


def is_trusted(app_dir: Path | None = None) -> bool | None:
    """Whether the local CA appears in the user's trust store.

    Returns ``None`` when it cannot be determined rather than guessing — an
    unknown answer displayed as "not trusted" sends users to re-run a command
    that already worked, and displayed as "trusted" hides the reason their
    add-in will not load. Only Windows and macOS are probed; on Linux the
    mechanism varies per distribution and by browser NSS store, so the honest
    answer there is "unknown".
    """
    paths = tls_paths(app_dir)
    if not paths.ca_cert.is_file():
        return False

    system = platform.system()
    try:
        if system == "Windows":
            exe = shutil.which("certutil")
            if not exe:
                return None
            proc = subprocess.run(  # noqa: S603
                [exe, "-user", "-verifystore", "Root", "AgntSpace Local CA"],
                capture_output=True, text=True, timeout=20, **no_window_kwargs(),
            )
            return proc.returncode == 0 and "AgntSpace Local CA" in (proc.stdout or "")
        if system == "Darwin":
            exe = shutil.which("security")
            if not exe:
                return None
            proc = subprocess.run(  # noqa: S603
                [exe, "find-certificate", "-c", "AgntSpace Local CA"],
                capture_output=True, text=True, timeout=20, **no_window_kwargs(),
            )
            return proc.returncode == 0
    except (subprocess.SubprocessError, OSError):
        return None
    return None


def install_trust(app_dir: Path | None = None) -> tuple[bool, str]:
    """Install the local CA into the CURRENT USER's trust store.

    Returns ``(ok, message)``; the message is user-facing prose, not a status
    code. Never raises — a failure here is a normal, recoverable situation
    (a locked-down machine, a managed device policy) and the caller needs to
    tell the user what to do next, which is to run the command from
    ``describe_trust_step`` themselves.

    Current-user scope on purpose: it needs no elevation on Windows or macOS,
    and it limits the blast radius of the CA to the account that asked for it.
    """
    paths = ensure_certificate(app_dir)
    system = platform.system()
    manual = describe_trust_step(app_dir)

    if system == "Windows":
        exe = shutil.which("certutil")
        if not exe:
            return False, f"certutil was not found on PATH. Run this yourself:\n  {manual}"
        cmd = [exe, "-user", "-addstore", "Root", str(paths.ca_cert)]
    elif system == "Darwin":
        exe = shutil.which("security")
        if not exe:
            return False, f"`security` was not found on PATH. Run this yourself:\n  {manual}"
        cmd = [
            exe, "add-trusted-cert", "-d", "-r", "trustRoot",
            "-k", str(Path.home() / "Library" / "Keychains" / "login.keychain-db"),
            str(paths.ca_cert),
        ]
    else:
        # Linux trust stores vary per distribution AND browsers keep their own
        # NSS databases. Automating it would work on some machines and silently
        # not on others, which is worse than telling the truth.
        return False, (
            "Automatic trust installation is not supported on this platform, because "
            "the trust store location varies by distribution and browsers keep their "
            f"own. Run this yourself:\n  {manual}"
        )

    try:
        proc = subprocess.run(  # noqa: S603
            cmd, capture_output=True, text=True, timeout=60, **no_window_kwargs(),
        )
    except (subprocess.SubprocessError, OSError) as exc:
        return False, f"Could not run the trust command ({exc}). Run this yourself:\n  {manual}"

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        return False, (
            f"The trust command failed:\n  {detail}\n\n"
            f"You can run it yourself:\n  {manual}"
        )

    return True, (
        f"AgntSpace's local certificate authority is now trusted for your user account.\n"
        f"Certificate: {paths.ca_cert}\n"
        "Restart Outlook so it picks up the new trust store."
    )
