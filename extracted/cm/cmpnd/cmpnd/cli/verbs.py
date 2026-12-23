"""Single declarative source of truth for verbs exposed in both front-ends.

The ``cmpnd`` CLI has two user-facing surfaces:

- one-shot, ``cmpnd <verb> [args]`` (argparse, ``cli/commands/top.py``)
- interactive, bare ``cmpnd`` drops into a Python REPL (``cli/shell.py``)

Both surfaces drive the same ``cmd_*`` handler functions. The risk —
flagged on PR #149 — is that one side gets a new verb (or a renamed
method) without the other catching up. Three guards converge here:

1. :data:`VERBS` is the only list of dual-bound verbs. Every CLI subparser
   and every REPL entity method is wired *through* this list.
2. :func:`assert_entity_methods` is a class decorator that fails at import
   time if an entity class is missing a method declared in VERBS.
3. ``tests/test_cli/test_parity.py`` enumerates the actual argparse
   choices and REPL namespace at runtime and cross-checks both against
   VERBS — so the lists can't drift even if someone bypasses the decorator.

Shell-only helpers (``whoami()``, ``tips_off()``) and asymmetric
features (``deps.d_xxx.traces``, ``Deployment.watch``) deliberately
stay out of VERBS. VERBS is for verbs that *must* exist on both sides;
front-end-only ergonomics live with their front-end.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal, TypeVar

from . import commands
from .commands import feedback as feedback_commands


@dataclass(frozen=True)
class Verb:
    """One verb's CLI ↔ REPL binding.

    ``handler`` is the shared ``cmd_*`` function — both front-ends call it
    with ``(client, Namespace(...))``. ``shell_kind`` picks the REPL form:
    ``"top_level"`` makes the verb a function in REPL globals (e.g. ``ps()``,
    ``deploy(path)``); ``"entity"`` binds it as a method on
    ``shell_entity`` (e.g. ``deps.d_xxx.status()``). ``shell_method``
    defaults to ``name`` and gives the registry a single hook to rename
    a method without the hint helpers going stale. ``shortcut_for`` names the
    namespaced command a verb repeats, such as ``"deployments list"`` for
    ``ps``. Its CLI help starts with "Shortcut for `cmpnd deployments list`".
    """

    name: str
    handler: Callable[..., Any]
    shell_kind: Literal["top_level", "entity"]
    shell_entity: str | None = None
    shell_method: str | None = None
    shortcut_for: str | None = None

    def __post_init__(self) -> None:
        if self.shell_kind == "entity" and not self.shell_entity:
            raise ValueError(f"Verb {self.name!r}: entity binding needs shell_entity.")

    @property
    def method(self) -> str:
        return self.shell_method or self.name


# Eagerly bind handler refs at module scope. Lazy resolution inside
# all_verbs() would also work, but the import cycle it would guard
# against isn't real — `top.py` only imports `verbs` from inside
# functions (`_shell_method`, `register`), never at module scope.
# Module-scope binding also makes the table trivially inspectable.
_VERBS: tuple["Verb", ...] = (
    Verb("ps", commands.top.cmd_ps, "top_level", shortcut_for="deployments list"),
    Verb("checkout", commands.top.cmd_checkout, "top_level"),
    Verb("deploy", commands.top.cmd_deploy, "top_level"),
    Verb("optimize", commands.top.cmd_optimize, "top_level"),
    Verb("feedback", feedback_commands.cmd_feedback, "top_level"),
    Verb("status", commands.top.cmd_status, "entity", "Deployment"),
    Verb("logs", commands.top.cmd_logs, "entity", "Deployment"),
    Verb("inspect", commands.top.cmd_inspect, "entity", "Deployment", shortcut_for="deployments show"),
    Verb("run", commands.top.cmd_run, "entity", "Deployment", shortcut_for="deployments run"),
    Verb("schema", commands.top.cmd_schema, "entity", "Deployment"),
    Verb("sample", commands.top.cmd_sample, "entity", "Deployment"),
)


def all_verbs() -> tuple[Verb, ...]:
    """Return the full verb table as a read-only snapshot."""
    return _VERBS


def by_name(name: str) -> Verb:
    for v in all_verbs():
        if v.name == name:
            return v
    raise KeyError(f"No verb named {name!r}. Known: {[v.name for v in all_verbs()]}")


def for_entity(entity_name: str) -> tuple[Verb, ...]:
    return tuple(v for v in all_verbs() if v.shell_kind == "entity" and v.shell_entity == entity_name)


def top_level() -> tuple[Verb, ...]:
    return tuple(v for v in all_verbs() if v.shell_kind == "top_level")


_EntityType = TypeVar("_EntityType", bound=type)


def assert_entity_methods(cls: _EntityType) -> _EntityType:
    """Class decorator: assert the entity exposes every verb declared for it.

    Drift guard at the class-definition boundary. If a new ``Verb`` is
    added with ``shell_entity="Deployment"`` but ``Deployment`` doesn't
    have a matching method, importing ``cmpnd.cli.shell`` raises — which
    means the broken state can't slip past CI silently as a "shell verb
    no longer exists" runtime error.
    """
    missing = [v.method for v in for_entity(cls.__name__) if not callable(getattr(cls, v.method, None))]
    if missing:
        raise TypeError(
            f"{cls.__name__} is the declared shell entity for verbs but is missing "
            f"methods: {missing}. Either add them, or update cmpnd.cli.verbs.VERBS."
        )
    return cls


# ---------------------------------------------------------------------------
# The resource-tier vocabulary
# ---------------------------------------------------------------------------
#
# VERBS above binds the *task* tier (`cmpnd ps`, `cmpnd run`) across two
# front-ends. The tables below govern the *resource* tier (`cmpnd <noun>
# <verb>`), which has no such binding and, until now, no rule either: four
# spellings for "read one" and four for "remove" reached main because nothing
# ever asked a new command to justify its name.
#
# The rule: every leaf of the resource tier is declared in exactly one table
# below, and ``tests/test_cli/test_parity.py`` enforces it. A command wanting a
# name outside CORE_VERBS has to add it here, next to its reason — which is the
# whole mechanism. Naming stays a decision someone makes and a reviewer sees,
# rather than whatever the author typed first.

#: The canonical five. A command doing one of these things spells it this way
#: and needs no entry anywhere else.
CORE_VERBS: frozenset[str] = frozenset({"list", "show", "create", "delete", "update"})

#: Operations the core five genuinely do not describe, each stored with the
#: reason it earns its own word. The bar is that the distinction is real and
#: folding it into a core verb would lose it — not that the word reads nicer.
DOMAIN_VERBS: dict[str, str] = {
    "approve": "a decision on a record that already exists; approving is not writing a field",
    "simulate": "puts a user into a subscription state Stripe never issued, outside production; "
    "update would read as changing the user's real subscription",
    "accept": "records that the user agreed to what they were shown — a price and terms, or a suggested dataset "
    "merge; create would hide that it is consent",
    "dismiss": "declines a suggestion and keeps both datasets it named; delete would read as removing data",
    "checkout": "starts a purchase on Stripe's payment page and answers its URL; nothing changes until the payment",
    "portal": "answers a short-lived link to Stripe's customer portal; it reads and writes no record of ours",
    "refund": "asks Stripe to return the remaining funds from a paid invoice and reports the refund status",
    "reject": "the negative half of approve — refusing is not deleting, the record stays and is decided",
    "revoke": "withdraws a credential's power while keeping its row; delete would take the audit trail with it",
    "invite": "mints a single-use invite, which is not yet the membership it may become",
    "promote": "grants platform-admin — a privilege change the audit log has to name as one",
    "demote": "revokes platform-admin",
    "enable": "restores a disabled account without recreating it",
    "disable": "suspends an account and keeps its rows — the reversible half of delete",
    "reset-password": "sets a credential the caller cannot read back, so it is not an update to a visible field",
    "elect-owner": "grants ownership out of the election queue, which has its own gate",
    "revoke-invite": "withdraws the open owner invites to an address; bare revoke would read as revoking the org",
    "run": "submits a deployment execution and optionally waits for its retained answer",
    "wait": "polls one accepted run until it settles or the local budget expires",
    "cancel": "settles an open run as cancelled and keeps its record; delete would read as removing the run",
    "pause": "stops a run's spending and keeps its search to resume; update would hide that the run stops",
    "resume": "returns a paused run to the queue from its checkpoint, which create would read as a new run",
    "follow": "tails a record until it settles — a list over time rather than a snapshot",
    "grep": "finds where a term occurs inside one record and answers the places, not the record; "
    "show would read the whole record and list would read many",
    "continue": "starts a run from one candidate of a completed run; create would hide that it inherits its data",
    "tag": "points one of a program's tags at a version, comparing against the version it held; "
    "update would hide that it can create the tag and that it changes what a name runs",
    "archive": "takes a deployment out of its program's list and stops it taking work, keeping every record; "
    "delete would read as removing it",
    "unarchive": "returns an archived deployment to its program's list, the reverse of archive",
    "mark-seen": "clears a notice for the whole organization and keeps its record; update would hide that "
    "nothing the caller supplies is written",
    "untag": "removes one of a program's tags and keeps the version it named; delete would read as "
    "deleting the version",
    "refresh": "re-reads a record from the system of record it mirrors; nothing the caller supplies is written",
    "allow": "grants permission to call a tool — a person's decision, never inferred from what code names",
    "deny": "the negative half of allow; the tool stays listed and stops being callable",
    "switch": "moves a local pointer among stored keys; nothing on the server changes",
    "enter": "selects a temporary organization scope for operator support",
    "leave": "ends operator support access or removes the caller's own membership",
    "join": "redeems an invite link into a membership of its org; create would hide that the invite decides the org "
    "and that the link is spent",
    "trash": "moves a program to the Trash, where it stays restorable, and delete would read as the permanent purge",
    "restore": "returns a program from the Trash with its history, which create would not",
    "purge": "deletes a program in the Trash for good, the irreversible step after trash",
    "rename": "gives a program a new current name and frees the old one for any program, which update would hide",
    "publish": "freezes a plan's draft as its next version, which no write changes again and update would not say",
    "diff": "compares two versions of one program, or two candidates of a run, part by part and changes "
    "nothing; show reads one record, and compare names the scoring of candidates over a valset",
    "redeploy": "creates a new version of a program from an existing one's source on another DSPy minor; "
    "create would hide that it copies the version and moves no tag",
    "deploy": "creates the version that runs one candidate of a run from the program the run started from; "
    "create would hide that it uploads nothing and answers the version the candidate already has",
    "move": "puts orgs on another version of their plan; the version and its values stay as they are",
    "comp": "gives an org a plan it does not pay for, until a date an operator sets; update would hide "
    "who grants it and that it ends",
    "acknowledge": "records which admin has read a submission and keeps the submission; update would hide who read it",
    "install": "writes files on the local machine and creates no server record",
    "uninstall": "removes files the CLI wrote on the local machine; delete would read as a server record",
    "status": "compares local files with what this package ships and exits 1 when they differ, "
    "so a script can gate on it; it reads no record from the server",
    "download": "writes a deployment's runnable program to the local machine and changes nothing on "
    "the server; show would hide that it writes files",
    "share": "publishes a trace or run at its link for anyone who holds it; update would hide that it "
    "leaves the organization",
    "unshare": "withdraws a share so the link stops opening the resource, which stays; delete would read "
    "as deleting the trace or run",
    "rotate": "replaces a secret under a name and keeps the name's address and settings; update would "
    "hide that a new secret is read in",
}

#: Leaves naming a related collection or sub-record rather than an action.
#: ``cmpnd programs traces <id>`` is "the traces of this program", with ``list``
#: implied — ``programs traces list`` would add a word carrying nothing. Kept
#: apart from DOMAIN_VERBS so the gate can tell a noun from a missing verb, and
#: so nobody reads this table as a licence to invent verbs.
RELATION_NOUNS: dict[str, str] = {
    "me": "the caller's own identity record",
    "keys": "the API keys belonging to a user",
    "pending": "the join requests awaiting a decision",
    "invites": "the invites an owner has issued",
    "traces": "the traces recorded for a program",
    "iterations": "the iterations of an optimization run",
    "iteration": "one iteration of an optimization run, with its proposal and the examples its reflection read",
    "candidates": "the candidate programs an optimization run produced",
    "candidate": "one candidate of an optimization run, with its instructions against a base",
    "compiled-program": "a run's optimized instructions and demos",
    "failing-examples": "datapoints failing across a program's optimizations",
    "dataset-analysis": "a run's always-fail / inconsistent example classification",
    "compare": "the comparison over a valset, and the sub-noun its own leaves hang from",
    "failed-examples": "the examples a compared candidate got wrong",
    "groups": "the groups of comparable runs, each a component, valset and metric two runs or more share",
    "examples": "the examples belonging to a dataset, an eval run or a program",
    "registry": "the registered programs, as distinct from the organization's programs",
    "optimized": "the compiled programs optimization runs produced, as distinct from the organization's programs",
    "stats": "the execution statistics of a program, or of the traces a filter matches",
    "usage": "a program's usage over time, or an organization's limits in use and recent activity",
    "activity": "a user's account milestones, memberships and recorded changes",
    "openapi": "the OpenAPI document a deployment serves",
    "lineage": "the versions a deployment was made from, back to the one a user deployed",
    "history": "a program's distinct prompt instructions over time",
    "evals": "the eval runs recorded against a program",
    "pushed": "the evals pushed to a program, which a run scores, as distinct from the eval runs list returns",
    "runs": "the durable executions accepted for a deployment or organization",
    "result": "the retained output or error of one deployment run",
    "protocols": "the protocols one credential serves, shown or changed without its key",
    "model-list-protocol": "the shape of one credential's model list, shown or set without its key",
    "default": "the org's default credential, which a deploy or run spends when it names none",
    "email": "the verified address the caller's notification email goes to, shown or chosen",
    "tags": "a program's tags and the versions they name",
    "tag-log": "every act that created or moved a program's tags, newest first",
}

#: Spellings that shipped before the vocabulary existed. **Closed set — a new
#: command may not use one.** Each maps to the canonical spelling it should be
#: reached by; where that canonical command exists, the legacy name stays alive
#: as a deprecated alias (:mod:`cmpnd.cli.deprecation`) rather than being
#: removed. The CLI ships on PyPI to users we do not control, so a hard rename
#: breaks scripts we cannot see — which is why CLAUDE.md's "no deprecation
#: cycles" rule, written for internal Go interfaces, does not reach these names.
LEGACY_SPELLINGS: dict[str, str] = {
    "search": "list",
    "get": "show",
    "add": "create",
    # The `set-<field>` family predates `update` and is pinned rather than
    # aliased: converging five commands onto one `update` with five flags is its
    # own change, not a side effect of settling the vocabulary. What the pin buys
    # now is that no *new* command joins the family.
    "set": "update",
    "set-limit": "update",
    "set-github-login": "update",
    "set-owner": "update",
    "set-scopes": "update",
    # Three flat siblings whose noun is "ownership request". They want to nest
    # as `org ownership request` / `list` / `withdraw`.
    "request-ownership": "ownership request",
    "ownership-requests": "ownership list",
    "withdraw-ownership": "ownership withdraw",
}


#: Whole command paths whose leaf is outside the tables above, each with its reason.
#: An entry admits one command, not the word: another group that wants the word adds
#: its own entry and its own reason.
COMMAND_SPELLINGS: dict[tuple[str, ...], str] = {
    ("evals", "push"): "the pushed eval's program names it, as `cmpnd deploy` names a program's source; "
    "create would read as recording an eval run, which the SDK alone does",
    ("providers", "add"): "the providers page's Add provider button and every model-provider CLI users "
    "know spell it add; create would read as a provider record apart from its key",
    ("providers", "remove"): "the pair of providers add, as the providers page spells it",
    ("org", "members", "remove"): "ends another member's membership with a leave's effects; delete would read "
    "as deleting their account, and the record of who removed them stays",
    ("org", "default"): "makes one of the caller's orgs the one new sign-ins start in; update would hide that "
    "it names an org rather than a value, and switch moves only the local key pointer",
    ("providers", "models"): "the models a provider's key can call, a read of the provider's own listing that "
    "list would confuse with the list of providers",
}


def classify_path(path: tuple[str, ...]) -> str:
    """Return which table declares the command at ``path``: ``"command"`` for an entry
    in :data:`COMMAND_SPELLINGS`, and otherwise :func:`classify` of its leaf."""
    if path in COMMAND_SPELLINGS:
        return "command"
    return classify(path[-1])


def classify(leaf: str) -> str:
    """Return which vocabulary table ``leaf`` belongs to.

    One of ``"core"``, ``"domain"``, ``"relation"`` or ``"legacy"`` — or
    ``"undeclared"``, which is what the parity gate fails on.
    """
    if leaf in CORE_VERBS:
        return "core"
    if leaf in DOMAIN_VERBS:
        return "domain"
    if leaf in RELATION_NOUNS:
        return "relation"
    if leaf in LEGACY_SPELLINGS:
        return "legacy"
    return "undeclared"
