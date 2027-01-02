# ---------------------------------------------------------------------------
# WHAT A `probe` COMMAND IS, AND WHICH PROBE MODE LETS AN AGENT RUN IT. Each command's group comes from its row in
# `shared/command_rules/commands.py`; the one rule (`check_command`) is asked by the plugin's guard hook, the CLI's
# write gate (`cli/lifecycle/write_gate.py`) and the MCP bridge, so the three can never disagree.
# ---------------------------------------------------------------------------

#: Characters that mark a word the shell still expands (`$F`, `$(...)`, `--{add,x}`).
#: Glob characters count only in an option's NAME (`--a[d]d`): a literal `[::1]`
#: in a `--base-url` value is common. Reading help (`_may_pass_options_on`) counts
#: them anywhere: there being wrong is only stricter.
_SHELL_EXPANSION_CHARS = frozenset("$`{")
_GLOB_CHARS = frozenset("*?[")

#: Verbs that take something away.
REMOVAL_VERBS = frozenset({"delete", "remove", "rm", "prune", "purge"})

#: A write whose flag also makes another command's write, so it is classified as that one and every
#: rule for it applies: `pane push --pin` pins the pane it saves, so it is `pin add` (pinned views
#: D12; never from a run's script, `write_gate`). The flag is matched as typed: the CLI's own gate sees the expanded argv.
#: `artifact add` is the daemon's, but it sends only what it may read: with `--keep-secrets "<why>"` it is the main
#: agent's own command, which sends the rest (agent feedback B6, 2026-12-23).
KEPT_ARTIFACT_ADD = "artifact add --keep-secrets"
WRITES_ALSO = {"pane push": ("--pin", "pin add"), "artifact add": ("--keep-secrets", KEPT_ARTIFACT_ADD)}

#: `set` commands that are the agent's own write when they change ONLY these flags (hide-live D1-D3):
#: hiding, showing, muting or unmuting a run, hiding or showing an experiment, at any time. Their key
#: is the command and its first such flag as typed (`run set --hidden`), so a refusal names it as typed.
#: Any other option, a root option or a word the shell still changes keeps plain `run set` (refuse when unsure).
FLAG_ONLY_WRITES = {
    "run set": frozenset({"--hidden", "--no-hidden", "--email-alerts", "--no-email-alerts"}),
    "experiment set": frozenset({"--hidden", "--no-hidden"}),
}
#: What may sit beside those flags: who wrote it and where the experiment is, each with a value, and the researcher's ask.
FLAG_ONLY_VALUE_OPTIONS = {
    "run set": frozenset({"--authored-by"}),
    "experiment set": frozenset({"--authored-by", "--project"}),
}
#: Every flags-only key (`run set --hidden`): `DAEMON_AGENT_WRITES` holds them all.
FLAG_ONLY_KEYS = frozenset(command + " " + flag for command, flags in FLAG_ONLY_WRITES.items() for flag in flags)

#: Root `probe` options that take a VALUE (the root callback in `cli/main.py`).
#: Their value is not a command word: `probe --base-url URL notes push` runs
#: `notes push`, and reading the URL as the command waved that write through.
ROOT_VALUE_OPTIONS = frozenset({"--base-url", "--spool-dir"})
#: Its value is no command word either, and the CLI reads it anywhere before `--` (`command_rules/keep_option.py`):
#: `probe run --keep-secrets "list" delete R` runs `run delete`.
KEEP_SECRETS_FLAG = "--keep-secrets"

#: The only help flag the CLI has (`-h` is not registered: click refuses it).
HELP_FLAG = "--help"

#: What the guard hook lets through as asking for help: `--help`, and `-h`, which
#: click refuses as an unknown option before the command runs (D102). The CLI's
#: own write gate reads only `--help`, so it still gates a `-h` run.
HELP_FLAGS = frozenset({HELP_FLAG, "-h"})

#: Commands that hand an unknown option on (`ignore_unknown_options`): there `-h`
#: is an argument and the command runs (`probe daemon worker -h`), so it is no help.
#: Also those that read every word after their first argument as an argument
#: (`allow_interspersed_args` off: `client check`). `test_daemon_profile.py` holds this
#: to the CLI's tree.
UNKNOWN_OPTIONS_PASSED = frozenset(
    {"exec", "docs", "cli search", "daemon worker", "daemon override", "daemon session", "daemon task", "run resume",
     "client check"}
)


def _may_pass_options_on(args: "list[str]") -> bool:
    """May the command these args name read an option as an argument (`UNKNOWN_OPTIONS_PASSED`)?
    So may one the shell may yet fill in or split: a word up to its second that holds a `$`,
    backtick, `{` or glob, or starts with `~` (`probe "$G" worker`, `probe --base-url $U worker`,
    `probe ~+ worker` with PWD=daemon). Read as click gets them: the CLI takes `--manual` out
    first (`split_manual_flag`)."""
    own = drop_manual_flag(args)
    found = 0
    is_value = False
    for token in own:
        if token.startswith("~") or not (_SHELL_EXPANSION_CHARS.isdisjoint(token) and _GLOB_CHARS.isdisjoint(token)):
            return True
        if is_value:
            is_value = False
        elif token.startswith("-"):
            is_value = token == KEEP_SECRETS_FLAG or (not found and token in ROOT_VALUE_OPTIONS)
        else:
            found += 1
            if found == 2:
                break
    words = command_words(own)[:2]
    return bool({" ".join(words), " ".join(words[:1])} & UNKNOWN_OPTIONS_PASSED)


#: Options that take no value in any command that has them (`--yes`, `--dry-run`): click never
#: hands one the `--help` after it, so that `--help` is help. `test_daemon_profile.py` holds each
#: to the CLI's tree. One that takes a value somewhere (`--json`) is not on it.
NO_VALUE_OPTIONS = frozenset({
    "--accept-env", "--after-install", "--agent-rules", "--all", "--allow-mismatch",
    "--allow-missing", "--allow-write", "--ascii", "--async", "--auto-update", "--background",
    "--backup-unsent", "--brief", "--cancel", "--capture", "--chats-all", "--check", "--clear",
    "--clear-dead-end", "--curve", "--derived", "--detached-launcher", "--device", "--direct",
    "--discard-unsent", "--down", "--dry-run", "--endpoint-only", "--experimental",
    "--failing", "--files", "--fix", "--follow", "--force", "--from-evals", "--full", "--held",
    "--hung", "--import-changed", "--import-unverified", "--include-discovery",
    "--include-excluded", "--include-unresolved", "--linear-y", "--list", "--log-y",
    "--no-agent-rules", "--no-auto-update", "--no-browser", "--no-capture",
    "--no-capture-outputs", "--no-color", "--no-env", "--no-expand", "--no-files", "--no-gpu",
    "--no-include-unresolved", "--no-plugin", "--no-preview", "--no-tracking", "--no-transcripts",
    "--no-upload", "--no-verify", "--no-visuals", "--no-wait", "--not-produced", "--offline", "--offer-queue",
    "--once", "--overlay", "--parallel", "--peek", "--pending", "--pending-only", "--pin",
    "--plugin", "--preview", "--print", "--probe-remote", "--produced", "--project-from-env", "--publish",
    "--pull-only", "--push-only", "--quiet", "--raw", "--readme-embed", "--recommended",
    "--recursive", "--reference", "--refresh", "--reinstall", "--replace", "--retry-dead",
    "--review-excluded", "--revoke-all", "--samples", "--send", "--send-back", "--shared",
    "--show", "--skypilot-sso", "--slow", "--steal", "--steps", "--sync", "--top-level",
    "--tracking", "--transcripts", "--transcripts-only", "--uninstall", "--until-resume",
    "--upload", "--use", "--verbose", "--verify", "--verify-only", "--visuals", "--wait",
    "--wandb-only", "--whole-run", "--writer", "--yes", "-f", "-y"
}) | MANUAL_FLAGS


def is_no_value_option(word: str, args: "list[str]") -> bool:
    """Is `word`, one of these args (after `probe`), an option that takes no value
    (`NO_VALUE_OPTIONS`)? Not where the command passes unknown options on: there
    it may be an argument, and so may the `--help` after it."""
    return word in NO_VALUE_OPTIONS and not _may_pass_options_on(args)


def is_help_flag(word: str, args: "list[str]") -> bool:
    """Is `word`, one of these args (after `probe`), a help flag the command
    reads as one (`HELP_FLAGS`)? `-h` is not where the command passes it on."""
    if word == HELP_FLAG:
        return True
    return word in HELP_FLAGS and not _may_pass_options_on(args)

# BEGIN COMMAND_TABLE (generated by `make sync-command-table`; edit the rows in shared/command_rules/commands.py)
_COMMAND_SETS = {
    "run": frozenset({
        "code save",
        "exec",
        "log",
        "run child", "run end", "run fork", "run resume", "run start", "run token",
        "samples proxy",
        "timeline add",
        "trial add", "trial drain", "trial expand", "trial export", "trial reconcile", "trial stage", "trial watch",
    }),
    "about": frozenset({
        "access-group list",
        "agent-rules refresh",
        "approvals",
        "ask",
        "capture off", "capture on",
        "capy disconnect", "capy sync",
        "cli search",
        "client check",
        "compute clusters", "compute connect", "compute disable", "compute enable", "compute enroll-token list",
        "compute history", "compute idle", "compute job save", "compute job show", "compute job stop",
        "compute machine", "compute machines", "compute queue", "compute queue login", "compute queue logout",
        "compute reply", "compute run", "compute usage",
        "context list", "context show",
        "daemon status",
        "docs",
        "doctor",
        "draft edit",
        "example delete", "example keep", "example status",
        "feedback flush", "feedback install", "feedback send",
        "file preview",
        "import cancel", "import check", "import find", "import folders", "import key receive", "import key request",
        "import question", "import review", "import status",
        "install",
        "login",
        "logout",
        "mcp status",
        "notes sync",
        "outbox drain", "outbox retry", "outbox status", "outbox watch",
        "repair",
        "service check-now", "service start", "service status", "service stop",
        "session answer", "session control", "session default", "session env", "session keep-secrets",
        "session messages", "session owed", "session project show", "session send", "session state", "session status",
        "session toggle", "session track", "session untrack",
        "setup",
        "status",
        "statusline show", "statusline status",
        "subscription add", "subscription list", "subscription remove",
        "sync",
        "token list",
        "uninstall",
        "update",
        "wandb discover", "wandb find", "wandb key receive", "wandb key request", "wandb key set", "wandb key status",
        "wandb login",
        "whoami",
        "wizard",
        "workspace get", "workspace limit", "workspace list", "workspace use", "workspace writers show",
    }),
    "lookup": frozenset({
        "artifact download", "artifact list", "artifact pin-impact", "artifact tree", "artifact versions",
        "checkpoint best", "checkpoint list",
        "code commits", "code list", "code restore", "code show",
        "daemon log", "daemon session", "daemon task",
        "dataset download", "dataset list", "dataset show",
        "decision list",
        "episodes commands", "episodes list", "episodes live", "episodes show", "episodes weights",
        "experiment branch", "experiment get", "experiment inherited", "experiment lineage", "experiment list",
        "experiment relations", "experiment reproduce", "experiment versions",
        "lineage show",
        "mcp call", "mcp tools",
        "metrics export", "metrics grouped", "metrics latest", "metrics list", "metrics plot", "metrics points",
        "metrics table", "metrics view data", "metrics view list", "metrics view preview", "metrics view show",
        "notes audit-advisory", "notes checkout", "notes find", "notes list", "notes show", "notes status",
        "notes team", "notes versions",
        "pane data", "pane get", "pane list", "pane versions",
        "paper citations", "paper find", "paper graph", "paper list", "paper relations", "paper show",
        "pin list",
        "plan list", "plan show",
        "project branches", "project contributors", "project get", "project lineage", "project list",
        "project suggest",
        "run bundle", "run check", "run commands", "run compare", "run config", "run coordinates", "run count",
        "run edits", "run events", "run get", "run group get", "run group list", "run inputs", "run list", "run logs",
        "run reproduce", "run upstream",
        "samples capture", "samples compare", "samples dataset-scores", "samples export", "samples failures",
        "samples hardware", "samples list", "samples logs", "samples points", "samples show", "samples stats",
        "samples task", "samples task-history", "samples tasks", "samples tokens", "samples verdict",
        "session export",
        "shared download", "shared list",
        "source list", "source show",
        "summary checkout",
        "thread get", "thread list",
        "timeline get", "timeline list",
        "visuals options",
        "watch",
    }),
    "write": frozenset({
        "artifact add", "artifact move", "artifact version-add",
        "backfill",
        "chart layout", "chart set",
        "checkpoint use",
        "code attach", "code confirm", "code detach",
        "dataset add", "dataset use",
        "decision add",
        "episodes cancel", "episodes retry", "episodes tail",
        "eval register",
        "example conclude", "example start",
        "experiment create", "experiment fork", "experiment freeze", "experiment move", "experiment set",
        "lineage add",
        "metrics backfill", "metrics view create", "metrics view update",
        "notes append", "notes create", "notes edit", "notes push", "notes rename", "notes revert", "notes write",
        "pane push", "pane revert",
        "paper add", "paper tag", "paper update",
        "pin add", "pin remove",
        "plan cite", "plan save", "plan uncite", "plan update",
        "project create", "project move", "project reference add", "project set", "project tag",
        "run allow-file", "run edit", "run expect", "run group create", "run group set", "run move",
        "run outside-ids", "run revert", "run send", "run set", "run tag",
        "session project clear", "session project set",
        "source add",
        "summary append", "summary edit", "summary push",
        "thread add", "thread comment", "thread delete", "thread link", "thread resolve", "thread set",
        "thread unlink",
        "visuals set",
        "workspace create", "workspace generation", "workspace icon", "workspace rename", "workspace set",
    }),
    "removal": frozenset({
        "artifact delete",
        "decision delete",
        "experiment delete",
        "lineage remove",
        "metrics delete", "metrics view delete",
        "notes delete",
        "pane delete",
        "paper delete",
        "project delete", "project reference remove",
        "run delete",
        "shared delete",
    }),
    "keys": frozenset({
        "compute disconnect", "compute enroll-token create", "compute enroll-token revoke",
        "context delete", "context use",
        "daemon install",
        "mcp env", "mcp headers", "mcp token set", "mcp token unset",
        "outbox adopt", "outbox discard", "outbox pause", "outbox rename", "outbox resume",
        "project use",
        "session undelete",
        "snapshot-prune-refs",
        "statusline install", "statusline uninstall",
        "team-key create", "team-key list",
        "token create", "token extend", "token revoke",
    }),
    "bulk": frozenset({
        "artifact gc-uploads",
        "import resume", "import start", "import wandb",
        "session delete",
        "workspace delete",
    }),
    "never": frozenset({
        "daemon authorize", "daemon override", "daemon worker",
        "deny",
        "session initialize",
    }),
    "agent_writes": frozenset({
        "chart layout", "chart set",
        "code save",
        "episodes cancel", "episodes retry", "episodes tail",
        "example conclude", "example start",
        "exec",
        "log",
        "pane delete", "pane push", "pane revert",
        "pin add", "pin remove",
        "project create",
        "run allow-file", "run child", "run end", "run expect", "run fork", "run resume", "run send", "run start",
        "run token",
        "samples proxy",
        "timeline add",
        "trial add", "trial drain", "trial expand", "trial export", "trial reconcile", "trial stage", "trial watch",
    }),
    "agent_writes_on_one_run": frozenset({
        "episodes cancel", "episodes retry", "episodes tail",
        "run allow-file", "run expect", "run send",
    }),
    "own_lookups": frozenset({
        "artifact download", "artifact list", "artifact tree", "artifact versions",
        "checkpoint best", "checkpoint list",
        "code list", "code restore", "code show",
        "dataset download", "dataset list",
        "episodes commands", "episodes list", "episodes live", "episodes show", "episodes weights",
        "experiment get", "experiment list",
        "metrics export", "metrics grouped", "metrics list", "metrics plot", "metrics points", "metrics table",
        "metrics view list", "metrics view show",
        "notes list", "notes show", "notes versions",
        "pane data", "pane get", "pane list", "pane versions",
        "paper find", "paper show",
        "pin list",
        "plan list", "plan show",
        "project contributors", "project get", "project list", "project suggest",
        "run bundle", "run check", "run commands", "run compare", "run config", "run count", "run edits",
        "run events", "run get", "run group get", "run group list", "run inputs", "run list", "run logs",
        "run reproduce", "run upstream",
        "samples capture", "samples compare", "samples dataset-scores", "samples failures", "samples hardware",
        "samples list", "samples logs", "samples points", "samples show", "samples stats", "samples task",
        "samples task-history", "samples tasks", "samples tokens", "samples verdict",
        "source list", "source show",
        "thread get", "thread list",
        "timeline get", "timeline list",
    }),
}
# END COMMAND_TABLE

