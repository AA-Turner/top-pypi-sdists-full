"""The view vocabulary both agent surfaces (MCP, page generation) speak, and the MCP's renamed tools and moved
views; generated into agent/. Imports only the standard library. Coverage may differ per surface, spelling may not. Why: DESIGN.md.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ..compat import StrEnum


class ViewKind(StrEnum):
    """Entities a view can be taken on.

    The shared noun list. A surface serves a subset of it and a contract test
    holds each surface to its subset, so one surface adding a kind never
    silently changes another's vocabulary.
    """

    PROJECT = "project"
    EXPERIMENT = "experiment"
    RUN = "run"
    #: One titled sub-note (0146), by its own id (the one catalog rows and sub-note lists carry).
    #: Card-only: the card is the document (title, body, headroom); history stays on the dashboard.
    SUB_NOTE = "sub_note"
    ARTIFACT = "artifact"
    #: One paper (0152) a research project was built from. A kind, not a filter on `papers`: it has its
    #: own row, distilled record and citation identity (`source_ref.paper_id`).
    PAPER = "paper"
    GROUP = "group"
    SESSION = "session"
    #: The tenant's one shared note. MCP-only: the assistant gets it in its system prompt every turn
    #: (`render_team_note`), and its cap is the assistant's whole tool-result budget.
    TEAM_NOTE = "team-note"
    #: The data catalog (C3/C4): a team dataset and its versions, an external source, a checkpoint.
    #: Reached by prefix ref only (`app/catalog/refs.py`). MCP-only today.
    DATASET = "dataset"
    SOURCE = "source"
    CHECKPOINT = "checkpoint"
    #: One research thread, by its id or `PROJECT#12`. MCP-only; `probe thread` writes.
    THREAD = "thread"


class View(StrEnum):
    """One word per purpose-shaped read.

    THIS IS THE THIN HARNESS. Capability lives in this parameter rather than in
    extra tools, so reading a trajectory costs a `view` value and not a
    `read_timeline_events` entry in every turn's catalog. The MCP's own contract module
    says the same thing in the same words, which is the point.
    """

    #: The cheap identity/status glance, and the default everywhere.
    CARD = "card"
    #: Explicit complete-record read on MCP; supports selecting one nested field.
    #: Delivery is bounded separately from the stored record's shape.
    RECORD = "record"
    #: The spans themselves, not span-type COUNTS.
    TRAJECTORY = "trajectory"
    #: Both relations on a run: the parent/child walk and artifact provenance edges (`_view_run_lineage`).
    #: The walk alone said "no lineage" for a run that consumed a dataset and produced 3 artifacts.
    LINEAGE = "lineage"
    #: Everything needed to run it again, plus an honest completeness verdict.
    REPRODUCE = "reproduce"
    #: The append-only lifecycle log.
    EVENTS = "events"
    #: Saved metric views. Without it an agent could save a view but never list it back.
    VIEWS = "views"
    #: One trial's begin/end filesystem diff. Needs a `trial`, which comes off
    #: the run's own files.
    DIFF = "diff"
    #: Which coding sessions produced this thing.
    SESSIONS = "sessions"
    #: The files registered under this entity. MCP-only as a VIEW.
    ARTIFACTS = "artifacts"
    #: Free-text notes as a document of their own.
    NOTES = "notes"
    #: Sweeps and ensembles under an experiment.
    GROUPS = "groups"
    #: Immutable published manifests.
    VERSIONS = "versions"
    #: A session's normalized transcript, in bounded sections.
    TRANSCRIPT = "transcript"
    #: A project's rendered README.
    README = "readme"
    #: Dashboard-visible authored Markdown on a project, experiment or run.
    SUMMARY = "summary"
    #: Complete unified saved Overview, including generated and authored content.
    OVERVIEW = "overview"
    #: Series summaries. MCP-only; the MCP's `metrics` tool is the richer
    #: per-grain read.
    METRICS = "metrics"
    #: Everything a new session needs to continue. MCP-only today.
    HANDOFF = "handoff"
    #: GitHub resolution per grain: a project's code sources and proxied timeline; an experiment's per-run
    #: `owner/repo@sha` and stored commit window; a run's own (compare diffs another). MCP-only today.
    CODE = "code"
    #: A published document's own text, bounded (the artifact-content lane, 1.36, as a view). An
    #: unpublished artifact refuses it; everything else about an artifact stays metadata.
    CONTENT = "content"
    #: A project's papers (0152), one row each: the paper's idea, the repo read alongside it, where they
    #: disagree. MCP-only today; the dashboard shows the same rows as a tab.
    PAPERS = "papers"
    #: What a fork reads live from its source: its runs as they were at the fork, or their files. Same
    #: word in the API and CLI (`GET .../experiments/{E}/inherited`, `probe experiment inherited`).
    INHERITED = "inherited"
    #: A project's or experiment's summary versions, newest first (who, when, via what), or one by number.
    #: MCP-only; a recorder rewriting the summary must see what it replaces and what a person last wrote.
    SUMMARY_HISTORY = "summary_history"
    #: Lines of work: a project's tree, or an experiment's line and those it split from; best value on the
    #: declared metric, effort, state, links (swarm D6). MCP-only; workspace: `browse mode=branches`.
    BRANCHES = "branches"
    #: A project's best-pick history, newest first: each pick and clear, who and why (#3624). The branches
    #: header shows only the current pick, hiding churn. MCP-only; workspace: rides `browse mode=branches`.
    PICKS = "picks"
    #: A run's edits, newest first (agentic W&B B.4): who changed which recorded data, how and why, and
    #: whether it was undone. Without it an agent reads a rescaled or cut curve as what the run logged.
    #: MCP-only and read-only; `probe run edit` makes one (GET /v1/runs/{ref}/edits).
    EDITS = "edits"
    #: What was asked of a running run (agentic W&B C.1): checkpoint, config, stop or a kind its script declared,
    #: who asked, what happened and why. MCP-only and read-only; `probe run send` asks (GET /v1/runs/{ref}/commands).
    COMMANDS = "commands"
    #: What differs between a run and up to nine others: changed settings, final numbers, data versions, code, and what is
    #: missing. MCP-only and read-only; `probe run compare` prints the same comparison.
    COMPARE = "compare"
    #: A project's, experiment's or run's panes (the visuals an agent wrote on its page): slug, title, place, what
    #: each recipe reads, never the HTML. MCP-only and read-only; `probe pane push` writes (GET .../panes).
    PANES = "panes"
    #: The choices that changed the work, oldest first: on a project its own and its experiments', on an
    #: experiment or run those filed under it or naming it. MCP-only and read-only; `probe decision add` writes.
    DECISIONS = "decisions"
    #: A project's plan: its stages in order (key, title, done-when, status) and the runs and experiments behind
    #: each. MCP-only and read-only; `probe plan save` writes (GET /v1/projects/{P}/plan).
    PLAN = "plan"
    #: Research threads: on a project its board, on an experiment or run every thread linking to it. MCP-only and
    #: read-only; `probe thread` writes (GET /v1/projects/{P}/threads, GET /v1/threads?link=).
    THREADS = "threads"


#: What a view MEANS on a kind. The union across both surfaces; each declares the
#: subset it serves. A pair absent here is a pair neither surface may invent.
VIEW_MATRIX: dict[ViewKind, frozenset[View]] = {
    ViewKind.SUB_NOTE: frozenset({View.CARD}),
    ViewKind.PROJECT: frozenset(
        {
            View.CARD,
            View.RECORD,
            View.NOTES,
            View.SUMMARY,
            View.README,
            View.OVERVIEW,
            View.SESSIONS,
            View.ARTIFACTS,
            View.CODE,
            View.PAPERS,
            # lineage plan 2 (L12/L18): its OWN links, in and out, and its
            # children each with a derived origin (GET /v1/projects/{id}/lineage).
            View.LINEAGE,
            # The summary's versions (GET /v1/projects/{P}/summary/versions[/{v}]).
            View.SUMMARY_HISTORY,
            # Its tree's lines of work (GET /v1/projects/{P}/branches).
            View.BRANCHES,
            # Its best pick's history (GET /v1/projects/{P}/best?history=N).
            View.PICKS,
            # The panes on its page (GET /v1/projects/{P}/panes).
            View.PANES,
            # Its decisions and its experiments' (GET /v1/projects/{P}/decisions?include=experiments).
            View.DECISIONS,
            # Its plan's stages and the records behind each (GET /v1/projects/{P}/plan).
            View.PLAN,
            # Its board of threads (GET /v1/projects/{P}/threads).
            View.THREADS,
        }
    ),
    ViewKind.EXPERIMENT: frozenset(
        {
            View.CARD,
            View.RECORD,
            View.NOTES,
            View.GROUPS,
            View.VERSIONS,
            View.REPRODUCE,
            View.LINEAGE,
            View.SESSIONS,
            View.ARTIFACTS,
            View.SUMMARY,
            View.OVERVIEW,
            # integrations-v2 phase 6: repo changes between this experiment's runs
            # (stored rows only; GET /v1/experiments/{ref}/code).
            View.CODE,
            # A fork's runs and files read live from its source
            # (GET /v1/projects/{P}/experiments/{E}/inherited).
            View.INHERITED,
            # The summary's versions
            # (GET /v1/projects/{P}/experiments/{E}/summary/versions[/{v}]).
            View.SUMMARY_HISTORY,
            # Its own line of work and the ones it split from
            # (GET /v1/projects/{P}/experiments/{E}/branch).
            View.BRANCHES,
            # The panes on its page (GET /v1/projects/{E}/panes: an experiment is served as a project).
            View.PANES,
            # Decisions filed under it or naming it (GET /v1/decisions?about=experiment:{E}).
            View.DECISIONS,
            # Threads linking to it (GET /v1/threads?link=experiment:{E}).
            View.THREADS,
        }
    ),
    ViewKind.RUN: frozenset(
        {
            View.CARD,
            View.RECORD,
            View.NOTES,
            View.TRAJECTORY,
            View.LINEAGE,
            View.REPRODUCE,
            View.EVENTS,
            View.VIEWS,
            View.DIFF,
            View.SESSIONS,
            View.METRICS,
            View.HANDOFF,
            View.ARTIFACTS,
            # integrations-v2 phase 6: the run's owner/repo@sha, and a diff against another run
            # (GET /v1/runs/{ref}/code and /code/compare).
            View.CODE,
            # Its edits, newest first (GET /v1/runs/{ref}/edits).
            View.EDITS,
            # What was asked of it while it ran (GET /v1/runs/{ref}/commands).
            View.COMMANDS,
            # What differs between it and the runs `view_options.compare_to` names.
            View.COMPARE,
            # Decisions naming it (GET /v1/decisions?about=run:{ref}).
            View.DECISIONS,
            # Threads linking to it (GET /v1/threads?link=run:{ref}).
            View.THREADS,
            # The panes on its page (GET /v1/projects/{run}/panes: a run is served by its id there).
            View.PANES,
        }
    ),
    #: `lineage` (0255): which run wrote this file and which read it. No `notes` here or on a group: since
    #: 2026-10-16 a file is described in its run's notes, a sweep in its experiment's.
    ViewKind.ARTIFACT: frozenset(
        {
            View.CARD,
            View.RECORD,
            View.VERSIONS,
            View.SESSIONS,
            View.CONTENT,
            View.LINEAGE,
        }
    ),
    ViewKind.GROUP: frozenset({View.CARD, View.RECORD}),
    #: `card` is the distilled record (row plus digest, what comparisons use). No separate `digest`
    #: view: the useful read would always be the second call.
    ViewKind.PAPER: frozenset({View.CARD}),
    ViewKind.SESSION: frozenset({View.CARD, View.RECORD, View.TRANSCRIPT}),
    ViewKind.TEAM_NOTE: frozenset({View.CARD, View.RECORD}),
    #: `versions`: a dataset's versions, a checkpoint's run's other saves. `lineage`: the provenance walk
    #: (`GET /v1/provenance`), which reaches sources. A source has no versions: its revision is in its key.
    ViewKind.DATASET: frozenset({View.CARD, View.RECORD, View.VERSIONS, View.LINEAGE}),
    ViewKind.CHECKPOINT: frozenset({View.CARD, View.RECORD, View.VERSIONS, View.LINEAGE}),
    ViewKind.SOURCE: frozenset({View.CARD, View.RECORD, View.LINEAGE}),
    #: `card` is the whole thread with its newest history; `events` the history before it.
    ViewKind.THREAD: frozenset({View.CARD, View.EVENTS}),
}


#: One agent-facing line per view (what it returns, no history), for the error a wrong view raises
#: and the MCP `entity` schema. `available_views` stays bare (`_views_offered`, MCP service); a view
#: absent here prints bare. DESIGN.md. These are the MCP reads: the page writer's own `summary`
#: reads only the person-written block (app/generation/agent/views/readers/summaries.py).
VIEW_PURPOSE: dict[View, str] = {
    View.CARD: "identity, status, and this kind's available_views",
    View.RECORD: "the raw source record, pageable; one field via view_options.field",
    View.SUMMARY: "the dashboard's Summary tab as text (Markdown; charts as placeholders)",
    View.OVERVIEW: "the same Summary page as saved HTML, with its chart data",
    View.NOTES: "hidden operational notes: decisions, caveats, handoffs",
    View.ARTIFACTS: "the files the work produced at this grain",
    View.VERSIONS: "an artifact's or dataset's versions (a checkpoint: its run's saves); the reuse check",
    View.METRICS: (
        "series summaries; the first page adds `key_metrics` (the run page's pinned top cards, [] = none)"
        " and `reward_curves` (an RL trainer's reward key and the look-alikes it logged, with what each"
        " means); view_options.key drills to raw points"
    ),
    View.TRAJECTORY: "the spans themselves",
    View.EVENTS: "the append-only lifecycle log; a thread's whole history, newest first",
    View.LINEAGE: "what it came from: parents, files read, and who wrote them",
    View.REPRODUCE: "everything needed to run it again, plus a completeness verdict",
    View.HANDOFF: "what a new session needs to continue the work",
    View.CODE: "the GitHub resolution at this grain; diff with view_options.compare_to",
    View.GROUPS: "sweeps and ensembles under an experiment",
    View.PAPERS: "the literature attached to this project",
    View.TRANSCRIPT: "a captured session's conversation, commands folded; view_options.grep or view_options.start_line",
    View.SESSIONS: "the captured agent sessions that touched this entity",
    View.CONTENT: "the artifact's own bytes",
    View.README: "the repository's README at this grain",
    View.VIEWS: "saved metric views on this entity",
    View.DIFF: "what changed, against the comparison this kind defines",
    View.INHERITED: "what a fork reads live from its source: its files, or its runs with runs=true",
    View.SUMMARY_HISTORY: "the summary's versions, newest first; view_options.version=N reads one's markdown",
    View.BRANCHES: "lines of work: best value, effort, state; view_options.branch for one in full",
    View.PICKS: "the best pick's history, newest first: who picked or cleared what, and why",
    View.EDITS: "the run's data edits, newest first: who changed what, how, why, and whether it was undone",
    View.COMMANDS: "what was asked of the running script (checkpoint, config, stop...), what happened, what it accepts (first page)",
    View.COMPARE: (
        "what differs between runs: changed settings, final numbers, data versions, code, and what is missing;"
        " view_options.compare_to names the others"
    ),
    View.PANES: "the visuals an agent wrote on its page: slug, title, place, what each reads; no HTML",
    View.DECISIONS: "why the work changed: each choice, its reason, who, when, what it touched; oldest first",
    View.PLAN: "the plan's stages in order: key, title, done-when, status, and the runs and experiments behind each",
    View.THREADS: "open questions, problems and ideas, and what was tried: a project's, or those linking to this",
}


class MissingMarker(StrEnum):
    """Why a payload is incomplete, in words a model can act on.

    A view that clips and says nothing is worse than one that refuses: the model
    reads a short list as a complete list and answers confidently from it. Every
    projection that can clip must emit one of these.
    """

    #: The server capped the rows before we saw them, and the route takes no
    #: offset -- so paging here would page an already-truncated list.
    ROWS_CAPPED_BY_SERVER = "rows_capped_by_server"
    #: We asked for a window and the window filled. Move the window, do not page.
    WINDOW_FULL = "window_full"
    #: The source route answered, but with a degraded body (legacy rows).
    SOURCE_DEGRADED = "source_degraded"


class Admits(StrEnum):
    """What citing power a GRANTED view hands the summary writer.

    THE HALF THAT MAKES CITING SAFE, as a table rather than as a branch. A
    Tier-2 grant widens the context and the allowed-ref set together, and the
    two must move as one -- so the rule lives beside the view it belongs to
    rather than inside an `elif` chain that a new view forgets to extend.

    Route-specific ON PURPOSE. A generic "admit whatever came back" reads a
    session digest's incidental run mention as a citeable measurement, and a
    card's `project_id` as something a metric block may point at.
    """

    #: Prose about a thing, not a reading of it. Nothing here is a source.
    NOTHING = "nothing"
    #: The rows the DATABASE returned become citeable -- never the ids asked
    #: for, which is how a scoped-out request stops being an existence oracle.
    RETURNED_IDS = "returned_ids"
    #: A metric read: the run AND the (run, key) pairs it actually carried.
    RUN_AND_METRIC_KEYS = "run_and_metric_keys"


#: Per view, not per kind: a `card` admits its own row's id, run or paper. A view absent here admits
#: NOTHING, asserted by a test so a new view cannot silently inherit citing power.
VIEW_ADMISSION: dict[View, Admits] = {
    View.CARD: Admits.RETURNED_IDS,
    View.RECORD: Admits.NOTHING,
    View.ARTIFACTS: Admits.RETURNED_IDS,
    View.GROUPS: Admits.RETURNED_IDS,
    View.VERSIONS: Admits.RETURNED_IDS,
    View.LINEAGE: Admits.RETURNED_IDS,
    View.PAPERS: Admits.RETURNED_IDS,
    View.INHERITED: Admits.RETURNED_IDS,
    View.TRAJECTORY: Admits.RETURNED_IDS,
    View.METRICS: Admits.RUN_AND_METRIC_KEYS,
    # Prose and documents: readable evidence, never a citation source.
    View.NOTES: Admits.NOTHING,
    View.SESSIONS: Admits.NOTHING,
    View.TRANSCRIPT: Admits.NOTHING,
    View.SUMMARY: Admits.NOTHING,
    View.SUMMARY_HISTORY: Admits.NOTHING,
    View.OVERVIEW: Admits.NOTHING,
    View.README: Admits.NOTHING,
    View.CONTENT: Admits.NOTHING,
    View.REPRODUCE: Admits.NOTHING,
    View.EVENTS: Admits.NOTHING,
    View.HANDOFF: Admits.NOTHING,
    View.CODE: Admits.NOTHING,
    View.DIFF: Admits.NOTHING,
    View.VIEWS: Admits.NOTHING,
    # Computed standings and effort: a reading of many records, not one.
    View.BRANCHES: Admits.NOTHING,
    # Who chose what, and when: a judgement about results, never a reading of one.
    View.PICKS: Admits.NOTHING,
    # Who changed the record, and why: an account of an edit, never a measurement.
    View.EDITS: Admits.NOTHING,
    # What someone asked a live run to do: an account of an ask, never a measurement.
    View.COMMANDS: Admits.NOTHING,
    # Many runs' settings and numbers side by side: a reading of many records, not one.
    View.COMPARE: Admits.NOTHING,
    # Visuals an agent wrote and the data they ask for: a recipe names keys, never a reading of one.
    View.PANES: Admits.NOTHING,
    # Why someone chose what they did: an account of a choice, never a measurement.
    View.DECISIONS: Admits.NOTHING,
    # What the work is for and how far it got: an account of intent, never a measurement.
    View.PLAN: Admits.NOTHING,
    # What people asked and tried: their words about results, never a measurement.
    View.THREADS: Admits.NOTHING,
}


#: The pairs the generation surface serves; a test holds its dispatcher to exactly this, and any other
#: pair refuses, naming what is valid. Narrower than VIEW_MATRIX: DESIGN.md (GENERATION_VIEWS).
GENERATION_VIEWS: dict[ViewKind, frozenset[View]] = {
    ViewKind.PROJECT: frozenset(
        {View.CARD, View.NOTES, View.SESSIONS, View.PAPERS, View.ARTIFACTS, View.SUMMARY}
    ),
    ViewKind.EXPERIMENT: frozenset(
        {View.CARD, View.NOTES, View.SESSIONS, View.LINEAGE, View.ARTIFACTS, View.SUMMARY}
    ),
    ViewKind.RUN: frozenset(
        {
            View.CARD,
            View.NOTES,
            View.SESSIONS,
            View.LINEAGE,
            View.METRICS,
            View.ARTIFACTS,
            # No `summary`: 0220 removed a run's authored document (a column, never on the
            # Overview page lane), so there is nothing to read.
        }
    ),
    # No `notes`: an artifact carries a `description`, not a notes document.
    ViewKind.ARTIFACT: frozenset({View.CARD, View.VERSIONS, View.CONTENT}),
    ViewKind.SESSION: frozenset({View.CARD}),
    ViewKind.PAPER: frozenset({View.CARD}),
}


@dataclass(frozen=True)
class ToolRename:
    """An MCP tool renamed outright. The MCP refuses the old name with `get_call_hint`; the assistant
    replays a stored call to it under the new name (`rename_input`), so an old chat keeps that evidence."""

    tool: str
    #: Old view -> new view; a view not named here kept its word.
    views: Mapping[str, str] = field(default_factory=dict)
    #: Old argument -> new argument, keyed by the OLD view; "" is every other view.
    arguments: Mapping[str, Mapping[str, str]] = field(default_factory=dict)

    def rename_input(self, tool_input: Mapping[str, Any]) -> dict[str, Any]:
        """A stored call's input in the new words. A view this table does not know keeps its value."""
        view = str(tool_input.get("view", ""))
        renames = self.arguments.get(view, self.arguments.get("", {}))
        renamed = {renames.get(key, key): value for key, value in tool_input.items()}
        if view in self.views:
            renamed["view"] = self.views[view]
        return renamed

    def get_call_hint(self) -> str:
        """The call to make instead, as the MCP's refusal names it: each new view and argument beside the old one it
        replaces, since a renamed view can reuse another's old word (`episodes` view `list` is `samples` `episodes`,
        and `samples` `list` is the old `branches`): a caller keeping its old view would read other rows, unrefused."""
        views = ", ".join(f'"{new}" for old "{old}"' for old, new in self.views.items())
        renamed = dict.fromkeys((old, new) for renames in self.arguments.values() for old, new in renames.items())
        parts = ([f"view={views}"] if views else []) + [f"{new}=... for old {old}=..." for old, new in renamed]
        return f"{self.tool}({'; '.join(parts)})" if parts else self.tool


