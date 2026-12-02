"""Encrypted credential store using Fernet (AES-128-CBC + HMAC).

Credentials are encrypted at rest. The encryption key is automatically
derived from your machine identity (hostname + username + install path).
No configuration needed — works out of the box.

No plaintext passwords ever touch disk.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import logging
import os
import platform
import stat
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from agntspace.infra.pii_redaction import register_known_secrets_from_record

log = logging.getLogger(__name__)


MASTER_KEY_ENV = "AGNTSPACE_MASTER_KEY"
MASTER_KEY_FILE_ENV = "AGNTSPACE_MASTER_KEY_FILE"
# Remote-node N2: the key a vault MOVE leaves in the app home (owner-only).
MASTER_KEY_FILENAME = "master.key"


def resolve_master_key() -> str | None:
    """The documented master-key input (bots B6 half 2, 2026-09-07).

    ``AGNTSPACE_MASTER_KEY`` (the value) or ``AGNTSPACE_MASTER_KEY_FILE`` (a
    path — a Docker/Podman secret mount). ``None`` means the machine-bound
    key: hostname + user + home, which is the right default on a person's
    own machine and the wrong one in a container, where none of the three
    survive a recreation and every stored secret becomes unreadable.
    """
    raw = os.environ.get(MASTER_KEY_ENV, "").strip()
    if raw:
        return raw
    path = os.environ.get(MASTER_KEY_FILE_ENV, "").strip()
    if path:
        try:
            value = Path(path).expanduser().read_text(encoding="utf-8").strip()
        except OSError as exc:
            log.warning("%s names %s but it cannot be read (%s); using the machine-bound key", MASTER_KEY_FILE_ENV, path, exc)
            return None
        return value or None
    # Third source (remote-node N2, 2026-09-08): the key a vault move left in
    # the app home — the node that received a vault boots with it, with no
    # environment to set (persona 4 never sets an env var).
    try:
        from agntspace.infra.config import app_home

        key_file = app_home() / MASTER_KEY_FILENAME
        if key_file.is_file():
            value = key_file.read_text(encoding="utf-8").strip()
            if value:
                return value
    except Exception:  # noqa: BLE001
        log.debug("app-home master.key unreadable", exc_info=True)
    return None


def _derive_key(master: str | None = None, home_dir: Path | None = None) -> bytes:
    """Derive the Fernet key.

    ``master`` — a caller-supplied key (``resolve_master_key()``: the
    ``AGNTSPACE_MASTER_KEY`` / ``_FILE`` input) — wins. Without it the key
    is derived from machine identity: hostname + OS username + install
    path, unique per machine/user with no configuration. That default is
    machine-BOUND by construction: move the store to another machine, or
    recreate the container it lives in, and the secrets are unreadable —
    which is why containers supply a master key.
    """
    if master:
        seed = master
    else:
        parts = [
            platform.node(),
            os.getenv("USERNAME", os.getenv("USER", "agntspace")),
            str(home_dir or Path.home() / ".agntspace"),
            "agntspace-credential-store-v1",
        ]
        seed = "|".join(parts)

    # SHA-256 → 32 bytes → base64-encode first 32 bytes for Fernet (needs url-safe base64)
    raw = hashlib.sha256(seed.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(raw)


@contextlib.contextmanager
def _exclusive_file_lock(lock_path: Path) -> Iterator[None]:
    """Inter-process mutual exclusion around one read-modify-write of the
    store file (bots B2, 2026-09-03). Advisory OS locks on a sibling
    ``.lock`` file — ``msvcrt.locking`` on Windows, ``fcntl.flock``
    elsewhere — so the web, worker and scheduler processes serialise their
    writes instead of clobbering each other's. Fails OPEN when the platform
    cannot lock (the write still happens; the pre-B2 behaviour), never
    closed: a credential write that silently vanished would be worse than
    a rare lost-update.
    """
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = None
    locked = False
    try:
        fh = open(lock_path, "a+b")  # noqa: SIM115 — held for the duration of the block
        try:
            if os.name == "nt":
                import msvcrt
                import time as _t

                # Lock one byte at offset 0; retries until the sibling releases.
                for _ in range(600):  # ~60 s at 100 ms
                    try:
                        fh.seek(0)
                        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                        locked = True
                        break
                    except OSError:
                        _t.sleep(0.1)
            else:
                import fcntl

                fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                locked = True
        except Exception:
            log.debug("credential store lock unavailable — proceeding unlocked", exc_info=True)
        yield
    finally:
        if fh is not None:
            if locked:
                with contextlib.suppress(Exception):
                    if os.name == "nt":
                        import msvcrt

                        fh.seek(0)
                        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            with contextlib.suppress(Exception):
                fh.close()


class CredentialStore:
    """Encrypted credential storage using Fernet symmetric encryption.

    All data is encrypted before writing to disk.
    Decrypted only in memory when needed.

    **Writes are per-key read-modify-write, atomic, and serialised across
    threads AND processes (bots B2, 2026-09-03).** Before B2 ``_save``
    rewrote the whole file from this process's in-memory snapshot with a
    bare ``write_bytes`` — so in the multiplexed stack a scheduler saving
    one key could silently erase a token the web process had just saved,
    and a crash mid-write left an unreadable Fernet blob (every secret
    gone). Now every ``set``/``delete`` re-reads the file under a process
    lock + an inter-process file lock, applies ONLY its own change, and
    writes through a temp file + ``os.replace``. The in-memory dict is a
    cache refreshed on every write; readers still see it without I/O.
    """

    @classmethod
    def default(cls) -> CredentialStore:
        """The app-home store with the resolved master key — for callers
        that have no ``app.state`` to read the shared instance from."""
        from agntspace.infra.config import app_home

        return cls(app_home() / "credentials.json", master_key=resolve_master_key())

    def __init__(self, path: Path, master_key: str | None = None) -> None:
        self._path = path
        self._key = _derive_key(master=master_key, home_dir=path.parent.parent)
        self._fernet = Fernet(self._key)
        self._data: dict[str, dict] = {}
        self._write_lock = threading.Lock()
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def get(self, service: str) -> dict | None:
        """Get decrypted credentials for a service."""
        record = self._data.get(service)
        if record and ("_inference_probe" in record or "_inference_probes" in record):
            return {k: v for k, v in record.items() if k not in {"_inference_probe", "_inference_probes"}}
        return record

    def set(self, service: str, credentials: dict) -> None:
        """Encrypt and store credentials for a service (read-modify-write)."""
        credentials = {
            k: v for k, v in credentials.items()
            if k not in {"_inference_probe", "_inference_probes"}
        }
        self._mutate(lambda data: data.__setitem__(service, credentials))
        self._feed_redactor(credentials)
        log.info("Credentials saved (encrypted) for: %s", service)

    def record_inference_probe(self, service: str, key: str, model: str, *, ok: bool) -> None:
        """Bind each tested model to the saved credential that answered."""
        def update(data: dict[str, dict]) -> None:
            record = data.get(service)
            if not record or record.get("api_key") != key:
                return
            now = time.time()
            probes = record.get("_inference_probes")
            probes = dict(probes) if isinstance(probes, dict) else {}
            legacy = record.pop("_inference_probe", None)
            if isinstance(legacy, dict):
                old_model, old_at = legacy.get("model"), legacy.get("at")
                if isinstance(old_model, str) and isinstance(old_at, (int, float)):
                    probes.setdefault(old_model, old_at)
            probes = {
                name: at for name, at in probes.items()
                if isinstance(name, str) and isinstance(at, (int, float)) and 0 <= now - at < 86400
            }
            if ok:
                probes[model] = now
            else:
                probes.pop(model, None)
            # Bound encrypted metadata even if clients test many model IDs.
            record["_inference_probes"] = dict(
                sorted(probes.items(), key=lambda item: item[1], reverse=True)[:32]
            )

        self._mutate(update)

    def inference_probe_current(self, service: str, model: str) -> bool:
        """Return public readiness only for the tested model within the last day."""
        record = self._data.get(service) or {}
        probes = record.get("_inference_probes")
        at = probes.get(model) if isinstance(probes, dict) else None
        if at is None:
            legacy = record.get("_inference_probe")
            at = legacy.get("at") if isinstance(legacy, dict) and legacy.get("model") == model else None
        return isinstance(at, (int, float)) and 0 <= time.time() - at < 86400

    def delete(self, service: str) -> None:
        """Remove credentials for a service."""
        if service in self._data:
            self._mutate(lambda data: data.pop(service, None))
            log.info("Credentials removed for: %s", service)

    def _mutate(self, change: Callable[[dict[str, dict]], object]) -> None:
        """Apply ``change`` to the ON-DISK state (re-read under the locks),
        write atomically, refresh the in-memory cache."""
        lock_path = self._path.with_name(self._path.name + ".lock")
        with self._write_lock, _exclusive_file_lock(lock_path):
            current = self._read_disk()
            if current is None:
                current = dict(self._data)
            change(current)
            self._data = current
            self._save()

    def _read_disk(self) -> dict[str, dict] | None:
        """The file's current contents, or None when there is no readable
        file this key can open (the caller then keeps ITS snapshot rather
        than silently emptying the store). A missing file is an empty dict."""
        if not self._path.exists():
            return {}
        try:
            decrypted = self._fernet.decrypt(self._path.read_bytes())
            data = json.loads(decrypted.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (InvalidToken, json.JSONDecodeError, OSError, ValueError):
            return None

    def list_services(self) -> list[str]:
        """List services with stored credentials."""
        return list(self._data.keys())

    def has(self, service: str) -> bool:
        return service in self._data

    def _disk_stamp(self) -> tuple[int, int] | None:
        """``(mtime_ns, size)`` of the file on disk; None when absent."""
        try:
            st = self._path.stat()
        except OSError:
            return None
        return (st.st_mtime_ns, st.st_size)

    def refresh_if_changed(self) -> bool:
        """Re-read the file when ANOTHER process wrote it since we last did.

        The in-memory dict is refreshed on this process's own writes only,
        so in the multiplexed stack a key saved from the web process was
        invisible to the scheduler and worker until they restarted — a
        typed-decision site in the scheduler kept reporting
        ``not_configured`` after the owner had pasted the key. Cheap (one
        ``stat``), so a reader that must see other processes' writes calls
        it before ``get``. Returns True when the cache was replaced. A file
        this key cannot open leaves the cache as it was.
        """
        stamp = self._disk_stamp()
        if stamp == self._loaded_stamp:
            return False
        current = self._read_disk()
        if current is None:
            return False
        self._data = current
        self._feed_redactor(self._data)
        self._loaded_stamp = stamp
        return True

    def _load(self) -> None:
        """Load and decrypt credentials from disk."""
        self._loaded_stamp: tuple[int, int] | None = self._disk_stamp()
        if not self._path.exists():
            self._data = {}
            return

        try:
            encrypted = self._path.read_bytes()
            decrypted = self._fernet.decrypt(encrypted)
            self._data = json.loads(decrypted.decode("utf-8"))
            self._feed_redactor(self._data)
        except InvalidToken:
            log.error(
                "Failed to decrypt credentials — machine identity may have changed. "
                "Re-enter your integration credentials in the control panel, "
                "or delete %s to reset.",
                self._path,
            )
            self._data = {}
        except (json.JSONDecodeError, OSError):
            log.warning("Failed to load credentials from %s", self._path)
            self._data = {}

    @staticmethod
    def _feed_redactor(record: dict) -> None:
        """Register this record's secret-shaped values with the log
        redactor (§9.19 known-value redaction) so format-less secrets —
        generic webhook secrets, client secrets, passwords — are scrubbed
        from every log surface regardless of shape. Fail-soft: redaction
        feeding must never break credential persistence."""
        try:
            register_known_secrets_from_record(record)
        except Exception:
            log.debug("known-secret registration failed", exc_info=True)

    def _save(self) -> None:
        """Encrypt and write credentials to disk ATOMICALLY: temp file in the
        same directory + ``os.replace``, so a crash mid-write leaves the
        previous file intact instead of a half-written Fernet blob."""
        self._path.parent.mkdir(parents=True, exist_ok=True)

        plaintext = json.dumps(self._data).encode("utf-8")
        encrypted = self._fernet.encrypt(plaintext)
        fd, tmp = tempfile.mkstemp(prefix=".creds-", suffix=".tmp", dir=str(self._path.parent))
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(encrypted)
                fh.flush()
                with contextlib.suppress(OSError):
                    os.fsync(fh.fileno())
            with contextlib.suppress(OSError):
                os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
            os.replace(tmp, self._path)
        finally:
            if os.path.exists(tmp):
                with contextlib.suppress(OSError):
                    os.unlink(tmp)

        # Restrict file permissions (owner only read/write)
        with contextlib.suppress(OSError):
            os.chmod(self._path, stat.S_IRUSR | stat.S_IWUSR)
        # Our own write is not "another process's": stamp what we just wrote
        # so refresh_if_changed() stays a no-op until someone else writes.
        self._loaded_stamp = self._disk_stamp()


# ─────────────────────────────────────────────────────────────────────────────
# Channel credential helpers
#
# Channels (Telegram, Discord, Slack) historically persisted their bot tokens
# to ``config.toml`` in plaintext via ``[channels.<name>] bot_token = "..."``.
# That's a real security issue — anyone with read access to the user's home
# directory could lift an active bot token. These helpers move channel
# credentials into the encrypted Fernet store under service key
# ``channel_<name>``, with backward-compat fallback to config.toml so existing
# deployments don't break before the boot-time migration runs.
# ─────────────────────────────────────────────────────────────────────────────

# Channels whose credentials we recognize as token-style secrets and migrate.
# Adding a new bot-token channel (e.g. "matrix") means adding it here AND
# implementing the channel class — they're paired by construction. This is
# deterministic security infrastructure, not user-tunable strategy.
_TOKEN_CHANNELS: tuple[str, ...] = ("telegram", "discord", "slack")  # arch:deterministic — security vocabulary, mirrors the bot-token channel implementations in channels/{telegram,discord,slack}.py and is paired with their constructors; no skill or YAML can change which channel produces secret material
_SECRET_KEYS: frozenset[str] = frozenset({"bot_token", "token", "access_token", "api_key"})  # arch:deterministic — security vocabulary; the canonical set of frontmatter keys treated as secrets across the encrypted-credentials guard, the migration scanner, and the CI plaintext-credential test; tuning this would silently widen or narrow what counts as a secret


def channel_service_name(channel: str) -> str:
    """Canonical credential-store key for a channel ('telegram' → 'channel_telegram')."""
    return f"channel_{channel}"


def _has_secret(creds: dict | None) -> bool:
    if not isinstance(creds, dict):
        return False
    return any(creds.get(k) for k in _SECRET_KEYS)


def load_channel_credentials(
    channel: str,
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None,
) -> dict:
    """Read channel credentials.

    Encrypted store wins; config.toml is a backward-compat fallback for
    deployments where the boot-time migration hasn't run yet (e.g. an
    older vault opened by a newer build before lifespan startup completes).
    """
    if credential_store is not None:
        existing = credential_store.get(channel_service_name(channel))
        if isinstance(existing, dict) and existing:
            return dict(existing)
    if settings_service is not None:
        try:
            section = settings_service.get_section("channels") or {}
            return dict(section.get(channel, {}) or {})
        except Exception:
            return {}
    return {}


def save_channel_credentials(
    channel: str,
    creds: dict,
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None,
) -> None:
    """Persist channel credentials to the encrypted store and strip any
    legacy plaintext copy from config.toml."""
    if credential_store is not None:
        credential_store.set(channel_service_name(channel), creds)
    _strip_plaintext_channel(channel, settings_service)


def clear_channel_credentials(
    channel: str,
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None,
) -> None:
    """Remove channel credentials from BOTH stores (idempotent)."""
    if credential_store is not None:
        with contextlib.suppress(Exception):
            credential_store.delete(channel_service_name(channel))
    _strip_plaintext_channel(channel, settings_service)


def _strip_plaintext_channel(channel: str, settings_service: object | None) -> None:
    """Remove ``[channels.<name>]`` from config.toml if present. Idempotent."""
    if settings_service is None:
        return
    try:
        all_cfg = settings_service.get_all()
    except Exception:
        return
    channels = all_cfg.get("channels")
    if not isinstance(channels, dict) or channel not in channels:
        return
    del channels[channel]
    all_cfg["channels"] = channels
    try:
        settings_service._write(all_cfg)  # noqa: SLF001 — internal write API
    except Exception:
        log.exception("Failed to strip plaintext credentials for channel %s", channel)


def migrate_plaintext_channel_credentials(
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None,
    channels: tuple[str, ...] = _TOKEN_CHANNELS,
    activity_logger: object | None = None,
) -> list[str]:
    """One-time idempotent migration: move plaintext channel tokens out of
    ``config.toml`` and into the encrypted credential store.

    Safe to call on every boot. Returns the list of channels migrated this run
    (empty when nothing needed migrating). Emits a high-importance ``security``
    activity event per channel so the user has an audit trail.

    Conflict policy: when both stores hold credentials for the same channel,
    the encrypted copy wins. The plaintext copy is always stripped from
    config.toml — that's the load-bearing security guarantee.
    """
    if credential_store is None or settings_service is None:
        return []
    try:
        all_cfg = settings_service.get_all()
    except Exception:
        return []
    section = all_cfg.get("channels")
    if not isinstance(section, dict):
        return []
    section = dict(section)  # don't mutate the live reference until we're done

    migrated: list[str] = []
    for channel in channels:
        creds = section.get(channel)
        if not _has_secret(creds):
            continue
        existing = credential_store.get(channel_service_name(channel))
        if _has_secret(existing):
            # Encrypted store already owns this channel — strip plaintext only.
            del section[channel]
            migrated.append(channel)
        else:
            credential_store.set(channel_service_name(channel), dict(creds))
            del section[channel]
            migrated.append(channel)
        if activity_logger is not None:
            with contextlib.suppress(Exception):
                activity_logger.log(
                    category="security",
                    action="channel_creds_migrated",
                    summary=f"Moved {channel} credentials from plaintext config.toml to encrypted store",
                    importance="high",
                    details={"channel": channel},
                )

    if not migrated:
        return []
    all_cfg["channels"] = section
    try:
        settings_service._write(all_cfg)  # noqa: SLF001 — internal write API
    except Exception:
        log.exception("Failed to write config.toml after migrating channel credentials")
        # Don't roll back the credential_store — encrypted copy is authoritative.
    return migrated


# ─────────────────────────────────────────────────────────────────────────────
# Perplexity research-provider credential helpers
#
# Perplexity is a separate cloud LLM provider used by the research skills
# (``research-web`` / ``research-deep`` / ``research-paper``). API key always
# encrypted at rest under service key ``perplexity``. Same shape as the
# channel helpers — single API surface for save/load/clear plus a one-time
# idempotent boot migration that strips any plaintext key from
# ``[research.perplexity] api_key = "..."`` if a user accidentally placed it
# in config.toml.
# ─────────────────────────────────────────────────────────────────────────────

PERPLEXITY_SERVICE: str = "perplexity"  # arch:deterministic — credential-store key, paired 1:1 with the integrations/perplexity.py client


def load_perplexity_credentials(
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None = None,
) -> dict:
    """Read Perplexity credentials.

    Encrypted store wins. ``settings_service`` is consulted only as a
    backward-compat fallback for boots that haven't run the migration yet
    (or if the user hand-edited their config.toml). Returns an empty dict
    when neither store has an entry.
    """
    if credential_store is not None:
        existing = credential_store.get(PERPLEXITY_SERVICE)
        if isinstance(existing, dict) and existing:
            return dict(existing)
    if settings_service is not None:
        try:
            section = settings_service.get_section("research") or {}
            sub = section.get("perplexity") or {}
            if isinstance(sub, dict):
                return dict(sub)
        except Exception:
            return {}
    return {}


def save_perplexity_credentials(
    creds: dict,
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None = None,
) -> None:
    """Persist Perplexity credentials to the encrypted store and strip any
    legacy plaintext copy from config.toml's ``[research.perplexity]`` section.
    """
    if credential_store is not None:
        credential_store.set(PERPLEXITY_SERVICE, dict(creds))
    _strip_plaintext_perplexity(settings_service)


def clear_perplexity_credentials(
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None = None,
) -> None:
    """Remove Perplexity credentials from BOTH stores (idempotent)."""
    if credential_store is not None:
        with contextlib.suppress(Exception):
            credential_store.delete(PERPLEXITY_SERVICE)
    _strip_plaintext_perplexity(settings_service)


def _strip_plaintext_perplexity(settings_service: object | None) -> None:
    """Remove ``[research.perplexity]`` from config.toml if present.

    Idempotent — silently no-ops when the section is absent or
    settings_service is None. We only strip the perplexity sub-table; other
    research providers (future) keep their own sub-tables intact.
    """
    if settings_service is None:
        return
    try:
        all_cfg = settings_service.get_all()
    except Exception:
        return
    research = all_cfg.get("research")
    if not isinstance(research, dict) or "perplexity" not in research:
        return
    research = dict(research)
    del research["perplexity"]
    if research:
        all_cfg["research"] = research
    else:
        # Drop the empty parent section too — keeps config.toml tidy.
        del all_cfg["research"]
    try:
        settings_service._write(all_cfg)  # noqa: SLF001 — internal write API
    except Exception:
        log.exception("Failed to strip plaintext Perplexity credentials from config.toml")


def migrate_plaintext_perplexity_credentials(
    *,
    credential_store: CredentialStore | None,
    settings_service: object | None,
    activity_logger: object | None = None,
) -> bool:
    """One-time idempotent migration: move plaintext Perplexity API key out of
    ``config.toml [research.perplexity]`` into the encrypted credential store.

    Safe to call on every boot. Returns True iff a migration happened. Emits a
    high-importance ``security`` activity event when it does.

    Conflict policy: when both stores hold a key, the encrypted copy wins; the
    plaintext copy is always stripped.
    """
    if credential_store is None or settings_service is None:
        return False
    try:
        all_cfg = settings_service.get_all()
    except Exception:
        return False
    research = all_cfg.get("research")
    if not isinstance(research, dict):
        return False
    sub = research.get("perplexity")
    if not isinstance(sub, dict) or not sub.get("api_key"):
        return False

    existing = credential_store.get(PERPLEXITY_SERVICE)
    if not (isinstance(existing, dict) and existing.get("api_key")):
        # Encrypted store has nothing usable — copy from plaintext.
        credential_store.set(PERPLEXITY_SERVICE, dict(sub))

    # Always strip plaintext (load-bearing security guarantee).
    research = dict(research)
    del research["perplexity"]
    if research:
        all_cfg["research"] = research
    else:
        del all_cfg["research"]
    try:
        settings_service._write(all_cfg)  # noqa: SLF001 — internal write API
    except Exception:
        log.exception("Failed to write config.toml after migrating Perplexity credentials")
        return False

    if activity_logger is not None:
        with contextlib.suppress(Exception):
            activity_logger.log(
                category="security",
                action="perplexity_creds_migrated",
                summary="Moved Perplexity API key from plaintext config.toml to encrypted store",
                importance="high",
                details={"service": PERPLEXITY_SERVICE},
            )
    return True


def save_channel_owner_chat_id(
    channel: str,
    chat_id: str,
    *,
    credential_store: CredentialStore | None,
) -> bool:
    """Remember the owner's chat id on the channel's credential record.

    Channels learn ``_chat_id`` only from inbound messages, so after a
    restart proactive surfaces (outreach, broadcast, background-delegation
    notices) cannot target a channel until the user happens to message it
    that boot. Persisting the last-known owner id (2026-07-02) closes
    that gap — it rides the encrypted per-channel record alongside the
    token (not a secret itself, but the record is the natural per-channel
    home and the store is already the single write path per Rule 7).

    Returns True when a write happened (id was new/changed). Fail-soft.
    """
    if credential_store is None or not chat_id:
        return False
    try:
        service = channel_service_name(channel)
        record = credential_store.get(service)
        record = dict(record) if isinstance(record, dict) else {}
        if record.get("owner_chat_id") == chat_id:
            return False
        record["owner_chat_id"] = chat_id
        credential_store.set(service, record)
        return True
    except Exception:
        log.debug("owner chat id persist failed for %s", channel, exc_info=True)
        return False


def restore_channel_owner_chat_ids(
    channel_manager: object,
    *,
    credential_store: CredentialStore | None,
) -> int:
    """Seed each registered channel's ``_chat_id`` from its stored record.

    Called once at boot after channel registration. Only fills channels
    whose ``_chat_id`` is still empty (a live inbound id always wins).
    Returns the number of channels restored. Fail-soft per channel.
    """
    if credential_store is None or channel_manager is None:
        return 0
    restored = 0
    try:
        channels = getattr(channel_manager, "_channels", {}) or {}
        for name, channel in channels.items():
            try:
                if getattr(channel, "_chat_id", None):
                    continue
                record = credential_store.get(channel_service_name(name))
                owner = (record or {}).get("owner_chat_id") if isinstance(record, dict) else None
                if owner:
                    channel._chat_id = str(owner)  # noqa: SLF001 — the broadcast/outreach convention attribute
                    restored += 1
            except Exception:
                log.debug("owner chat id restore failed for %s", name, exc_info=True)
    except Exception:
        log.debug("owner chat id restore sweep failed", exc_info=True)
    return restored


# ── env API keys → the encrypted store (bots B6 half 2, 2026-09-07) ──────
# Provider name (the key the UI saves under) ← Settings field (env alias).
_ENV_API_KEY_FIELDS: tuple[tuple[str, str], ...] = (  # arch:deterministic — provider ids ↔ settings fields
    ("anthropic", "anthropic_api_key"),
    ("openai", "openai_api_key"),
    ("gemini", "gemini_api_key"),
    ("xai", "xai_api_key"),
)


def migrate_env_api_keys(
    *, credential_store: CredentialStore | None, settings: object, activity_logger: object | None = None,
) -> list[str]:
    """Copy API keys that arrived through the ENVIRONMENT into the encrypted
    store, once. A container's compose file is where they arrive; after the
    first boot the variable can be removed and the key still works. Live
    calls read the store first and the environment only when the store has
    no key for that provider, so a key saved later in Settings → LLM is the
    one that runs. Idempotent: a provider already in the store is never
    overwritten — the UI's saved key wins over the environment.
    Returns the providers stored; emits ONE high-importance event."""
    if credential_store is None:
        return []
    stored: list[str] = []
    for provider, field in _ENV_API_KEY_FIELDS:
        value = str(getattr(settings, field, "") or "").strip()
        if not value or value == "ollama":
            continue
        try:
            if credential_store.get(provider):
                continue
            credential_store.set(provider, {"api_key": value})
            stored.append(provider)
        except Exception:  # noqa: BLE001
            log.warning("env API key for %s could not be stored", provider, exc_info=True)
    if stored and activity_logger is not None:
        try:
            activity_logger.log(
                "security", "env_api_keys_stored",
                f"API keys from the environment were saved to the encrypted store: {', '.join(stored)} — the variables can be removed",
                {"providers": stored}, importance="high",
            )
        except Exception:  # noqa: BLE001
            log.debug("env_api_keys_stored event failed", exc_info=True)
    return stored


# ─────────────────────────────────────────────────────────────────────────────
# TypeSafe AI (Jev) decision-provider credential helpers (2026-09-21)
#
# The first backend of the typed-decision interface (llm/decisions.py). The
# key lives ONLY in the encrypted store under service ``typesafe`` — it never
# had a config.toml home, so unlike Perplexity there is no plaintext copy to
# strip and no migration. Per-install: each person brings their own key,
# exactly like an LLM provider key.
# ─────────────────────────────────────────────────────────────────────────────

TYPESAFE_SERVICE: str = "typesafe"  # arch:deterministic — credential-store key, paired 1:1 with llm/typesafe_provider.py


def load_typesafe_credentials(*, credential_store: CredentialStore | None) -> dict:
    """Read TypeSafe credentials; ``{}`` when none are saved."""
    if credential_store is None:
        return {}
    existing = credential_store.get(TYPESAFE_SERVICE)
    return dict(existing) if isinstance(existing, dict) else {}


def save_typesafe_credentials(creds: dict, *, credential_store: CredentialStore | None) -> None:
    """Persist TypeSafe credentials to the encrypted store."""
    if credential_store is None:
        raise RuntimeError("no credential store — cannot save the TypeSafe key")
    credential_store.set(TYPESAFE_SERVICE, dict(creds))


def clear_typesafe_credentials(*, credential_store: CredentialStore | None) -> None:
    """Remove TypeSafe credentials (idempotent)."""
    if credential_store is not None:
        with contextlib.suppress(Exception):
            credential_store.delete(TYPESAFE_SERVICE)
