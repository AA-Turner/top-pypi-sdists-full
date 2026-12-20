"""The task behind ``flyte create sandbox-template``: an empty sandbox disk, published as an artifact.

A sandbox pool's nodes copy every new session disk from a template: a Union volume holding one formatted,
empty 8 GiB ext4 ``volume.img``. This task makes one in the project and domain it runs in (its chunks
land under the run's raw data path) and publishes it as the artifact ``sandbox-template-<cluster pool>``,
kind ``volume``, with the volume's JSON in its ``sandbox/volume_json`` attr, which is what a sandbox pool
reads from the template it is given.

The task is cached on the cluster pool and :data:`TEMPLATE_FORMAT_VERSION`, so asking again returns the
template already made. Imported only when a template is made: defining the task environment imports the
volume and Kubernetes modules.
"""

from __future__ import annotations

import asyncio
import shutil
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _dist_version
from pathlib import Path

import flyte

import flyteplugins.union
from flyteplugins.union.io import RWVolume, allow_volumes
from flyteplugins.union.io._base_volume import (
    VolumeArtifact,
    _is_already_exists,
    _volume_identity_hash,
    create_volume_artifact,
)

#: Bump when a template's layout changes (size, filesystem, options): every cluster pool's cached template
#: is then made again on its next ``flyte create sandbox-template``.
TEMPLATE_FORMAT_VERSION = 1

#: The size of a template's ``volume.img``: what a session's disk can grow to.
TEMPLATE_DISK_SIZE = "8G"

#: The attr holding the template volume's JSON; a sandbox node writes the disks it commits under the same.
VOLUME_JSON_ATTR = "sandbox/volume_json"

_MKFS_OPTIONS = "root_owner=0:0,lazy_itable_init=1,lazy_journal_init=1,nodiscard"


def template_artifact_name(cluster_pool: str) -> str:
    """The artifact a cluster pool's template is published as."""
    return f"sandbox-template-{cluster_pool}"


def _plugin_version() -> str:
    try:
        return _dist_version("flyteplugins-union")
    except PackageNotFoundError:
        return ""


def is_release(version: str) -> bool:
    """A version published to the package index (not a local or development build)."""
    return bool(version) and "dev" not in version and "+" not in version


def package_root() -> Path:
    """The directory holding the ``flyteplugins`` package: site-packages, or a checkout's ``src``."""
    return Path(flyteplugins.union.__file__).resolve().parents[2]


def default_image() -> flyte.Image:
    """Debian with FUSE, mkfs.ext4 and this release of the plugin."""
    version = _plugin_version()
    package = f"flyteplugins-union=={version}" if is_release(version) else "flyteplugins-union"
    return (
        flyte.Image.from_debian_base(name="sandbox-template", python_version=sys.version_info[:2])
        .with_apt_packages("fuse3", "e2fsprogs")
        .with_pip_packages(package)
    )


env = flyte.TaskEnvironment(
    name="sandbox_template",
    image=default_image(),
    resources=flyte.Resources(cpu=1, memory="2Gi"),
    pod_template=allow_volumes(),
)


async def _sh(*argv: str) -> None:
    proc = await asyncio.create_subprocess_exec(*argv)
    if await proc.wait() != 0:
        raise RuntimeError(f"{argv[0]} exited {proc.returncode}")


def _mkfs() -> str:
    for candidate in (shutil.which("mkfs.ext4"), "/usr/sbin/mkfs.ext4", "/sbin/mkfs.ext4"):
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError("mkfs.ext4 is not installed in this image: install e2fsprogs")


async def _publish(volume, name: str) -> str:
    """Publish the finalized ``volume`` as artifact ``name``; its version, the volume's identity hash."""
    version = _volume_identity_hash(volume)
    # The volume's own facts (volume/name, volume/locator, sizes), as any published volume carries, and its JSON.
    attrs = volume._artifact_attrs(VolumeArtifact(name=name, attrs={VOLUME_JSON_ATTR: volume.model_dump_json()}))
    try:
        await create_volume_artifact(
            volume,
            name=name,
            version=version,
            description="An empty sandbox disk: the template a sandbox pool's nodes copy session disks from",
            attrs=attrs,
        )
    except Exception as e:
        if not _is_already_exists(e):
            raise
    return version


@env.task(cache=flyte.Cache(behavior="override", version_override=f"sandbox-template-v{TEMPLATE_FORMAT_VERSION}"))
async def make_sandbox_template(cluster_pool: str) -> str:
    """Makes an empty sandbox disk and publishes it for ``cluster_pool``. Returns its artifact, name:version."""
    volume = RWVolume.new()
    mount = Path(await volume.mount())
    image = mount / "volume.img"
    await _sh("truncate", "-s", TEMPLATE_DISK_SIZE, str(image))
    await _sh(_mkfs(), "-q", "-F", "-E", _MKFS_OPTIONS, str(image))
    template = await volume.finalize(message=f"sandbox template v{TEMPLATE_FORMAT_VERSION}")
    name = template_artifact_name(cluster_pool)
    version = await _publish(template, name)
    print(f"published {name}:{version}", flush=True)
    return f"{name}:{version}"
