from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, Optional, Protocol

if TYPE_CHECKING:
    from flyteplugins.union.io._internal._juicefs._metadata import MetadataStore


def compat_region_default(endpoint: Optional[str]) -> Optional[str]:
    """Region an S3-compatible endpoint insists on when the caller pinned none.

    Cloudflare R2 rejects any region outside its own set (``auto``, ``wnam``,
    ``enam``, ``weur``, ``eeur``, ``apac``, ``oc``) with ``InvalidRegionName`` --
    so the AWS SDK default of ``us-east-1``, or an ``AWS_REGION`` inherited from
    an EKS pod, breaks every request. ``auto`` is R2's documented answer. Other
    S3-compatible stores (MinIO, RustFS, Ceph RGW, OCI) accept whatever region
    the SDK sends, so they get ``None`` and the ambient default.
    """
    host = (endpoint or "").split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0].lower()
    if host.endswith(".r2.cloudflarestorage.com"):
        return "auto"
    return None


_logger = logging.getLogger(__name__)

# The JuiceFS client's Go memory limit (GOMEMLIMIT), so the garbage collector
# works harder as the client nears it instead of letting the heap run to twice
# its live size. A block volume's trim followed by its checkpoint has a live
# heap of 1.1-2.7 GB in badger's table builders (memtable flushes and
# compaction from the trim's metadata writes, then the checkpoint's copy);
# under Go's default pacing the heap reached 4.6 GB and RSS 4.25 GB, which
# OOM-kills an 8 GiB pod with sessions in it. At 2 GiB the same sequence
# peaked at 2.24 GB RSS, the trim took as long and the checkpoint 0.8 s longer
# (staging, 2026-10-07). 1 GiB is too low: the live heap needs ~1.6 GB during
# a trim, and the GC thrashes (a trim took 90 s instead of 29 s).
CLIENT_MEMORY_LIMIT_ENV = "UNION_VOLUME_CLIENT_MEMORY_LIMIT"
CLIENT_MEMORY_LIMIT_DEFAULT = "2GiB"
_GO_SIZE_RE = re.compile(r"^\d+(B|KiB|MiB|GiB|TiB)?$")


def apply_client_memory_limit(env: dict) -> None:
    """Set the client's GOMEMLIMIT in *env* from ``UNION_VOLUME_CLIENT_MEMORY_LIMIT``
    (default 2GiB; ``off`` sets none).

    Overrides a GOMEMLIMIT inherited from the task: that one is sized for the
    task's own Go programs, not for the volume client."""
    value = os.environ.get(CLIENT_MEMORY_LIMIT_ENV, CLIENT_MEMORY_LIMIT_DEFAULT).strip()
    if value.lower() in ("off", "none", "0", ""):
        env.pop("GOMEMLIMIT", None)
        return
    if not _GO_SIZE_RE.match(value):
        _logger.warning(
            "%s=%r is not a Go memory size (e.g. 2GiB, 1536MiB); using %s",
            CLIENT_MEMORY_LIMIT_ENV,
            value,
            CLIENT_MEMORY_LIMIT_DEFAULT,
        )
        value = CLIENT_MEMORY_LIMIT_DEFAULT
    env["GOMEMLIMIT"] = value


def export_access_key_env(env: dict, *, region: Optional[str] = None) -> None:
    """Hand a client process the object-store access keys propeller injected.

    On dataplanes whose object store is configured with access keys the task
    pod carries them as ``FLYTE_AWS_ACCESS_KEY_ID`` / ``FLYTE_AWS_SECRET_ACCESS_KEY``
    (plus the endpoint); the JuiceFS client, like every AWS SDK, reads the plain
    ``AWS_*`` names. Applied to EVERY client subprocess -- ``format``, the mount
    daemon, ``status``, ``checkpoint`` -- not just the daemon: ``format`` is the
    first thing that talks to the bucket, and without the keys it fails with
    "no EC2 IMDS role found". Never overrides a value the caller already set,
    and does nothing on IRSA / workload-identity pods, which carry no keys.
    """
    for k in ("ACCESS_KEY_ID", "SECRET_ACCESS_KEY", "SESSION_TOKEN"):
        v = env.get(f"FLYTE_AWS_{k}")
        if v and not env.get(f"AWS_{k}"):
            env[f"AWS_{k}"] = v
    # A region the endpoint insists on (R2's ``auto``) beats an inherited AWS one.
    region = region or compat_region_default(env.get("AWS_ENDPOINT_URL") or env.get("FLYTE_AWS_ENDPOINT"))
    if region and env.get("AWS_REGION") != region:
        env["AWS_REGION"] = region
        env["AWS_DEFAULT_REGION"] = region