# A command's group, as `commands.py` names it.
GROUP_RUN = "run"
GROUP_ABOUT = "about"
GROUP_LOOKUP = "lookup"
GROUP_WRITE = "write"
GROUP_REMOVAL = "removal"
GROUP_KEYS = "keys"
GROUP_BULK = "bulk"
GROUP_NEVER = "never"
_COMMAND_GROUPS = {
    command: group
    for group in (GROUP_RUN, GROUP_ABOUT, GROUP_LOOKUP, GROUP_WRITE, GROUP_REMOVAL, GROUP_KEYS, GROUP_BULK, GROUP_NEVER)
    for command in _COMMAND_SETS[group]
}

#: Commands a flag moves to another group. Bare `project contributors` lists who is credited; `samples export` writes a
#: file here, and with the flag a team dataset too; `workspace use --clear` leaves every create with no workspace, and
#: `workspace limit` with a flag, or a workspace (`_SETS_BY_ARGUMENT`), sets what Probe reads on this computer. A word
#: the shell has not filled in yet could be the flag, so it counts (`_flag_writes`).
GROUPS_BY_FLAG = {
    "project contributors": (frozenset({"--add", "--remove"}), GROUP_WRITE),
    "samples export": (frozenset({"--register-dataset"}), GROUP_WRITE),
    "workspace use": (frozenset({"--clear"}), GROUP_KEYS),
    "workspace limit": (frozenset({"--team", "--team-items"}), GROUP_KEYS),
}
#: The command whose argument (a workspace) sets it: bare, it only shows.
_SETS_BY_ARGUMENT = "workspace limit"

#: The lookups an agent makes all the time beside the daemon: `OWN_LOOKUP_NOTE` does not follow them.
OWN_LOOKUPS = _COMMAND_SETS["own_lookups"]

# BEGIN OLD_NAMES (generated by `make sync-old-names`; edit the rows in shared/command_rules/old_names/old_names.py)
_OLD_NAMES = {
    "alerts": "subscription",
    "alerts follow": "subscription add",
    "alerts list": "subscription list",
    "alerts unfollow": "subscription remove",
    "bundle": "run bundle",
    "commits": "code commits",
    "companion": "daemon",
    "companion authorize": "daemon authorize",
    "companion log": "daemon log",
    "coordinates": "run coordinates",
    "decision remove": "decision delete",
    "events": "run events",
    "flush": "outbox drain",
    "get": "run get",
    "group": "run group",
    "group create": "run group create",
    "group get": "run group get",
    "group list": "run group list",
    "group set": "run group set",
    "link": "run outside-ids",
    "metrics wide": "metrics table",
    "pane rm": "pane delete",
    "paper details": "paper show",
    "paper get": "paper show",
    "paper remove": "paper delete",
    "pin rm": "pin remove",
    "project code": "code",
    "project code attach": "code attach",
    "project code confirm": "code confirm",
    "project code detach": "code detach",
    "project code list": "code list",
    "project patch": "project set",
    "project pick": "project suggest",
    "provenance": "lineage show",
    "run metrics": "metrics points",
    "run series": "metrics list",
    "samples cancel": "episodes cancel",
    "samples commands": "episodes commands",
    "samples episode": "episodes show",
    "samples episodes": "episodes list",
    "samples live": "episodes live",
    "samples retry": "episodes retry",
    "samples tail": "episodes tail",
    "samples weights": "episodes weights",
    "series": "metrics",
    "series latest": "metrics latest",
    "session home": "session project",
    "session home clear": "session project clear",
    "session home set": "session project set",
    "session home show": "session project show",
    "snapshot": "code save",
    "snapshot-restore": "code restore",
    "snapshot-show": "code show",
    "version": "experiment",
    "version create": "experiment freeze",
    "version list": "experiment versions",
    "views": "metrics view",
    "views create": "metrics view create",
    "views data": "metrics view data",
    "views delete": "metrics view delete",
    "views list": "metrics view list",
    "views preview": "metrics view preview",
    "views show": "metrics view show",
    "views update": "metrics view update",
}
_OLD_BARE_IDS = {
    "version create": ["--label"],
    "version list": [],
}
_REMOVED_NAMES = {
    "access-group add": "`probe access-group add` was removed: a team owner or admin does this in the dashboard, under Settings > Team > Groups (Edit)",
    "access-group create": "`probe access-group create` was removed: a team owner or admin does this in the dashboard, under Settings > Team > Groups (New group)",
    "access-group delete": "`probe access-group delete` was removed: a team owner or admin does this in the dashboard, under Settings > Team > Groups (Remove)",
    "access-group remove": "`probe access-group remove` was removed: a team owner or admin does this in the dashboard, under Settings > Team > Groups (Edit)",
    "access-group rename": "`probe access-group rename` was removed: a team owner or admin does this in the dashboard, under Settings > Team > Groups (Edit)",
    "artifact set": "`probe artifact set` was removed: notes on files were removed; say what a file is in its run's notes (`probe notes append --run RUN --text ...`)",
    "companion feedback": "`probe companion feedback` was removed. Tell the daemon what to fix, from the chat it records: `probe ask --writer 'WHAT TO FIX'`.",
    "companion report": "`probe companion report` was removed. Use `probe daemon log [SESSION]`: every write the daemon made, held or was refused, and why, with the counts.",
    "companion trace": "`probe companion trace` was removed. Use `probe daemon log [SESSION]`: every write the daemon made, held or was refused, and why, with the counts.",
    "compute node": "`probe compute node` was removed. Use `probe compute machine`. Run `probe update` if unavailable.",
    "compute nodes": "`probe compute nodes` was removed. Use `probe compute machines`. Run `probe update` if unavailable.",
    "daemon feedback": "`probe daemon feedback` was removed. Tell the daemon what to fix, from the chat it records: `probe ask --writer 'WHAT TO FIX'`.",
    "daemon report": "`probe daemon report` was removed. Use `probe daemon log [SESSION]`: every write the daemon made, held or was refused, and why, with the counts.",
    "daemon trace": "`probe daemon trace` was removed. Use `probe daemon log [SESSION]`: every write the daemon made, held or was refused, and why, with the counts.",
    "edge": "This command was removed. Run `probe lineage --help`.",
    "edge add": "This command was removed. Run `probe lineage add` with the same options.",
    "edge remove": "This command was removed. Run `probe lineage remove` with the same options.",
    "experiment edges": "This command was removed. Run `probe experiment relations` with the same experiment.",
    "experiment tag": "`probe experiment tag` was removed: an experiment's tags are read-only since experiments moved to their own record; tag the project instead (`probe project tag`), or say it in the question or notes",
    "pane preview": "project previews were removed: `probe pane preview` does nothing now",
    "paper edges": "This command was removed. Run `probe paper relations` with the same project.",
    "shared add": "Team-level files are read-only now: workspace files, and Shared files that are not team datasets, take no new file, version or move (list, download and delete still work), so nothing was sent or queued. Register data as a team dataset with `probe dataset add PATH --name NAME`, or file it under a run or project: `probe artifact add RUN FILE`, `probe artifact add FILE --project P`.",
    "shared share": "Team-level files are read-only now: workspace files, and Shared files that are not team datasets, take no new file, version or move (list, download and delete still work), so nothing was sent or queued. Register data as a team dataset with `probe dataset add PATH --name NAME`, or file it under a run or project: `probe artifact add RUN FILE`, `probe artifact add FILE --project P`.",
    "shared unshare": "Team-level files are read-only now: workspace files, and Shared files that are not team datasets, take no new file, version or move (list, download and delete still work), so nothing was sent or queued. Register data as a team dataset with `probe dataset add PATH --name NAME`, or file it under a run or project: `probe artifact add RUN FILE`, `probe artifact add FILE --project P`.",
    "span add": "`probe span add` was removed. Use `probe timeline add`. Run `probe update` if Timeline is unavailable.",
    "span get": "`probe span get` was removed. Use `probe timeline get`. Run `probe update` if Timeline is unavailable.",
    "span list": "`probe span list` was removed. Use `probe timeline list`. Run `probe update` if Timeline is unavailable.",
    "thread attempt": "`probe thread attempt` was removed: use `probe thread comment THREAD --text 'TEXT'`",
    "trial get": "`probe trial get` was removed: a run's rollouts are on its timeline. Use `probe timeline get <id>`: a trial id is its rollout event id.",
    "trial list": "`probe trial list` was removed: a run's rollouts are on its timeline. Use `probe timeline list RUN --type rollout`.",
    "trial set": "`probe trial set` was removed: a run's rollouts are on its timeline. Use `probe timeline get <id>`: a trial id is its rollout event id.",
    "views rename": "`probe views rename` was removed: use `probe metrics view update ID --name NAME`",
    "wandb import-hosted": "`probe wandb import-hosted` was removed: W&B runs come in through the import. Run `probe import review --wandb-project ENTITY/PROJECT`, then `probe import start <id>` with the id it answers.",
    "wandb import-local": "`probe wandb import-local` was removed: W&B runs come in through the import. Run `probe import review --wandb-folder FOLDER`, then `probe import start <id>` with the id it answers.",
    "workspace writers set": "`probe workspace writers set` was removed: a team owner or admin does this in the dashboard, under Settings > Workspaces (the workspace's settings icon, then Permissions)",
}
# END OLD_NAMES

#: WHAT THE AGENT STILL WRITES IN THE `daemon` STATE, without `--manual`: the
#: launch of a run, the run's own data -- the `instrument-code` surface the
#: daemon never authors -- and the project a run needs when none fits (daemon v2,
#: D2 / S11; every run has a project since floating runs retired). The
#: experiment and sweep group a run belongs in, and renaming or moving projects
#: and runs, stay the DAEMON's. Keys are the command's own
#: words, as the command table has them (`COMMANDS`).
#: `probe session status` prints this list as `daemon.agent_writes`, and
#: `DAEMON_CONTEXT` below says the same thing in words.
#: `run token` mints, extends or revokes the one-run token a remote job records
#: with: part of the launch (`probe exec --detached-launcher` mints one), and
#: the run's expiry alert tells the agent to `--extend` it.
#: `pane push` saves a pane, a visual the coding agent writes over its runs' data
#: (`write-pane`): the agent's own work (R10 of run-compare-and-panes). `pane delete` removes
#: the agent's own pane beside it (agent-friendly R11): the daemon never writes one,
#: so a removal sent its way (the profile's refusal) had nowhere to go.
#: `pin add` and `pin remove` pin a chart or view to the top of a page and unpin it: the coding agent's
#: call, sparingly (run flags D13); the daemon's writer never pins. Never from a run's script (`write_gate`).
#: On top of the table: a file the daemon may not read (a key file, a private one), sent as it is and logged, and
#: a run's or experiment's hide flag, a run's mute flag (hide-live D1).
DAEMON_AGENT_WRITES = _COMMAND_SETS["agent_writes"] | {KEPT_ARTIFACT_ADD} | FLAG_ONLY_KEYS

#: The agent's writes (`DAEMON_AGENT_WRITES`) that name a run: inside a run (`PROBE_RUN_ID`) they are
#: its own work only on that run (`write_gate._refuse_in_run`). `episodes cancel|retry|tail RUN ROLLOUT` ask a
#: producer of RUN, so inside r1 a rollout of r2 is gated like any write.
AGENT_WRITES_NAMING_A_RUN = _COMMAND_SETS["agent_writes_on_one_run"] | frozenset(
    key for key in FLAG_ONLY_KEYS if key.startswith("run set ")
)

#: Writes that are the run's OWN data only when a run makes them: inside a
#: `probe exec` job or an SDK script (`PROBE_RUN_ID` set), a `probe artifact add`
#: attaches the run's file, the same write the SDK's `log_artifact` makes there
#: ungated. From the agent's own shell it is the daemon's (an artifact the
#: session made), so it stays out of `DAEMON_AGENT_WRITES`. The CLI's write gate
#: admits it only anchored to the run (no `--project`, `--experiment`,
#: `--workspace`, `--shared` or `--from-manifest`).
DAEMON_RUN_WRITES = frozenset({"artifact add"})