#: Old MCP tool name -> its rename, the one table. Empty since 2026-12-18 (Episodes vs Samples): `episodes` is a tool
#: again, so its 11-30..12-18 calls are replayed per view by `MOVED_VIEWS`, never as a whole-tool rename.
RENAMED_TOOLS: dict[str, ToolRename] = {}


@dataclass(frozen=True)
class ViewMove:
    """Where one MCP tool view lives now: another tool, another view name, or both. The MCP refuses the old call with
    `get_call_hint`; the assistant replays a stored one in the new words (`move_input`), never running it again."""

    tool: str
    view: str
    #: Old argument -> new argument.
    arguments: Mapping[str, str] = field(default_factory=dict)

    def move_input(self, tool_input: Mapping[str, Any]) -> dict[str, Any]:
        """A stored call's input in the new tool's words."""
        moved = {self.arguments.get(key, key): value for key, value in tool_input.items()}
        moved["view"] = self.view
        return moved

    def get_call_hint(self) -> str:
        """The call to make instead, as the MCP's refusal names it."""
        renamed = "".join(f"; {new}=... for old {old}=..." for old, new in self.arguments.items())
        return f'{self.tool}(view="{self.view}"{renamed})'


#: `samples` views the `episodes` tool holds since 2026-12-18 (what only RL training has), old -> new view.
_TO_EPISODES = {
    "episodes": "list",
    "episode": "show",
    **{view: view for view in ("step_tasks", "live", "live_turns", "weights")},
}
#: Views of the 11-30..12-18 `episodes` tool that `samples` holds now, old -> new view (its `list`, `step_tasks`,
#: `live`, `live_turns` and `weights` read the same on today's `episodes`; its `episode` is `episodes` `show`).
_OLD_EPISODES_TO_SAMPLES = {
    "branches": "list",
    "branch": "show",
    "task_branches": "task_samples",
    **{
        view: view
        for view in (
            "task_list", "task_history", "tokens", "hardware", "failures", "verdict", "logs", "stats", "capture",
            "tasks", "task", "curve", "compare", "best_checkpoint", "points", "points_capture",
        )
    },
}  # fmt: skip
#: The old tool's `branch` argument is `sample` on both tools today.
_OLD_BRANCH = {"branch": "sample"}

#: Old MCP tool -> old view -> where it lives now: the one table of moved views (2026-12-18, Episodes vs Samples).
#: The MCP refuses each with its hint (`server/retired.py`); the assistant's history replays each stored call.
MOVED_VIEWS: dict[str, dict[str, ViewMove]] = {
    "samples": {old: ViewMove(tool="episodes", view=new) for old, new in _TO_EPISODES.items()},
    "episodes": {
        "episode": ViewMove(tool="episodes", view="show", arguments=_OLD_BRANCH),
        **{
            old: ViewMove(tool="samples", view=new, arguments=_OLD_BRANCH)
            for old, new in _OLD_EPISODES_TO_SAMPLES.items()
        },
    },
}