@dataclass(frozen=True)
class _MountConfig:
    meta_dir: str
    cache_dir: str
    writeback: bool
    upload_delay: Optional[str]
    max_uploads: int
    attr_cache: float
    entry_cache: float
    dir_entry_cache: float
    # Writer-session domain composed into the high bits of every slice ID
    # by clients that support --slice-domain (see _domains.claim_domain).
    # None/0 = legacy unpartitioned IDs. Only meaningful on writable mounts;
    # backends silently omit the flag when the client binary predates it.
    slice_domain: Optional[int] = None

    # Broker mode (unprivileged mounts): JFS_SUPER_COMM socket of the
    # premounted channel this mount adopts instead of calling mount(2).
    # None = legacy privileged mount. Persisted in the config so fork's
    # flush/remount cycle re-adopts the same channel (see _broker).
    broker_comm: Optional[str] = None
    # Broker control socket + channel subpath, exported to the client as
    # UVOL_BROKER_SOCKET/UVOL_BROKER_SUBPATH so go-fuse delegates the
    # passthrough backing-registration ioctl (init-userns CAP_SYS_ADMIN)
    # to the broker instead of attempting it in-pod.
    broker_socket: Optional[str] = None
    broker_subpath: Optional[str] = None

    # When True, the mount is read-only — writes through the FUSE mount
    # return EROFS. The metadata store is still started (a daemon-backed store loads the
    # index) but no chunk uploads can happen. Useful for "expose a prior
    # volume's state without forking" workflows.
    read_only: bool = False
    # EXPERIMENTAL: when True (and the bundled juicefs supports it), the mount is
    # started with JUICEFS_PASSTHROUGH=1 so the kernel serves read/write directly
    # against a local staging file under cache_dir (no per-op daemon upcall),
    # reconciled into slices on release. Removes the FUSE per-op tax on small
    # writes (~270 -> ~150k durable 4K-randwrite IOPS in benchmarks). Never set
    # for read_only mounts. On by default for writable mounts (Volume.mount sets
    # it from the environment); opt out with UNION_JUICEFS_PASSTHROUGH=0.
    passthrough: bool = False
    # Enable extended attributes on the mount (``--enable-xattr``). Off by
    # default (JuiceFS's default); needed when the volume must carry
    # ``user.*``/``trusted.*`` xattrs, e.g. as an overlayfs upper/lower layer,
    # where overlayfs stores its opaque/redirect markers as ``trusted.overlay.*``.
    enable_xattr: bool = False
    # Where the client process writes its log. ``None`` leaves it on this
    # process's stdout, which is what a task pod wants.
    log_path: Optional[str] = None

    # --- Read-throughput / kernel-cache tuning (consumed by mount_cmd) ---
    # Warm reads already hit the kernel page cache at RAM speed; these knobs
    # target *cold* sequential reads, which JuiceFS otherwise serializes at
    # the upstream default of --prefetch=1 with 128K FUSE IOs.
    #
    #   prefetch       blocks fetched from object storage in parallel
    #                  (JuiceFS default 1 -> serial cold reads)
    #   buffer_size    total read/write buffer in MiB (JuiceFS default 300)
    #   max_readahead  readahead window in MiB per read session
    #   max_fuse_io    max size of a single FUSE request (JuiceFS default 128K)
    # buffer_size was 2048. Read speed is the same at 256, 512 and 2048 (cold
    # walk of 101k files and cold large-file reads, staging 2026-10-07), while
    # 2048 held ~0.75 GB more client memory during reads than 256.
    prefetch: int = 16
    buffer_size: int = 512
    max_readahead: int = 512
    max_fuse_io: str = "1M"

    # Object-store region pinned on the Volume, if any. Threaded into the client
    # environment as AWS_REGION so an S3-compatible store that insists on a
    # particular value (R2: ``auto``) gets it on format AND mount.
    region: Optional[str] = None
    # Upper bound on the on-disk chunk cache, in MiB. None = leave the client
    # on its own default, which is 100 GiB. That default is actively dangerous
    # when the cache dir is a sizeLimit-ed emptyDir: the client will happily
    # fill past the limit and kubelet evicts the pod. allow_volumes(cache_size=)
    # therefore publishes the volume's size and mount() passes it through.
    cache_size_mb: Optional[int] = None
    # Octal permission string for cached blocks (JuiceFS --cache-mode; the
    # client derives directory modes from it: 0666 -> 0777 dirs). None keeps
    # the client default, 0600, which is right for a per-pod cache. A cache
    # shared between pods must be 0666: pods of one namespace can run as
    # different uids, and the client's <uuid>/ subtree and block files would
    # otherwise be unreadable to every uid but the first one's.
    cache_mode: Optional[str] = None

    # FUSE kernel writeback-cache mode (-o writeback_cache). Batches small
    # writes in the page cache for big small-write throughput gains. OFF by
    # default: it makes mtime lazy (interacts with JuiceFS' mtime-keyed cache
    # invalidation) and widens the crash-loss window. It is NOT a correctness
    # risk for commit(): _base_volume.commit() runs syncfs before draining the
    # writeback staging queue, so kernel dirty pages are flushed into JuiceFS
    # first. Opt-in until the mtime/durability tradeoffs are validated.
    writeback_cache: bool = False

    # Environment that points the mount DAEMON at a loopback credential
    # endpoint instead of static keys (see :mod:`.._credentials`). Per-mount
    # rather than global on purpose: two mounts in one process get different
    # scoped sessions, and a global would silently hand the second mount the
    # first one's. None = the daemon uses the ambient credential chain, which
    # is what every in-pod mount does.
    credential_env: Optional[Dict[str, str]] = None


