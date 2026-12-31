"""Canonical sandbox folder roots and path builders.

Every absolute sandbox folder root lives here exactly once. All other modules import from this
module rather than defining their own literals, so a root moves in one place.
"""

DEFAULT_WORKSPACE = "/workspace"
"""The sandbox folder the agent works in."""

HARNESS_FILES_ROOT = "/harness-files"
"""The sandbox root under which the Harness writes each Session's files."""

SANDBOX_FILES_ROOT = "/tmp/agent-files"  # noqa: S108
"""The sandbox folder that holds the folder a container driver resolves for each files namespace.

The file tools reach only the workspace and ``/tmp``, so it is a folder of ``/tmp``.
"""

# SANDBOX_FILES_ROOT before it moved. Skill catalogs saved then name it: a Session keeps its catalog
# across Continue-As-New, and its children inherit it. A driver writes the folder of it that such a
# catalog names as it is named, so the skills are where the catalog says.
# TODO(previous-files-root): remove it, with each use tagged so, once no Session started on a build
# that wrote here (mistralai-agents 1.2.0rc2 or earlier, or a worker built from this repo before
# the move) can still run. Its lifetime limit, counted from its first run, ends it: within 7 days
# on a managed worker, a year on a self-hosted one. A worker still on such a build must drain its
# Sessions before it upgrades past the release that removes this; that release's changelog says so.
PREVIOUS_SANDBOX_FILES_ROOT = "/tmp/vibe-harness-files"  # noqa: S108

PLUGINS_ROOT = "/plugins"
"""Sandbox path every mounted plugin lives under, at `<name>/<version>`. Outside the workdir, as
skills are, so nothing the model does in its workspace changes a plugin."""

PLUGIN_DATA_ROOT = "/plugin-data"
"""Sandbox path of the folders plugins may write to, one per plugin name, kept across versions."""

SKILLS_ROOT = "/skills"
"""Sandbox path every skill folder lives under. It is outside the workdir, so nothing the model
does in its workspace can commit, change or delete a skill."""

SUBAGENT_SKILLS_ROOT = "/subagent-skills"
"""Sandbox path a child Session writes its own skills under, in a folder named after the Session.
The root's ``/skills`` stays untouched while other Sessions of the tree read it."""

LINKED_SKILLS_ROOT = "/linked-skills"
"""The sandbox namespace linked skills are written under, ``<root>/<id>/<version>/<name>``;
drivers may relocate it."""

SESSION_INPUTS_ROOT = "/session-inputs"
"""The logical sandbox root of uploaded Session Files; each driver declares where it lives."""

OCR_TOOL_RESULTS_ROOT = "/tool-results/ocr"
"""The sandbox folder the artifacts of one OCR document go under, ``<root>/<sha256>``;
drivers relocate it."""

MANAGED_SANDBOX_ROOTS: frozenset[str] = frozenset(
    {
        DEFAULT_WORKSPACE,
        HARNESS_FILES_ROOT,
        SANDBOX_FILES_ROOT,
        PREVIOUS_SANDBOX_FILES_ROOT,
        PLUGINS_ROOT,
        PLUGIN_DATA_ROOT,
        SKILLS_ROOT,
        SUBAGENT_SKILLS_ROOT,
        LINKED_SKILLS_ROOT,
        SESSION_INPUTS_ROOT,
        OCR_TOOL_RESULTS_ROOT,
    }
)
"""Every canonical sandbox folder root. No other module defines these as string literals."""


def plugin_root(name: str, version: str) -> str:
    """The sandbox folder the plugin `name` at `version` is mounted in."""
    return f"{PLUGINS_ROOT}/{name}/{version}"


def plugin_data_root(name: str) -> str:
    """The sandbox folder the plugin `name` may write to: its `${PLUGIN_DATA}`."""
    return f"{PLUGIN_DATA_ROOT}/{name}"


def session_files_root(session_id: str) -> str:
    """The sandbox folder the Harness writes one Session's files under."""
    return f"{HARNESS_FILES_ROOT}/{session_id}"


__all__ = [
    "DEFAULT_WORKSPACE",
    "HARNESS_FILES_ROOT",
    "SANDBOX_FILES_ROOT",
    "PREVIOUS_SANDBOX_FILES_ROOT",
    "PLUGINS_ROOT",
    "PLUGIN_DATA_ROOT",
    "SKILLS_ROOT",
    "SUBAGENT_SKILLS_ROOT",
    "LINKED_SKILLS_ROOT",
    "SESSION_INPUTS_ROOT",
    "OCR_TOOL_RESULTS_ROOT",
    "MANAGED_SANDBOX_ROOTS",
    "plugin_root",
    "plugin_data_root",
    "session_files_root",
]
