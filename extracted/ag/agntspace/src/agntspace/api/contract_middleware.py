"""Contract enforcement middleware for ALL API endpoints.

Maps every write endpoint (POST/PUT/PATCH/DELETE) to a contract action.
Checks the contract before the request handler runs. Returns 403 if blocked,
428 if confirmation required.

GET requests are never blocked (read access is controlled at the tool level).
User-initiated actions (chat, onboarding) are exempt — the contract governs
the *agent*, not the user.
"""

from __future__ import annotations

import logging

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from agntspace.infra.path_security import normalize_for_match

log = logging.getLogger(__name__)

# Map: (method, path_prefix) → contract_action
# More specific paths are checked first (longest prefix match)
ROUTE_CONTRACT_MAP: list[tuple[str, str, str]] = [
    ("POST", "/api/artifacts", "write_vault"),
    # Video editor (VID1-01, 2026-11-15) — edit projects, the streamed import
    # (which also passes edit_video to VaultWriter.authorize_stream), ingest,
    # cancel, camera box and sync offset.
    # VID1-02: renders have their own prefix because this matcher is a plain
    # path prefix (no {pid} segments); nested under /projects they could only
    # ever resolve to edit_video.
    ("POST", "/api/video/renders", "render_video"),
    ("DELETE", "/api/video/renders", "render_video"),
    ("POST", "/api/video/projects", "edit_video"),
    ("PUT", "/api/video/projects", "edit_video"),
    ("PATCH", "/api/video/projects", "edit_video"),
    ("DELETE", "/api/video/projects", "edit_video"),
    # VID1-03: the brand kit every overlay reads (the Look panel and the CLI).
    ("PUT", "/api/video/brand-kit", "edit_video"),
    # VID1-05: approving or removing a video style rule writes the person's
    # style file; forgetting a saved example trashes its still.
    ("POST", "/api/video-style-rules/proposals", "edit_video"),
    # VID1-09: approving style notes adds a reference to the visuals skill.
    ("POST", "/api/video-style-studies/proposals", "edit_video"),
    ("DELETE", "/api/video/style-rules", "edit_video"),
    ("DELETE", "/api/video/approved-work", "edit_video"),
    # VID1-10: the golden set and its blind picks.
    ("POST", "/api/video/golden", "edit_video"),
    ("DELETE", "/api/video/golden", "edit_video"),
    # === CRITICAL — always enforced ===
    ("PUT", "/api/contract", "modify_contract"),
    ("POST", "/api/contract/private-answer", "read_vault"),
    ("PUT", "/api/vault/file/system/identity/SOUL", "modify_soul"),
    ("PUT", "/api/vault/file/system/identity/CONTRACT", "modify_contract"),
    ("POST", "/api/emergency", "override_security"),

    # === Credentials & integrations ===
    ("POST", "/api/settings/credentials", "write_vault"),
    ("DELETE", "/api/settings/credentials", "write_vault"),
    ("PUT", "/api/settings", "write_vault"),
    ("POST", "/api/settings/ollama/pull", "write_vault"),
    ("DELETE", "/api/settings/ollama", "write_vault"),
    ("PUT", "/api/llm/assignments", "write_vault"),  # free-model per-task assignments
    ("PUT", "/api/llm/routing", "write_vault"),  # routing knobs (hybrid tiers / prefer-local / cost-routing) → vault overlay
    ("PUT", "/api/llm/capability-override", "write_vault"),  # free-model H4 capability override
    ("PUT", "/api/llm/default-chat-model", "write_vault"),  # free-model global default chat model

    # === Email ===
    ("POST", "/api/email/connect", "read_inbox"),
    ("POST", "/api/email/disconnect", "read_inbox"),
    ("POST", "/api/email/send", "send_email"),
    ("POST", "/api/email/draft", "draft_content"),
    ("DELETE", "/api/email/learning/rules", "draft_content"),
    ("POST", "/api/email/message", "read_inbox"),
    ("POST", "/api/email/sync", "read_inbox"),

    # === Channels ===
    ("POST", "/api/channels/broadcast", "send_notification"),
    ("POST", "/api/channels/whatsapp_cloud/connect", "send_message"),
    ("POST", "/api/channels/whatsapp_cloud/disconnect", "send_message"),
    ("POST", "/api/channels/whatsapp/connect", "send_message"),
    ("POST", "/api/channels/whatsapp/disconnect", "send_message"),

    # === Knowledge base ===
    # NOTE: POST /api/kb (create KB) is exempt — user-initiated structural action
    # NOTE: POST /api/kb/{slug}/scrape is user-initiated — exempt like create
    # NOTE: POST /api/media/transcribe is user-initiated — exempt like scrape
    #       (queues a work-queue job; the vault write happens in the handler
    #       under writer.trusted_scope, same accountability as KB ingest)
    # NOTE: DELETE /api/media/jobs + clear-finished + transcript/archive are
    #       user-initiated UI actions — exempt (job rows are bookkeeping;
    #       archive is a reversible move of an agent-authored artifact)
    # NOTE: POST /api/media/jobs/{id}/derive is user-initiated — exempt like
    #       transcribe (queues a work-queue job; the write to the agent-
    #       authored transcript happens in the handler under trusted_scope)
    # NOTE: DELETE /api/kb, /api/wiki/article, /api/wiki/stale are user-initiated UI actions — exempt
    # NOTE: POST/DELETE /api/wiki/article/{slug}/attachments (2026-11-22) are user-initiated
    #       UI actions on the user's own files — exempt like the rest of /api/wiki/article;
    #       a removed attachment goes to the vault trash, never unlinked

    # === Wiki ===
    ("DELETE", "/api/wiki/reset", "reset_wiki"),

    # === Projects ===
    ("POST", "/api/projects", "modify_project"),
    ("PUT", "/api/projects", "modify_project"),
    ("PATCH", "/api/projects", "modify_project"),
    # Deleting a cluster ungroups its projects, which writes PROJECT.md.
    # That write needs modify_project. DELETE /api/projects/{slug} stays
    # unmapped: it removes the directory and does not go through VaultWriter.
    ("DELETE", "/api/projects/clusters", "modify_project"),
    # NOTE: DELETE /api/projects is user-initiated UI action — exempt

    # === Focus sessions ===
    # NOTE: /api/focus/* is deliberately UNMAPPED — the focus timer is a pure
    # user tool (start/pause/stop your own stopwatch), same exemption class
    # as POST /api/kb create. The one vault side-effect (progress note on the
    # attached task) is a bookkeeping write carrying
    # trust_reason="focus_session_note" (graph_persist pattern), so it never
    # needs a contract authorization in scope.

    ("PUT", "/api/agent-runs/ci/learning/lessons", "write_vault"),
    ("PUT", "/api/agent-runs/ci/learning", "write_vault"),
    ("POST", "/api/agent-runs/ci/learning/check", "write_vault"),
    ("PUT", "/api/agent-runs/ci/github-app", "write_vault"),
    ("DELETE", "/api/agent-runs/ci/github-app", "write_vault"),
    ("PUT", "/api/agent-runs/ci/settings", "write_vault"),  # config.toml [agent_runs], like PUT /api/settings
    # Pause / resume / dismiss a GitHub Actions run: cancels or re-runs it on GitHub, an
    # outward-facing change, so it has its own action (confirm tier in the template).
    ("POST", "/api/agent-runs/ci/runs", "control_ci"),
    # === Agent runs (coding-agent observability) ===
    # NOTE: /api/agent-runs/* is deliberately UNMAPPED — the routes are
    # bookkeeping: agents report their own run telemetry (events), and the
    # owner cancels a run. Neither writes the vault nor acts on the agent's
    # behalf, the same exemption class as /api/focus.

    # === Time reporting ===
    # NOTE: /api/time/* is deliberately UNMAPPED — the timesheet is a user
    # tool (log, edit, submit your own hours), same exemption class as
    # /api/focus. It does not write the vault. The agent uses log_time
    # (journal_write) and time_report (list_tasks) instead of these routes.
    # The one exception writes a PDF and a CSV into a project's output folder.
    # Sending one goes through the email route's own send_email check.
    ("POST", "/api/time/client-reports", "write_vault"),

    # === Tasks ===
    ("POST", "/api/tasks", "create_task"),
    ("PATCH", "/api/tasks", "create_task"),
    ("PUT", "/api/tasks", "create_task"),  # task reassignment
    ("DELETE", "/api/tasks", "create_task"),

    # === Goals ===
    ("POST", "/api/goals", "create_task"),
    ("PATCH", "/api/goals", "create_task"),
    ("PUT", "/api/goals", "create_task"),  # edit goal description/target_date
    ("DELETE", "/api/goals", "create_task"),  # detach goal from project

    # === Calendar (H4 view surface, 2026-07-24) ===
    # Reads (GET /events, /upcoming) are never gated. Writes reuse the two
    # existing "Calendar management" domain actions the create_event agent
    # tool already uses — no new action, so no default-deny on existing vaults.
    ("POST", "/api/calendar/events", "create_event"),
    ("DELETE", "/api/calendar/events", "schedule_calendar"),  # "Create or modify calendar events"
    # Calendar v2 (2026-07-27). `update_event` is its OWN action, not a reuse of
    # create_event: changing an existing commitment carries a different risk
    # from adding one (a silent reschedule is how a meeting gets missed), and a
    # separate action lets the contract gate the two independently.
    ("PATCH", "/api/calendar/events", "update_event"),
    ("POST", "/api/calendar/person-dates", "create_event"),
    # P4 ICS import creates events, so it reuses the confirm-tier
    # `create_event` action. Deliberately NOT a new action: a new one
    # default-denies on every existing vault (the trap `update_event` and
    # `sync_calendar_external` both fell into on 2026-07-27).
    ("POST", "/api/calendar/import.ics", "create_event"),
    ("POST", "/api/calendar/reminders", "update_event"),  # covers /{id}/snooze + /{id}/dismiss (prefix match)
    ("DELETE", "/api/calendar/reminders", "update_event"),
    # Connecting/pulling an external calendar is its own confirm-tier action —
    # it reaches a third-party account, which is a different risk from editing
    # a local event.
    ("POST", "/api/calendar/outlook/sync", "sync_calendar_external"),
    # P4 subscribe feeds. Same action as the Outlook pull, because it is the
    # same thing: the server fetches an external calendar on a timer. Note
    # this action is one of the two that default-deny on existing vaults
    # until adopted at /proposals — feeds inherit that gate deliberately
    # rather than borrowing a weaker action to dodge it (Rule 3).
    ("POST", "/api/calendar/feeds", "sync_calendar_external"),
    ("DELETE", "/api/calendar/feeds", "sync_calendar_external"),

    # === Investor ===
    # Every mutating investor route reuses EXISTING finance actions rather than
    # minting new ones. A brand-new action default-denies on every existing vault
    # until adopted at /proposals (the trap `update_event` and
    # `sync_calendar_external` both fell into on 2026-07-27), and the risk here is
    # genuinely the same shape: recording a trade, a price mark or an FX rate is
    # "write down a money fact that already happened", which is exactly what
    # `financial_entry` means. Nothing on this surface reaches a broker — there is
    # no order-placement path in the product — so no stronger gate is warranted.
    #
    # The two actions that WILL be new (`fetch_market_data`, and the one guarding
    # the written investment policy) arrive with the provider layer and the policy
    # substrate, where the risk genuinely differs and the default-deny is correct.
    ("POST", "/api/investor/transactions", "financial_entry"),
    ("DELETE", "/api/investor/transactions", "delete_transaction"),
    ("POST", "/api/investor/prices", "financial_entry"),
    ("POST", "/api/investor/fx-rates", "financial_entry"),
    # ── Outbound calls, listed BEFORE the generic /instruments entry ──
    # `_find_action` is first-match-wins over LIST ORDER (its docstring says
    # "longest prefix" but the loop returns on the first `startswith`), so
    # these must precede the broader prefix or they never fire. Both reach a
    # third party and can spend metered quota, which is `fetch_market_data`,
    # not `financial_entry` — the latter means "write down a money fact you
    # already know" and nothing outbound is that.
    # Drafting reaches the LLM and refreshes fundamentals on the way, so it
    # takes the outbound gate rather than a write gate — it writes nothing.
    # Removing valuation history is the most destructive act in this module —
    # a run cannot be recomputed, because the prices and holdings behind it are
    # gone. `delete_transaction` is the existing action for "remove a financial
    # record", so it inherits that gate rather than minting a new one that
    # would default-deny on every vault (the trap Rule 3 documents).
    ("POST", "/api/investor/valuations/prune-incoherent", "delete_transaction"),
    ("POST", "/api/investor/thesis/draft", "fetch_market_data"),
    # Accepting DOES write, and it writes into the decision journal. Same
    # `financial_entry` gate every other investor write takes.
    ("POST", "/api/investor/thesis/accept", "financial_entry"),
    ("POST", "/api/investor/instruments/search", "fetch_market_data"),
    # Deliberately NOT /instruments/{id}/research/refresh: the matcher is a
    # plain startswith with no placeholder support, so a route with an id in
    # the middle cannot be gated distinctly from its parent prefix and would
    # silently inherit `financial_entry`. The route carries the instrument in
    # its body instead, so its gate is expressible.
    ("POST", "/api/investor/research/refresh", "fetch_market_data"),
    ("POST", "/api/investor/instruments", "financial_entry"),
    # Prefix-matches /accounts and /accounts/{id}/replay. Replay is a pure
    # recomputation and arguably needs no gate at all; inheriting the stricter one
    # is the conservative direction to be wrong in.
    ("POST", "/api/investor/accounts", "financial_entry"),
    # Decision journal. Same gate: recording why you hold something is a
    # write to your own money records, and nothing here reaches a broker.
    ("POST", "/api/investor/theses", "financial_entry"),
    ("DELETE", "/api/investor/demo", "delete_transaction"),
    # Restoring the example book writes rows, so it takes the same gate every
    # other investor write takes. Removal is the destructive direction and
    # already carries the stricter one.
    ("POST", "/api/investor/demo", "financial_entry"),
    # Phase 2 — the two routes that reach OUTSIDE this machine. `financial_entry`
    # would be the wrong gate: these do not record a fact the user already knows,
    # they call a third party (and on a paid provider, spend). Same reasoning as
    # `sync_calendar_external`, and the same accepted consequence: on an existing
    # vault the action is absent and therefore denied until adopted at
    # /proposals. The probe is gated too — a liveness call is still an outbound
    # request, and a "free" health check is exactly the kind of exception that
    # turns a gate into a formality.
    ("POST", "/api/investor/market/refresh", "fetch_market_data"),
    ("POST", "/api/investor/market/probe", "fetch_market_data"),
    # Finance currency normalization reaches the same configured provider and
    # therefore carries the same outbound-data permission as investor FX.
    ("POST", "/api/finance/fx-total", "fetch_market_data"),
    # Connecting a provider is CONFIGURATION, not a fetch, so it reuses
    # `write_vault` — the same gate every other credential-bearing settings
    # route uses (`POST /api/settings/credentials`). Deliberately NOT
    # `fetch_market_data`: that action default-denies until adopted, and a user
    # must be able to SET UP a provider before deciding to grant the agent
    # permission to use it. Gating setup behind the thing setup enables would
    # be a deadlock.
    ("POST", "/api/investor/market/providers", "write_vault"),
    # Same reasoning for the schedule switch: it is configuration, and it grants
    # nothing by itself — the cron handler still asks for `fetch_market_data` on
    # every tick and reports the refusal. Gating the switch behind the action it
    # schedules would mean you could not set up a timer before deciding whether
    # to allow what it does.
    ("POST", "/api/investor/market/schedule", "write_vault"),

    # === Journal ===
    ("POST", "/api/journal", "journal_write"),

    # === Memory ===
    ("POST", "/api/memory/generate", "update_memory"),
    ("POST", "/api/memory/compact", "update_memory"),
    ("POST", "/api/memory/pending", "update_memory"),
    # Corrections ledger + summary edits reuse update_memory (same trust
    # domain as approve/reject) — a NEW action name would default-deny on
    # every existing vault whose CONTRACT.md predates the feature.
    ("POST", "/api/memory/corrections", "update_memory"),
    ("POST", "/api/memory/calibrations", "update_memory"),
    ("PUT", "/api/memory/summaries", "update_memory"),

    # === Reflection ===
    ("POST", "/api/reflections", "daily_briefing"),

    # === Orchestrator ===
    ("POST", "/api/agent-executions", "delegate_task"),
    ("POST", "/api/delegations", "delegate_task"),
    # A concrete SkillSchool tune_skill item drafts files under
    # system/skill-revisions. The later proposal approval remains the only
    # operation that can write the live SKILL.md.
    ("POST", "/api/orchestrator/simulate/plan/approve", "write_vault"),
    ("POST", "/api/orchestrator/agents", "delegate_task"),
    ("PUT", "/api/orchestrator/agents", "delegate_task"),
    ("DELETE", "/api/orchestrator/agents", "delegate_task"),
    ("POST", "/api/orchestrator/dispatch", "delegate_task"),
    # B4: authoring a workflow writes a vault file. The old run route
    # `/api/orchestrator/workflow/{id}` (a prefix of this one, which is why
    # these rows were kept above it) was replaced by /api/workflow-runs.
    ("POST", "/api/orchestrator/workflows", "write_vault"),
    ("DELETE", "/api/orchestrator/workflows", "write_vault"),
    # WFL1-02: starting, cancelling and retrying a stored run is running a
    # workflow, as before. One prefix covers the start and its two actions.
    ("POST", "/api/workflow-runs", "delegate_task"),

    # === Skills ===
    ("POST", "/api/skills/create", "write_vault"),
    # Run a skill now (ARMS Phase 3a): the same gate as running a routine now.
    # The person pressing Run IS the decision; the skill's own tools are
    # contract-checked one by one inside the dispatch.
    ("POST", "/api/skills/run/", "delegate_task"),
    ("PUT", "/api/skills", "write_vault"),
    # /note revisions (ARMS Phase 5): drafting writes the pending revision,
    # approving writes the skill, rejecting removes the pending files.
    ("POST", "/api/skill-revisions/", "write_vault"),

    # === Ontology-predicate proposals (Rule 21 slice 2) ===
    # Approving writes ontology.yaml through VaultWriter. With no entry here
    # the middleware ran no check, so the scope's authorized set stayed EMPTY
    # and the write was refused by the runtime guard — the button 400'd for
    # its whole life. `write_vault` (allow tier) is the same gate PUT
    # /api/skills uses, and ontology.yaml lives in that same skill tree; the
    # user clicking Approve in /proposals IS the decision, so the confirm-tier
    # `modify_vault_file` would only add a second prompt to their own click.
    # Covers .../reject too — dismissing is a mutation, and it writes no vault
    # file, so the gate costs it nothing.
    ("POST", "/api/ontology-predicates/proposals", "write_vault"),

    # === Ontology page (2026-08-13) ===
    # Every mutation rewrites ontology.yaml through the same
    # memory.ontology_service functions the proposal-approve path and the
    # update_ontology agent tool drive — same file, same `write_vault` gate.
    # Trailing slash on the prefixes so none of them can swallow the sibling
    # /api/ontology-predicates surface above (matching is startswith).
    ("POST", "/api/ontology/predicates", "write_vault"),
    ("PUT", "/api/ontology/predicates/", "write_vault"),
    ("DELETE", "/api/ontology/predicates/", "write_vault"),
    ("PUT", "/api/ontology/entity-types/", "write_vault"),
    ("POST", "/api/ontology/inference-rules", "write_vault"),
    ("DELETE", "/api/ontology/inference-rules/", "write_vault"),
    # Dismissing a gap signal writes no vault file (automation.db bookkeeping
    # only) but is a user mutation of the same curation surface — same
    # reasoning as the proposals reject entry above: the gate costs it nothing.
    ("DELETE", "/api/ontology/signals/", "write_vault"),

    # === Graph ===
    ("POST", "/api/graph/build", "write_vault"),
    ("POST", "/api/graph/refresh", "write_vault"),
    ("POST", "/api/graph/triples", "write_vault"),
    ("POST", "/api/graph/decay", "write_vault"),

    # === Guardian ===
    ("POST", "/api/guardian", "override_security"),
    ("DELETE", "/api/guardian", "override_security"),

    # === Sync ===
    ("POST", "/api/sync", "write_vault"),

    # === Daily cycle ===
    ("POST", "/api/daily", "daily_briefing"),

    # === Cron ===
    ("POST", "/api/blueprints", "delegate_task"),
    # A3 routines: creating a schedule is a standing grant of future work
    # (confirm-tier create_automation); run/enable/disable/delete of an
    # existing routine are ordinary user-initiated bookkeeping.
    ("POST", "/api/routines/create-from-draft", "create_automation"),
    ("POST", "/api/routines/", "delegate_task"),
    ("PUT", "/api/routines", "delegate_task"),
    ("PATCH", "/api/routines", "delegate_task"),
    ("POST", "/api/routines", "create_automation"),
    ("DELETE", "/api/routines", "delegate_task"),
    # B1: a person running one command in a project workspace (the dock's
    # Files panel or `agntspace run`). Confirm tier — the request IS the
    # user's approval; the agent tool goes through the ConfirmationGate.
    ("POST", "/api/run-command", "run_command"),
    ("POST", "/api/rea/action", "run_command"),  # Per-server MCP checks in the route.
    # B2: the agent's browser. Reading a page (dock URL bar, CLI, the
    # worker/scheduler proxy) is browser_read (allow tier — the block tier
    # refuses it exactly as it refuses the tool); session management
    # (sign-in / sign-out / policy / install) is the user's own state on their
    # own machine, the same write_vault tier the Settings credential forms use.
    ("POST", "/api/browser/read", "browser_read"),
    ("POST", "/api/browser/screens", "browser_read"),
    ("POST", "/api/browser/sites", "write_vault"),
    ("PUT", "/api/browser/sites", "write_vault"),
    ("DELETE", "/api/browser/sites", "write_vault"),
    ("POST", "/api/browser/install", "write_vault"),
    # B5 half 2: a recording is the user's own headed window + a routine
    # DRAFT written to the vault — the same tier as sign-in. Replaying a
    # recorded draft (/api/routines/drafts/{id}/try) enforces browser_act
    # inside the route (428 on the confirm tier, 403 on a block).
    ("POST", "/api/browser/record", "write_vault"),
    ("DELETE", "/api/browser/record", "write_vault"),
    # B3: the action verbs, called by the dock, the CLI and the sibling
    # proxy; a preview reads the form (browser_read), acting is browser_act,
    # sending is browser_submit. Handoff Done/Cancel are the user's own
    # clicks on their own screen (unmapped, like take-over / resume).
    ("POST", "/api/browser/submit/preview", "browser_read"),
    ("POST", "/api/browser/submit", "browser_submit"),
    ("POST", "/api/browser/act", "browser_act"),
    ("POST", "/api/cron", "delegate_task"),
    ("DELETE", "/api/cron", "delegate_task"),

    # === Domains ===
    ("PUT", "/api/domains", "write_vault"),

    # === Vault file writes (catch-all for vault) ===
    ("PUT", "/api/vault/file", "modify_vault_file"),

    # === File browser management (2026-08-15) ===
    # Reversible operations = "change a vault file". Trash is a MOVE into
    # agntspace/.trash/, never an unlink, so it sits under modify_ too.
    ("POST", "/api/vault/browse/mkdir", "modify_vault_file"),
    ("POST", "/api/vault/browse/rename", "modify_vault_file"),
    ("POST", "/api/vault/browse/move", "modify_vault_file"),
    ("POST", "/api/vault/browse/trash", "modify_vault_file"),   # also matches /trash/restore
    ("POST", "/api/vault/browse/upload", "modify_vault_file"),
    # NOTE: DELETE /api/vault/browse/trash/{id} (PERMANENT) is a user-initiated
    # UI action behind a confirm dialog — exempt, same as DELETE /api/wiki/article.
    # The contract lists delete_vault_file under block: for the AGENT; no agent
    # tool calls this route, so the block is honoured by construction.

    # === Costs budget ===
    ("PUT", "/api/costs/budget", "write_vault"),
    ("POST", "/api/costs/skills/review", "write_vault"),

    # === Search reindex ===
    ("POST", "/api/search/reindex", "write_vault"),

    # === MCP ===
    # Remote access (2026-09-07): minting / revoking the node's access tokens and
    # ending sessions are the user's own settings (write_vault tier). login and
    # logout are the credential handshake itself — reachable BEFORE a credential
    # exists, gated by the access gate + a per-peer rate limit, not the contract.
    ("POST", "/api/access/tokens", "write_vault"),
    ("DELETE", "/api/access/tokens", "write_vault"),
    ("DELETE", "/api/access/sessions", "write_vault"),
    ("PUT", "/api/access/tls", "write_vault"),
    ("POST", "/api/access/pairings", "write_vault"),
    # Machines (2026-11-13): a command on a joined machine is the run_command
    # action (confirm tier — the owner's request IS the confirmation, as for
    # POST /api/run-command); joining, removing, runners and the repository
    # switch are the owner's own settings (write_vault). The machine channel
    # (/api/machine-agent/*) is deliberately UNMAPPED: bookkeeping a machine
    # reports, behind its own token check — the /api/agent-runs/events class.
    ("POST", "/api/machines/commands", "run_command"),
    ("POST", "/api/machines", "write_vault"),
    ("PATCH", "/api/machines", "write_vault"),
    ("PUT", "/api/machines", "write_vault"),
    ("DELETE", "/api/machines", "write_vault"),
    # This computer as a machine of another AgntSpace (2026-11-18): offering,
    # allowing a hub after comparing the code, joining with a link, leaving.
    # The owner's own settings for this computer, like the hub's switches.
    ("POST", "/api/this-machine", "write_vault"),
    ("DELETE", "/api/this-machine", "write_vault"),
    ("POST", "/api/node/listen", "write_vault"),
    ("POST", "/api/node/import", "write_vault"),
    ("POST", "/api/node/restart", "write_vault"),
    ("POST", "/api/node/move/inspect", "write_vault"),
    ("POST", "/api/node/move/rollback", "write_vault"),
    ("POST", "/api/node/move", "write_vault"),
    ("DELETE", "/api/access/pairings", "write_vault"),
    ("POST", "/api/mcp/servers/add", "write_vault"),
    ("POST", "/api/mcp/servers", "write_vault"),  # connect/disconnect
    ("DELETE", "/api/mcp/servers", "write_vault"),

    # === Integrations ===
    ("POST", "/api/integrations", "write_vault"),

    # === Autopilot ===
    ("POST", "/api/autopilot", "daily_briefing"),
]

