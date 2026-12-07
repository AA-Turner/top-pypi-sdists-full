"""Project service: container for tasks, goals, subagents, and knowledge."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from agntspace.infra.timezone import local_today, now_local
from agntspace.text.sections import (
    append_to_section,
    extract_section,
    replace_section,
)
from agntspace.vault.reader import (
    VaultDocument,
    VaultReader,
    dump_frontmatter,
    load_frontmatter,
    set_frontmatter_field,
    set_frontmatter_fields,
)
from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)

STATUSES = ("active", "on_hold", "completed", "archived")

# Directory under projects/ that holds cluster files, never a project.
# list_projects skips it; create/rename refuse it as a project slug.
CLUSTER_DIR = "_clusters"

# Chip colors. Presentation tokens only — the UI maps each name onto theme
# variables. Not a content policy.
CLUSTER_COLORS = (  # arch:deterministic — chip color tokens
    "slate", "blue", "green", "amber", "violet", "rose", "teal", "orange",
)

_RESERVED_PROJECT_SLUGS = frozenset({CLUSTER_DIR})


class ClusterExistsError(ValueError):
    """``create_cluster`` was asked for a cluster that already exists.

    Create never overwrites. ``slug`` / ``title`` name the existing cluster
    so a caller can offer it instead of a bare refusal.
    """

    def __init__(self, slug: str, title: str = "") -> None:
        self.slug = slug
        self.title = title or slug
        super().__init__(f"Cluster already exists: {slug}")


class ClusterNotFoundError(LookupError):
    """A project was pointed at a cluster slug that is not on disk."""

    def __init__(self, slug: str) -> None:
        self.slug = slug
        super().__init__(f"Cluster not found: {slug}")


class ProjectMergeError(ValueError):
    """A merge was refused before anything was written.

    ``reason`` is a stable code the API and the agent tool both return:
    ``same_project``, ``not_found``, ``reserved``.
    """

    def __init__(self, reason: str, message: str, *, slug: str = "") -> None:
        self.reason = reason
        self.slug = slug
        super().__init__(message)


class ProjectExistsError(ValueError):
    """``create_project`` was asked for a project that already exists.

    Create NEVER overwrites: until 2026-09-25 it wrote PROJECT.md
    unconditionally, so a second "Boat" replaced the first one's
    description, milestones, links and log. A ``ValueError`` so the callers
    that already treat one as a refusal keep doing so; ``slug`` / ``title``
    / ``status`` name the existing project, so a caller can offer it
    instead of a bare "no".
    """

    def __init__(self, slug: str, title: str = "", status: str = "") -> None:
        self.slug = slug
        self.title = title or slug
        self.status = status or "active"
        super().__init__(f"Project already exists: {slug}")


def project_slug_from_path(path: str) -> str:
    """The slug of the project whose ``PROJECT.md`` path ``create_project``
    returned (``projects/<slug>/PROJECT.md``).

    The one reader of that shape, so nobody re-derives a slug from the
    title: three callers did, three different ways, and the agent tool's
    (``lower().replace(" ", "-")``) named a project that did not exist for
    any title with punctuation in it.
    """
    return PurePosixPath(path).parent.name


# The BODY of a new PROJECT.md. The frontmatter is never a text template: it
# is emitted by the YAML emitter (`dump_frontmatter`), so a title holding a
# `"` or a `: ` is a value, not a syntax error (CLAUDE.md "FRONTMATTER IS
# EMITTED, NEVER INTERPOLATED").
_PROJECT_BODY = """## Description

{description}

## Milestones


## Log
- {timestamp} — Project created.
"""

_CLUSTER_BODY = """## Description