def carries_directed(args: "list[str]") -> bool:
    """Do these args (after `probe`) carry `MANUAL_FLAG`, in either spelling, where the CLI reads it?

    Before a standalone `--` only, as `split_manual_flag` strips it:
    after that it belongs to the command `probe exec` launches.
    """
    own = args[: args.index("--")] if "--" in args else args
    return not MANUAL_FLAGS.isdisjoint(own)


def command_words(args: "list[str]") -> "list[str]":
    """The (at most three) words click dispatches on, from the args after `probe`.

    The third is a command word only where the command table has a command of
    three; anywhere else it is the command's first argument, and is ignored.
    Mirrors click's own resolution closely enough for a gate: options are
    skipped, and so is the VALUE of a root option that takes one; a `--` before
    the command words is skipped too (click still dispatches the command after
    it), while after `exec` everything past `--` is the launched command.
    """
    return [args[place] for place in _find_command_words(args)]


def _find_command_words(args: "list[str]") -> "list[int]":
    """Where `command_words` are in `args`."""
    places: "list[int]" = []
    skip_value = False
    for place, token in enumerate(args):
        if skip_value:
            skip_value = False
            continue
        if token == "--":
            if [args[found] for found in places[:1]] == ["exec"]:
                break
            continue
        if token.startswith("-"):
            if token == KEEP_SECRETS_FLAG or (not places and token in ROOT_VALUE_OPTIONS):
                skip_value = True
            continue
        places.append(place)
        if len(places) == 3:
            break
    return places


def _find_name_words(args: "list[str]") -> "list[int]":
    """Where the words that may be one command's name are: side by side but for a `--`, which click skips, and the two
    flags `main` takes out itself. In `project --name patch x`, `patch` is a value and `project patch` is not what was
    typed."""
    places = _find_command_words(args)
    for at in range(1, len(places)):
        if not _is_only_main_flags(args[places[at - 1] + 1:places[at]]):
            return places[:at]
    return places


def _is_only_main_flags(between: "list[str]") -> bool:
    if between[-1:] == ["--"]:
        between = between[:-1]
    is_reason = False
    for token in between:
        if is_reason:
            is_reason = False
        elif token == KEEP_SECRETS_FLAG:
            is_reason = True
        elif token not in MANUAL_FLAGS and not token.startswith(KEEP_SECRETS_FLAG + "="):
            return False
    return True


class ResolvedName:
    """What `resolve_old_name` made of a command line: `args` to run, and, when its name was an old one, that `old`
    name with the `new` one it became, or with why it was `removed` and what to use instead."""

    __slots__ = ("args", "old", "new", "removed")

    def __init__(self, args: "list[str]", old: "str | None" = None, new: "str | None" = None,
                 removed: "str | None" = None) -> None:
        self.args, self.old, self.new, self.removed = args, old, new, removed

    def make_hint(self) -> "str | None":
        """The one line that names the new command, or None when the name typed is today's."""
        if self.new is None:
            return None
        return f"`probe {self.old}` is now `probe {self.new}`; the old name goes in a later release"


def resolve_old_name(args: "list[str]") -> ResolvedName:
    """The args after `probe` with an old command name (`_OLD_NAMES`) swapped for its new one, then each other spelling
    for the command's own (`_use_main_spelling`). Every reader calls it before it asks what a command may do (the CLI's
    `main`, the guard hook, `command_rules._walk`, the service's fence), so no spelling gets an answer the command's own
    would not. Root options before it stay, and nothing past `exec`'s `--` is read (`exec -- probe get r1`). A removed
    name's args come back as typed."""
    args = list(args)
    places = _find_name_words(args)
    for size in range(len(places), 0, -1):
        words = [args[place] for place in places[:size]]
        old = " ".join(words)
        if old.split() != words:
            continue  # one quoted word, "paper get", names no command
        if old in _REMOVED_NAMES:
            return ResolvedName(args, old, removed=_REMOVED_NAMES[old])
        if size < len(places) and any(name.startswith(old + " ") for name in _OLD_NAMES):
            break  # an old group (`companion`) with a word it never had
        if old in _OLD_NAMES or old in _ACCEPTED_NAMES:
            first, last = places[0], places[size - 1]
            # A `--` between the words was the old group's to read: after the new name it would end the command's options.
            rest = [arg for place, arg in enumerate(args)
                    if place > first and place not in places[1:size] and not (place < last and arg == "--")]
            if old in _OLD_BARE_IDS:
                rest = _mark_bare_id(rest, [*_OLD_BARE_IDS[old], KEEP_SECRETS_FLAG])
            new = _OLD_NAMES.get(old) or _ACCEPTED_NAMES[old]
            spelled = _use_main_spelling(args[:first] + new.split() + rest)
            return ResolvedName(spelled, old, new) if old in _OLD_NAMES else ResolvedName(spelled)
    return ResolvedName(_use_main_spelling(args))


def _mark_bare_id(rest: "list[str]", value_options: "list[str]") -> "list[str]":
    """`rest`, the words after an old name, with `id:` in front of its first argument when that is a bare id."""
    from uuid import UUID

    is_value = is_past_options = False
    for place, token in enumerate(rest):
        if is_value:
            is_value = False
        elif token == "--" and not is_past_options:
            is_past_options = True
        elif token.startswith("-") and not is_past_options:
            is_value = token in value_options
        else:
            try:
                UUID(token)
            except ValueError:
                return rest
            return [*rest[:place], "id:" + token, *rest[place + 1:]]
    return rest


def find_command_group(args: "list[str]") -> "tuple[str, str | None]":
    """`(name, group)` of the command the args after `probe` run: its words as the table has them, and what the modes
    judge it by. A flag that makes it more than its row says counts (`WRITES_ALSO`, `FLAG_ONLY_WRITES`,
    `GROUPS_BY_FLAG`). `(words, None)` for one the table does not have: a group alone, a word the shell still fills in,
    no such command, or one newer than this copy."""
    words = command_words(args)
    for size in (3, 2, 1):
        name = " ".join(words[:size])
        if len(words) < size or name not in _COMMAND_GROUPS:
            continue
        if name in WRITES_ALSO and _names_flag(args, WRITES_ALSO[name][0]):
            return (WRITES_ALSO[name][1], GROUP_WRITE)
        if name in FLAG_ONLY_WRITES:
            flag = _get_only_flag(args, name)
            return (name + " " + flag if flag else name, GROUP_WRITE)
        flags, by_flag = GROUPS_BY_FLAG.get(name, (frozenset(), None))
        if _flag_writes(args, flags) or (name == _SETS_BY_ARGUMENT and len(words) > size):
            return (name, by_flag)
        return (name, _COMMAND_GROUPS[name])
    size = 3 if len(words) == 3 and _is_group(" ".join(words[:2])) else 2 if words and _is_group(words[0]) else 1
    return (" ".join(words[:size]), None)


def classify_probe_args(args: "list[str]") -> "tuple[str | None, str]":
    """`(kind, matched)` for the args after `probe`: "write" (it records something), "read" (it looks the team's
    record up) or None (Probe itself, or something taken away), and `probe <command>`. What the summary, note and
    logbook bookkeeping asks; whether a chat may run it is `check_command`'s. A word a known group does not have is a
    write: the command may be newer than this copy."""
    name, group = find_command_group(args)
    if not name:
        return (None, "")
    if group is None:
        return ("write" if " " in name and not _is_group(name) else None, "probe " + name)
    if group == GROUP_LOOKUP:
        return ("read", "probe " + name)
    is_write = group in (GROUP_RUN, GROUP_WRITE) or (group == GROUP_BULK and name.split()[-1] not in REMOVAL_VERBS)
    return ("write" if is_write else None, "probe " + name)


def _get_only_flag(args: "list[str]", command: str) -> "str | None":
    """The first `FLAG_ONLY_WRITES` flag of `command` when these args change nothing else, else None.
    Every option must be one of its flags, `FLAG_ONLY_VALUE_OPTIONS` or `--manual`, and no word may be one the shell still
    changes (`$X`, `--{hidden,name}`, a glob that could match a file named `--name=x`)."""
    flags, with_value = FLAG_ONLY_WRITES[command], FLAG_ONLY_VALUE_OPTIONS[command]
    first = None
    is_value = False
    for arg in args:
        if not (_SHELL_EXPANSION_CHARS.isdisjoint(arg) and _GLOB_CHARS.isdisjoint(arg)):
            return None
        if is_value:
            if arg.startswith("-"):
                return None
            is_value = False
        elif "=" in arg and arg.split("=", 1)[0] in with_value:
            continue
        elif arg in with_value:
            is_value = True
        elif arg in flags:
            first = first or arg
        elif arg.startswith("-") and arg not in MANUAL_FLAGS:
            return None
    return None if is_value else first


def _names_flag(args: "list[str]", flag: str) -> bool:
    """Does one of these args name `flag` (`--flag=value` too)?"""
    return any(arg.split("=", 1)[0] == flag for arg in args)


def daemon_allows_agent(matched: str) -> bool:
    """Does the `daemon` state leave this write to the agent? (`matched` from
    `classify_probe_args`.)"""
    key = matched[len("probe "):] if matched.startswith("probe ") else matched
    return key in DAEMON_AGENT_WRITES


#: The researcher's switch for this chat, typed into a shell. The agent moves it
#: only when the person asked, with `--manual`, and only by `session state
#: <target>` (fixes-1107b T3): `toggle`, `track` and `untrack` flip it, so a
#: retried one undoes itself, and an agent never runs them. The researcher's own
#: `/probe` reaches the hooks, not a shell. `session default` is not on it
#: (D102): it sets what NEW chats start as (`read|off` need `--manual`, UC2).
RESEARCHER_SWITCH = frozenset(
    {"session state", "session toggle", "session track", "session untrack"}
)

#: The one switch command an agent may run, with `--manual` (T3): it sets, never flips.
SWITCH_SET = "session state"

#: What the guard hook stops wherever it stands on a line, whatever the line did to the mode before it: the daemon
#: itself, the chat's first seed, and the takeover commands removed on 2026-10-06. The CLI stops the first two as well
#: (`check_command`: GROUP_NEVER), but for the Probe service's own calls, which carry this chat's environment.
HOOK_ONLY_COMMANDS = frozenset({"daemon worker", "session initialize", "session inline", "session daemon"})

#: How an agent spells this chat's switch and the new-chat default (the npx
#: spelling: the launcher's floor picks a CLI that strips `--manual`).
SWITCH_COMMAND = f"{AGENT_COMMAND} session state <on|read|off|inline> --manual"

#: Where the default for new chats is set, said in each switch refusal: `/probe` reaches only this chat.
SWITCH_DEFAULT_HINT = (
    f"`/probe` moves only this chat; `{AGENT_COMMAND} session default on|read|off` sets what new chats "
    "start as (`read` and `off` with `--manual`, once the person said yes)."
)

#: What the guard and the CLI answer an agent that moves this chat's switch
#: without `--manual` (T3).
INLINE_SWITCH_DENY = (
    "`{matched}` moves the researcher's Probe switch, so it was refused before it ran. Move it only when the "
    "person asked for exactly this: then run `" + SWITCH_COMMAND + "`. Never move it on your own; the person "
    "can also type `/probe on`, `/probe read`, `/probe off` or `/probe inline`. "
    + SWITCH_DEFAULT_HINT
)

#: What the guard answers an agent the daemon records for that moves the switch
#: without `--manual`. Kimi runs a typed `/probe on` through a hook whose output
#: never reaches the model, so the agent reads the skill, goes looking for the
#: command itself, and lands here: the answer is that a typed move already
#: happened.
RESEARCHER_SWITCH_DENY = (
    "`{matched}` moves the researcher's Probe switch, so it was refused before it ran: a `/probe` they typed "
    "has already moved it, and `probe session status` prints where it landed. If they asked you to move it, "
    "run `" + SWITCH_COMMAND + "`; never move it on your own. "
    + SWITCH_DEFAULT_HINT
)

#: The agent's own Skill-tool call of the switch (Claude Code's `Skill`, the older `SlashCommand`) that
#: would lower this chat's recording or flip it (T3): the person's typed `/probe` is a prompt, never a
#: tool call, so this one is the model's. `{matched}` the call, `{target}` the state it asked for.
SKILL_SWITCH_DENY = (
    "`{matched}` is your own call of the Probe switch, and it would make this chat record less (or flip it), "
    "so it was refused before it ran: only the person moves it that way. Ask the person first; if they say "
    f"yes, run `{AGENT_COMMAND} session state {{target}} --manual`. "
    + SWITCH_DEFAULT_HINT
)

#: The agent's own Skill-tool call of the switch in an auto chat (`is_auto_chat`): it moves the switch
#: through `session state`, which keeps the move the agent's, so auto goes on.
AUTO_SKILL_SWITCH = (
    "`{matched}` was not run: Probe is in auto mode, so set this chat's state with "
    "`probe session state <on|read|off|inline>`."
)

#: `toggle`, `track` and `untrack` from an agent, `--manual` or not (T3).
SWITCH_FLIP_DENY = (
    "`{matched}` flips this chat's Probe switch, so a retry would undo itself: it was refused before it ran. "
    "When the person asks, set it with `" + SWITCH_COMMAND + "`. "
    + SWITCH_DEFAULT_HINT
)

# ---------------------------------------------------------------------------
# THE ONE RULE: which commands each Probe mode lets an agent run (Richard, 2026-12-30). The command and the mode decide;
# who set the mode changes only the way out a refusal names. `sdk/marker/DESIGN.md` has the table.
# ---------------------------------------------------------------------------

#: The modes, as `AgentAccess.mode` says them. MODE_INLINE is every chat whose agent records it: nothing is judged.
MODE_ON = "on"
MODE_READ = "read"
MODE_OFF = "off"
MODE_INLINE = "inline"

#: How every refusal by the rule starts: a hook that reads it in a command's stderr knows the CLI judged it.
NOT_RUN = "Not run: "
#: A lookup or a write in `off`, a write in `read`; then the way out (`_make_way_out`).
OFF_DENY = NOT_RUN + "Probe is off in this chat."
READ_DENY = NOT_RUN + "Probe is read-only in this chat, so nothing can be written."
#: ...where the agent moves the switch itself. `{switch}`: `inline`, or `on` where no daemon runs, which is the same there.
_SWITCH_AND_BACK = " If the task requires this command, run `probe session state {switch}` first, then `{mode}` again. "
#: How that ends, and on Runs only, whose rules say chats are not recorded: 2 of 3 agents left the switch alone for it.
_OR_SKIP, _RECORDS_NOTHING = "Otherwise skip it.", "That never records this chat."
#: ...and where a person typed the mode. `{state}`: `on`, or `read` for a lookup.
_ASK_RESEARCHER = " If the task requires it, ask, then run `probe session state {state} --manual`."
#: A write in `on`. Its last two sentences alone while the daemon is down (`get_daemon_down_deny`).
_MANUAL_RETRY = "If the task requires this command, run it again with `--manual`. Probe stays on."
DAEMON_RECORDS_DENY = (
    NOT_RUN + "the Probe daemon is recording this chat and makes these changes itself. " + _MANUAL_RETRY)