class _VolumeBackend(Protocol):
    name: str
    client_binary: str

    def store(self, metadata_store_type: str) -> "MetadataStore": ...

    async def format(
        self,
        *,
        storage: str,
        bucket: str,
        meta_url: str,
        name: str,
        access_key: Optional[str] = None,
        region: Optional[str] = None,
    ) -> None: ...

    async def dump_metadata(self, meta_url: str, dump_path: str, *, keep_secret_key: bool = False) -> None: ...

    async def load_metadata(self, meta_url: str, dump_path: str) -> None: ...

    def supports_chunk_layers(self) -> bool: ...

    async def push_chunk_layer(self, meta_url: str, *, name: str, below: int) -> None: ...

    def mount_cmd(self, *, config: _MountConfig, meta_url: str, mount_path: str) -> list[str]: ...

    def nfs_mount_cmd(
        self,
        *,
        config: _MountConfig,
        meta_url: str,
        mount_path: str,
        attr_timeout_ms: int = 1000,
        serve_only: bool = False,
    ) -> list[str]: ...

    def is_mounted(self, mount_path: str) -> bool: ...

    def is_nfs_mounted(self, mount_path: str) -> bool: ...

    async def unmount(self, mount_path: str, *, flush: bool = False) -> None: ...

    async def drain_writeback(self, mount_path: str, *, timeout: float = 600.0) -> bool: ...

    def refused_writes(self, mount_path: str) -> Optional[int]: ...

    def sync_filesystem(self, path: str) -> None: ...

    def query_stats_via_mount(self, mount_path: str) -> tuple[Optional[int], Optional[int]]: ...

    async def query_stats(self, meta_url: str) -> tuple[Optional[int], Optional[int]]: ...

    async def query_format_name(self, meta_url: str) -> Optional[str]: ...

    async def warmup(
        self, paths: list, *, threads: int = 50, check: bool = False, timeout: float = 3600.0
    ) -> tuple[bool, str]: ...