{description}
"""


def _as_int(value: object, default: int) -> int:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _cluster_color(value: object) -> str:
    text = str(value or "")
    return text if text in CLUSTER_COLORS else CLUSTER_COLORS[0]


def _as_str_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value if str(item).strip()]
    return []


def _union_list(left: object, right: object) -> list[str]:
    merged: list[str] = []
    for item in _as_str_list(left) + _as_str_list(right):
        if item not in merged:
            merged.append(item)
    return merged


def _meaningful_description(text: str) -> str:
    cleaned = text.strip()
    if cleaned in ("", "No description yet."):
        return ""
    return cleaned


def _append_new_lines(existing: str, incoming: str) -> str | None:
    """Lines in ``incoming`` that are not already in ``existing``.

    None when there is nothing to add, so the caller leaves the section
    alone instead of rewriting it.
    """
    have = {line.strip() for line in existing.splitlines() if line.strip()}
    extra = [
        line.rstrip() for line in incoming.splitlines()
        if line.strip() and line.strip() not in have
    ]
    if not extra:
        return None
    base = existing.rstrip()
    addition = "\n".join(extra)
    return f"{base}\n{addition}" if base else addition


def _unique_filename(dest_dir: Path, name: str) -> str:
    if not (dest_dir / name).exists():
        return name
    stem = Path(name).stem
    suffix = Path(name).suffix
    for number in range(2, 1000):
        candidate = f"{stem}-{number}{suffix}"
        if not (dest_dir / candidate).exists():
            return candidate
    raise ProjectMergeError(
        "collision", f"Could not place '{name}' without overwriting a file.",
    )

class ProjectService:
    """Manages project files in vault/projects/."""

    def __init__(self, vault_reader: VaultReader, vault_writer: VaultWriter) -> None:
        self._reader = vault_reader
        self._writer = vault_writer
        # Post-wired in main.py so project/goal/task relationships land in the
        # graph the moment a file is written, not on the next full rebuild.
        self._graph = None  # type: ignore[assignment]

    def _refresh_graph(self) -> None:
        """Refresh structural triples if the graph is wired."""
        if self._graph is not None:
            try:
                self._graph.refresh_structural_triples()
            except Exception as exc:  # pragma: no cover
                log.debug("Graph structural refresh failed: %s", exc)

    def _resolve(self, relative_path: str):
        """Resolve a logical vault path to a physical Path."""
        if self._reader.paths:
            return self._reader.paths.resolve(relative_path)
        return self._reader._vault_dir / relative_path  # noqa: SLF001

    def create_project(
        self,
        title: str,
        description: str = "",
        target_date: str = "",
        related_goals: list[str] | None = None,
        assigned_agents: list[str] | None = None,
        linked_kbs: list[str] | None = None,
        cluster: str = "",
        parent: str = "",
    ) -> str:
        """Create a new project. Returns the relative vault path
        (``projects/<slug>/PROJECT.md`` — read the slug back with
        :func:`project_slug_from_path`).

        Raises :class:`ProjectExistsError` when the name's project already
        exists — create never overwrites one — and ``ValueError`` for a
        name with no letter or digit in it, whose empty slug would otherwise
        reach the path resolver as ``projects//PROJECT.md``.
        ``cluster`` is a cluster slug; an unknown one raises
        :class:`ClusterNotFoundError` before anything is written.
        """
        slug = self._slugify(title)
        if not slug:
            raise ValueError("A project name needs at least one letter or digit.")
        if slug in _RESERVED_PROJECT_SLUGS:
            raise ValueError("That name is reserved.")
        existing = self.get_project(slug)
        if existing is not None:
            raise ProjectExistsError(
                slug,
                title=str(existing.metadata.get("title") or slug),
                status=str(existing.metadata.get("status") or "active"),
            )
        cluster_slug = (cluster or "").strip()
        if cluster_slug and self.get_cluster(cluster_slug) is None:
            raise ClusterNotFoundError(cluster_slug)
        parent = (parent or "").strip()
        if parent:
            self.validate_parent(slug, parent)
        path = f"projects/{slug}/PROJECT.md"
        # LOCAL: both uses are display — the `created:` frontmatter date and
        # the first `## Log` line. append_log() stamps every later line with
        # now_local(), so a UTC first line made the log read backwards.
        now = now_local()
        metadata = {
            "title": title,
            "entity_type": "project",
            "status": "active",
            "created": now.strftime("%Y-%m-%d"),
            "target_date": target_date,
            "related_goals": list(related_goals or []),
            "assigned_agents": list(assigned_agents or []),
            "linked_kbs": list(linked_kbs or []),
            "cluster": cluster_slug,
        }
        if parent:
            metadata["parent"] = parent
        body = _PROJECT_BODY.format(
            description=description or "No description yet.",
            timestamp=now.strftime("%Y-%m-%d %H:%M"),
        )
        self._write_project_md(slug, dump_frontmatter(metadata, body))
        if parent:
            self._append_log(slug, f"Sub-project of {parent}.")
        # Create project sub-directories. 2026-04-27: `notes/` removed from
        # project bases — wiki/ classifies everything via the agent. Project
        # bases also gain `wiki/`, `library/`, `inbox/` so they're fully
        # wikized like main + dedicated bases (see plan-knowledge-architecture-v3.md).
        # 2026-09-03 (bots B1): `workspace/` (a bot's durable working directory —
        # clones, builds, drafts) + `downloads/` beside `output/`; run_command
        # and the workspace_* tools are confined to these.
        for sub in ("tasks", "output", "wiki", "library", "inbox", "workspace", "downloads"):
            gitkeep = f"projects/{slug}/{sub}/.gitkeep"
            self._writer.write(gitkeep, "", contract_action="modify_project")
        self._refresh_graph()
        return path

    def get_project(self, slug: str) -> VaultDocument | None:
        """Get a project by slug."""
        path = f"projects/{slug}/PROJECT.md"
        if not self._reader.exists(path):
            return None
        return self._reader.read(path)

    def list_projects(self, status_filter: str | None = None) -> list[dict]:
        """List all projects, optionally filtered by status."""
        projects_dir = self._resolve("projects")
        if not projects_dir.is_dir():
            return []

        results = []
        for child in sorted(projects_dir.iterdir()):
            if not child.is_dir():
                continue
            # Cluster files live here. A PROJECT.md dropped into that folder
            # is still not a project.
            if child.name == CLUSTER_DIR:
                continue
            project_file = child / "PROJECT.md"
            if not project_file.is_file():
                continue
            slug = child.name
            doc = self._reader.read(f"projects/{slug}/PROJECT.md")
            meta = doc.metadata
            status = meta.get("status", "active")
            if status_filter and status != status_filter:
                continue
            try:
                updated_at = datetime.fromtimestamp(
                    project_file.stat().st_mtime, UTC
                ).isoformat()
            except OSError:
                updated_at = ""
            results.append({
                "slug": slug,
                "title": meta.get("title", slug),
                "status": status,
                "created": meta.get("created", ""),
                "target_date": meta.get("target_date", ""),
                "related_goals": meta.get("related_goals", []) or [],
                "assigned_agents": meta.get("assigned_agents", []) or [],
                "linked_kbs": meta.get("linked_kbs", []) or [],
                "cluster": str(meta.get("cluster") or ""),
                "parent": str(meta.get("parent") or ""),
                "client": str(meta.get("client") or ""),
                "updated_at": updated_at,
            })
        return results

    def validate_parent(self, slug: str, parent: str) -> None:
        """Refuse a parent that would make more than one level of sub-projects.

        Empty ``parent`` is always valid (it clears the link). The child does
        not have to exist yet, so create can validate before it writes.
        """
        parent = (parent or "").strip()
        if not parent:
            return
        if parent == slug:
            raise ValueError("project_parent_self")
        parent_doc = self.get_project(parent)
        if parent_doc is None:
            raise ValueError("project_parent_missing")
        if str(parent_doc.metadata.get("parent") or "").strip():
            raise ValueError("project_parent_nested")
        for item in self.list_projects():
            if str(item.get("parent") or "") == slug:
                raise ValueError("project_parent_has_children")

    def set_parent(self, slug: str, parent: str) -> None:
        """Set or clear the one-level sub-project link on PROJECT.md."""
        if self.get_project(slug) is None:
            raise FileNotFoundError(f"Project not found: {slug}")
        parent = (parent or "").strip()
        self.validate_parent(slug, parent)
        self._update_metadata(slug, "parent", parent)
        if parent:
            self._append_log(slug, f"Sub-project of {parent}.")
        else:
            self._append_log(slug, "Cleared sub-project parent.")

    def update_status(self, slug: str, new_status: str) -> None:
        """Update a project's status."""
        if new_status not in STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        self._update_metadata(slug, "status", new_status)
        self._append_log(slug, f"Status changed to {new_status}.")

    def update_project(
        self,
        slug: str,
        title: str | None = None,
        description: str | None = None,
        target_date: str | None = None,
        related_goals: list[str] | None = None,
        assigned_agents: list[str] | None = None,
        linked_kbs: list[str] | None = None,
        client: str | None = None,
    ) -> None:
        """Update project fields.

        ``client`` is the slug of a card in the contacts collection; ``""``
        clears it. A sub-project without a client of its own reports under its
        parent's. The caller checks the card exists.

        Every frontmatter field goes through the YAML emitter. These were
        regex substitutions that only matched the quoted form this service
        writes at create (``title: "..."``) — but the status write (and a
        KB rename, and a hand edit in Obsidian) re-emits the block
        unquoted, after which every title and target-date edit matched
        nothing, wrote the file back unchanged, and returned success: the
        panel said "Saved" and nothing was (live on dehler-38, 2026-09-25).
        The list regexes' ``\\s*`` also spanned newlines, so a block-style
        list with two items kept its second as a stray line.
        """
        path = f"projects/{slug}/PROJECT.md"
        doc = self._reader.read(path)
        content = doc.raw

        fields: dict = {}
        if title is not None:
            fields["title"] = title
        if target_date is not None:
            fields["target_date"] = target_date
        if related_goals is not None:
            fields["related_goals"] = list(related_goals)
        if assigned_agents is not None:
            fields["assigned_agents"] = list(assigned_agents)
        if linked_kbs is not None:
            fields["linked_kbs"] = list(linked_kbs)
        if client is not None:
            fields["client"] = client.strip()
        if fields:
            content = set_frontmatter_fields(content, fields)
        if description is not None:
            content = replace_section(content, "Description", description)

        self._write_project_md(slug, content)
        # Edge-affecting changes (goals/agents lists, title) need a refresh.
        if related_goals is not None or assigned_agents is not None or title is not None:
            self._refresh_graph()

    def add_milestone(self, slug: str, milestone: str) -> None:
        """Add a milestone to the project."""
        path = f"projects/{slug}/PROJECT.md"
        doc = self._reader.read(path)
        now = local_today()
        line = f"- [ ] {milestone} (added {now})"
        self._write_project_md(slug, append_to_section(doc.raw, "Milestones", line))
        self._append_log(slug, f"Milestone added: {milestone}")

    def add_log(self, slug: str, note: str) -> None:
        """Add a log entry."""
        self._append_log(slug, note)

    def get_project_detail(self, slug: str) -> dict | None:
        """Get full project detail including content sections."""
        doc = self.get_project(slug)
        if not doc:
            return None
        meta = doc.metadata
        return {
            "slug": slug,
            "title": meta.get("title", slug),
            "status": meta.get("status", "active"),
            "created": meta.get("created", ""),
            "target_date": meta.get("target_date", ""),
            "related_goals": meta.get("related_goals", []) or [],
            "assigned_agents": meta.get("assigned_agents", []) or [],
            "linked_kbs": meta.get("linked_kbs", []) or [],
            "cluster": str(meta.get("cluster") or ""),
            "parent": str(meta.get("parent") or ""),
            "client": str(meta.get("client") or ""),
            "description": self._extract_section(doc.content, "Description"),
            "milestones": self._extract_section(doc.content, "Milestones"),
            "log": self._extract_section(doc.content, "Log"),
        }

    def rename_project(self, slug: str, new_title: str) -> dict:
        """Rename a project: move dir, update title, rewrite task project field."""
        import shutil

        old_dir = self._resolve(f"projects/{slug}")
        if not old_dir.is_dir():
            raise FileNotFoundError(f"Project not found: {slug}")

        new_slug = self._slugify(new_title)
        if not new_slug:
            raise ValueError("New title produces an empty slug")
        if new_slug in _RESERVED_PROJECT_SLUGS:
            raise ValueError("That name is reserved.")

        # Refuse a collision BEFORE writing anything: this used to rewrite
        # the title first, so a refused rename still renamed.
        new_dir = self._resolve(f"projects/{new_slug}")
        if new_slug != slug and new_dir.exists():
            raise ValueError(f"Project already exists: {new_slug}")

        # The title through the emitter, under the route's contract action.
        # The write used to declare no contract_action, which the VaultWriter
        # guard refuses inside a request scope — every rename from the UI
        # was a 500 (measured 2026-09-25 under the real middlewares).
        doc = self._reader.read(f"projects/{slug}/PROJECT.md")
        self._write_project_md(slug, set_frontmatter_field(doc.raw, "title", new_title))

        if new_slug == slug:
            self._refresh_graph()
            return {"slug": slug, "tasks_updated": 0}

        shutil.move(str(old_dir), str(new_dir))

        # Rewrite task project field in files that moved
        tasks_dir = new_dir / "tasks"
        tasks_updated = 0
        if tasks_dir.is_dir():
            for task_file in tasks_dir.glob("*.md"):
                task_path = f"projects/{new_slug}/tasks/{task_file.name}"
                try:
                    tdoc = self._reader.read(task_path)
                    self._writer.write(
                        task_path,
                        set_frontmatter_field(tdoc.raw, "project", new_slug),
                        contract_action="modify_project",
                    )
                    tasks_updated += 1
                except Exception:  # noqa: BLE001 — one bad task never blocks the rename
                    log.warning(
                        "rename %s -> %s: could not repoint task %s",
                        slug, new_slug, task_file.name, exc_info=True,
                    )

        self._refresh_graph()
        return {"slug": new_slug, "tasks_updated": tasks_updated}

    def delete_project(self, slug: str) -> None:
        """Delete a project directory and clean up KB wiki project pages."""
        import shutil

        # Clean up wiki/projects/{slug}/ in all KBs that may have project pages
        agnt_kb_dir = self._resolve("knowledge")
        if agnt_kb_dir.is_dir():
            for kb_dir in agnt_kb_dir.iterdir():
                if not kb_dir.is_dir():
                    continue
                project_wiki_dir = kb_dir / "wiki" / "projects" / slug
                if project_wiki_dir.is_dir():
                    shutil.rmtree(project_wiki_dir)

        projects_dir = self._resolve(f"projects/{slug}")
        if projects_dir.is_dir():
            shutil.rmtree(projects_dir)

        # Retract structural triples now that the files are gone.
        self._refresh_graph()

    def merge_recorded(self, into: str, source: str) -> bool:
        """True when ``into`` already carries the merge note for ``source``.

        The note is written before files move, so a retry can tell a
        finished fold from a project that was never merged.
        """
        doc = self.get_project(into)
        if doc is None or not source:
            return False
        return f"({source}) into this project." in self._extract_section(doc.content, "Log")

    def pending_task_renames(self, into: str) -> dict[str, str]:
        """Task slugs renamed during a merge that focus has not caught up with.

        ``renamed_from`` is removed once the focus sessions move. A crash
        between the file rename and that update leaves the field, and the
        next attempt reads it back.
        """
        tasks_dir = self._resolve(f"projects/{into}/tasks")
        if not tasks_dir.is_dir():
            return {}
        found: dict[str, str] = {}
        for path in sorted(tasks_dir.glob("*.md")):
            doc = self._reader.read(f"projects/{into}/tasks/{path.name}")
            old = str(doc.metadata.get("renamed_from") or "").strip()
            if old:
                found[old] = path.stem
        return found

    def clear_task_renames(self, into: str, new_slugs: list[str]) -> None:
        """Drop ``renamed_from`` once focus sessions point at the new slug."""
        for slug in new_slugs:
            logical = f"projects/{into}/tasks/{slug}.md"
            if not self._reader.exists(logical):
                continue
            doc = self._reader.read(logical)
            if "renamed_from" not in doc.metadata:
                continue
            metadata, body = load_frontmatter(doc.raw)
            metadata.pop("renamed_from", None)
            self._writer.write(
                logical, dump_frontmatter(metadata, body),
                contract_action="modify_project",
            )

    def merge_into(self, source: str, into: str) -> dict:
        """Fold ``source``'s files and PROJECT.md into ``into``, then remove it.

        The survivor keeps its title, slug, and status. Goals, agents, and
        knowledge bases are united. A blank target date or cluster is filled
        from the source so the work does not silently lose its date or its
        group. The source description, milestones, and log are appended.
        Every child of the source directory moves, not only the known
        subfolders. Two files with the same name: the survivor's file stays
        and the incoming one is renamed ``stem-2``. Task files record
        ``renamed_from`` so focus sessions can follow the new slug.

        Idempotent after the fold note is written: a retry does not append
        the description twice, and files already moved are left where they are.
        """
        import shutil

        if not source or not into or source == into:
            raise ProjectMergeError(
                "same_project",
                "Choose two different projects. Nothing was merged.",
            )
        if source in _RESERVED_PROJECT_SLUGS or into in _RESERVED_PROJECT_SLUGS:
            raise ProjectMergeError(
                "reserved", "That name is reserved. Nothing was merged.",
            )
        source_doc = self.get_project(source)
        into_doc = self.get_project(into)
        if source_doc is None:
            raise ProjectMergeError(
                "not_found",
                f"No project '{source}'. Nothing was merged.",
                slug=source,
            )
        if into_doc is None:
            raise ProjectMergeError(
                "not_found",
                f"No project '{into}'. Nothing was merged.",
                slug=into,
            )

        source_title = str(source_doc.metadata.get("title") or source)
        into_title = str(into_doc.metadata.get("title") or into)
        folded = self._fold_project_record(source, into, source_title)
        stats: dict = {"files_moved": 0, "task_renames": {}}
        source_dir = self._resolve(f"projects/{source}")
        into_dir = self._resolve(f"projects/{into}")
        if source_dir.is_dir():
            for child in sorted(source_dir.iterdir(), key=lambda path: path.name):
                if child.name == "PROJECT.md":
                    continue
                if child.is_dir():
                    self._absorb_tree(
                        child, into_dir / child.name,
                        f"projects/{into}/{child.name}",
                        tasks_level=(child.name == "tasks"),
                        source=source, into=into, stats=stats,
                    )
                elif child.is_file():
                    self._place_file(
                        child, into_dir, f"projects/{into}",
                        tasks_level=False, source=source, into=into, stats=stats,
                    )
            shutil.rmtree(source_dir)

        knowledge = self._resolve("knowledge")
        if knowledge.is_dir():
            for kb_dir in sorted(knowledge.iterdir(), key=lambda path: path.name):
                if not kb_dir.is_dir():
                    continue
                wiki_source = kb_dir / "wiki" / "projects" / source
                if not wiki_source.is_dir():
                    continue
                wiki_into = kb_dir / "wiki" / "projects" / into
                self._absorb_tree(
                    wiki_source, wiki_into,
                    f"knowledge/{kb_dir.name}/wiki/projects/{into}",
                    tasks_level=False, source=source, into=into, stats=stats,
                )
                shutil.rmtree(wiki_source)

        self._refresh_graph()
        return {
            "source": source,
            "into": into,
            "source_title": source_title,
            "into_title": into_title,
            "folded": folded,
            "files_moved": stats["files_moved"],
            "task_renames": dict(stats["task_renames"]),
        }

    def _fold_project_record(self, source: str, into: str, source_title: str) -> bool:
        """Write the survivor's PROJECT.md. False when this merge is already recorded."""
        if self.merge_recorded(into, source):
            return False
        source_doc = self._reader.read(f"projects/{source}/PROJECT.md")
        into_doc = self._reader.read(f"projects/{into}/PROJECT.md")
        source_meta = source_doc.metadata
        into_meta = into_doc.metadata
        fields: dict = {}
        if (
            not str(into_meta.get("target_date") or "").strip()
            and str(source_meta.get("target_date") or "").strip()
        ):
            fields["target_date"] = str(source_meta.get("target_date"))
        if (
            not str(into_meta.get("cluster") or "").strip()
            and str(source_meta.get("cluster") or "").strip()
        ):
            fields["cluster"] = str(source_meta.get("cluster"))
        for key in ("related_goals", "assigned_agents", "linked_kbs"):
            merged = _union_list(into_meta.get(key), source_meta.get(key))
            if merged != _as_str_list(into_meta.get(key)):
                fields[key] = merged
        content = set_frontmatter_fields(into_doc.raw, fields) if fields else into_doc.raw

        source_description = _meaningful_description(
            self._extract_section(source_doc.content, "Description"),
        )
        into_description = _meaningful_description(
            self._extract_section(content, "Description"),
        )
        if source_description and source_description not in into_description:
            combined = (
                f"{into_description}\n\n{source_description}".strip()
                if into_description else source_description
            )
            content = replace_section(content, "Description", combined)

        source_milestones = self._extract_section(source_doc.content, "Milestones")
        milestone_body = _append_new_lines(
            self._extract_section(content, "Milestones"), source_milestones,
        )
        if milestone_body is not None:
            content = replace_section(content, "Milestones", milestone_body.strip())

        source_log = self._extract_section(source_doc.content, "Log")
        log_body = _append_new_lines(self._extract_section(content, "Log"), source_log)
        if log_body is not None:
            content = replace_section(content, "Log", log_body.strip())

        timestamp = now_local().strftime("%Y-%m-%d %H:%M")
        note = (
            f"- {timestamp} — Merged '{source_title}' ({source}) into this project."
        )
        content = append_to_section(content, "Log", note)
        self._write_project_md(into, content)
        return True

    def _absorb_tree(
        self,
        src: Path,
        dest: Path,
        logical_dir: str,
        *,
        tasks_level: bool,
        source: str,
        into: str,
        stats: dict,
    ) -> None:
        dest.mkdir(parents=True, exist_ok=True)
        if not src.is_dir():
            return
        for child in sorted(src.iterdir(), key=lambda path: path.name):
            if child.is_dir():
                self._absorb_tree(
                    child, dest / child.name, f"{logical_dir}/{child.name}",
                    tasks_level=False, source=source, into=into, stats=stats,
                )
            elif child.is_file():
                self._place_file(
                    child, dest, logical_dir,
                    tasks_level=tasks_level, source=source, into=into, stats=stats,
                )

    def _place_file(
        self,
        src: Path,
        dest_dir: Path,
        logical_dir: str,
        *,
        tasks_level: bool,
        source: str,
        into: str,
        stats: dict,
    ) -> None:
        if src.name == ".gitkeep" and (dest_dir / ".gitkeep").exists():
            return
        dest_dir.mkdir(parents=True, exist_ok=True)
        name = _unique_filename(dest_dir, src.name)
        target = dest_dir / name
        import shutil
        shutil.move(str(src), str(target))
        stats["files_moved"] += 1
        if not name.endswith(".md"):
            return
        logical = f"{logical_dir}/{name}"
        try:
            doc = self._reader.read(logical)
        except Exception:
            log.warning("merge: could not read %s after moving it", logical, exc_info=True)
            return
        fields: dict = {}
        if str(doc.metadata.get("project") or "") == source:
            fields["project"] = into
        if tasks_level:
            old_slug = Path(src.name).stem
            new_slug = Path(name).stem
            if old_slug != new_slug:
                fields["renamed_from"] = old_slug
                stats["task_renames"][old_slug] = new_slug
        if not fields:
            return
        self._writer.write(
            logical, set_frontmatter_fields(doc.raw, fields),
            contract_action="modify_project",
        )

    def list_output_files(self, slug: str) -> list[dict]:
        """List files in a project's output/ directory with companion metadata."""
        import frontmatter  # type: ignore[import-untyped]

        out_dir = self._resolve(f"projects/{slug}/output")
        if not out_dir.is_dir():
            return []

        results: list[dict] = []
        seen_companions: set[str] = set()

        for f in sorted(out_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if f.name.startswith(".") or not f.is_file() or f.is_symlink():
                continue
            # Skip companion .md files (they are metadata, not primary outputs)
            if f.suffix == ".md" and f.stem.endswith((".pptx", ".docx", ".xlsx", ".pdf", ".html", ".htm")):
                seen_companions.add(f.name)
                continue

            stat = f.stat()
            entry: dict = {
                "filename": f.name,
                "path": str(f.relative_to(self._reader.paths.root_dir)) if self._reader.paths else f.name,
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
                "type": f.suffix.lstrip(".") or "unknown",
            }

            # Read companion .md for metadata if it exists
            companion = f.with_suffix(f.suffix + ".md")
            if companion.exists() and not companion.is_symlink():
                try:
                    post = frontmatter.load(str(companion))
                    entry["output_type"] = post.get("output_type", "")
                    entry["agent"] = post.get("agent", "")
                    entry["ingested"] = post.get("ingested", False)
                    raw_date = post.get("date", "")
                    entry["date"] = str(raw_date) if raw_date else ""
                    entry["title"] = post.get("title", f.stem)
                    entry["has_companion"] = True
                except Exception:
                    entry["title"] = f.stem
                    entry["has_companion"] = False
            else:
                entry["title"] = f.stem
                entry["has_companion"] = False

            results.append(entry)

        return results

    # ── Clusters ──
    #
    # A cluster groups projects (company work, a startup, hobbies). Membership
    # lives on the project (`cluster:` frontmatter). The cluster file is only
    # the group's identity: title, description, order, color. One project
    # belongs to at most one cluster. Deleting a cluster ungroups its
    # projects; it never deletes them.

    def list_clusters(self) -> list[dict]:
        """Every cluster, ordered by ``position`` then title."""
        counts: dict[str, int] = {}
        for project in self.list_projects():
            slug = project.get("cluster") or ""
            if slug:
                counts[slug] = counts.get(slug, 0) + 1

        clusters_dir = self._resolve(f"projects/{CLUSTER_DIR}")
        if not clusters_dir.is_dir():
            return []

        results: list[dict] = []
        for path in sorted(clusters_dir.glob("*.md")):
            if path.name.startswith("."):
                continue
            slug = path.stem
            doc = self._reader.read(self._cluster_rel(slug))
            meta = doc.metadata
            results.append({
                "slug": slug,
                "title": str(meta.get("title") or slug),
                "description": self._extract_section(doc.content, "Description").strip(),
                "position": _as_int(meta.get("position"), 0),
                "color": _cluster_color(meta.get("color")),
                "created": str(meta.get("created") or ""),
                "project_count": counts.get(slug, 0),
            })
        results.sort(key=lambda row: (row["position"], row["title"].lower(), row["slug"]))
        return results

    def get_cluster(self, slug: str) -> VaultDocument | None:
        """The cluster file, or None when that slug is not a cluster."""
        if not slug or "/" in slug or slug.startswith("."):
            return None
        path = self._cluster_rel(slug)
        if not self._reader.exists(path):
            return None
        return self._reader.read(path)

    def create_cluster(self, title: str, description: str = "") -> str:
        """Create a cluster. Returns its slug.

        Raises :class:`ClusterExistsError` when that name's cluster already
        exists, and ``ValueError`` for a name with no letter or digit.
        """
        slug = self._slugify(title)
        if not slug:
            raise ValueError("A cluster name needs at least one letter or digit.")
        existing = self.get_cluster(slug)
        if existing is not None:
            raise ClusterExistsError(
                slug, title=str(existing.metadata.get("title") or slug),
            )
        now = now_local()
        existing_rows = self.list_clusters()
        position = 1 + max((row["position"] for row in existing_rows), default=-1)
        color = CLUSTER_COLORS[len(existing_rows) % len(CLUSTER_COLORS)]
        metadata = {
            "title": title.strip(),
            "entity_type": "project_cluster",
            "author": "user",
            "date": now.strftime("%Y-%m-%d"),
            "created": now.strftime("%Y-%m-%d"),
            "position": position,
            "color": color,
        }
        body = _CLUSTER_BODY.format(description=description.strip())
        self._write_cluster_md(slug, dump_frontmatter(metadata, body))
        return slug

    def update_cluster(
        self,
        slug: str,
        title: str | None = None,
        description: str | None = None,
        color: str | None = None,
    ) -> None:
        """Change a cluster's title, description, or color. The slug stays.

        The slug is the id projects point at. Renaming the title does not
        rewrite every member.
        """
        doc = self.get_cluster(slug)
        if doc is None:
            raise ClusterNotFoundError(slug)
        fields: dict = {}
        if title is not None:
            cleaned = title.strip()
            if not cleaned:
                raise ValueError("A cluster name needs at least one letter or digit.")
            fields["title"] = cleaned
        if color is not None:
            if color not in CLUSTER_COLORS:
                raise ValueError(f"Unknown cluster color: {color}")
            fields["color"] = color
        content = doc.raw
        if fields:
            content = set_frontmatter_fields(content, fields)
        if description is not None:
            content = replace_section(content, "Description", description.strip())
        self._write_cluster_md(slug, content)

    def delete_cluster(self, slug: str) -> list[str]:
        """Delete a cluster and ungroup its projects. Returns those slugs.

        Projects themselves are kept.
        """
        if self.get_cluster(slug) is None:
            raise ClusterNotFoundError(slug)
        cleared: list[str] = []
        for project in self.list_projects():
            if (project.get("cluster") or "") == slug:
                self.set_project_cluster(project["slug"], None, _log=False)
                cleared.append(project["slug"])
        path = self._resolve(self._cluster_rel(slug))
        if path.is_file():
            path.unlink()
        return cleared

    def reorder_clusters(self, slugs: list[str]) -> None:
        """Write ``position`` 0..n-1 in the given order.

        The list must be every current cluster exactly once. A partial list
        would leave two clusters with the same position and a later reorder
        could not tell which one the user meant.
        """
        current = [row["slug"] for row in self.list_clusters()]
        if len(slugs) != len(set(slugs)) or sorted(slugs) != sorted(current):
            raise ValueError("Reorder must list every cluster exactly once.")
        for index, slug in enumerate(slugs):
            doc = self._reader.read(self._cluster_rel(slug))
            self._write_cluster_md(
                slug, set_frontmatter_field(doc.raw, "position", index),
            )

    def set_project_cluster(
        self,
        project_slug: str,
        cluster_slug: str | None,
        *,
        _log: bool = True,
    ) -> str:
        """Move a project into a cluster, or clear it when ``cluster_slug`` is empty.

        Returns the stored slug ("" when ungrouped). Unknown cluster raises
        :class:`ClusterNotFoundError`. Missing project raises ``FileNotFoundError``.
        An assignment that changes nothing does not rewrite the file.
        """
        doc = self.get_project(project_slug)
        if doc is None:
            raise FileNotFoundError(f"Project not found: {project_slug}")
        target = (cluster_slug or "").strip()
        label = ""
        if target:
            cluster = self.get_cluster(target)
            if cluster is None:
                raise ClusterNotFoundError(target)
            label = str(cluster.metadata.get("title") or target)
        current = str(doc.metadata.get("cluster") or "")
        if current == target:
            return target
        self._update_metadata(project_slug, "cluster", target)
        if _log:
            if target:
                self._append_log(project_slug, f"Moved into cluster {label}.")
            else:
                self._append_log(project_slug, "Removed from its cluster.")
        return target

    # ── Internal ──

    def _update_metadata(self, slug: str, key: str, value) -> None:
        """Set one PROJECT.md frontmatter key, escaped by the YAML emitter.

        Was a bare ``f"{key}: {value}"`` regex substitution that wasn't even
        scoped to the frontmatter block — a body line starting with ``status:``
        was an equally good match.
        """
        doc = self._reader.read(f"projects/{slug}/PROJECT.md")
        self._write_project_md(slug, set_frontmatter_field(doc.raw, key, value))

    def _cluster_rel(self, slug: str) -> str:
        return f"projects/{CLUSTER_DIR}/{slug}.md"

    def _write_cluster_md(self, slug: str, content: str) -> None:
        if not content.endswith("\n"):
            content += "\n"
        self._writer.write(
            self._cluster_rel(slug), content, contract_action="modify_project",
        )

    def _write_project_md(self, slug: str, content: str) -> None:
        """The one writer of a project's PROJECT.md. The file always ends in
        a newline — the YAML emitter strips it, and a file ending mid-line
        is what used to make an appended log line miss its section."""
        if not content.endswith("\n"):
            content += "\n"
        self._writer.write(
            f"projects/{slug}/PROJECT.md", content, contract_action="modify_project",
        )

    def _append_log(self, slug: str, note: str) -> None:
        doc = self._reader.read(f"projects/{slug}/PROJECT.md")
        timestamp = now_local().strftime("%Y-%m-%d %H:%M")
        self._write_project_md(
            slug, append_to_section(doc.raw, "Log", f"- {timestamp} — {note}"),
        )

    @staticmethod
    def _extract_section(content: str, heading: str) -> str:
        """The text of every ``## <heading>`` section, joined in order.

        Joined rather than first-only: the old log append could leave a
        project with two ``## Log`` sections, and reading only the first
        hid every entry after it (dehler-38's "Status changed to archived").
        The file is left as the user has it; the reader stops hiding it.
        """
        return extract_section(content, heading)

    @staticmethod
    def _slugify(text: str) -> str:
        slug = text.lower().strip()
        slug = re.sub(r"[^\w\s-]", "", slug)
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = re.sub(r"-+", "-", slug)
        return slug[:60].strip("-")