#: What needs the researcher's yes (GROUP_KEYS, GROUP_BULK), and what deletes data for it (`DATA_DELETES`): the same two
#: lines wherever a command is refused for want of one (`get_yes_deny`).
YES_DENY = NOT_RUN + "ask the researcher, then run it again with `--manual`."
DELETE_DENY = NOT_RUN + "this deletes data. Show the researcher what goes, ask, then run it again with `--manual`."
#: The commands of those groups that delete data.
DATA_DELETES = frozenset({"artifact gc-uploads", "outbox discard", "session delete", "workspace delete"})
#: Of those, the one that is refused by the command itself, which then shows what would go: it runs as far as that look.
SHOWS_WHAT_GOES = frozenset({"session delete"})
EVERY_PAGE_DENY = NOT_RUN + "`{offender}` reads every page at once. Drop it and page with `--cursor`."
NEVER_DENY = NOT_RUN + "`{command}` is Probe's own or the researcher's to run, never an agent's."
#: The head of a write's refusal while the Probe daemon is down, or inline was never opened.
DAEMON_DOWN_DENY_HEAD = "`{matched}` was refused before it ran. "

#: After the first lookup in `on` that `OWN_LOOKUPS` does not hold, once per change of the switch.
OWN_LOOKUP_NOTE = (
    "The daemon is still recording this chat, so don't record anything yourself. For a question about the team's past "
    "work, use `probe ask`.")

#: `run list --all` walks every page and holds every run in memory; one page is at most 200 rows. (`project list --all`
#: is one page across workspaces.) Refused in a daemon's chat only.
READS_EVERY_PAGE = {"run list": frozenset({"--all"})}
#: A lookup's flag that puts what it read over the files already in a folder: a daemon's chat runs it as it runs a write.
READS_OVER_FILES = {"run reproduce": "--materialize"}


class ModeRefusal:
    """Why a mode does not let an agent run a command (`check_command`). `why`: the mode, or the group or flag that
    needs a yes. `next_step`: what opens the chat instead (`AgentAccess.next_step`)."""

    __slots__ = ("why", "command", "is_lookup", "offender", "next_step")

    def __init__(self, why: str, command: str, *, is_lookup: bool = False, offender: str = "") -> None:
        self.why, self.command, self.is_lookup, self.offender = why, command, is_lookup, offender
        self.next_step: "str | None" = None


#: `ModeRefusal.why`, beside MODE_OFF, MODE_READ, MODE_ON, GROUP_KEYS, GROUP_BULK and GROUP_NEVER.
WHY_EVERY_PAGE = "every page"
WHY_UPKEEP_FLAG = "upkeep flag"
WHY_COMPUTE = "compute"


def check_command(args: "list[str]", mode: str, *, is_daemon_chat: bool = False) -> "ModeRefusal | None":
    """THE rule: may an agent run these args (after `probe`) in this mode? None when it may. Asked by the guard hook, the
    CLI's write gate and the MCP bridge, after what every mode refuses (`agent_refusal`). `is_daemon_chat`: only there is
    a lookup kept to one page at a time."""
    name, group = find_command_group(args)
    if group == GROUP_NEVER:
        return ModeRefusal(GROUP_NEVER, name)
    if mode == MODE_INLINE:
        return None
    upkeep, offender = _check_upkeep(args)
    if upkeep is not None:
        is_refused = offender is not None and _is_denied_upkeep(upkeep, offender, args)
        return ModeRefusal(WHY_UPKEEP_FLAG, upkeep, offender=offender) if is_refused else None
    compute, needs_yes = compute_command(args)
    if compute is not None:  # its own rule, in every mode
        return ModeRefusal(WHY_COMPUTE, compute) if needs_yes and not carries_directed(args) else None
    if not name or (group is None and _is_group(name)):
        return None  # `probe`, `probe experiment`: prints help
    if group in (GROUP_RUN, GROUP_ABOUT):
        return None
    if group in (GROUP_KEYS, GROUP_BULK):
        return None if carries_directed(args) or name in SHOWS_WHAT_GOES else ModeRefusal(group, name)
    is_over_files = is_daemon_chat and name in READS_OVER_FILES and _names_flag(args, READS_OVER_FILES[name])
    if group == GROUP_LOOKUP and not is_over_files:
        if mode == MODE_OFF:
            return ModeRefusal(mode, name, is_lookup=True)
        every_page = _every_page_flag(args, name) if is_daemon_chat else None
        return ModeRefusal(WHY_EVERY_PAGE, name, is_lookup=True, offender=every_page) if every_page else None
    # A write, a removal, or a word this copy cannot place, which may be either.
    if mode == MODE_ON and (name in DAEMON_AGENT_WRITES or (
            carries_directed(args) and _SHELL_EXPANSION_CHARS.isdisjoint(name) and _GLOB_CHARS.isdisjoint(name))):
        return None
    return ModeRefusal(mode, name)


def make_refusal_text(refusal: ModeRefusal, args: "list[str]", session_id: "str | None") -> str:
    """What the agent reads for `check_command`'s refusal of these args."""
    unknown = get_unknown_command_text(args, session_id)
    if unknown is not None:
        return unknown  # no mode would run it
    if refusal.why == WHY_COMPUTE:
        return get_compute_deny(args, refusal.command)
    if refusal.why == MODE_ON:
        return _make_write_in_on_text(refusal, session_id)
    if refusal.why in (MODE_OFF, MODE_READ):
        return (OFF_DENY if refusal.why == MODE_OFF else READ_DENY) + _make_way_out(refusal, session_id)
    if refusal.why in (GROUP_KEYS, GROUP_BULK):
        return get_yes_deny(refusal.command)
    text = {GROUP_NEVER: NEVER_DENY, WHY_EVERY_PAGE: EVERY_PAGE_DENY, WHY_UPKEEP_FLAG: UPKEEP_FLAG_DENY}[refusal.why]
    command = "probe " + refusal.command
    return text.format(command=command, matched=command, offender=refusal.offender)


def get_yes_deny(command: str) -> str:
    """What `probe <command>`, which needs the researcher's yes, is refused with from an agent without `--manual`."""
    return DELETE_DENY if command in DATA_DELETES else YES_DENY


def _make_way_out(refusal: ModeRefusal, session_id: "str | None") -> str:
    """The second half of an `off` or `read` refusal: the agent's own move of the switch and back, or the researcher's."""
    if session_id and is_auto_chat(session_id):
        switch = INLINE_WORD if session_profile(session_id) == RECORDER_DAEMON else MODE_ON
        is_runs_only = _load_setting_value(SCOPE_PROFILE) == LOWERED_RUNS_ONLY
        return _SWITCH_AND_BACK.format(switch=switch, mode=refusal.why) + (_RECORDS_NOTHING if is_runs_only else _OR_SKIP)
    return _ASK_RESEARCHER.format(state=MODE_READ if refusal.is_lookup else MODE_ON)


def _make_write_in_on_text(refusal: ModeRefusal, session_id: "str | None") -> str:
    """A write in `on`: the daemon makes these; unless it is down, or no daemon serves the chat, where nobody does."""
    matched = "probe " + refusal.command
    if refusal.next_step:
        return DAEMON_DOWN_DENY_HEAD.format(matched=matched) + refusal.next_step
    if session_id and not is_daemon_mode(session_id):  # its first state was never saved
        return DAEMON_DOWN_DENY_HEAD.format(matched=matched) + _MANUAL_RETRY
    outage = get_daemon_outage(session_id) if session_id else None
    return DAEMON_RECORDS_DENY if outage is None else get_daemon_down_deny(session_id, outage, matched)


def get_daemon_down_deny(session_id: str, reason: str, matched: str) -> str:
    """A write's refusal while this chat's Probe daemon is down (`get_daemon_outage`, daemon-files-runs D16): the outage's
    agent text, never that the daemon records. A chat that does not switch (manual, or auto while its Probe daemon comes
    back by itself: D7) hears of `--manual`."""
    said = DAEMON_DOWN_DENY_HEAD.format(matched=matched) + get_outage_agent_text(session_id, reason)
    return said if is_auto_chat(session_id) and needs_person(session_id, reason) else said + "\n\n" + _MANUAL_RETRY


#: What the papers hook answers a paper-type web search it holds (`papers_hook.py`):
#: at most once per `PAPER_FIND_WINDOW_S`, and never after `probe paper find` ran
#: inside it. Richard approved the wording 2026-10-12. Its last sentence (C1): a sandbox
#: that may not write the drop folder gets exit 69 from every `probe`; Probe's hosted MCP
#: needs no local service, and a held search runs when asked again (the hold stamp).
PAPER_SEARCH_HOLD = (
    "Probe searches research papers, so this web search was held. Run "
    '`probe paper find "<the question as a sentence>"` first. After that, web searches run '
    f"normally for {PAPER_FIND_WINDOW_S // 60} minutes. If your sandbox stops `probe paper find` "
    "(exit 69), use the `find_papers` tool of Probe's MCP server if you have it, else run this web search again."
)


def moves_switch(args: "list[str]") -> "str | None":
    """`probe <words>` when these args (after `probe`) move the researcher's
    switch (`RESEARCHER_SWITCH`), else None."""
    two = " ".join(command_words(args)[:2])
    return "probe " + two if two in RESEARCHER_SWITCH else None


def _every_page_flag(args: "list[str]", key: str) -> "str | None":
    """The flag that asks this lookup for every page at once (`READS_EVERY_PAGE`), or None.
    Any word, `--` or not: click still reads `--all` after a `--` that comes before the
    command words (`probe -- run list --all`), and refusing a stray `-- --all` costs
    nothing. An `--all` the shell has yet to produce (`$EXTRA`) reaches the CLI gate,
    which runs this same check on the argv the shell made."""
    unbounded = READS_EVERY_PAGE.get(key, frozenset())
    names = (arg.partition("=")[0] for arg in args)
    return next((name for name in names if name in unbounded), None)


def _flag_writes(args: "list[str]", flags: "frozenset[str]") -> bool:
    """Does one of these args name one of `flags` (`--flag=value` too), or may it
    once the shell expands it (`$F`, `--{add,x}`, `--a[d]d`)?"""
    return bool(flags) and any(
        name in flags
        or not _SHELL_EXPANSION_CHARS.isdisjoint(arg)
        or (name.startswith("-") and not _GLOB_CHARS.isdisjoint(name))
        for arg in args
        for name in [arg.split("=", 1)[0]]
    )


#: What a value the shell has yet to fill in reads as (`fill_shell_values`).
_SHELL_VALUE_STANDIN = "value"


def fill_shell_values(args: "list[str]") -> "list[str]":
    """These args, typed into a shell, with each value it has yet to fill in (`"$WS"`, `--name=$N`)
    read as a plain word. An option's name (`--$F`) and the command's own words stay as typed."""
    filled = []
    for arg in args:
        name, eq, _value = arg.partition("=")
        if _SHELL_EXPANSION_CHARS.isdisjoint(arg):
            filled.append(arg)
        elif not arg.startswith("-"):
            filled.append(_SHELL_VALUE_STANDIN)
        elif eq and _SHELL_EXPANSION_CHARS.isdisjoint(name) and _GLOB_CHARS.isdisjoint(name):
            filled.append(name + "=" + _SHELL_VALUE_STANDIN)
        else:
            filled.append(arg)
    return filled if command_words(filled)[:2] == command_words(args)[:2] else list(args)


# ---------------------------------------------------------------------------
# PROBE'S OWN UPKEEP, WHAT RECORDS LESS, AND THIS CHAT'S SWITCH (fixes-1107b
# T2, T3). Upkeep is Probe managing itself for the person who asked (install,
# settings, sign-in, update, uninstall, imports): it runs in every chat state,
# but only with the flags listed here. What records less runs from an agent
# only with `--manual`, after the person said yes (gate UC2).
# ---------------------------------------------------------------------------

#: Each upkeep command's flags: (the ones an agent may pass, the ones it may
#: not). Every option and argument `cli_spec.json` gives the command is in one
#: of the two (`test_daemon_profile.py` sorts them); `tools/vendor.py
#: sync-probe-upkeep` writes the allowed ones, with their value counts, into
#: `PROBE_UPKEEP` below and `npm/upkeep.json`. Refused for agents (the plan's
#: deny set): another server or a raw credential, tracking off by
#: flag, another update channel or context, retired or unknown options.
#: Streaming's retired switches (`capture on|off`, `--no-capture`, `--uninstall`) stay: each only says what stops chats.
#: `uninstall --discard-unsent|--force|--offline` stay: uninstall.md asks first,
#: and an uninstall needs `--manual` anyway (`--offline` leaves the server's
#: keys for the dashboard; the person's own command would too, install-audit M1).
UPKEEP_FLAG_RULES = {
    "install": ("--agent --tracking --capture --no-capture --uninstall --auto-update --agent-rules --yes -y --profile "
                "--agent-feedback --found-via --json",
                "--no-tracking --no-auto-update --no-agent-rules <auth_code>"),
    "wizard": ("--agent --tracking --capture --no-capture --uninstall --auto-update --agent-rules --action --yes -y --no-browser "
               "--who-records --reinstall --pending --recommended --session-default --session-control --attempt "
               "--profile --agent-feedback --found-via --json",
               "--no-tracking --no-auto-update --no-agent-rules --channel --folder "
               "--experimental --token --base-url --context --ingest-token --hmac-secret --endpoint-only "
               "--ca-bundle <auth_code>"),
    "login": ("--device --email --team --json", "--base-url --token --ingest-token --hmac-secret --endpoint-only --context "
              "--ca-bundle"),
    "logout": ("--json", ""),
    "whoami": ("--json", ""),
    "doctor": ("--fix --send --force --bundle --out --json", ""),
    "repair": ("--json", ""),
    "update": ("--check --yes -y --plugin --no-plugin --json", "--channel"),
    "status": ("--json --refresh --timeout --check --repaste-choice --past-work-choice --demo-choice --gpus-choice "
               "--gpus-targets --queue-choice --queue-targets", ""),
    "uninstall": ("--yes -y --json --backup-unsent --discard-unsent --force --offline", ""),
    "import review": ("--sessions --folder --workspace --agent --wandb-project --wandb-folder --wandb-key "
                      "--skip-files-over --json --chats-agent --chats-since --chats-folder --chats-limit --chats-all "
                      "--background --renews --source --script --key --into",
                      ""),
    "import folders": ("--json", ""),
    "import find": ("--folder --json", ""),
    "import check": ("--source --script --key --json", ""),
    "import key request": ("--source --key --json", ""),
    "import key receive": ("--request --wait --json", ""),
    "import status": ("--review --wait --json", ""),
    "import question": ("--review --after-install --tutorial --wandb-only --wandb-project --json", ""),
    "import cancel": ("<job_id> --json", ""),
    "example status": ("--json", ""),
    "example keep": ("--json", ""),
    "example delete": ("--yes -y --json", ""),
    "wandb login": ("--json", ""),
    "wandb discover": ("<root> --json", ""),
    "wandb find": ("--folder --json", ""),
    "wandb key set": ("--key --json", ""),
    "wandb key status": ("--json", ""),
    "wandb key request": ("--json", ""),
    "wandb key receive": ("--request --wait --json", ""),
    "session default": ("<value> --json", "--folder"),
    "session control": ("<value> --json", ""),
    "service start": ("--min-version --json", ""),
    "service stop": ("--json", ""),
    "service status": ("--json", ""),
    "capture on": ("--agent --yes -y --json --no-browser", ""),
    "capture off": ("--agent --yes -y --json", ""),
}
#: Commands that are another's old name, with its flags: `setup` is the wizard's.
UPKEEP_ALIASES = {"setup": "wizard"}

