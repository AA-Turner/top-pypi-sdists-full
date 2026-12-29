"""Which vault folder each model-facing source reads, and the one check that
keeps a gated folder from a cloud model.

Owner decision 2026-11-10, "enforce everywhere": in cloud mode the content of
a gated folder does not reach the model through ANY path. Until then the gate
covered the paths that take a file path (``read_vault_file``, search, the
relevant-memories block, the graph tools). The product's own prompt blocks and
service-backed tools take no path: ``read_journal`` asks the journal service,
``list_tasks`` asks the task service, the ``# Today's Journal`` block is
gathered before any tool runs. They sent the default gated folders
(``journal``, ``projects``, ``goals``) to the model on every turn.

A source that takes no path cannot be gated by path, so each one DECLARES the
folder it reads here, and three callers ask the same question of the same
table:

* ``ToolExecutor.execute`` and ``agent.tool_dispatch.run_tool`` - every tool
  call, from the main agent, a subagent or the MCP server;
* ``Agent._gather_volatile_kwargs`` - the per-turn prompt blocks;
* the background pipelines that build a prompt from a folder
  (``withheld_folder`` with the folder they are about to read).

The table is a fact about the code (which handler reads which folder), not a
preference, so it lives here and not in a skill YAML: a YAML that fails to
load would open the gate. ``tests/arch/test_gated_sources_cover_the_tools.py``
fails when a tool handler touches one of these services and is in neither
table.  # arch:deterministic - structural map of handlers to folders

A source is withheld when a gated folder TOUCHES its folder: the source's
folder lies inside the gated one, or the gated one lies inside the source's.
Gating ``projects/acme`` therefore withholds the whole task list, not only
that project's rows. That is stricter than necessary and it is the safe
reading: these tools return rows from the whole folder and none of them
filters by row yet.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from agntspace.mcp.contract_action import is_mcp_tool
from agntspace.security.vault_privacy import STRICT, reserved_private, strict_enabled

#: Tools that RETURN stored content, by the logical folder they read.
#: A tool that only writes what the model supplied (``create_task``,
#: ``journal_write``, ``update_goal``) is not here: nothing leaves the vault
#: through it. ``WRITE_ONLY_TOOLS`` names those, so the guard can tell
#: "decided" from "forgotten".
TOOL_FOLDERS: dict[str, tuple[str, ...]] = {
    # journal/user/user-journal_DATE.md and the notes beside it
    "read_journal": ("journal",),
    # every task is a file under projects/{slug}/tasks/
    "list_tasks": ("projects",),
    "get_task": ("projects",),
    "list_projects": ("projects",),
    "list_project_clusters": ("projects",),
    # returns both projects' titles, task counts and what moved
    "merge_projects": ("projects", "finance"),
    # a project's workspace / downloads / output files
    "workspace_list": ("projects",),
    "workspace_read": ("projects",),
    # a video edit project's recordings live under
    # projects/{slug}/downloads/video/, and its transcript is derived from them
    "list_video_projects": ("projects",),
    "get_video_transcript": ("projects",),
    # the edit list quotes the cut words of that transcript
    "get_video_edit": ("projects",),
    # the improvement numbers count corrections and review comments on those edits (VID1-10)
    "get_video_progress": ("projects",),
    # the overlay template library: shipped plus the person's own (VID1-03);
    # read through the video edit service, so gating projects withholds it too
    "list_video_templates": ("system/video-templates", "projects"),
    # where the screen of a recording changed (VID1-16)
    "get_screen_activity": ("projects",),
    # the privacy findings (masked text) of a recording (VID1-16)
    "get_video_privacy_review": ("projects",),
    # the quality gate's findings quote an overlay's text and the cited words (VID1-08)
    "get_video_quality": ("projects",),
    # renders sit in projects/{slug}/output/videos; a failed check quotes a word
    "render_video_edit": ("projects",),
    "list_goals": ("goals",),
    "goal_summary": ("goals",),
    # Legacy "finances" and "contacts" match at the contract boundary.
    "set_payment_status": ("finance",),
    "resolve_merchant": ("finance",),
    "manage_categories": ("finance",),
    "ingest_receipt": ("finance",),
    "upsert_contact": ("collections/contacts",),
    "collections_update_item": ("collections",),
    "collections_add_item": ("collections",),
    "recall_memory": ("memory",),
    "deep_memory_recall": ("memory",),
    "finance_summary": ("finance",),
    "finance_analytics": ("finance",),
    "list_transactions": ("finance",),
    "list_line_items": ("finance",),
    "query_finance": ("finance",),
    "list_merchants": ("finance",),
    "query_budget": ("finance",),
    "generate_finance_report": ("finance",),
    "list_categories": ("finance",),
    "finance_duplicates": ("finance",),
    "collections_list": ("collections",),
    "collections_list_items": ("collections",),
    # contact cards are items of the ``contacts`` collection
    "find_contact": ("collections/contacts",),
    "career_summary": ("career",),
    "list_career_items": ("career",),
    "list_career_listings": ("career",),
    "screen_career_listing": ("career",),
}

#: Tools over the same services that send nothing stored to the model: their
#: result is an acknowledgement built from the call's own arguments.
WRITE_ONLY_TOOLS: frozenset[str] = frozenset({
    # returns the cuts the model sent and the refusal reasons, no recording text
    "propose_video_cuts",
    # returns the overlays the model sent and the refusal reasons (VID1-03)
    "propose_video_overlays",
    # returns the effects the model sent and the refusal reasons (VID1-16)
    "propose_video_effects",
    # returns the results the model sent and a revision number (VID1-04)
    "propose_video_revision",
    "propose_video_script",
    # queues a quality check of the project; returns only the job id (VID1-08)
    "check_video_quality",
    "journal_write",
    "create_task", "update_task", "update_task_status", "add_task_progress",
    "delete_task", "hand_over_task",
    "create_project", "update_project", "add_project_milestone",
    "log_project_progress", "create_project_cluster", "update_project_cluster",
    "delete_project_cluster", "assign_project_cluster",
    "create_goal", "update_goal", "update_goal_status", "delete_goal",
    "report_goal_progress",
    "workspace_write", "workspace_delete",
    "collections_create",
    "commit_transaction", "delete_transaction", "update_transaction", "record_transaction",
})

#: Per-turn prompt blocks, by the folder their content comes from. The key is
#: the keyword ``build_volatile_suffix`` / ``build_system_prompt`` takes.
#: ``open_loops_text`` is stored under ``memory/`` and BUILT from journal
#: lines, so it is withheld with the journal: a copy of gated text under
#: another path is still gated text.
CONTEXT_FOLDERS: dict[str, tuple[str, ...]] = {
    "journal_today": ("journal",),
    "active_tasks": ("projects",),
    "active_projects": ("projects",),
    "active_goals": ("goals",),
    "open_loops_text": ("journal",),
    "finance_summary": ("finance",),
    "portfolio_summary": ("finance",),
}

#: What each withheld prompt block is called when the model is told about it.
CONTEXT_LABELS: dict[str, str] = {
    "journal_today": "today's journal",
    "active_tasks": "the task list",
    "active_projects": "the project list",
    "active_goals": "the goals",
    "open_loops_text": "the open loops taken from the journal",
    "finance_summary": "the spending summary",
    "portfolio_summary": "the portfolio summary",
}


def withheld_folder(contract: Any, folders: Iterable[str]) -> str | None:
    """The gated folder that keeps a source reading ``folders`` from a cloud
    model, or None when the source may be sent.

    No contract: nothing is gated (a bare unit-test executor). A contract
    that cannot answer: withheld, naming the folder asked about, as
    ``read_vault_file`` does (fail closed)."""
    if contract is None:
        return None
    for folder in folders:
        if not folder:
            continue
        try:
            hit = contract.gated_folder_for_cloud(folder)
        except Exception:  # noqa: BLE001 - an unreadable contract withholds
            return str(folder)
        # ``hit`` must be a real answer. A stub that returns a truthy
        # non-string (a Mock) is not a readable contract either.
        if hit is None or hit is False or hit == "":
            continue
        return hit if isinstance(hit, str) else str(folder)
    return None


def refusal(source: str, folder: str) -> dict[str, Any]:
    """What a withheld tool call returns: the cause, that nothing was read,
    and what the user can do (the failure-explanation shape, Rule 26)."""
    if folder == STRICT:
        return {
            "ok": False, "gated": True, "error": "strictly_private",
            "message": "Withheld. Use the private reader on this computer’s Contract page. "
                       "Ordinary local chat cannot access strictly private data.",
        }
    return {
        "ok": False,
        "gated": True,
        "error": "gated_directory",
        "reason": "gated_directory",
        "folder": folder,
        "message": (
            f"{source} was not run: it reads the '{folder}' folder, which the "
            "contract keeps from cloud models, and the privacy mode is cloud. "
            "Nothing was read. Do not answer from memory or guess what the "
            "folder holds. Tell the user it is withheld and that they can "
            "switch the privacy mode to local, or remove the folder from the "
            "gated folders on the Contract page. Tools that add or change an "
            "item (create, update, journal_write) still work."
        ),
    }


def tool_refusal(contract: Any, tool_name: str, inputs: dict | None = None) -> dict[str, Any] | None:
    """The refusal for ``tool_name`` when the folder it reads is gated for a
    cloud model, else None. The ONE check both tool entry points make."""
    folders = TOOL_FOLDERS.get(tool_name)
    # Mutations may acknowledge user-supplied data for Protected sources,
    # but ordinary agents cannot target Strict records even for a write.
    if tool_name in {"set_budget", "delete_budget", "commit_transaction", "delete_transaction", "update_transaction", "record_transaction"}:
        if withheld_folder(contract, ("finance",)) == STRICT:
            return refusal(tool_name, STRICT)
    if tool_name in {"query_decisions", "list_conversations"} and strict_enabled(getattr(contract, "rules", None)):
        if tool_name != "list_conversations" or not (inputs or {}).get("conversation_id"):
            return refusal(tool_name, STRICT)
    if tool_name == "time_report":
        folders = ("collections/contacts",)
    if tool_name == "query_provenance" and inputs and isinstance(inputs.get("path"), str):
        folders = (inputs["path"],)
    if tool_name == "update_project" and inputs and inputs.get("client"):
        folders = ("collections/contacts",)
    if tool_name == "ingest_receipt" and inputs and isinstance(inputs.get("path"), str):
        folders = ("finance", inputs["path"])
    if is_mcp_tool(tool_name) and inputs and contract is not None:
        # External helpers do not share the reader. Refuse direct requests
        # naming a protected source, regardless of the chat model's mode.
        def protected_arg(arg):
            if isinstance(arg, dict):
                return any(protected_arg(v) for v in arg.values())
            if isinstance(arg, list):
                return any(protected_arg(v) for v in arg)
            if not isinstance(arg, str) or not arg.strip():
                return False
            hit = contract.gated_folder_touching(arg)
            return isinstance(hit, str) and bool(hit)
        if protected_arg(inputs):
            return {"ok": False, "gated": True, "error": "external_private_source",
                    "message": "External tools cannot access this source. Use the private reader instead."}

    if folders == ("collections",) and tool_name != "collections_list" and inputs:
        slug = inputs.get("collection")
        if isinstance(slug, str) and slug and slug.replace("-", "").replace("_", "").isalnum():
            folders = (f"collections/{slug}",)
    if not folders:
        return None
    folder = withheld_folder(contract, folders)
    if folder is None:
        return None
    return refusal(f"The tool {tool_name}", folder)


def filter_context(contract: Any, kwargs: dict[str, Any]) -> dict[str, str]:
    """Remove the prompt blocks whose folder is gated for a cloud model from
    ``kwargs`` (in place) and return ``{block key: gated folder}`` for each
    one removed, whether or not it held anything: the model is told the
    folder is withheld, not that it is empty."""
    withheld: dict[str, str] = {}
    for key, folders in CONTEXT_FOLDERS.items():
        folder = withheld_folder(contract, folders)
        if folder is None:
            continue
        withheld[key] = folder
        if key in kwargs:
            kwargs[key] = None
    return withheld


#: Source names some writers store instead of a path. The system bridge
#: records task facts with the source ``tasks``; every task is a file under
#: ``projects/``.
SOURCE_ALIASES: dict[str, str] = {"tasks": "projects"}


class GatedSourceCheck:
    """"Is this source file in a gated folder?", for the fact store.

    Whatever the privacy mode: the store asks which facts ARE from a gated
    folder and its callers decide whether to withhold them. Answers are kept
    per source and dropped when the contract's folder list changes, because
    a query asks about the same few hundred sources thousands of times."""

    def __init__(self, contract: Any) -> None:
        self._contract = contract
        self._seen: dict[str, bool] = {}
        self._policy_key: tuple | None = None

    def cloud(self) -> bool:
        """Whether gated facts are withheld now (privacy mode not local)."""
        if self._contract is None:
            return False
        try:
            rules = self._contract.rules
            return strict_enabled(rules) or getattr(rules, "privacy_mode", "cloud") != "local"
        except Exception:  # noqa: BLE001 - an unreadable mode withholds
            return True

    def strict(self) -> bool:
        return self._contract is not None and strict_enabled(self._contract.rules)

    def __call__(self, source: str) -> bool:
        if reserved_private(source):
            return True
        if not source or self._contract is None:
            return False
        rules = self._contract.rules
        if getattr(rules, "privacy_invalid", False) is True:
            return True
        protected = tuple(rules.gated_dirs)
        private = tuple(getattr(rules, "strictly_private_dirs", None) or ())
        active = strict_enabled(rules)
        # A new reserved tree or a change to receipt lineage can invalidate
        # a previously public fact without changing either editable list.
        revision = getattr(self._contract, "finance_privacy_revision", None)
        ledger = revision() if active and callable(revision) else False
        key = protected, private, active, getattr(rules, "private_root_present", False), ledger
        if key != self._policy_key:
            self._policy_key = key
            self._seen = {}
        if not protected and not active:
            return False
        known = self._seen.get(source) if ledger is not None else None
        if known is None:
            path = SOURCE_ALIASES.get(source, source)
            known = bool(self._contract.is_under_gated_dir(path)
                         or ("#" in path and self._contract.is_under_gated_dir(path.split("#", 1)[0])))
            if ledger is not None:
                self._seen[source] = known
        return known


def any_gated_for_cloud(contract: Any) -> str | None:
    """A gated folder when the privacy mode is cloud and the contract gates
    any folder, else None - for text whose source folder is unknown (an
    agent run's error text may quote whatever its tools read). Fails closed:
    a contract that cannot answer withholds."""
    if contract is None:
        return None
    try:
        rules = contract.rules
        if strict_enabled(rules):
            return STRICT
        if getattr(rules, "privacy_mode", "cloud") == "local":
            return None
        gated = [str(d) for d in (getattr(rules, "gated_dirs", None) or []) if str(d).strip()]
    except Exception:  # noqa: BLE001 - an unreadable contract withholds
        return "the gated folders"
    return gated[0] if gated else None


def may_send(contract: Any, folder: str) -> bool:
    """Whether a background pipeline may put content from ``folder`` into a
    prompt: false when the folder is gated and the privacy mode is cloud."""
    return withheld_folder(contract, (folder,)) is None


class GatedFolderWithheld(RuntimeError):
    """A background pipeline asked for content of a gated folder to put in
    a prompt for a cloud model. The message is written to be read by that
    model, because the pipelines print the exception into their context
    where the content would have been."""

    def __init__(self, folder: str) -> None:
        self.folder = folder
        super().__init__(
            f"withheld: the '{folder}' folder is gated in the contract and the "
            "privacy mode is cloud, so nothing was read. Do not guess what it "
            "holds, and do not describe it as empty."
        )


class WithheldSource:
    """Stands in for a service whose folder is gated: every read raises
    ``GatedFolderWithheld``. For pipelines that read inside ``try`` blocks
    and print the failure where the content would have gone."""

    def __init__(self, folder: str) -> None:
        self._folder = folder

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(name)

        def _refuse(*_args: Any, **_kwargs: Any) -> Any:
            raise GatedFolderWithheld(self._folder)

        return _refuse


def model_source(contract: Any, service: Any, folder: str, *, refuse: bool = True) -> Any:
    """``service`` as a pipeline may read it FOR A PROMPT: itself, or, when
    its folder is gated for a cloud model, a stand-in that refuses every
    read (``refuse=True``) or None (for code that tests ``if service:``)."""
    gated = withheld_folder(contract, (folder,))
    if gated is None:
        return service
    return WithheldSource(gated) if refuse else None


def visible_proposals(contract: Any, proposals: dict) -> dict:
    """Drop mixed-source titles and recompute totals over the visible subset."""
    from collections import Counter

    hidden = set()
    if not may_send(contract, "finance"):
        hidden.update(("finance_duplicate", "category_orphan", "uncategorized_line",
                       "merchant_hint", "receipt_exemplar"))
    if not may_send(contract, "collections/contacts"):
        hidden.update(("contact", "contact_candidate"))
    if not hidden:
        return proposals
    counts = {k: v for k, v in (proposals.get("by_kind") or {}).items() if k not in hidden}
    items = [i for i in proposals.get("items") or [] if i.get("kind") not in hidden]
    return {**proposals, "total": sum(counts.values()), "by_kind": counts,
            "items": items, "by_severity": dict(Counter(i.get("severity") for i in items))}