# Exempt paths — never contract-checked (user-initiated, not agent actions)
EXEMPT_PATHS = frozenset({
    "/api/chat",             # User-initiated chat
    "/api/transcribe",       # Speech-to-text for chat input
    "/api/onboarding/chat",  # Onboarding conversation
    "/api/health",           # Health check
    "/api/orchestrator/reload",  # Admin reload
    "/api/emergency-stop",   # Safety mechanism — never gated
    "/api/resume",           # Resume after emergency stop
    "/api/launch",           # Service lifecycle — user-initiated
})


def _find_action(method: str, path: str) -> str | None:
    """Find the contract action for a route. Longest prefix match wins.

    The path is canonicalized first (`.` / `..` / `//` collapsed). Without
    that, `PUT /api/vault/file/system/identity/../identity/SOUL.md` misses
    the `/api/vault/file/system/identity/SOUL` prefix and falls through to
    the weaker `modify_vault_file` — while still writing SOUL.md. Same for
    CONTRACT.md, which makes it a governance bypass (Rule 3), and for every
    other prefix in the map: this is the choke point, so normalizing here
    protects all of them, not just the two identity files.

    Normalization can only make classification STRICTER (a dodged prefix now
    matches), never looser. A path that normalizes onto a prefix but 404s at
    the router just authorizes an action nobody uses — harmless.

    Uses the SAME helper as `api/routes/vault.py:_contract_action_for_vault_path`
    by construction. If the two ever normalize differently they disagree, and
    the VaultWriter runtime guard turns that disagreement into
    ContractBypassError on a legitimate write.
    """
    canonical = normalize_for_match(path)
    for route_method, route_prefix, action in ROUTE_CONTRACT_MAP:
        if method == route_method and canonical.startswith(route_prefix):
            return action
    return None


class ContractMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware that enforces the contract on all write endpoints."""

    async def dispatch(self, request: Request, call_next) -> Response:  # noqa: ANN001
        method = request.method
        # Read the RAW ASGI scope path, not request.url.path. starlette
        # reconstructs request.url from the Host header and, before the
        # PYSEC-2026-161 fix (starlette <1.0.1), a malformed Host header
        # (containing /, ?, #) can make request.url.path differ from the
        # path the router actually dispatched on — letting an attacker move
        # a write request past this contract gate while it still executes
        # against the real route. The router dispatches on scope["path"], so
        # gating on the same value keeps the contract check aligned with the
        # executed route regardless of the installed starlette version.
        path = request.scope.get("path") or request.url.path

        # A paired device is a separate principal even with a full token.
        from agntspace.api.private_access import direct_owner
        from agntspace.security.vault_privacy import strict_enabled
        gate = getattr(request.app.state, "contract", None)
        route = normalize_for_match(path).casefold()
        if route.startswith("/api/") and gate is not None and strict_enabled(getattr(gate, "rules", None)):
            area = route.removeprefix("/api/").split("/", 1)[0]
            service = {"contacts": "collections/contacts", "tasks": "projects",
                       "people": "collections/contacts", "imports": "finance"}.get(area, area)
            # SQL joins, rollups and unsourced historical rows cannot be
            # filtered safely at this boundary, even for an owner session.
            graph_route = route.removeprefix("/api/graph/")
            if (area == "graph" and method == "GET" and graph_route not in {"query", "search", "stats"}
                    and not graph_route.startswith(("entity/", "path/"))):
                return Response("Full graph includes records without source paths. Use a filtered query.",
                                status_code=403)
            if gate.is_strictly_private("finance", tree=True) is True:
                ledger = getattr(request.app.state, "finance_ledger", None)
                if getattr(ledger, "privacy_filtered", False) is True:
                    await ledger.refresh_privacy()
                if area in {"finance", "imports"}:
                    part = route.removeprefix("/api/finance/").split("/", 1)[0]
                    # Stored exports, raw imports and training artifacts can
                    # predate a rule and lack reliable transaction identifiers.
                    if (gate.is_strictly_private("finance") is True
                            or getattr(ledger, "privacy_filtered", False) is not True
                            or area == "imports" or part in {
                                "reports", "activity", "hint-proposals", "exemplar-proposals",
                                "quarantine", "learning",
                            }):
                        return Response("This view includes private source material.", status_code=403)
            if (area in {"time", "time-reports", "people", "contacts"}
                        and gate.is_strictly_private("collections/contacts", tree=True)):
                return Response("This view includes strictly private records. Use the private reader.",
                                status_code=403)
            if not direct_owner(request) and (
                area in {"vault", "contract", "onboarding", "graph", "memory", "agent-runs",
                         "conversations", "search", "decisions", "activity"}
                or (area != "finance" and gate.is_strictly_private(service, tree=True) is True)
            ):
                return Response("Available only directly on this computer", status_code=403)

        # Only check write methods
        if method not in ("POST", "PUT", "PATCH", "DELETE"):
            return await call_next(request)

        # Exempt paths
        for exempt in EXEMPT_PATHS:
            if path.startswith(exempt):
                return await call_next(request)

        # External-agent safety controls stay reachable even when the owner
        # blocks new delegation. Exact approval policy is revalidated by the
        # execution service; this exemption is what keeps Deny and Stop from
        # being accidentally disabled by a `delegate_task` block.
        if path.startswith("/api/agent-executions/") and (
            path.endswith("/cancel") or "/approval-decisions/" in path
        ):
            return await call_next(request)

        # Channel webhooks are incoming — don't block
        if "/webhook" in path or "/incoming" in path:
            return await call_next(request)

        # Find the contract action
        action = _find_action(method, path)
        if not action:
            # No mapping = no enforcement (unmapped routes pass through)
            return await call_next(request)

        # Get the contract enforcer
        contract = getattr(request.app.state, "contract", None)
        if not contract:
            return await call_next(request)

        # Check frozen state
        frozen = getattr(request.app.state, "frozen", False)
        if frozen and action != "override_security":
            return Response(
                content="Agent is frozen — emergency stop active",
                status_code=503,
                media_type="text/plain",
            )

        # Enforce
        result = contract.check(action)
        if not result.allowed:
            log.warning("Contract middleware BLOCKED: %s %s → %s: %s", method, path, action, result.reason)
            return Response(
                content=f"Contract blocked: {result.reason}",
                status_code=403,
                media_type="text/plain",
            )

        if result.requires_confirmation:
            log.info("Contract middleware CONFIRM: %s %s → %s", method, path, action)
            # For API calls, confirmation-required means proceed with a warning header
            # (the UI can show this to the user)
            response = await call_next(request)
            response.headers["X-Contract-Confirmation"] = f"Action '{action}' requires confirmation"
            return response

        return await call_next(request)