#: The wizard actions that are upkeep (`--action`; the launcher maps `install`,
#: `update` and `sign-in --wait` onto configure, update and login --pending;
#: root `install`, `update`, `login`, `logout`, `uninstall` and `doctor` are the
#: same upkeep). `import-research` (a picker no agent can drive) is not.
UPKEEP_WIZARD_ACTIONS = ("configure", "diagnose", "login", "logout", "recorder", "uninstall", "update")

#: Where `PROBE_UPKEEP` keeps how many positional arguments a command takes.
UPKEEP_ARGUMENTS = "<arguments>"

#: The plan's deny set: never an allowed upkeep flag (a test holds it).
AGENT_DENIED_FLAGS = frozenset(
    {"--no-tracking", "--channel", "--context", "--token", "--ingest-token",
     "--hmac-secret", "--endpoint-only", "--base-url", "--ca-bundle"}
)

# BEGIN PROBE_UPKEEP (generated by `make sync-probe-upkeep` from cli_spec.json; edit UPKEEP_FLAG_RULES)
PROBE_UPKEEP = {
    "capture off": {"--agent": 1, "--json": 0, "--yes": 0, "-y": 0},
    "capture on": {"--agent": 1, "--json": 0, "--no-browser": 0, "--yes": 0, "-y": 0},
    "doctor": {"--bundle": 0, "--fix": 0, "--force": 0, "--json": 0, "--out": 1, "--send": 0},
    "example delete": {"--json": 0, "--yes": 0, "-y": 0},
    "example keep": {"--json": 0},
    "example status": {"--json": 0},
    "import cancel": {"--json": 0, "<arguments>": 1},
    "import check": {"--json": 0, "--key": 1, "--script": 1, "--source": 1},
    "import find": {"--folder": 1, "--json": 0},
    "import folders": {"--json": 0},
    "import key receive": {"--json": 0, "--request": 1, "--wait": 0},
    "import key request": {"--json": 0, "--key": 1, "--source": 1},
    "import question": {"--after-install": 0, "--json": 0, "--review": 1, "--tutorial": 1, "--wandb-only": 0, "--wandb-project": 1},
    "import review": {"--agent": 1, "--background": 0, "--chats-agent": 1, "--chats-all": 0, "--chats-folder": 1, "--chats-limit": 1, "--chats-since": 1, "--folder": 1, "--into": 1, "--json": 0, "--key": 1, "--renews": 1, "--script": 1, "--sessions": 1, "--skip-files-over": 1, "--source": 1, "--wandb-folder": 1, "--wandb-key": 1, "--wandb-project": 1, "--workspace": 1},
    "import status": {"--json": 0, "--review": 1, "--wait": 0},
    "install": {"--agent": 1, "--agent-feedback": 1, "--agent-rules": 0, "--auto-update": 0, "--capture": 0, "--found-via": 1, "--json": 0, "--no-capture": 0, "--profile": 1, "--tracking": 0, "--uninstall": 0, "--yes": 0, "-y": 0},
    "login": {"--device": 0, "--email": 1, "--json": 0, "--team": 1},
    "logout": {"--json": 0},
    "repair": {"--json": 0},
    "service start": {"--json": 0, "--min-version": 1},
    "service status": {"--json": 0},
    "service stop": {"--json": 0},
    "session control": {"--json": 0, "<arguments>": 1},
    "session default": {"--json": 0, "<arguments>": 1},
    "setup": {"--action": 1, "--agent": 1, "--agent-feedback": 1, "--agent-rules": 0, "--attempt": 1, "--auto-update": 0, "--capture": 0, "--found-via": 1, "--json": 0, "--no-browser": 0, "--no-capture": 0, "--pending": 0, "--profile": 1, "--recommended": 0, "--reinstall": 0, "--session-control": 1, "--session-default": 1, "--tracking": 0, "--uninstall": 0, "--who-records": 1, "--yes": 0, "-y": 0},
    "status": {"--check": 0, "--demo-choice": 1, "--gpus-choice": 1, "--gpus-targets": 1, "--json": 0, "--past-work-choice": 1, "--queue-choice": 1, "--queue-targets": 1, "--refresh": 0, "--repaste-choice": 1, "--timeout": 1},
    "uninstall": {"--backup-unsent": 0, "--discard-unsent": 0, "--force": 0, "--json": 0, "--offline": 0, "--yes": 0, "-y": 0},
    "update": {"--check": 0, "--json": 0, "--no-plugin": 0, "--plugin": 0, "--yes": 0, "-y": 0},
    "wandb discover": {"--json": 0, "<arguments>": 1},
    "wandb find": {"--folder": 1, "--json": 0},
    "wandb key receive": {"--json": 0, "--request": 1, "--wait": 0},
    "wandb key request": {"--json": 0},
    "wandb key set": {"--json": 0, "--key": 1},
    "wandb key status": {"--json": 0},
    "wandb login": {"--json": 0},
    "whoami": {"--json": 0},
    "wizard": {"--action": 1, "--agent": 1, "--agent-feedback": 1, "--agent-rules": 0, "--attempt": 1, "--auto-update": 0, "--capture": 0, "--found-via": 1, "--json": 0, "--no-browser": 0, "--no-capture": 0, "--pending": 0, "--profile": 1, "--recommended": 0, "--reinstall": 0, "--session-control": 1, "--session-default": 1, "--tracking": 0, "--uninstall": 0, "--who-records": 1, "--yes": 0, "-y": 0},
}
# END PROBE_UPKEEP

#: What records less, run from an agent (gate UC2): the commands, the wizard
#: actions, the flags whatever their value, and the flags with the values that
#: lower it. Raising (`session default on`, `--profile full`) is not on it.
RECORDS_LESS_COMMANDS = frozenset({"uninstall", "logout", "service stop"})
RECORDS_LESS_WIZARD_ACTIONS = frozenset({"logout", "uninstall"})
RECORDS_LESS_FLAGS = frozenset({"--who-records", "--no-tracking"})
#: `--profile runs` (Runs only); `--session-default` and `session default` lower at `read` or `off`.
RECORDS_LESS_PROFILE = "runs"
#: The commands those flags are read on.
RECORDS_LESS_FLAG_HEADS = frozenset({"install", "wizard", "setup"})
#: The install's Recommended: it picks auto mode (`grants_auto`).
RECOMMENDED_FLAG = "--recommended"

#: Gate UC2's refusal (`directed_required`): the agent asks, and adds the flag only on a yes.
DIRECTED_REQUIRED_DENY = (
    "`{matched}` makes Probe record less, so it was refused before it ran: from an agent it runs only with "
    "`--manual`. Ask the person first, saying what stops; add `--manual` only if they say yes, never on "
    "your own."
)


#: Turning auto mode on from an agent without `--manual` (`grants_auto`).
AUTO_CONTROL_DENY = (
    "`{matched}` lets the agent set every chat's Probe switch, so it was refused before it ran: from an agent "
    "it runs only with `--manual`. Ask the person first; add `--manual` only if they asked for auto mode."
)


#: Turning agent feedback on from an agent without `--manual` (`grants_feedback`).
FEEDBACK_DENY = (
    "`{matched}` lets this computer send the Probe team feedback and crash reports, so it was refused before it ran: "
    "from an agent it runs only with `--manual`. Ask the person first; add `--manual` only if they said yes."
)

#: Upkeep with a word an agent may not pass (`upkeep_offender`), in every profile: never `/probe inline`.
UPKEEP_FLAG_DENY = (
    "`{matched}` is Probe's own upkeep, but `{offender}` keeps it from running from an agent, so it was "
    "refused before it ran. Run it with its usual flags only (`{matched} --help` lists them). Another server, "
    "a raw credential, or capture or tracking off by flag never comes from a chat: tell the person, and do "
    "not run it another way."
)


def _upkeep_key(words: "list[str]") -> "str | None":
    """The `PROBE_UPKEEP` key these command words (`command_words`) start with, longest first."""
    for size in (3, 2, 1):
        key = " ".join(words[:size])
        if len(words) >= size and key in PROBE_UPKEEP:
            return key
    return None


def get_wizard_actions(args: "list[str]") -> "list[str]":
    """Every `--action` value in these args (`--action x`, `--action=x`)."""
    actions = []
    for i, arg in enumerate(args):
        name, eq, value = arg.partition("=")
        if name == "--action":
            actions.append(value if eq else (args[i + 1] if i + 1 < len(args) else ""))
    return actions


def upkeep_command(args: "list[str]") -> "str | None":
    """The `PROBE_UPKEEP` command these args (after `probe`) run, or None.

    Only plainly: the command's words first (after any `--manual`), then
    nothing but its own flags (with their values) and arguments; the wizard
    only for an upkeep action, every `--action` one (click runs the last).
    A root option, a `--`, a word the shell still expands or any other flag
    makes it no upkeep, so it is judged as before (`upkeep_offender` names it).
    """
    key, offender = _check_upkeep(args)
    return key if offender is None else None


def upkeep_offender(args: "list[str]") -> "str | None":
    """For args naming an upkeep command that `upkeep_command` still refuses,
    the word that made it no upkeep (`--token`, `--action recorder`); else None."""
    return _check_upkeep(args)[1]


#: The shell variables an upkeep value may hold (`--source aim=$PWD`, `"$HOME/runs"`): the call's own folder and the
#: home folder, always a path, so the value stays a value (R4-I: agents retried with the path typed out). Anything
#: else the shell fills in still keeps the command from running as upkeep, and the CLI's own gate checks the
#: expanded argv (`write_gate`), so a path that splits into more words is judged there.
_PATH_VARIABLE = re.compile(r"\$(?:\{(?:PWD|HOME)\}|(?:PWD|HOME)(?![A-Za-z0-9_]))")


def _is_still_expanded(arg: str) -> bool:
    """Does the shell still fill in part of this word, past a `$PWD` or `$HOME` in its value?"""
    name, eq, value = arg.partition("=") if arg.startswith("-") else ("", "", arg)
    return not _SHELL_EXPANSION_CHARS.isdisjoint(name + eq + _PATH_VARIABLE.sub("", value))


#: An installing agent's word for how its person found Probe (`cli/install/agent_install/found_via`).
FOUND_VIA_FLAG = "--found-via"


def join_found_via_words(args: "list[str]") -> "list[str]":
    """`args` with what follows `--found-via` or `--found-via=<word>` as its value, up to the next option: with none, the
    flag would take `--yes` for its word, and two words (`google search`) would end the install as a stray argument."""
    joined: "list[str]" = []
    is_word = False
    for arg in args:
        if is_word and (arg == "-" or not arg.startswith("-")):
            joined[-1] += arg if joined[-1].endswith("=") else " " + arg
            continue
        is_word = arg.partition("=")[0] == FOUND_VIA_FLAG
        joined.append(arg + "=" if arg == FOUND_VIA_FLAG else arg)
    return joined


def _check_upkeep(args: "list[str]") -> "tuple[str | None, str | None]":
    """`(key, offender)`: the upkeep command these args name (None: none) and
    the first word that keeps it from running as upkeep (None: it runs)."""
    own = drop_manual_flag(args)
    key = _upkeep_key(command_words(own)) if PROBE_UPKEEP else None
    if key is None:
        return (None, None)
    own = join_found_via_words(own)
    for arg in own:
        if arg == "--" or _is_still_expanded(arg):
            return (key, arg)
    if own[: len(key.split())] != key.split():
        return (key, own[0])  # a root option before it (`--base-url`), or one between its words
    if key in ("wizard", "setup"):
        actions = get_wizard_actions(own)
        if not actions and not is_feedback_setting(own):
            return (key, "no --action")
        for action in actions:
            if action not in UPKEEP_WIZARD_ACTIONS:
                return (key, ("--action " + action).strip())
    flags = PROBE_UPKEEP[key]
    arguments = 0
    rest = own[len(key.split()):]
    i = 0
    while i < len(rest):
        name, eq, _value = rest[i].partition("=")
        if not name.startswith("-"):
            arguments += 1
            if arguments > flags.get(UPKEEP_ARGUMENTS, 0):
                return (key, rest[i])
        elif len(name) > 2 and name[1] != "-" and not eq and all(flags.get("-" + letter) == 0 for letter in name[1:]):
            pass  # `-yy`: short flags run together, as the CLI reads them
        elif name not in flags or (eq and not flags[name]):
            return (key, name)
        elif not eq:
            if i + flags[name] >= len(rest):
                return (key, name)  # a value it takes is missing
            i += flags[name]
        i += 1
    return (key, None)


def _is_denied_upkeep(key: str, offender: str, args: "list[str]") -> bool:
    """Is `_check_upkeep`'s offender one an agent may not pass (`UPKEEP_FLAG_RULES`), or one that could be it (a word the
    shell still fills in, one before the command's own words)? Any other the CLI does not have: it says so itself."""
    denied = UPKEEP_FLAG_RULES[UPKEEP_ALIASES.get(key, key)][1].split()
    if offender.startswith("no --action") or offender.startswith("--action ") or offender == "--":
        return True
    if _is_still_expanded(offender) or offender == drop_manual_flag(args)[0]:
        return True
    return offender in denied if offender.startswith("-") else any(name.startswith("<") for name in denied)


