"""Mount a Session's plugins in its sandbox at their first use.

A Session lists its plugins from their metadata alone: it mounts no file and starts no server
at its start. The Runtime mounts a plugin version the first time the model reads one of its
skills or calls one of its tools, through the Host's `PluginMount`: the Host knows where the
files are (a bundled folder, a Registry download), the Runtime knows when they are needed.
"""

import re
from collections.abc import Sequence
from typing import Protocol

from ...app_server.session.models.configuration import PluginDefinition, PluginSourceDefinition
from .models import (
    PluginCapabilityConfiguration,
    PluginMountTarget,
    SessionMaterialization,
    plugin_data_root,
)
from .skills import (
    RegistrySkillContent,
    RegistrySkillPin,
    RegistrySkillSource,
    SkillHost,
    SkillReadRequest,
    SkillVerificationRequest,
    SkillWriteRequest,
)


class PluginMount(Protocol):
    """Write one plugin version's files in the Session's sandbox, at `target.root`.

    Idempotent: a plugin already mounted is left as it is, so the Runtime may ask before each
    server start and each skill read. A sandbox that was replaced since the last mount gets the
    files again. Returns the folder the files are in, as the sandbox's commands see it: a
    sandbox that runs commands on the host, such as a local host sandbox, places them in a
    host folder rather than at `target.root`.
    """

    async def mount(self, target: PluginMountTarget) -> str: ...

    def locate(self, root: str) -> str:
        """The folder the sandbox's commands find the files written at `root` in.

        A managed sandbox moves every files root; the Runtime shows the model the moved paths,
        of a plugin's root, its skills and its `${PLUGIN_DATA}`.
        """
        ...


def moved_roots(value: str, moves: Sequence[tuple[str, str]]) -> str:
    """`value` with each whole `root` of `moves` replaced by its located folder, wherever it is.

    A command or an argument may hold a path anywhere, as `--out=/plugin-data/x` does. Only a
    whole root moves: `/plugin-data/pdf` leaves `/plugin-data/pdf-studio` as it is.
    """

    for root, located in moves:
        # A function, so a `\` in the located path is not read as a group reference.
        value = re.sub(
            f"{re.escape(root)}(?![A-Za-z0-9._-])",
            lambda _match, located=located: located,
            value,
        )
    return value


def located_plugin(
    plugin: PluginCapabilityConfiguration, mount: PluginMount
) -> PluginCapabilityConfiguration:
    """`plugin` with its root and `${PLUGIN_DATA}` where the sandbox's commands find them.

    Its skill paths, and its servers' command, args, cwd and env, move with them. A plugin
    already located stays as it is.
    """

    if plugin.located_root is not None:
        return plugin
    moves = [
        (root, mount.locate(root)) for root in (plugin.target.root, plugin_data_root(plugin.name))
    ]

    def moved(value: str) -> str:
        for root, located in moves:
            if value == root or value.startswith(f"{root}/"):
                return f"{located}{value[len(root) :]}"
        return value

    def moved_text(value: str) -> str:
        return moved_roots(value, moves)

    return plugin.model_copy(
        update={
            "located_root": moves[0][1],
            "skills": [
                skill.model_copy(update={"path": moved(skill.path)}) for skill in plugin.skills
            ],
            "mcp_servers": [
                server.model_copy(
                    update={
                        "source": server.source.model_copy(
                            update={
                                "command": moved_text(server.source.command),
                                "args": [moved_text(arg) for arg in server.source.args],
                                "cwd": (
                                    moved(server.source.cwd)
                                    if server.source.cwd is not None
                                    else None
                                ),
                                "env": {
                                    name: moved_text(value)
                                    for name, value in server.source.env.items()
                                },
                            }
                        )
                    }
                )
                for server in plugin.mcp_servers
            ],
        }
    )


class PluginCatalog(Protocol):
    """List the plugins of `sources`, such as the AI Registry's, as the Session's user.

    Each comes back pinned to one version, with its metadata only: the Runtime keeps them
    until the Session's plugins change, and the `PluginMount` gets their files at their first
    use. Raises when the listing fails: the Runtime leaves a notice and goes on without them.
    """

    async def list_plugins(
        self, sources: list[PluginSourceDefinition]
    ) -> list[PluginDefinition]: ...


class PluginMountingSkillHost:
    """A `SkillHost` that mounts a plugin before it reads one of the plugin's skills."""

    def __init__(
        self,
        host: SkillHost,
        mount: PluginMount,
        materialization: SessionMaterialization,
    ) -> None:
        self._host = host
        self._mount = mount
        self._materialization = materialization

    @property
    def workspace(self) -> str:
        return self._host.workspace

    async def pin_registry_skills(
        self, sources: list[RegistrySkillSource]
    ) -> list[RegistrySkillPin]:
        return await self._host.pin_registry_skills(sources)

    async def fetch_registry_skills(
        self, pins: list[RegistrySkillPin]
    ) -> list[RegistrySkillContent]:
        return await self._host.fetch_registry_skills(pins)

    async def write_materialized_skills(self, request: SkillWriteRequest) -> None:
        await self._host.write_materialized_skills(request)

    async def verify_materialized_skills(self, request: SkillVerificationRequest) -> bool:
        return await self._host.verify_materialized_skills(request)

    async def read_materialized_skill(self, request: SkillReadRequest) -> bytes:
        plugin = self._materialization.plugin_for_path(request.path)
        if plugin is None:
            return await self._host.read_materialized_skill(request)
        mounted_root = await self._mount.mount(plugin.target)
        # A sandbox may place the files elsewhere than the plugin's root: read them there.
        located = f"{mounted_root}{request.path[len(plugin.root) :]}"
        return await self._host.read_materialized_skill(
            request.model_copy(update={"path": located})
        )


__all__ = ["PluginMount", "PluginMountingSkillHost", "located_plugin"]