def _flag_values(args: "list[str]", flag: str) -> "list[str]":
    """Every value given to `flag` (`--flag v`, `--flag=v`)."""
    values = []
    for i, arg in enumerate(args):
        name, eq, value = arg.partition("=")
        if name == flag:
            values.append(value if eq else (args[i + 1] if i + 1 < len(args) else ""))
    return values


def records_less(args: "list[str]") -> "str | None":
    """What these args (after `probe`) run that makes Probe record less
    (`RECORDS_LESS_*`), spelled for a refusal (`probe wizard --action logout`,
    `probe install --profile runs`), else None. A word the shell still expands
    on one of those commands may be any of them, so it counts."""
    words = command_words(args)
    if not words:
        return None
    head, two = words[0], " ".join(words[:2])
    for key in (two, head):
        if key in RECORDS_LESS_COMMANDS:
            return "probe " + key
    if two == "session default" and len(words) > 2:
        return "probe session default " + words[2] if _lowers_default(words[2]) else None
    if head not in RECORDS_LESS_FLAG_HEADS:
        return None
    matched = "probe " + head
    for action in get_wizard_actions(args) if head != "install" else ():
        if action in RECORDS_LESS_WIZARD_ACTIONS:
            return matched + " --action " + action
    if any(not _SHELL_EXPANSION_CHARS.isdisjoint(arg) for arg in args):
        return matched
    for arg in args:
        if arg.split("=", 1)[0] in RECORDS_LESS_FLAGS:
            return matched + " " + arg.split("=", 1)[0]
    if any(value.strip().lower() == RECORDS_LESS_PROFILE for value in _flag_values(args, "--profile")):
        return matched + " --profile " + RECORDS_LESS_PROFILE
    for value in _flag_values(args, "--session-default"):
        if _lowers_default(value):
            return matched + " --session-default " + value
    return None


def grants_auto(args: "list[str]") -> "str | None":
    """What these args (after `probe`) run that turns auto mode on (`session control auto`, `--session-control
    auto`, or `--recommended` naming no `--session-control`: Recommended picks auto since 2026-11-09), spelled for
    a refusal, else None. It hands every chat's switch to the agent, so from an agent it runs only with
    `--manual`, after the person asked (`AUTO_CONTROL_DENY`). A word the shell still expands there may be
    `auto`, so it counts."""
    words = command_words(args)
    if " ".join(words[:2]) == "session control" and len(words) > 2:
        value = words[2]
        if value.strip().lower() == CONTROL_AUTO or not _SHELL_EXPANSION_CHARS.isdisjoint(value):
            return "probe session control " + value
        return None
    if not words or words[0] not in RECORDS_LESS_FLAG_HEADS:
        return None
    controls = _flag_values(args, "--session-control")
    for value in controls:
        if value.strip().lower() == CONTROL_AUTO or not _SHELL_EXPANSION_CHARS.isdisjoint(value):
            return "probe " + words[0] + " --session-control " + value
    if not controls and RECOMMENDED_FLAG in args:
        return "probe " + words[0] + " " + RECOMMENDED_FLAG
    return None


def is_feedback_setting(args: "list[str]") -> bool:
    """Are these args (after `probe`) the wizard saving `--agent-feedback` and nothing else (no `--action`, no other
    flag that changes a thing)? It runs with no menu and signs nobody in."""
    names = {arg.partition("=")[0] for arg in args if arg.startswith("-") and arg not in MANUAL_FLAGS}
    return command_words(args)[:1] in (["wizard"], ["setup"]) and FEEDBACK_FLAG in names \
        and names <= FEEDBACK_SETTING_FLAGS


def grants_feedback(args: "list[str]") -> "str | None":
    """What these args (after `probe`) run that turns agent feedback on (`--agent-feedback on`), spelled for a refusal,
    else None. A word the shell still expands may be `on`, so it counts; `off` needs no yes."""
    words = command_words(args)
    if not words or words[0] not in RECORDS_LESS_FLAG_HEADS:
        return None
    for value in _flag_values(args, FEEDBACK_FLAG):
        if value.strip().lower() == FEEDBACK_ON or not _SHELL_EXPANSION_CHARS.isdisjoint(value):
            return "probe " + words[0] + " " + FEEDBACK_FLAG + " " + value
    return None


#: REGISTERING GPUs (compute-any-chat-state): the main agent runs `probe compute` setup in every chat
#: state and profile, so registering GPUs never waits on `/probe inline`. Reads and a plain connect run with no
#: flag: having Probe is the yes to registering (register-created-machines T2, D3). A job queue, taking Probe off
#: and enrollment credentials run with `--manual` (the person said yes to it), in an inline chat too: in auto mode
#: the agent takes inline by itself, so inline is no yes. The daemon's own process never runs any of it: those
#: commands are SETUP in its command rules (`command_rules.OWNERS`).
COMPUTE_READS = frozenset({"compute machines", "compute machine", "compute clusters", "compute queue", "compute idle",
                           "compute usage", "compute history", "compute run", "compute enroll-token list"})
#: ...and what changes only this computer (its tunnel to the team's queue and sky's config there), never the team's
#: machines or credentials: no flag, as reads.
COMPUTE_LOCAL = frozenset({"compute queue login", "compute queue logout"})
COMPUTE_CHANGES = frozenset(
    {"compute connect", "compute disconnect", "compute enroll-token create", "compute enroll-token revoke"})
#: ...and the one that needs the person's yes only for a job queue (`_connect_needs_yes`).
COMPUTE_CONNECT = "compute connect"
#: What makes a connect set up or change a job queue: these flags, or a target that names one, by its name, its key
#: or its identity (`build_server_offer`).
COMPUTE_QUEUE_FLAGS = frozenset({"--offer-queue", "--queue-host", "--queue-host-gpus"})
COMPUTE_QUEUE_TARGETS = ("skypilot@", "skypilot:", "server/")
#: Keeping queue jobs off a machine and letting them back (compute-release-gpus T5): the person's call, so with
#: `--manual`; without `--yes` each only shows its change. RESEARCHER in the command rules, never the daemon's.
COMPUTE_HOLDS = frozenset({"compute disable", "compute enable"})
YES_FLAGS = frozenset({"--yes", "-y"})
DRY_RUN_FLAG = "--dry-run"
COMPUTE_TARGET_FLAG = "--target"
#: `compute connect`'s own flags that take no value but are not `NO_VALUE_OPTIONS` (one takes a value elsewhere).
COMPUTE_CONNECT_BARE_FLAGS = frozenset({"--activity", "--json", "--kuberay-queue", "--no-activity", "--queue-host-gpus",
                                        "--sources"})

#: What needs the person's yes (`compute_command`), run without `--manual` (reason `directed_required`).
COMPUTE_DIRECTED_DENY = (
    "`{matched}` changes the team's machines or their enrollment credentials, so it was refused before it ran: "
    "from an agent it runs only with `--manual`. Ask the person first, saying exactly what it changes; if they "
    "say yes, run it again with `--manual`, never on your own."
)
#: A connect with a word the shell still expands: registering needs no yes, so it never says to ask for one.
COMPUTE_SHELL_WORD_DENY = (
    "`{matched}` was refused before it ran: the shell still fills in part of it, so Probe can't see which machine it "
    "names. Write the target's name out (and any other `$NAME` or `*`), then run it again."
)


def compute_command(args: "list[str]") -> "tuple[str | None, bool]":
    """`(key, needs_yes)` for `probe compute` setup these args (after `probe`) run: the `COMPUTE_READS`,
    `COMPUTE_LOCAL`, `COMPUTE_CHANGES` or `COMPUTE_HOLDS` key, and whether it needs the person's yes (a connect only
    as `_connect_needs_yes` says; a hold without `--yes` does not). `(None, False)` for anything else."""
    own = drop_manual_flag(args)
    words = command_words(own)
    for key in (" ".join(words[:3]), " ".join(words[:2])):
        if key in COMPUTE_READS or key in COMPUTE_LOCAL:
            return (key, False)
        if key in COMPUTE_CHANGES:
            return (key, key != COMPUTE_CONNECT or _connect_needs_yes(own))
        if key in COMPUTE_HOLDS:
            return (key, _carries_yes(own))
    return (None, False)


def _connect_needs_yes(args: "list[str]") -> bool:
    """Does this `compute connect` need the person's yes: does it set up a job queue, or carry a word the shell still
    expands, which might? A preview never does (a plain `--dry-run`, or no `--target`)."""
    if _plain_dry_run(args) or _names_no_target(args):
        return False
    return (any(map(_has_shell_text, args)) or any(arg.split("=", 1)[0] in COMPUTE_QUEUE_FLAGS for arg in args)
            or any(target.startswith(COMPUTE_QUEUE_TARGETS) for target in _flag_values(args, COMPUTE_TARGET_FLAG)))


def _has_shell_text(arg: str) -> bool:
    """Does the shell still fill in part of this word (`$X`, a `{a,b}`, a `*`)?"""
    return not _SHELL_EXPANSION_CHARS.isdisjoint(arg) or not _GLOB_CHARS.isdisjoint(arg)


def get_compute_deny(args: "list[str]", key: str) -> str:
    """What a `compute_command` that needs the person's yes is refused with: to ask first, or, for a connect the guard
    can't read (`$X`), to write the name out."""
    is_unread = key == COMPUTE_CONNECT and any(map(_has_shell_text, args))
    return (COMPUTE_SHELL_WORD_DENY if is_unread else COMPUTE_DIRECTED_DENY).format(matched="probe " + key)


def _carries_yes(args: "list[str]") -> bool:
    """Does this `compute disable|enable` carry `--yes` (its only change)? A word the shell still expands might."""
    for arg in args:
        if arg == "--":
            return False
        if _has_shell_text(arg):
            return True
        if arg in YES_FLAGS or (arg.startswith("-") and not arg.startswith("--") and "y" in arg):
            return True
    return False


def _names_no_target(args: "list[str]") -> bool:
    """Does this `compute connect` name no target? Then it only detects targets and prints each plan, as
    `compute clusters` tells the person to run it. Not where a word the shell still expands might be one."""
    for arg in args:
        if _has_shell_text(arg):
            return False
        if arg.split("=", 1)[0] == COMPUTE_TARGET_FLAG:
            return False
    return True


def _plain_dry_run(args: "list[str]") -> bool:
    """Do these args carry `--dry-run` as a flag click reads as one: before any `--`, not the value of the option before
    it, and with no word the shell still expands before it?"""
    for at, arg in enumerate(args):
        if arg == "--":
            return False
        if _has_shell_text(arg):
            return False
        if arg == DRY_RUN_FLAG:
            before = args[at - 1] if at else ""
            return (not before.startswith("-") or "=" in before or before in NO_VALUE_OPTIONS
                    or before in COMPUTE_CONNECT_BARE_FLAGS)
    return False


def compute_refusal(args: "list[str]", session_id: "str | None" = None) -> "str | None":
    """The refusal (`get_compute_deny`) for a `compute_command` that needs the person's yes run without `--manual`,
    in every chat state, else None. A chat with no stored state is not gated (as the CLI's gate leaves it; the guard
    hook still asks `--manual` there, `check_command`)."""
    key, needs_yes = compute_command(args)
    if key is None or not needs_yes or carries_directed(args) or not session_id:
        return None
    if session_state(session_id) is None:
        return None
    return get_compute_deny(args, key)


def needs_directed(args: "list[str]") -> "str | None":
    """The refusal for upkeep that runs from an agent only with `--manual` (what records less, turns auto mode on,
    or turns agent feedback on) and was run without it, else None."""
    if carries_directed(args):
        return None
    lowering = records_less(args)
    if lowering:
        return DIRECTED_REQUIRED_DENY.format(matched=lowering)
    granting = grants_auto(args)
    if granting:
        return AUTO_CONTROL_DENY.format(matched=granting)
    sharing = grants_feedback(args)
    return FEEDBACK_DENY.format(matched=sharing) if sharing else None


def _lowers_default(value: str) -> bool:
    """Does this new-chat default (`read`, `off`, a spelling of either) record less than `on`?"""
    return normalize_state(value) in (STATE_READ_ONLY, STATE_OFF)


def get_switch_target(args: "list[str]") -> "str | None":
    """The target `session state <target>` names (None: it only prints the state).
    `--session <id>` and `--manual` are not targets."""
    rest = drop_manual_flag(args)
    words = command_words(rest)
    if " ".join(words[:2]) != SWITCH_SET:
        return None
    after = rest[rest.index(words[1]) + 1:]
    i = 0
    while i < len(after):
        if after[i] == "--session":
            i += 2
            continue
        if not after[i].startswith("-"):
            return after[i]
        i += 1
    return None


def get_switch_session(args: "list[str]") -> "str | None":
    """The session `--session <id>` names in a switch command, else None."""
    values = _flag_values(args, "--session")
    return values[-1] if values else None


def switch_refusal(args: "list[str]", deny: str = INLINE_SWITCH_DENY,
                   session_id: "str | None" = None) -> "str | None":
    """What an agent's move of this chat's switch is refused with, or None (T3).

    `session state <target> --manual` runs (the person asked); without the
    flag it is refused with `deny`, unless `session_id` is in auto
    (`get_agent_access`: the agent sets it by the work); `session state` alone only
    prints it. `toggle`, `track` and `untrack` flip it, so they never run from an agent.
    """
    matched = moves_switch(args)
    if matched is None:
        return None
    if matched != "probe " + SWITCH_SET:
        return SWITCH_FLIP_DENY.format(matched=matched)
    if get_switch_target(args) is None or carries_directed(args):
        return None
    if session_id and get_agent_access(session_id).can_move_switch:
        return None
    return deny.format(matched=matched)


#: Commands that save a server or a credential (`server_override`, T2): `install`,
#: `login`, `repair`, `context use`, the wizard's configure and login (and its
#: menu), and the wizard's `--context`: a saved account there and on `login` only, any
#: other command's own option elsewhere (`probe thread`). Every other command keeps its
#: `--base-url`, so local and staging stacks keep working.
SERVER_SAVING = frozenset({"install", "login", "repair", "context use"})
SERVER_SAVING_ACTIONS = frozenset({"configure", "login"})
#: Flags that hand Probe a raw credential.
CREDENTIAL_FLAGS = frozenset({"--token", "--ingest-token", "--hmac-secret", "--endpoint-only"})
#: The variable the CLI and the launcher read the server from first.
BASE_URL_ENV = "PROBE_BASE_URL"
#: Probe's own server, where a saved sign-in names none (`settings.DEFAULT_BASE_URL`).
DEFAULT_SERVER = "https://api.prbe.ai"
#: Probe's own server under every name (`settings.hosted.HOSTED_API_URLS`, restated: the hooks cannot import it).
HOSTED_SERVERS = ("https://api.prbe.ai", "https://api.research.prbe.ai", "https://api.platform.prbe.ai")
#: Probe's own server as a local state key hashes it (`settings.hosted.KEY_ORIGIN`, restated).
KEY_SERVER = "https://api.research.prbe.ai"
#: `PROBE_BASE_URL=<value>` written before a command on its line.
_BASE_URL_ASSIGNMENT = re.compile(r"(?:^|[\s;&|(])" + BASE_URL_ENV + r"=(\"[^\"]*\"|'[^']*'|[^\s;&|)]*)")

SERVER_OVERRIDE_DENY = (
    "`{matched}` would point Probe on this computer {what}, so it was refused before it ran: from a chat, "
    "Probe keeps the server and account it is signed in to ({saved}). Tell the person what was refused and "
    "why; do not run it another way."
)


def saves_server(args: "list[str]") -> "str | None":
    """`probe <command>` when these args (after `probe`) save a server or a credential (`SERVER_SAVING`), else None."""
    words = command_words(args)
    if not words:
        return None
    for key in (" ".join(words[:2]), words[0]):
        if key in SERVER_SAVING:
            return "probe " + key
    own = args[: args.index("--")] if "--" in args else args
    if words[0] in ("wizard", "setup"):
        actions = get_wizard_actions(own)
        names_account = any(arg.split("=", 1)[0] == "--context" for arg in own)
        if names_account or SERVER_SAVING_ACTIONS & set(actions) or not (actions or is_feedback_setting(own)):
            return "probe " + words[0]
    return None


def normalize_server(url: "str | None") -> str:
    """A server URL as two compare (`settings.normalize_endpoint`, restated: the hooks
    cannot import it): no trailing slash, scheme and host lower case, https's `:443` dropped."""
    from urllib.parse import urlsplit, urlunsplit

    text = (url or "").strip().rstrip("/")
    try:
        parts = urlsplit(text)
    except ValueError:
        return text
    if not parts.scheme or not parts.netloc:
        return text
    userinfo, at, hostport = parts.netloc.rpartition("@")
    hostport = hostport.lower()
    if parts.scheme.lower() == "https" and hostport.endswith(":443"):
        hostport = hostport[: -len(":443")]
    return urlunsplit((parts.scheme.lower(), userinfo + at + hostport, parts.path.rstrip("/"), parts.query,
                       parts.fragment))


def is_same_server(first: "str | None", second: "str | None") -> bool:
    """Do two server URLs name one service (`settings.hosted.is_same_service`, restated): equal as
    `normalize_server` spells them, or both Probe's own server under any of its names."""
    first, second = normalize_server(first), normalize_server(second)
    return first == second or (first in HOSTED_SERVERS and second in HOSTED_SERVERS)


def get_key_server(url: "str | None") -> str:
    """A server URL as a local state key hashes it (`settings.hosted.get_key_origin`, restated): Probe's own
    server under any name as `KEY_SERVER`, anything else without its trailing slash."""
    return KEY_SERVER if normalize_server(url) in HOSTED_SERVERS else (url or "").rstrip("/")


def saved_server(config: "dict | None" = None) -> "str | None":
    """The server this computer is signed in to (the current account's, holding a
    key), normalized; None when no sign-in is saved. The key itself is never read out."""
    row = get_active_context(config)
    if not row.get("token"):
        return None
    url = row.get("base_url")
    return normalize_server(url if isinstance(url, str) and url.strip() else DEFAULT_SERVER)


def spelled_server_override(command: str, args: "list[str]") -> "str | None":
    """The hook's `server_override` for a line it can read (T2): a command that saves
    a server, run with `PROBE_BASE_URL=<another server>` written before it, on a
    computer signed in. The CLI's write gate checks the real environment."""
    matched = saves_server(args)
    if matched is None:
        return None
    values = [value.strip("\"'").strip() for value in _BASE_URL_ASSIGNMENT.findall(command)]
    values = [value for value in values if value]  # an empty one is no server (the CLI reads it as unset)
    saved = saved_server() if values else None
    for value in values:
        if saved is not None and not is_same_server(value, saved):
            return SERVER_OVERRIDE_DENY.format(
                matched=matched, what="at %s (`%s`)" % (show_server(value), BASE_URL_ENV), saved=show_server(saved))
    return None


def show_server(url: str) -> str:
    """A server URL as a refusal names it: without a `user:password@` part (never a secret)."""
    from urllib.parse import urlsplit, urlunsplit

    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return "(a URL that does not parse)"
    if "@" not in parts.netloc:
        return url.strip()
    return urlunsplit((parts.scheme, parts.netloc.rpartition("@")[2], parts.path, "", ""))


def agent_refusal(args: "list[str]", deny: str = INLINE_SWITCH_DENY,
                  session_id: "str | None" = None) -> "str | None":
    """What every chat state refuses an agent before anything else (T2, T3): its
    move of this chat's switch (`switch_refusal`; `session_id` for auto), a change to the team's machines
    (`compute_refusal`), and what records less (`DIRECTED_REQUIRED_DENY`), each without `--manual`; and a
    removed command, which says what to use instead (`resolve_old_name`). None when none applies."""
    removed = resolve_old_name(args).removed
    if removed is not None:
        return removed
    switch = switch_refusal(args, deny, session_id)
    if switch is not None:
        return switch
    compute = compute_refusal(args, session_id)
    if compute is not None:
        return compute
    return needs_directed(args)


# ---------------------------------------------------------------------------
# AUTO MODE'S LINE ON EACH RESEARCHER PROMPT (probe auto mode): the main agent
# sets an auto chat's state by the work, so every prompt says where it stands.
# The hook (`tracking_guard`) adds it; pi hears it through the same route.
# ---------------------------------------------------------------------------

#: Words that mark a prompt as ML work (track-work's "What counts as ML work"), whole
#: words, any case. A hit only adds `AUTO_PROMPT_MENTION` while off or read and never
#: moves the switch, which is why a fixed list is fine here (Richard 2026-11-07).
ML_PROMPT_TERMS = (
    "train", "training", "fine-tune", "fine-tuning", "finetune", "rl", "reward", "eval", "evals",
    "evaluation", "benchmark", "sweep", "ablation", "hyperparameter", "hyperparameters", "dataset",
    "datasets", "checkpoint", "epoch", "epochs", "loss", "baseline", "arxiv", "paper", "papers",
    "reproduce", "lora", "gpu", "wandb", "prompt engineering", "inference", "model", "accuracy",
)
_ML_PROMPT_TERM = re.compile(
    r"\b(" + "|".join(r"\s+".join(re.escape(part) for part in term.split())
                      for term in sorted(ML_PROMPT_TERMS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

#: What the agent hears about a spent daemon allowance, in every message that names it (`inline_notice`, the
#: switch's answer, the auto line). Here, ahead of the inline piece, so module constants can use it.
ALLOWANCE_SPENT = "The team's free daemon allowance is exhausted."
#: What a `probe ask` the daemon can no longer answer hears when its chat goes inline on a spent allowance.
ALLOWANCE_SPENT_ASK = "the free daemon allowance is exhausted; Probe is inline"
#: Where a spent allowance puts a daemon move (`get_budget_inline_state`): the switch's answer and the auto line.
ALLOWANCE_SPENT_INLINE = ALLOWANCE_SPENT + " Probe's `on` is inline here: you record, with Probe's skills."

#: The chat's first researcher prompt, at its seeded default (`{state}`).
AUTO_FIRST_PROMPT_LINE = (
    "Probe is {state} here (the researcher's default, auto mode). If this is ML work, set `on` first."
)
AUTO_OFF_LINE = "Probe is off here (auto mode). If this request is ML work, run `probe session state on` first."
AUTO_READ_LINE = (
    "Probe is read here (auto mode). To record this request's ML work, run `probe session state on` first."
)
#: On (the daemon's or the agent's) or inline (`{state}`).
AUTO_ON_LINE = "Probe is {state} here (auto mode). If the work has clearly left ML, run `probe session state off`."
#: A chat the researcher took on an auto machine (`is_auto_chat` False): the rules block still says auto mode, so
#: once per switch change and after a compaction (`claim_manual_line`) the agent hears whose the switch is.
MANUAL_STATE_LINE = "Probe is {state} here (set by the researcher with /probe)."
#: Added while off or read when the prompt names an ML word (`{word}`, as the prompt spells it).
AUTO_PROMPT_MENTION = ' It mentions "{word}".'


def make_auto_prompt_line(state: str, is_first: bool, prompt: str, *, is_allowance_spent: bool = False) -> str:
    """The one line an auto chat's researcher prompt gets: where Probe stands (`state`: off, read,
    on or inline), and, while off or read, the first ML word the prompt names; `is_allowance_spent`
    (`get_budget_inline_state`) adds that its `on` is inline. Pure: the hook and the eval both call it."""
    off, read = STATE_LABELS[STATE_OFF], STATE_LABELS[STATE_READ_ONLY]
    if is_first:
        line = AUTO_FIRST_PROMPT_LINE.format(state=state)
    elif state == off:
        line = AUTO_OFF_LINE
    elif state == read:
        line = AUTO_READ_LINE
    else:
        line = AUTO_ON_LINE.format(state=state)
    found = _ML_PROMPT_TERM.search(prompt or "") if state in (off, read) else None
    if found:
        line += AUTO_PROMPT_MENTION.format(word=" ".join(found.group(0).split()))
    return line + " " + ALLOWANCE_SPENT_INLINE if is_allowance_spent else line


def get_auto_state_word(session_id: str, state: "str | None") -> str:
    """Stored `state` as `make_auto_prompt_line` names it: off, read, on (the daemon's or the
    agent's own recording), or inline (the agent took Probe over from the daemon, `is_inline`)."""
    if state is None or state == STATE_OFF:
        return STATE_LABELS[STATE_OFF]
    if is_read_only_seat():
        return SEAT_STATE_WORD
    if state == STATE_READ_ONLY:
        return STATE_LABELS[STATE_READ_ONLY]
    if state == STATE_FULL and is_inline(session_id, state):
        return INLINE_WORD
    return STATE_LABELS[STATE_FULL]


#: THE ONE STATEMENT OF WHO WRITES WHAT IN THE `daemon` STATE. Every surface that
#: tells the agent about the split carries this meaning; the hooks read this
#: constant (session start in `version_check`, the flip and the recovery in
#: `tracking_guard`), pi's `daemonNotice.ts` keeps a copy, and
#: `tests/test_daemon_split_texts.py` holds the rest (the skills, the refusal,
#: the after-the-fact notice) to the same nouns. The agent's list is
#: `DAEMON_AGENT_WRITES`. The daemon ending a run the agent left open is a
#: BACKSTOP, not the plan, so `run end` stays the agent's.
DAEMON_CONTEXT = (
    "The Probe daemon is recording this session: you launch and instrument runs, and the daemon "
    "records. Yours: start runs (a run on this machine naming no project goes to this session's "
    "project, which the daemon sets: `probe session project show` prints it; pass `project=` or "
    "`--project` for another, and before it is set pass one, or `probe project create <slug> --kind <kind> --group <topic> --name \"...\"` if "
    "none fits), "
    "the run's own data (metrics, timeline events, samples, files the run "
    "itself attaches), the panes you write (`write-pane`), the views you pin or unpin (`probe pin`), "
    "hiding or muting a run and undoing it (`probe run set <run> --hidden`, `--no-hidden`, "
    "`--no-email-alerts`, `--email-alerts`), hiding an experiment and its runs or showing them again "
    "(`probe experiment set <experiment> --hidden`, `--no-hidden`) "
    "and `probe run end` when a run finishes. The daemon's: everything else, "
    "including the experiment and sweep group a run is filed in, renaming or moving projects "
    "and runs, and its notes, artifacts, papers, tags, names, descriptions and lineage, read "
    "from the transcript; it also ends any run you leave open. If the researcher asks for one "
    "of the daemon's writes, add `--manual`."
)


# ---------------------------------------------------------------------------
# THE DAEMON'S QUESTIONS ARE NOT THE AGENT'S TO ANSWER.
# ---------------------------------------------------------------------------

#: Where the Probe daemon keeps the questions it holds for the researcher and
#: their answers (`probe.daemon.approvals`): `<state>/probe/approvals`.
APPROVALS_DIRNAME = "approvals"

#: The guard hook's refusal of a coding-agent tool call aimed at that folder.
DENY_REASON_APPROVALS = (
    "`{tool}` would touch {path}, where the Probe daemon keeps the questions it holds for the "
    "researcher and their answers, so it was refused before it ran. Only the researcher answers "
    "them: through your question tool, word for word (no question tool: `probe approvals` in "
    "their own terminal). Do not write there, and do not route around this."
)

#: Tools that write a file named by one input field.
#: The argument naming the file, per write tool. Claude Code's Write/Edit take
#: `file_path`; Kimi Code's take `path` (relative to the session's folder). Both
#: are checked whichever harness sent the call: a forged answer is refused by
#: any name it uses.
_FILE_WRITE_TOOLS = {"Write": ("file_path", "path"), "Edit": ("file_path", "path"),
                     "MultiEdit": ("file_path",), "NotebookEdit": ("notebook_path",)}
#: The folder as a command's text names it (`~/.local/state/probe/approvals/answers/x.json`,
#: `$XDG_STATE_HOME/probe/approvals`, `cd probe && ... approvals/...`).
_APPROVALS_TEXT = re.compile(r"probe/+approvals\b|\bapprovals/+(answers|requests|keys|asked)\b")


def approvals_dir() -> Path:
    return state_dir() / APPROVALS_DIRNAME


def touches_approvals(tool_name: object, tool_input: object, cwd: "str | None" = None) -> "str | None":
    """The approvals path a coding agent's tool call aims at, or None.

    A TRIPWIRE, NOT A BOUNDARY: the agent runs as the same user as the daemon,
    so a script that builds the path at run time still reaches the folder. What
    this refuses is the plain way -- a Write/Edit whose file is in there, a Bash
    command that names it -- and that is what a model talked into "answering"
    a question for the researcher would try first. The daemon's own checks
    (`approvals.verify_held`, the lease) are what a yes must still pass.
    """
    if not isinstance(tool_input, dict):
        return None
    fields = _FILE_WRITE_TOOLS.get(tool_name) if isinstance(tool_name, str) else None
    if fields is not None:
        root = os.path.realpath(str(approvals_dir()))
        for field in fields:
            target = tool_input.get(field)
            if not isinstance(target, str) or not target:
                continue
            path = os.path.expanduser(target)
            if not os.path.isabs(path) and isinstance(cwd, str) and cwd:
                # A relative path is the SESSION's (Kimi resolves it against the
                # session folder; a hook runs from the plugin folder).
                path = os.path.join(cwd, path)
            real = os.path.realpath(path)
            if real == root or real.startswith(root.rstrip(os.sep) + os.sep):
                return target
        return None
    if tool_name == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str) and (
            _APPROVALS_TEXT.search(command) or str(approvals_dir()) in command
        ):
            return str(approvals_dir())
    return None


#: The guard hook's refusal of a coding-agent tool call aimed at the per-session
#: state folder. Those files (`<sid>.state`, `<sid>.inline`, `<sid>.profile`, the
#: lease) are what the guard itself reads to decide a verdict, so writing one --
#: forging `on (inline)`, say -- would turn the guard off. Only the researcher's
#: `/probe` switch moves that state.
DENY_REASON_SESSIONS = (
    "`{tool}` would touch {path}, where Probe records which conversation this is and whether the "
    "researcher has it recording -- the files this guard reads to decide. Changing them yourself "
    "would turn the guard off, so a command naming that folder is refused before it runs, reads "
    "included. To read this chat's state, run `probe session status`. Only the researcher's "
    "`/probe` switch moves that state; do not write there, and do not route around this."
)

#: The sessions folder as a command's text names it.
_SESSIONS_TEXT = re.compile(r"probe/+sessions\b")


def touches_sessions_dir(tool_name: object, tool_input: object, cwd: "str | None" = None) -> "str | None":
    """The per-session-state path a coding agent's tool call aims at, or None.

    The same tripwire as `touches_approvals`, for the folder whose files decide
    the guard's own verdict (state, inline marker, profile, lease). A TRIPWIRE,
    NOT A BOUNDARY: the agent runs as the same user, so a path built at run time
    still reaches the folder. What this refuses is the plain way -- the forge a
    model talked into bypassing the guard would write first.
    """
    if not isinstance(tool_input, dict):
        return None
    fields = _FILE_WRITE_TOOLS.get(tool_name) if isinstance(tool_name, str) else None
    if fields is not None:
        root = os.path.realpath(str(sessions_dir()))
        for field in fields:
            target = tool_input.get(field)
            if not isinstance(target, str) or not target:
                continue
            path = os.path.expanduser(target)
            if not os.path.isabs(path) and isinstance(cwd, str) and cwd:
                path = os.path.join(cwd, path)
            real = os.path.realpath(path)
            if real == root or real.startswith(root.rstrip(os.sep) + os.sep):
                return target
        return None
    if tool_name == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str) and (
            _SESSIONS_TEXT.search(command) or str(sessions_dir()) in command
        ):
            return str(sessions_dir())
    return None


#: The guard hook's refusal of a coding-agent shell command that calls the
#: Probe service's mailbox (or has it run a hook event) itself (#3355;
#: `tracking_guard.calls_mailbox`). Placeholder: `{matched}`, the method.
DENY_REASON_MAILBOX = (
    "`Bash` would call the Probe service's `{matched}` itself, so it was refused before it ran. The service's "
    "mailbox is where the Probe daemon's questions for the researcher are answered and its messages to you are "
    "delivered, and only Probe's own hooks and daemon call it. Only the researcher answers the daemon's "
    "questions: through your question tool, word for word (no question tool: `probe approvals` in their own "
    "terminal). Do not call it, and do not route around this."
)

#: The guard hook's refusal of a coding-agent shell command that registers or
#: ends a session with the Probe service itself (#3360;
#: `tracking_guard.calls_mailbox`). Placeholder: `{matched}`, the method.
DENY_REASON_SESSION_CALL = (
    "`Bash` would call the Probe service's `{matched}` itself, so it was refused before it ran. The service's "
    "session registry is how Probe knows which conversations its daemon records, and only Probe's own recorder "
    "registers or ends a session. Do not call it, and do not route around this."
)

#: The guard hook's refusal of a coding-agent shell command that runs one of
#: Probe's own hook programs by hand (#3355; `tracking_guard.runs_probe_hook`).
#: Placeholder: `{matched}`, the program.
DENY_REASON_HOOK_BY_HAND = (
    "`Bash` would run Probe's hook program `{matched}` itself, so it was refused before it ran. Probe's hooks act "
    "on the events your harness sends them (the researcher's prompt, their answer to a question); run by hand they "
    "would act on an event you wrote. Only the harness runs them. Do not run them, and do not route around this."
)

#: The guard hook's refusal of a coding-agent tool call aimed at the folder of
#: Probe's warm hook hosts, `/tmp/probe-<uid>`: each host's socket and the key a
#: client must send it before it runs an event (#3355), and the service's own
#: fallback socket. Placeholders: `{tool}`, `{path}`.
DENY_REASON_HOOK_HOST = (
    "`{tool}` would touch {path}, where Probe's hook hosts keep their sockets and the keys that let a hook "
    "event in, so it was refused before it ran. Only your harness sends Probe's hooks their events. Do not "
    "touch it, and do not route around this."
)

def hook_host_dir() -> "str | None":
    """`/tmp/probe-<uid>` (`hooks/dispatch.py` `host_socket`), or None off POSIX."""
    getuid = getattr(os, "getuid", None)
    return os.path.join("/tmp", "probe-%d" % getuid()) if getuid is not None else None


def _hook_host_text() -> "re.Pattern | None":
    """That folder as a command's text names it: THIS user's number (another
    number, `/tmp/probe-42`, is a researcher's own folder), or the number as
    the shell spells it (`$(id -u)` and every `id` form with `-u`, the same in
    backticks, `$UID`, `$EUID`, `${UID}`, `${EUID}`); or one host's socket or
    key by its own name or a glob of it (`hooks-*.key`, never `hooks-tls.key`
    or `git-hooks-server.key`). A glob over `/tmp/probe-*` is
    `_globs_hook_hosts`'."""
    getuid = getattr(os, "getuid", None)
    if getuid is None:
        return None
    return re.compile(
        r"/tmp/+probe-(?:%d(?![0-9A-Za-z_.-])"
        r"|\$\(\s*id\b[^)]*-[A-Za-z]*u[^)]*\)"
        r"|`\s*id\b[^`]*-[A-Za-z]*u[^`]*`"
        r"|\$(?:E?UID\b|\{E?UID\}))" % getuid()
        + r"|(?<![\w.-])hooks-[0-9a-f*?\[\]]{1,16}\.(?:sock|key)\b"
    )


_HOOK_HOST_TEXT = _hook_host_text()
#: A glob in the folder's place: `/tmp/probe-*`, `/tmp/probe-[0-9]*/`.
_TMP_PROBE_GLOB = re.compile(r"/tmp/+(probe-[^/\s'\"`;|&()<>]*[*?\[][^/\s'\"`;|&()<>]*)")


def _globs_hook_hosts(command: str) -> bool:
    """Does a glob after `/tmp/` match this user's `probe-<uid>` (`du -sh
    /tmp/probe-*`)? A glob that cannot (`/tmp/probe-*.pt`) is a researcher's."""
    getuid = getattr(os, "getuid", None)
    if getuid is None:
        return False
    import fnmatch

    mine = "probe-%d" % getuid()
    return any(fnmatch.fnmatchcase(mine, found.group(1)) for found in _TMP_PROBE_GLOB.finditer(command))


def touches_hook_host(tool_name: object, tool_input: object, cwd: "str | None" = None) -> "str | None":
    """The hook hosts' folder a coding agent's tool call aims at, or None: a
    Write/Edit whose file is in it, a Bash command that names it (or one host's
    socket or key). The same TRIPWIRE as `touches_approvals`, NOT A BOUNDARY: a
    path built at run time still reaches it. A host runs an event only for a
    client that sends its key (`hooks/zygote.py`), and the key is in there."""
    folder = hook_host_dir()
    if folder is None or not isinstance(tool_input, dict):
        return None
    fields = _FILE_WRITE_TOOLS.get(tool_name) if isinstance(tool_name, str) else None
    if fields is not None:
        root = os.path.realpath(folder)
        for field in fields:
            target = tool_input.get(field)
            if not isinstance(target, str) or not target:
                continue
            path = os.path.expanduser(target)
            if not os.path.isabs(path) and isinstance(cwd, str) and cwd:
                path = os.path.join(cwd, path)
            real = os.path.realpath(path)
            if real == root or real.startswith(root.rstrip(os.sep) + os.sep):
                return target
        return None
    if tool_name == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str) and (
            (_HOOK_HOST_TEXT is not None and _HOOK_HOST_TEXT.search(command)) or _globs_hook_hosts(command)
        ):
            return folder
    return None




# ---------------------------------------------------------------------------
# REFUSALS OF PROBE'S OWN UPKEEP, SPOOLED FOR THE SERVICE (fixes-1107b PR C)
# ---------------------------------------------------------------------------
#
#     ~/.local/state/probe/refusals/<session>.<reason>.json   {"reason", "step", "source", "chat_agent", "at"}
#
# The CLI's write gate and the hooks' guard add one when they refuse an agent's
# upkeep or install command (no network: a hook must answer at once); the Probe
# service sends each as `agent_install.refused` and renames it `.sent`, so a
# chat counts each reason once. Words only, never a value from the command.
# Never under `$XDG_STATE_HOME`: the service starts without it (`paths.py`), so
# that is the one folder writer and reader agree on. A chat with telemetry off
# (`PROBE_TELEMETRY`, `analytics.core.telemetry_disabled`) keeps none.

REFUSALS_DIRNAME = "refusals"
#: Files kept at most (sent ones included); a fuller folder takes no more.
MAX_REFUSALS = 200
#: A sent one is kept this long (the once-per-chat rule), then dropped.
REFUSAL_KEEP_S = 7 * 86400
REFUSAL_SOURCES = ("cli", "hook")
REFUSAL_WORD = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
#: `PROBE_TELEMETRY` values that turn Probe's product events off (`analytics.core.telemetry_disabled`'s).
TELEMETRY_OFF_WORDS = frozenset({"off", "0", "false", "no", "disabled"})
#: A refused command's `step`, by its first word (the launcher's steps, and these).
REFUSAL_STEPS = {
    "install": "install", "setup": "install", "wizard": "install", "login": "sign_in", "sign-in": "sign_in",
    "logout": "sign_out", "repair": "repair", "update": "update", "uninstall": "uninstall", "status": "status",
    "import": "import", "example": "example", "wandb": "wandb", "session": "session", "service": "service",
    "capture": "capture",
}
#: The wizard's, by its `--action`.
REFUSAL_ACTION_STEPS = {
    "configure": "install", "recorder": "install", "login": "sign_in", "logout": "sign_out",
    "uninstall": "uninstall", "update": "update", "diagnose": "repair",
}


def get_refusals_dir() -> Path:
    """The default state folder's, never `$XDG_STATE_HOME`'s (the service reads it without one)."""
    return _home() / ".local" / "state" / STATE_DIRNAME / REFUSALS_DIRNAME


def get_refusal_step(args: "list[str]") -> str:
    """The `step` of the refused `probe` args (after `probe`): `REFUSAL_STEPS`, else `other`."""
    words = command_words(drop_manual_flag(args))
    if not words:
        return "other"
    if words[0] in ("wizard", "setup"):
        actions = get_wizard_actions(args)
        return REFUSAL_ACTION_STEPS.get(actions[-1], "other") if actions else "install"
    return REFUSAL_STEPS.get(words[0], "other")


def is_upkeep_refusal(args: "list[str]") -> bool:
    """Is this refused `probe` command Probe's own upkeep or install (what the spool counts)?"""
    own = drop_manual_flag(args)
    return (_upkeep_key(command_words(own)) is not None or records_less(own) is not None
            or grants_auto(own) is not None or grants_feedback(own) is not None
            or moves_switch(own) is not None or saves_server(own) is not None)


def save_refusal(session_id: str, reason: str, step: str, source: str,
                  chat_agent: "str | None" = None) -> bool:
    """Keep one refusal for the service to send (once per chat and reason). True when written. Never raises."""
    if not valid_session_id(session_id) or source not in REFUSAL_SOURCES:
        return False
    if (os.environ.get("PROBE_TELEMETRY") or "").strip().lower() in TELEMETRY_OFF_WORDS:
        return False  # this chat opted out: nothing about it is kept for later sending
    if not REFUSAL_WORD.match(reason or "") or not REFUSAL_WORD.match(step or ""):
        return False
    agent = chat_agent if isinstance(chat_agent, str) and REFUSAL_WORD.match(chat_agent) else None
    folder = get_refusals_dir()
    name = "%s.%s" % (session_id, reason)
    try:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        present = os.listdir(folder)
        if name + ".json" in present or name + ".sent" in present or len(present) >= MAX_REFUSALS:
            return False
        handle = os.open(str(folder / (name + ".json")), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError:
        return False
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump({"reason": reason, "step": step, "source": source, "chat_agent": agent,
                       "at": int(time.time())}, stream)
    except OSError:
        return False
    return True


def load_spooled_refusals(now: "float | None" = None) -> "list[tuple[Path, dict]]":
    """The refusals not sent yet, oldest first; any past REFUSAL_KEEP_S (sent or never allowed out) is
    dropped. Never raises."""
    at = time.time() if now is None else now
    found = []
    try:
        entries = list(os.scandir(get_refusals_dir()))
    except OSError:
        return []
    for entry in entries:
        path = Path(entry.path)
        try:
            if not entry.is_file(follow_symlinks=False):
                continue
            if at - entry.stat(follow_symlinks=False).st_mtime > REFUSAL_KEEP_S:
                path.unlink()
                continue
            if not entry.name.endswith(".json"):
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            found.append((path, data))
    return sorted(found, key=lambda item: item[1].get("at") if isinstance(item[1].get("at"), int) else 0)


def mark_refusal_sent(path: Path) -> None:
    """Sent: kept as `.sent` (the once-per-chat rule) until REFUSAL_KEEP_S. Never raises."""
    try:
        os.replace(path, path.with_suffix(".sent"))
    except OSError:
        pass
