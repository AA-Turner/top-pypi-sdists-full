"""Activity awareness middleware — logs every successful mutating user action.

Implements Architectural Requirement #13 (AGENT AWARENESS OF MANUAL USER ACTIONS).

Anything a user can do by hand through the REST API (which the UI and CLI both
call) must emit a structured event through ActivityLogger so the agent's world
model stays complete. This middleware catches every successful write request
(POST/PUT/PATCH/DELETE with 2xx response) and records it.

Categories:
    user            — generic manual action (creates, edits, settings changes)
    user_override   — user corrected or reversed an agent decision (rejections,
                      unapprovals, contract edits, emergency stops)

Exempt paths: health checks, polling endpoints, webhooks, and anything already
logged by a dedicated service hook (chat, journal writes, memory generation).
"""

from __future__ import annotations

import logging
from functools import lru_cache

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

log = logging.getLogger(__name__)


# Path-prefix classification: (method, prefix) → (category, action, summary, importance)
# Longest prefix match wins. First match used.
_CLASSIFICATION: list[tuple[str, str, str, str, str, str]] = [
    ("POST", "/api/costs/model-evaluation/rubrics", "user", "model_evaluation_rubric_created", "User predeclared a model evaluation rubric", "medium"),
    ("POST", "/api/costs/model-evaluation/outcomes", "user", "model_evaluation_outcome_recorded", "User recorded a measured model outcome", "low"),
    ("POST", "/api/artifacts", "user", "artifact_created", "User created an artifact", "medium"),
    ("POST", "/api/agent-executions/approval-decisions", "user", "agent_execution_approval_decided", "User decided an agent operation approval", "high"),
    ("POST", "/api/agent-executions", "user", "agent_execution_started", "User started an external agent", "medium"),
    ("POST", "/api/agent-runtimes/feature", "user_override", "subscription_agents_toggled", "User changed subscription-agent availability", "high"),
    ("POST", "/api/agent-runtimes/codex/oauth/start", "user", "codex_oauth_started", "User started Codex subscription sign-in", "medium"),
    ("POST", "/api/agent-runtimes/codex/refresh", "user", "codex_account_refreshed", "User refreshed Codex subscription access", "medium"),
    ("POST", "/api/agent-runtimes/claude-code/refresh", "user", "claude_code_account_refreshed", "User checked direct Claude Code subscription access", "medium"),
    ("POST", "/api/agent-runtimes/claude-code/verify", "user", "claude_code_subscription_verified", "User requested direct Claude Code subscription inference verification", "medium"),
    ("POST", "/api/agent-runtimes/claude-code/qualify-isolation", "user", "claude_code_isolation_qualified", "User requested Claude Code Windows isolation qualification", "high"),
    ("POST", "/api/agent-runtimes/codex/disconnect", "user", "codex_account_disconnected", "User disconnected Codex subscription access", "high"),
    ("POST", "/api/agent-runtimes/codex/verify", "user", "codex_subscription_verified", "User requested Codex subscription inference verification", "medium"),
    ("POST", "/api/agent-runtimes/codex/qualify-isolation", "user", "codex_isolation_qualified", "User requested Codex Windows isolation qualification", "high"),
    ("POST", "/api/agent-runtimes/codex/qualify-edit-isolation", "user", "codex_edit_isolation_qualified", "User requested Codex staged-edit isolation qualification", "high"),
    # ── Critical identity / safety — always high importance, user_override ──
    ("POST",   "/api/contract/private-answer",          "user", "private_read", "User consulted the private reader", "low"),
    ("PUT",    "/api/contract",                        "user_override", "contract_edited",   "User edited CONTRACT.md",            "high"),
    ("PUT",    "/api/vault/file/system/identity/SOUL", "user_override", "soul_edited",       "User edited SOUL.md",                "high"),
    ("PUT",    "/api/vault/file/system/identity/USER", "user_override", "user_profile_edited","User edited USER.md",                "high"),
    ("POST",   "/api/emergency",                       "user_override", "emergency_stop",    "User triggered emergency stop",      "high"),
    ("PUT",    "/api/relationship",                    "user_override", "relationship_edited","User edited RELATIONSHIP.md",       "high"),
    ("POST",   "/api/relationship/insight",            "user_override", "relationship_insight","User added/removed relationship insight","medium"),
    ("POST",   "/api/relationship/pending/approve",   "user_override", "relationship_approved","User approved weekly relationship evolution","high"),
    ("POST",   "/api/relationship/pending/reject",    "user_override", "relationship_rejected","User rejected weekly relationship evolution","medium"),

    # ── Persona switching (Option A, 2026-05-06) ──
    ("POST",   "/api/persona/switch",                  "user",          "persona_switched",  "User switched active personality",   "medium"),
    ("POST",   "/api/persona/reset",                   "user",          "persona_reset",     "User reset to base personality",     "low"),

    # ── Memory / reflection overrides ──
    ("POST",   "/api/memory/reject",                   "user_override", "memory_rejected",   "User rejected a memory entry",       "high"),
    ("POST",   "/api/memory/unapprove",                "user_override", "memory_unapproved", "User unapproved a memory entry",     "high"),
    ("POST",   "/api/memory/approve",                  "user",          "memory_approved",   "User approved a memory entry",       "medium"),
    ("POST",   "/api/memory/correction",               "user_override", "memory_corrected",  "User corrected a memory fact",       "high"),
    ("POST",   "/api/memory/calibrations",             "user",          "memory_calibrated", "User calibrated: correction, linked memories, skill note", "high"),
    ("PUT",    "/api/memory/summaries",                "user",          "memory_summary_edited", "User edited a memory summary layer", "medium"),
    ("POST",   "/api/memory/generate",                 "user",          "memory_generated",  "User triggered memory generation",   "medium"),
    ("POST",   "/api/memory/compact",                  "user",          "memory_compacted",  "User triggered memory compaction",   "medium"),
    ("POST",   "/api/memory/pending/batch-approve",     "user",          "memory_batch_approved","User batch approved pending memory",  "medium"),
    ("POST",   "/api/memory/dream-review/batch-confirm","user",          "dream_batch_confirmed","User batch confirmed dream beliefs", "medium"),
    ("POST",   "/api/memory/dream-review/",            "user",          "dream_review",      "User reviewed a dream-extracted belief","medium"),
    ("POST",   "/api/memory/counterfactual/",          "user",          "hypothesis_restored","User restored a rejected hypothesis","medium"),
    ("POST",   "/api/memory/dream",                    "user",          "dream_phase_run",   "User triggered a dream phase",       "medium"),
    ("POST",   "/api/reflection/reject",               "user_override", "reflection_rejected","User rejected a reflection",         "high"),
    ("POST",   "/api/reflection/unapprove",            "user_override", "reflection_unapproved","User unapproved a reflection",     "high"),
    ("POST",   "/api/reflections/batch-approve",        "user",          "reflection_batch_approved","User batch approved reflections","medium"),
    ("POST",   "/api/reflections",                     "user",          "reflection_created","User requested a reflection",        "medium"),

    # ── Action plan / heal proposals ──
    ("POST",   "/api/orchestrator/plan/approve",       "user",          "plan_approved",     "User approved action plan items",    "medium"),
    ("POST",   "/api/orchestrator/plan/reject",        "user_override", "plan_rejected",     "User rejected action plan items",    "high"),
    ("POST",   "/api/orchestrator/proposals/approve",  "user",          "heal_approved",     "User approved a heal proposal",      "medium"),
    ("POST",   "/api/orchestrator/proposals/reject",   "user_override", "heal_rejected",     "User rejected a heal proposal",      "medium"),

    # ── Guardian / security ──
    ("POST",   "/api/guardian",                        "user_override", "guardian_updated",  "User edited Guardian blacklist",     "high"),
    ("DELETE", "/api/guardian",                        "user_override", "guardian_cleared",  "User removed a Guardian entry",      "medium"),

    # ── Pairing / security (user approves/rejects unknown senders) ──
    ("POST",   "/api/security/pairing/approve",        "user",          "pairing_approved",  "User approved a pairing request",    "medium"),
    ("POST",   "/api/security/pairing/reject",         "user_override", "pairing_rejected",  "User rejected a pairing request",    "medium"),
    ("POST",   "/api/security/allowlist",              "user",          "allowlist_added",   "User added to allowlist",            "medium"),
    ("DELETE", "/api/security/allowlist",              "user",          "allowlist_removed", "User removed from allowlist",        "medium"),
    ("PUT",    "/api/security/dm-policy",              "user",          "dm_policy_changed", "User changed DM policy",             "medium"),
    ("DELETE", "/api/security/dm-policy",              "user",          "dm_policy_override_cleared", "User cleared per-channel DM policy override", "medium"),

    # ── Wiki CRUD (user curation) ──
    # Sub-action POSTs like `/rename`, `/verify`, `/reject`, `/consolidate`,
    # `/repair` are resolved by the suffix-override branch in `_classify()`,
    # so the base `/api/wiki/article` only needs the "create" entry.
    ("POST",   "/api/wiki/article",                    "user",          "wiki_created",      "User created a wiki article",        "medium"),
    ("PUT",    "/api/wiki/article",                    "user",          "wiki_edited",       "User edited a wiki article",         "medium"),
    ("DELETE", "/api/wiki/article",                    "user",          "wiki_deleted",      "User deleted a wiki article",        "medium"),
    # Article attachments (2026-11-22). The handlers log a richer event
    # themselves and set activity_recorded; these rows keep the
    # classification true (a removed attachment is not a deleted article).
    ("POST",   "/api/wiki/article/{slug}/attachments", "user",          "wiki_file_attached","User attached a file to a wiki article", "medium"),
    ("DELETE", "/api/wiki/article/{slug}/attachments", "user",          "wiki_attachment_removed", "User removed a file from a wiki article", "medium"),
    ("DELETE", "/api/wiki/reset",                      "user_override", "wiki_reset",        "User reset a wiki",                  "high"),
    # Phase 8 (2026-04-30) — feedback queue resolve. Live in /api/wiki/feedback/{id}/resolve;
    # actual classification happens in the suffix-override branch below for the user-action
    # discriminator. This prefix entry exists so the Rule 13 coverage test passes.
    ("POST",   "/api/wiki/feedback",                   "user",          "wiki_feedback_action", "User acted on wiki feedback",     "low"),

    # ── Capabilities — optional-feature install surface ──
    # Session 102 item #3: the user clicked "Install model" in
    # Settings → Capabilities, which pulls an embedding model via
    # Ollama. The route also emits a service-level ActivityLogger
    # event from inside the stream (see capabilities.py) — this
    # middleware entry covers the HTTP-boundary ping so the user
    # action shows up in the decisions timeline even if the
    # streaming log path racer'd the response.
    ("POST",   "/api/capabilities/semantic_search/install", "user", "embedding_model_install", "User triggered embedding model install", "medium"),

    # ── Knowledge bases (structural user actions) ──
    # Longest-prefix-match wins, so this specific route beats /api/kb above
    # (would otherwise classify as `kb_created`). Phase 4.75 — user clicked
    # "re-ingest with {tier}" on a Wiki source viewer.
    ("POST",   "/api/kb/extraction/upgrade",           "user",          "kb_extraction_reextracted","User re-extracted a source with a higher tier", "medium"),
    ("POST",   "/api/kb/entity-pages/sweep",            "user",          "entity_pages_swept","User ran the entity-page sweep (graph-known people -> wiki stubs)", "medium"),
    ("POST",   "/api/kb",                              "user",          "kb_created",        "User created a knowledge base",      "medium"),
    ("PUT",    "/api/kb",                              "user",          "kb_renamed",        "User renamed a knowledge base",      "medium"),
    ("DELETE", "/api/kb",                              "user_override", "kb_deleted",        "User deleted a knowledge base",      "high"),
    # Ingest / compile / reflect are user-triggered pipeline runs. They
    # show up as knowledge-category events on the backend side too via
    # KnowledgeBaseService.ingest(), but the middleware entry records
    # that a USER specifically asked for it vs. watcher auto-ingest.
    ("POST",   "/api/kb/inbox/ingest",                 "user",          "kb_inbox_ingested", "User triggered inbox ingest",        "medium"),
    ("POST",   "/api/kb/job/all",                      "user",          "kb_wiki_job_all",   "User ran wiki job across all KBs",   "medium"),

    # ── Projects / tasks / goals ──
    ("POST",   "/api/projects",                        "user",          "project_created",   "User created a project",             "medium"),
    ("PUT",    "/api/projects",                        "user",          "project_updated",   "User updated a project",             "medium"),
    ("PATCH",  "/api/projects",                        "user",          "project_patched",   "User patched a project",             "medium"),
    ("DELETE", "/api/projects",                        "user",          "project_deleted",   "User deleted a project",             "medium"),
    # Longer than /api/projects so a cluster write is not recorded as creating,
    # updating, or deleting a project. Handlers emit the same action with the
    # cluster's name and set activity_recorded, which skips this row.
    # Longer than POST /api/projects, so folding one project into another
    # is not recorded as creating a project.
    ("POST",   "/api/projects/merge",                  "user",          "project_merged", "User merged one project into another", "high"),
    ("POST",   "/api/projects/clusters",               "user",          "project_cluster_created", "User created a project cluster", "medium"),
    ("PUT",    "/api/projects/clusters/order",         "user",          "project_cluster_reordered", "User reordered project clusters", "low"),
    ("PUT",    "/api/projects/clusters/{slug}",        "user",          "project_cluster_updated", "User updated a project cluster", "medium"),
    ("DELETE", "/api/projects/clusters/{slug}",        "user",          "project_cluster_deleted", "User deleted a project cluster", "medium"),
    ("PUT",    "/api/projects/{slug}/cluster",         "user",          "project_cluster_assigned", "User moved a project into a cluster", "medium"),
    ("POST",   "/api/tasks",                           "user",          "task_created",      "User created a task",                "medium"),
    ("PATCH",  "/api/tasks",                           "user",          "task_updated",      "User updated a task",                "low"),
    ("PUT",    "/api/tasks/{slug}/agent",              "user",          "task_handed_over",  "User handed a task to another agent", "medium"),
    ("PUT",    "/api/tasks",                           "user",          "task_reassigned",   "User reassigned a task",             "medium"),
    ("DELETE", "/api/tasks",                           "user",          "task_deleted",      "User deleted a task",                "medium"),
    ("POST",   "/api/goals",                           "user",          "goal_created",      "User created a goal",                "medium"),
    ("PATCH",  "/api/goals",                           "user",          "goal_updated",      "User updated a goal",                "medium"),
    ("DELETE", "/api/goals",                           "user",          "goal_detached",     "User detached a goal from project",  "medium"),

    # ── Focus sessions ──
    # Coarse rows; _classify() suffix-overrides split start/pause/resume/stop.
    # The rich completion event (minutes, task) is emitted by FocusService
    # itself on finalization — that also covers server-side auto-completion,
    # which never passes through this middleware.
    ("PUT",    "/api/file-inboxes/setup",              "user",          "file_inbox_policy", "User changed file inbox rules",      "high"),
    ("POST",   "/api/focus",                           "user",          "focus_session",     "User used the focus timer",          "low"),
    ("PUT",    "/api/focus",                           "user",          "focus_goal_updated","User changed the focus daily goal",  "low"),
    ("PUT",    "/api/agent-runs/ci/learning/lessons", "user", "ci_registry_edited", "User edited a registry lesson", "medium"),
    ("PUT",    "/api/agent-runs/ci/learning",          "user",          "ci_lesson_reviewed", "User reviewed a CI prevention rule", "medium"),
    ("POST",   "/api/agent-runs/ci/learning/check",    "user",          "ci_lesson_checked", "User requested CI guidance or checked paths", "low"),
    ("PUT",    "/api/agent-runs/ci/github-app",        "user",          "github_app_connected", "User connected or refreshed a GitHub App", "medium"),
    ("DELETE", "/api/agent-runs/ci/github-app",        "user",          "github_app_disconnected", "User disconnected a GitHub App", "medium"),
    ("PUT",    "/api/agent-runs/ci/settings",          "user",          "agent_runs_ci_settings", "User changed which GitHub repositories Agent runs watches", "low"),
    ("POST",   "/api/agent-runs/{run_id}/cancel",      "user",          "agent_run_cancel_requested", "User asked a coding agent run to stop", "medium"),
    # The routes log their own richer event (run title, repo, PRs) and mark it recorded.
    ("POST",   "/api/agent-runs/ci/runs/{run_id}/pause",   "user",      "ci_run_pause",   "User paused a GitHub Actions run", "medium"),
    ("POST",   "/api/agent-runs/ci/runs/{run_id}/resume",  "user",      "ci_run_resume",  "User resumed a paused GitHub Actions run", "medium"),
    ("POST",   "/api/agent-runs/ci/runs/{run_id}/dismiss", "user",      "ci_run_dismiss", "User dismissed a paused GitHub Actions run", "medium"),
    # Machines (2026-11-13): every route below also records its own, more
    # specific event (machine name, argv, repo) and sets activity_recorded, so
    # these rows are the fallback when that event could not be written.
    ("POST",   "/api/machines/join-codes",             "user",          "machine_join_code_created", "User created a code for another computer to join as a machine", "high"),
    ("POST",   "/api/machines/nearby/join",            "user",          "machine_nearby_join_started", "User started joining a nearby computer (code shown on both)", "high"),
    ("POST",   "/api/machines/nearby/{session}/confirm", "user",        "machine_nearby_confirmed", "User confirmed the code and sent the join to a nearby computer", "high"),
    ("POST",   "/api/machines/nearby/{session}/cancel", "user",         "machine_nearby_cancelled", "User cancelled joining a nearby computer", "low"),
    ("POST",   "/api/machines/commands",               "user",          "machine_command_requested", "User ran a command on a joined machine", "high"),
    ("POST",   "/api/machines/runners/remove",         "user",          "machine_runner_remove_requested", "User removed a GitHub runner from a machine", "high"),
    ("POST",   "/api/machines/runners",                "user",          "machine_runner_install_requested", "User added a GitHub runner to a machine", "high"),
    ("POST",   "/api/machines/jobs/{job_id}/cancel",   "user",          "machine_job_cancel_requested", "User asked a machine to stop a job", "medium"),
    ("PUT",    "/api/machines/routing",                "user",          "machine_repo_routing_changed", "User switched a repository's CI between their machines and GitHub", "high"),
    ("PATCH",  "/api/machines/{machine_id}",           "user",          "machine_renamed", "User renamed a machine", "low"),
    ("DELETE", "/api/machines/{machine_id}",           "user",          "machine_removed", "User removed a machine and revoked its token", "high"),
    # This computer as a machine (machines/this_machine.py logs these itself).
    ("POST",   "/api/this-machine/offer/{pairing_id}/decide", "user",   "machine_join_decided", "User allowed or refused another computer's request to use this one", "high"),
    ("POST",   "/api/this-machine/offer",              "user",          "machine_offer_started", "User let another AgntSpace on this network join this computer", "medium"),
    ("DELETE", "/api/this-machine/offer",              "user",          "machine_offer_stopped", "User stopped offering this computer", "low"),
    ("POST",   "/api/this-machine/join-own-hub",       "user",          "machine_joined_own_hub", "User made this computer a machine of its own AgntSpace", "high"),
    ("POST",   "/api/this-machine/join",               "user",          "machine_joined_hub", "User joined this computer to another AgntSpace with a link", "high"),
    ("POST",   "/api/this-machine/leave",              "user",          "machine_left_hub", "User made this computer leave another AgntSpace", "high"),

    # ── Journal ──
    # More-specific routes go BEFORE the generic /api/journal POST so
    # longest-prefix-match wins. /note carries a richer payload (heading +
    # body, possibly with embedded images); /attach is the upload step that
    # precedes a /note write — the user is preparing content, not writing
    # the journal entry itself, so it sits at low importance.
    ("POST",   "/api/journal/note",                    "user",          "journal_note_written","User wrote a rich note",           "medium"),
    ("PUT",    "/api/journal/note",                    "user",          "journal_note_edited","User edited a rich note",           "low"),
    ("PUT",    "/api/journal/line",                    "user",          "journal_line_edited","User edited a journal entry",        "low"),
    ("DELETE", "/api/journal/line",                    "user",          "journal_line_deleted","User deleted a journal entry",      "low"),
    ("POST",   "/api/journal/attach",                  "user",          "journal_attached",  "User uploaded a journal attachment", "low"),
    ("POST",   "/api/journal",                         "user",          "journal_written",   "User wrote a journal entry",         "medium"),

    # ── Settings / integrations ──
    ("PUT",    "/api/settings/llm",                    "user",          "llm_settings",      "User changed LLM settings",          "medium"),
    ("PUT",    "/api/settings/perplexity",             "user",          "perplexity_settings","User changed Perplexity research settings","medium"),
    ("PUT",    "/api/settings/typesafe",               "user",          "typesafe_settings", "User changed the typed-decision settings (TypeSafe key, data tier or a site switch)","medium"),
    ("POST",   "/api/settings/typesafe/test",          "user",          "typesafe_key_tested","User tested the TypeSafe key",     "low"),
    # Free-model per-task routing (the handlers also emit their own richer
    # llm-category events; these keep the Rule 13 middleware-coverage symmetry).
    ("PUT",    "/api/llm/assignments",                 "user",          "model_assignment_changed","User changed per-task model assignments","medium"),
    ("PUT",    "/api/llm/routing",                     "user",          "model_routing_changed","User changed model routing knobs",     "medium"),
    ("PUT",    "/api/llm/capability-override",         "user",          "capability_override_set", "User overrode a model's capabilities",    "low"),
    ("PUT",    "/api/llm/default-chat-model",          "user",          "default_chat_model_changed","User changed the default chat model",   "medium"),

    # Research-deep plan approval gate (S3.A) — chat-originated research_topic_deep
    # calls persist a pending plan; the user explicitly approves/rejects.
    # Approve = user-act (medium); reject = user_override (the user is
    # overriding the agent's plan suggestion, low importance because
    # rejection is a routine "no thanks" rather than an emergency stop).
    ("POST",   "/api/research/plan",                   "user",          "research_plan_decided","User approved/rejected a research plan","medium"),

    # Research-deep recommended-update proposals (S3.B) — synthesis pages
    # emit one Rule 21 proposal per Recommended Vault Updates bullet.
    # Approve / reject / dismiss feed the researcher's trust posterior
    # (S4) and surface in the agent's get_relationship_context().
    # The apply route dispatches the editor agent to mutate the vault,
    # so it gets its own classification + higher importance — and is
    # listed BEFORE the generic prefix so longest-prefix-match wins.
    ("POST",   "/api/research/proposal",               "user",          "research_update_decided","User approved/rejected a research update proposal","medium"),

    # Research subscriptions (gap #7) — heartbeat-driven recurring research.
    # The cron handler dispatches research-deep on each firing, which
    # spends Perplexity tokens autonomously. user/medium so the agent
    # sees the subscription create as a major decision in
    # get_relationship_context.
    ("POST",   "/api/research/subscriptions",           "user",          "research_subscription_created","User created/updated a research subscription","medium"),
    ("DELETE", "/api/research/subscriptions",           "user_override", "research_subscription_deleted","User removed a research subscription","low"),
    ("PUT",    "/api/settings/locale",                 "user",          "locale_changed",    "User changed locale",                "low"),
    ("PUT",    "/api/settings",                        "user",          "settings_updated",  "User updated settings",              "medium"),
    ("POST",   "/api/settings/credentials",            "user",          "credentials_set",   "User set credentials",               "medium"),
    ("DELETE", "/api/settings/credentials",            "user",          "credentials_removed","User removed credentials",          "medium"),
    ("POST",   "/api/settings/ollama/pull",            "user",          "ollama_pull",       "User pulled an Ollama model",        "medium"),
    ("DELETE", "/api/settings/ollama",                 "user",          "ollama_deleted",    "User deleted an Ollama model",       "medium"),
    ("POST",   "/api/integrations",                    "user",          "integration_added", "User added an integration",          "medium"),

    # ── Channels (connect/disconnect is user-initiated) ──
    ("POST",   "/api/channels/whatsapp/connect",       "user",          "whatsapp_connect",  "User connected WhatsApp",            "medium"),
    ("POST",   "/api/channels/whatsapp/disconnect",    "user",          "whatsapp_disconnect","User disconnected WhatsApp",        "medium"),
    ("POST",   "/api/channels/whatsapp/mode",          "user",          "whatsapp_mode",     "User changed WhatsApp mode",         "medium"),
    ("POST",   "/api/channels/whatsapp_cloud/connect", "user",          "whatsapp_cloud_connect", "User connected WhatsApp Cloud",  "medium"),
    ("POST",   "/api/channels/whatsapp_cloud/disconnect", "user",       "whatsapp_cloud_disconnect", "User disconnected WhatsApp Cloud", "medium"),
    ("POST",   "/api/channels/telegram/connect",       "user",          "telegram_connect",  "User connected Telegram",            "medium"),
    ("POST",   "/api/channels/telegram/disconnect",    "user",          "telegram_disconnect","User disconnected Telegram",        "medium"),
    ("POST",   "/api/channels/discord/connect",        "user",          "discord_connect",   "User connected Discord",             "medium"),
    ("POST",   "/api/channels/discord/disconnect",     "user",          "discord_disconnect","User disconnected Discord",          "medium"),
    ("POST",   "/api/channels/slack/connect",          "user",          "slack_connect",     "User connected Slack",               "medium"),
    ("POST",   "/api/channels/slack/disconnect",       "user",          "slack_disconnect",  "User disconnected Slack",            "medium"),
    ("POST",   "/api/channels",                        "user",          "channel_connect",   "User connected a channel",           "medium"),

    # ── Email ──
    ("POST",   "/api/email/connect",                   "user",          "email_connect",     "User connected email",               "medium"),
    ("POST",   "/api/email/disconnect",                "user",          "email_disconnect",  "User disconnected email",            "medium"),

    # ── Orchestrator / subagents ──
    ("POST",   "/api/orchestrator/agents/sync/run",    "user",          "agent_sync_run",    "User ran agent sync pass",           "medium"),
    ("POST",   "/api/orchestrator/agents/sync/accept", "user",          "agent_sync_accepted","User accepted a shipped agent upgrade","medium"),
    ("POST",   "/api/orchestrator/agents/sync/keep-mine","user_override","agent_sync_kept_mine","User kept vault edit over shipped agent upgrade","medium"),
    ("POST",   "/api/orchestrator/agents",             "user",          "agent_created",     "User created a subagent",            "medium"),
    ("PUT",    "/api/orchestrator/agents",             "user",          "agent_edited",      "User edited a subagent",             "medium"),
    ("DELETE", "/api/orchestrator/agents",             "user",          "agent_deleted",     "User deleted a subagent",            "medium"),
    # ── Confirmation gate (A2, 2026-09-02) ──
    ("POST",   "/api/confirmations/tier/revert",       "user_override", "contract_tier_reverted", "User undid an Always-allow tier change", "high"),
    ("POST",   "/api/confirmations",                   "user",          "confirmation_responded", "User answered a pending confirmation", "medium"),

    # ── Skills ──
    ("POST",   "/api/skills/create",                   "user",          "skill_created",     "User created a skill",               "medium"),
    ("POST",   "/api/skills/run/{skill_name}",         "user",          "skill_ran_manually", "User ran a skill now",              "medium"),
    ("POST",   "/api/skills/import",                   "user",          "skill_imported",    "User imported a skill",              "medium"),
    ("POST",   "/api/skills/sync/run",                 "user",          "skill_sync_run",    "User ran skill sync pass",           "medium"),
    ("POST",   "/api/skills/sync/accept",              "user",          "skill_sync_accepted","User accepted a shipped skill upgrade","medium"),
    ("POST",   "/api/skills/sync/keep-mine",           "user_override", "skill_sync_kept_mine","User kept vault edit over shipped upgrade","medium"),
    ("PUT",    "/api/skills",                          "user",          "skill_edited",      "User edited a skill",                "medium"),
    ("POST",   "/api/skills/{skill_name}/notes",       "user",          "skill_note_added",  "User noted a fix for a skill",       "low"),
    ("POST",   "/api/review/comments",                 "user",          "media_review_added", "User pinned feedback to a media output", "low"),
    ("POST",   "/api/review/comments/{comment_id}/teach", "user",       "media_review_taught", "User sent media feedback to the producing skill", "medium"),
    ("DELETE", "/api/review/comments/{comment_id}",    "user_override", "media_review_deleted", "User removed pinned media feedback", "low"),
    ("DELETE", "/api/skills/{skill_name}/notes/{note_id}", "user",      "skill_note_dismissed", "User dismissed a skill note",     "low"),
    ("POST",   "/api/skill-revisions/{skill_name}",    "user",          "skill_revision_drafted", "User drafted a skill revision from its notes", "medium"),
    ("POST",   "/api/skill-revisions/{skill_name}/approve", "user",     "skill_revision_applied", "User applied a skill revision", "medium"),
    ("POST",   "/api/skill-revisions/{skill_name}/reject",  "user",     "skill_revision_rejected", "User rejected a skill revision", "medium"),
    ("POST",   "/api/connectors/discover",             "user",          "connector_discovery", "User looked for a way to connect an app", "low"),
    ("DELETE", "/api/skills",                          "user_override", "skill_deleted",     "User deleted a skill",               "medium"),

    # ── MCP ──
    ("POST",   "/api/mcp/servers/add",                 "user",          "mcp_added",         "User added an MCP server",           "medium"),
    ("POST",   "/api/mcp/servers",                     "user",          "mcp_toggled",       "User connected/disconnected an MCP server","medium"),
    ("DELETE", "/api/mcp/servers",                     "user",          "mcp_removed",       "User removed an MCP server",         "medium"),
    # Minting a token creates a new credential that can reach every tool
    # in the contract from anywhere — security-relevant (high).
    ("POST",   "/api/blueprints",                      "user",          "blueprint_instantiated", "User created an automation from a blueprint", "medium"),
    # A3 routines (2026-09-02)
    ("POST",   "/api/routines/{name}/run",            "user",          "routine_ran_manually", "User ran a routine now", "low"),
    ("POST",   "/api/routines/{name}/enable",         "user",          "routine_enabled",      "User enabled a routine", "low"),
    ("POST",   "/api/routines/{name}/disable",        "user",          "routine_disabled",     "User paused a routine", "low"),
    ("POST",   "/api/routines/drafts/{draft_id}/try", "user",          "routine_draft_tried",  "User tried a routine draft once", "low"),
    ("PUT",    "/api/routines/drafts/{draft_id}",     "user",          "routine_draft_edited", "User edited a routine draft", "low"),
    ("DELETE", "/api/routines/drafts/{draft_id}",     "user",          "routine_draft_discarded", "User discarded a routine draft", "low"),
    ("POST",   "/api/routines/create-from-draft/{draft_id}", "user",   "routine_created_from_draft", "User saved a routine draft as a routine", "medium"),
    ("PATCH",  "/api/routines/{name}",                "user",          "routine_edited",       "User edited a routine", "medium"),
    ("POST",   "/api/routines",                       "user",          "routine_created",      "User created a routine for an agent", "medium"),
    ("DELETE", "/api/routines/{name}",                "user",          "routine_deleted",      "User deleted a routine", "medium"),
    # B1 workspace shell (the route writes its own detailed high-importance row too)
    ("POST",   "/api/run-command",                    "user",          "command_requested",    "User ran a command in a project workspace", "medium"),
    ("POST",   "/api/rea/action",                     "user",          "rea_action",           "User approved a local REA action", "high"),
    # B2 agent browser (the profile manager writes its own high-importance security rows for sign-in/out)
    ("POST",   "/api/browser/read",                   "user",          "browser_read_requested", "User opened a page in the agent browser", "medium"),
    ("POST",   "/api/browser/screens",                "user",          "browser_screen_opened", "User opened a new agent browser screen", "low"),
    ("POST",   "/api/browser/screens/{id}/take-over", "user",          "browser_take_over_requested", "User took over an agent browser screen", "medium"),
    ("POST",   "/api/browser/screens/{id}/resume",    "user",          "browser_resume_requested", "User handed an agent browser screen back", "medium"),
    ("POST",   "/api/browser/screens/{id}/stop",      "user",          "browser_screen_stopped_by_user", "User stopped an agent browser screen", "low"),
    ("POST",   "/api/browser/sites/sign-in",          "user",          "browser_sign_in_requested", "User opened a sign-in window for the agent browser", "high"),
    ("PUT",    "/api/browser/sites/{host}/policy",    "user_override", "browser_site_policy_set", "User changed a site's browser policy (vision / agents / allow)", "medium"),
    ("DELETE", "/api/browser/sites/sign-in/{sign_in_id}", "user",      "browser_sign_in_cancel_requested", "User cancelled a sign-in window for the agent browser", "medium"),
    ("DELETE", "/api/browser/sites/{host}",           "user",          "browser_sign_out_requested", "User signed out of a site in the agent browser", "high"),
    ("POST",   "/api/browser/install",                "user",          "browser_install_requested", "User started the Chromium install", "medium"),
    ("POST",   "/api/browser/record/{recording_id}/stop", "user",      "browser_recording_stopped", "User stopped a browser recording; its steps became a routine draft", "medium"),
    ("POST",   "/api/browser/record",                 "user",          "browser_recording_started", "User started recording a browser task for an agent routine", "high"),
    ("DELETE", "/api/browser/record/{recording_id}",  "user",          "browser_recording_cancelled", "User cancelled a browser recording; nothing kept", "low"),
    ("POST",   "/api/browser/act",                    "user",          "browser_act_requested", "User acted on a page in the agent browser", "medium"),
    ("POST",   "/api/browser/submit/preview",         "user",          "browser_submit_previewed", "User previewed a web form the agent browser would send", "low"),
    ("POST",   "/api/browser/submit",                 "user",          "browser_submit_requested", "User sent a web form from the agent browser", "high"),
    ("POST",   "/api/browser/handoffs/{handoff_id}/done",     "user",          "browser_handoff_done", "User finished a browser step handed to them and gave the screen back", "medium"),
    ("POST",   "/api/browser/handoffs/{handoff_id}/cancel",   "user",          "browser_handoff_cancel_requested", "User cancelled a browser step handed to them", "medium"),
    ("POST",   "/api/mcp/elicitations",                "user",          "mcp_elicitation_answered", "User answered an MCP mid-call request", "high"),
    ("POST",   "/api/mcp/tokens",                      "user",          "mcp_token_minted",  "User minted an MCP bearer token",    "high"),
    # Remote access (2026-09-07). The handlers ALSO emit security events with the
    # ids and peer; these rows are the Rule-13 classification of the user action.
    ("POST",   "/api/access/tokens",                   "user",          "access_token_minted", "User minted an access token for remote use", "high"),
    ("DELETE", "/api/access/tokens/{token_id}",        "user",          "access_token_revoked", "User revoked an access token (its sessions ended)", "high"),
    ("DELETE", "/api/access/sessions/{session_id}",    "user",          "remote_session_ended", "User ended a remote session", "medium"),
    ("POST",   "/api/access/login",                    "user",          "remote_login",      "A remote sign-in opened a session with an access token", "medium"),
    ("POST",   "/api/access/logout",                   "user",          "remote_logout",     "A remote session was ended by its user", "low"),
    ("PUT",    "/api/access/tls",                      "user",          "tls_names_changed", "User changed the names this AgntSpace serves HTTPS under (certificate re-issued)", "high"),
    ("POST",   "/api/access/pairings",                 "user",          "device_pairing_created", "User created a device pairing code", "medium"),
    ("DELETE", "/api/access/pairings/{pairing_id}",    "user",          "device_pairing_cancelled", "User cancelled a device pairing code", "low"),
    ("POST",   "/api/access/pair",                     "user",          "device_paired",     "A device was paired to this AgntSpace with a pairing code", "high"),
    ("POST",   "/api/access/desktop-account",          "user",          "desktop_account_event", "The desktop app reported an agntspace.com account sign-in or sign-out", "high"),
    ("POST",   "/api/node/listen",                     "user",          "node_listen_enabled", "User made this AgntSpace listen on the network from its next start (a node for other devices)", "high"),
    ("POST",   "/api/node/import",                     "user",          "vault_import_staged", "A vault from another machine was staged on this node (applied at the next start)", "high"),
    ("POST",   "/api/node/restart",                    "user",          "server_restart_requested", "User restarted AgntSpace from the app (every process; a staged vault import is applied between boots)", "high"),
    ("POST",   "/api/node/move/inspect",               "user",          "vault_move_inspected", "User paired with a node to move the vault there and inspected its vault", "medium"),
    ("POST",   "/api/node/move/rollback",              "user",          "vault_move_rolled_back", "User rolled back the vault move; this AgntSpace owns its vault again at the next start", "high"),
    ("POST",   "/api/node/move",                       "user",          "vault_move_started", "User started moving the vault to a node", "high"),
    # Revocation shuts off a live credential — user_override (they are
    # overriding a prior decision to trust this token), high importance.
    ("DELETE", "/api/mcp/tokens",                      "user_override", "mcp_token_revoked", "User revoked an MCP bearer token",   "high"),

    # ── Graph / memory health ──
    ("POST",   "/api/graph/build",                     "user",          "graph_rebuilt",     "User forced a full graph rebuild",   "medium"),
    ("POST",   "/api/graph/refresh",                   "user",          "graph_refreshed",   "User refreshed the knowledge graph", "low"),
    ("POST",   "/api/graph/triples",                   "user",          "triple_edited",     "User edited a triple",               "medium"),
    ("POST",   "/api/graph/decay",                     "user",          "graph_decay_run",   "User ran graph decay",               "low"),
    ("POST",   "/api/memory/health/repair",            "user",          "memory_repaired",   "User ran memory auto-repair",        "medium"),

    # ── Sync / vault location ──
    ("POST",   "/api/sync",                            "user",          "sync_configured",   "User changed vault sync",            "high"),

    # ── Plugins ──
    ("POST",   "/api/plugins",                         "user",          "plugin_toggled",    "User enabled/disabled a plugin",     "medium"),

    # ── Budget ──
    ("PUT",    "/api/costs/budget",                    "user",          "budget_changed",    "User updated cost budget",           "low"),
    ("PUT",    "/api/costs/inference-budget-policy",   "user",          "inference_budget_policy_changed", "User updated scoped inference budgets", "low"),
    ("POST",   "/api/costs/skills/review",             "user",          "skill_retirement_reviewed", "User reviewed unused skills for retirement", "medium"),

    # ── Search ──
    ("POST",   "/api/search/reindex",                  "user",          "search_reindexed",  "User triggered search reindex",      "low"),

    # ── Domains ──
    ("PUT",    "/api/domains",                         "user",          "domain_edited",     "User edited a domain module",        "medium"),

    # ── Canvas ──
    ("POST",   "/api/canvas",                          "user",          "canvas_action",     "User took a canvas action",          "low"),
    ("DELETE", "/api/canvas",                          "user",          "canvas_cleared",    "User cleared canvas items",          "low"),

    # ── Video generation ──
    ("POST",   "/api/video",                           "user",          "video_render_queued","User queued a video render",        "medium"),
    ("DELETE", "/api/video/jobs",                      "user_override", "video_render_cancelled","User cancelled a video render",   "medium"),

    # ── Video editor (VID1-01) ── import + camera box record their own rows
    # (with file, size and the corrected box), so these are the rest.
    ("POST",   "/api/video/projects",                  "user",          "video_edit_created",    "User created a video edit project",        "medium"),
    ("PATCH",  "/api/video/projects/{pid}",            "user",          "video_edit_renamed",    "User renamed a video edit project",        "medium"),
    ("DELETE", "/api/video/projects/{pid}",            "user",          "video_edit_deleted",    "User deleted a video edit project (recordings moved to the trash)", "high"),
    ("PUT",    "/api/video/projects/{pid}/sources/{role}", "user",      "video_source_imported", "User imported a recording",                "medium"),
    ("POST",   "/api/video/projects/{pid}/ingest",     "user",          "video_ingest_started",  "User started preparing a recording",       "medium"),
    ("POST",   "/api/video/projects/{pid}/jobs/{job_id}/cancel", "user_override", "video_ingest_cancel_requested", "User stopped preparing a recording", "medium"),
    ("PUT",    "/api/video/projects/{pid}/camera-box", "user_override", "video_camera_box_set",  "User marked the camera box",               "medium"),
    ("PUT",    "/api/video/projects/{pid}/sync-offset", "user_override", "video_sync_offset_set", "User nudged the screen/camera sync offset", "medium"),
    # VID1-02 — the cut. The edit handlers record their own event (a
    # correction of a suggested cut is user_override, Rule 27); these rows
    # classify the routes for the agent's world model.
    ("POST",   "/api/video/projects/{pid}/edit/ops",   "user",          "video_edit_changed",    "User changed the edit of a recording",     "medium"),
    ("POST",   "/api/video/projects/{pid}/edit/undo",  "user",          "video_edit_undone",     "User undid an edit",                       "medium"),
    ("POST",   "/api/video/projects/{pid}/edit/redo",  "user",          "video_edit_redone",     "User redid an edit",                       "medium"),
    ("POST",   "/api/video/projects/{pid}/cut-draft",  "user",          "video_cut_draft_requested", "User asked for a new first cut",       "medium"),
    ("POST",   "/api/video/projects/{pid}/visuals-draft", "user",       "video_visuals_draft_requested", "User asked for suggested visuals", "medium"),
    ("PUT",    "/api/video/brand-kit",                 "user",          "video_brand_kit_set",   "User changed the brand kit of their videos", "medium"),
    ("POST",   "/api/video/projects/{pid}/privacy-review", "user",      "video_privacy_review_requested", "User started the privacy review of a recording", "medium"),
    ("POST",   "/api/video/projects/{pid}/privacy-review/findings/{fid}/decide", "user", "video_privacy_decided", "User decided on a privacy finding in a recording", "medium"),
    ("POST",   "/api/video/projects/{pid}/quality",    "user",          "video_quality_check_requested", "User asked for a quality check of a video draft", "medium"),
    ("POST",   "/api/video/projects/{pid}/quality/findings/{fid}/dismiss", "user_override", "video_quality_finding_dismissed", "User dismissed a quality-gate finding", "medium"),
    ("POST",   "/api/video/projects/{pid}/quality/findings/{fid}/restore", "user", "video_quality_finding_restored", "User restored a quality-gate finding", "medium"),
    ("POST",   "/api/video/projects/{pid}/edit/restore-revision", "user", "video_edit_version_restored", "User went back to an earlier version of a video edit", "medium"),
    ("POST",   "/api/video/projects/{pid}/review/comments", "user",     "video_review_commented", "User pinned a comment on a video edit",    "medium"),
    ("PATCH",  "/api/video/projects/{pid}/review/comments/{cid}", "user", "video_review_comment_changed", "User changed a comment on a video edit", "medium"),
    ("DELETE", "/api/video/projects/{pid}/review/comments/{cid}", "user", "video_review_comment_deleted", "User deleted a comment on a video edit", "low"),
    ("POST",   "/api/video/projects/{pid}/review/send", "user",         "video_review_sent",     "User sent comments to the video editor",   "medium"),
    ("POST",   "/api/video/projects/{pid}/review/comments/{cid}/teach", "user", "video_review_taught", "User taught a lesson from a video comment to a skill", "medium"),
    ("POST",   "/api/video/projects/{pid}/generate",   "user",          "video_media_generated", "User generated an image for a video", "high"),
    ("POST",   "/api/video/projects/{pid}/narrate",    "user",          "video_narrate_requested", "User asked for a video without a camera from the script", "medium"),
    ("POST",   "/api/video/projects/{pid}/script-draft", "user",        "video_script_draft_requested", "User asked for a script draft", "medium"),
    ("PUT",    "/api/video/projects/{pid}/script",     "user",          "video_script_saved",    "User edited a video script", "medium"),
    ("POST",   "/api/video/projects/{pid}/style-study", "user",         "video_style_study_requested", "User asked for a style study of a video", "medium"),
    ("POST",   "/api/video/golden",                    "user",          "video_golden_added",    "User added a video project to the golden set", "medium"),
    ("DELETE", "/api/video/golden/{bid}",              "user",          "video_golden_removed",  "User removed a video project from the golden set", "low"),
    ("POST",   "/api/video/golden/{bid}/compare",      "user",          "video_golden_compared", "User started a blind golden comparison", "low"),
    ("POST",   "/api/video/golden/comparisons/{cid}/decide", "user",    "video_golden_decided",  "User picked in a blind golden comparison", "medium"),
    ("DELETE", "/api/video/approved-work/{aid}",       "user_override", "video_approved_forgotten", "User forgot a saved video example",  "low"),
    ("DELETE", "/api/video/style-rules/{rule_id}",     "user_override", "video_style_rule_removed", "User removed a video style rule",    "medium"),
    ("POST",   "/api/video/projects/{pid}/assets",     "user",          "video_asset_added",     "User added an image to a video project",   "medium"),
    ("POST",   "/api/video/projects/{pid}/assets/from-vault", "user",   "video_asset_added",     "User added a knowledge-base image to a video project", "medium"),
    ("PATCH",  "/api/video/projects/{pid}/assets/{aid}", "user",        "video_asset_terms_set", "User changed the terms of an image in a video project", "medium"),
    ("DELETE", "/api/video/projects/{pid}/assets/{aid}", "user",        "video_asset_removed",   "User removed an image from a video project", "low"),
    ("POST",   "/api/video/renders/{pid}",             "user",          "video_render_started",  "User started rendering an edited video",   "medium"),
    ("DELETE", "/api/video/renders/{pid}/{rid}",       "user",          "video_render_deleted",  "User deleted a rendered video (moved to the trash)", "medium"),
    ("POST",   "/api/video/ffmpeg/recheck",            "user",          "ffmpeg_rechecked",      "User asked AgntSpace to check FFmpeg again", "low"),

    # ── Media transcription ──
    ("POST",   "/api/media/transcribe",                "user",          "media_transcribe_queued","User queued a video/audio URL for transcription", "medium"),
    ("POST",   "/api/media/jobs/clear-finished",       "user",          "media_jobs_cleared",    "User cleared finished media transcription jobs",  "low"),
    ("DELETE", "/api/media/jobs/{job_id}",             "user_override", "media_job_deleted",     "User deleted a media transcription job",          "low"),
    ("POST",   "/api/media/jobs/{job_id}/transcript/archive", "user_override", "media_transcript_archived", "User archived a media transcript",   "medium"),
    ("POST",   "/api/media/jobs/{job_id}/derive",      "user",          "media_derive_queued",   "User requested a transcript derivative (summary/quotes)", "medium"),
    ("POST",   "/api/media/mentions/backfill",         "user",          "media_mentions_backfill_queued", "User queued Mentions for existing transcripts", "medium"),
    ("POST",   "/api/media/name-corrections",          "user_override", "media_name_corrected",  "User corrected a name in transcript Mentions", "medium"),
    ("DELETE", "/api/media/name-corrections/{heard}",  "user",          "media_name_correction_removed", "User removed a transcript name correction", "low"),

    # ── Web clipper (Stage E4 — v3.5) ──
    ("POST",   "/api/clip",                            "user",          "web_clipped",       "User clipped a web page to inbox",   "low"),

    # ── Outlook add-in ──
    # Same shape as the web clipper one line up: an external client the user
    # drives by hand, writing into the vault inbox. The route ALSO logs its own
    # event carrying the sender + attachment counts, which this generic entry
    # cannot know; both fire, matching the clipper's established pattern.
    ("POST",   "/api/email-clip",                      "user",          "email_clipped",     "User saved an email from Outlook",   "low"),

    # NOTE: ``/api/wiki/article/{slug}/ai-action`` (Stage E2 — v3.5) is
    # classified via the ``suffix_overrides`` dict below, NOT here, so
    # the generic /api/wiki/article prefix above doesn't shadow it.

    # ── Finance subsystem (Phase 1) ──
    # Approve / reject are the user's decisions on agent-drafted transactions.
    # Update / delete on a verified row is correction of a prior approval and
    # tagged user_override accordingly. Ingest + upload are user-triggered
    # extraction runs; merchant upserts are routine bookkeeping.
    ("POST",   "/api/finance/transactions/{txn_id}/approve","user",       "transaction_approved","User approved a draft transaction", "medium"),
    ("POST",   "/api/finance/transactions/{txn_id}/reject", "user_override","transaction_rejected","User rejected a draft transaction","medium"),
    # Category management (2026-07-20, parallel session f015369f) —
    # classified here during the same-day push (the routes landed without
    # Rule-13 rows; flagged by the classification guard at push time).
    # Create/rename/delete reshape the categorization vocabulary the
    # suggestion engine runs on; skip-list edits change what ingest skips.
    ("POST",   "/api/finance/categories",                  "user",        "finance_category_changed","User created or modified an expense category","medium"),
    # Investor (Rule 13 — the agent must know what the user did by hand).
    # Recording a trade is a decision the agent should be able to reason about
    # later: "you added to NVDA in March" is context for every subsequent answer.
    ("POST",   "/api/investor/transactions",               "user",        "investor_txn_recorded", "User recorded an investment transaction", "medium"),
    ("DELETE", "/api/investor/transactions",               "user_override","investor_txn_deleted", "User deleted an investment transaction", "medium"),
    ("POST",   "/api/investor/prices",                     "user",        "investor_mark_recorded","User recorded a manual price mark",       "low"),
    ("POST",   "/api/investor/fx-rates",                   "user",        "investor_fx_recorded",  "User recorded an FX rate",                "low"),
    ("POST",   "/api/finance/fx-total",                    "user",        "finance_fx_total",       "User converted a finance total", "low"),
    ("POST",   "/api/investor/accounts",                   "user",        "investor_account_added","User created or updated an investment account","medium"),
    ("POST",   "/api/investor/instruments",                "user",        "investor_instrument_added","User added an instrument to the security master","low"),
    # An ATTENTION signal rather than a change to the book: the page renders
    # from cache and never fetches, so reaching this route means the user
    # deliberately asked for fresh fundamentals on one instrument (and spent
    # metered quota to get them). "You pulled fresh numbers on AMD twice this
    # week" is context the agent should have. Low importance because nothing
    # the user OWNS changed — the record is untouched, only what they looked at.
    # A 4-segment literal path, so it outranks the /instruments row above it
    # under the segment-wise matcher rather than depending on ordering.
    ("POST",   "/api/investor/research/refresh",           "user",        "investor_research_refreshed","User refreshed live fundamentals for an instrument","low"),
    # The journal is the highest-value thing the user writes here: "you
    # bought Volvo because you thought the cycle had bottomed" is context
    # for every later conversation about that holding.
    ("POST",   "/api/investor/theses",                     "user",        "investor_thesis_written","User wrote or updated an investment thesis","medium"),
    # The draft/accept pair is deliberately TWO events, because the route pair
    # is deliberately two actions: `/thesis/draft` persists nothing (a draft
    # that saved itself would be the product putting words in the user's mouth
    # and quoting them back as their own reasoning later), and `/thesis/accept`
    # is the moment those words become theirs.
    #
    # Drafting is classified even though it writes nothing: it is an ATTENTION
    # signal that also spends — it reaches the LLM and may reach a metered
    # market-data provider. "You asked for a thesis on AMD and did not accept
    # it" is exactly the kind of thing the agent should be able to notice.
    ("POST",   "/api/investor/thesis/draft",               "user",        "investor_thesis_drafted","User asked for a drafted investment thesis","low"),
    # Its OWN action rather than a reuse of investor_thesis_written: the whole
    # point of this route is recording WHO authored the reasoning, so
    # "accepted a draft" and "wrote it by hand" must not collapse into one
    # event the agent cannot tell apart months later.
    ("POST",   "/api/investor/thesis/accept",              "user",        "investor_thesis_accepted","User accepted a drafted investment thesis","medium"),
    # Clearing the seeded example book is the moment the vault becomes
    # the user's OWN record, which is worth knowing: every later answer
    # about the portfolio is about their data from here on.
    ("DELETE", "/api/investor/demo",                       "user",        "investor_demo_removed","User removed the seeded example portfolio","medium"),
    # The agent must know these rows are examples again, or it will discuss
    # them as though the user actually holds them.
    ("POST",   "/api/investor/demo",                       "user",        "investor_demo_restored","User restored the seeded example portfolio","medium"),
    # Phase 2. A refresh CHANGES the numbers every later answer is built on, so
    # the agent needs to know a run happened and when — "your total moved
    # because prices refreshed, not because you traded" is only sayable if this
    # event exists. The probe is a liveness check that stores nothing, hence low.
    ("POST",   "/api/investor/market/refresh",             "user",        "investor_market_refreshed","User refreshed market data from the connected providers","medium"),
    ("POST",   "/api/investor/market/probe",               "user",        "investor_market_probed", "User probed the market-data providers",   "low"),
    # Connecting a data source changes where the portfolio's numbers COME FROM,
    # which the agent needs in its world model: "your prices are live now" is
    # only sayable if this event exists. The key itself is never in the event.
    ("POST",   "/api/investor/market/providers",           "user",        "investor_market_provider_configured", "User connected or changed a market-data provider", "medium"),
    # Handing the agent a standing instruction to fetch on a timer is a
    # relationship change, not a preference — it is exactly the class of
    # standing rule Rule 13 wants visible in the world model.
    ("POST",   "/api/investor/market/schedule",            "user",        "investor_market_schedule_changed", "User turned the unattended market refresh on or off", "medium"),
    ("PUT",    "/api/finance/categories/skip-list",        "user",        "finance_skip_list_changed","User edited the category skip-list","medium"),
    # skip-list row sits BEFORE the {slug} rows so longest-prefix wins.
    ("PUT",    "/api/finance/categories/{slug}",           "user",        "finance_category_renamed","User renamed an expense category (ledger retagged)","medium"),
    ("DELETE", "/api/finance/categories/{slug}",           "user_override","finance_category_deleted","User deleted an expense category (ledger retagged)","medium"),
    # NOTE: Phase-2 routes are placed BEFORE the generic /api/finance/transactions
    # row so longest-prefix-match wins. /suggest is user-initiated (UI button)
    # and should be visible to the agent so it knows the user manually
    # re-ran the suggestion engine — distinct from auto-fire after ingest.
    ("POST",   "/api/finance/transactions/{txn_id}/suggest", "user",       "suggestion_requested","User re-triggered category + project suggestions","low"),
    # User asked the model to re-read an existing draft's receipt in place
    # (e.g. to recover a misread discount row). Medium because it mutates the
    # draft's line items + totals. Placed BEFORE the generic
    # /api/finance/transactions rows so longest-prefix-match wins.
    ("POST",   "/api/finance/transactions/{txn_id}/reextract","user",       "receipt_reextracted","User re-extracted a draft receipt","medium"),
    ("POST",   "/api/finance/transactions/{txn_id}/split", "user",          "receipt_split",     "User split a multi-receipt photo into separate drafts","medium"),
    ("POST",   "/api/finance/transactions/{txn_id}/unsplit","user",         "receipt_unsplit",   "User undid a multi-receipt split (merged draft restored)","medium"),
    # In-place discount-sign repair (no image re-read). Placed BEFORE the
    # generic /api/finance/transactions rows so longest-prefix-match wins.
    ("POST",   "/api/finance/transactions/{txn_id}/repair-discounts","user", "receipt_discounts_repaired","User repaired a draft's misread discount","medium"),
    # Settlement state — did the money actually move (2026-07-28). A different
    # axis from approve/reject: those say the RECORD is trustworthy, this says
    # the OBLIGATION is settled. The agent must see it, because it changes what
    # "outstanding" means the next time it is asked. Placed BEFORE the generic
    # /api/finance/transactions rows so longest-prefix-match wins.
    ("POST",   "/api/finance/transactions/{txn_id}/payment","user",        "payment_status_set","User recorded whether a transaction is paid","medium"),
    # A transaction the user TYPED, with no receipt behind it (cash handed to a
    # person). The agent has no other way to learn this spend happened — there
    # is no ingest event, no document, no watcher hit. Without this row the
    # agent's picture of the ledger silently omits every paperless payment.
    # The user CLOSING the merchant question rather than answering it: "this
    # one never had a seller written down anywhere". A decided blank, not an
    # untouched one. The agent must see it, because it is the difference
    # between a gap it should keep raising and one the user has ruled on —
    # exactly what makes 518 permanently-blank rows stop reading as unfinished
    # work. Placed BEFORE the generic /api/finance/transactions rows.
    ("POST",   "/api/finance/transactions/no-merchant",     "user",        "merchant_marked_absent","User settled that a transaction has no merchant to record","medium"),
    # One merchant decision applied to a whole group of identically-described
    # rows. `user_override` rather than `user`: the rows already carried a
    # merchant value (the import's placeholder) and the user is REPLACING the
    # engine's answer, which is the correction signal Rule 27 learns from —
    # distinct from filling a blank the engine never attempted.
    ("POST",   "/api/finance/transactions/assign-merchant", "user_override","merchant_bulk_assigned","User assigned one merchant to a group of transactions","medium"),
    # Attributing INDIVIDUAL lines, not whole receipts. `user_override` because
    # the sweep's whole purpose is replacing what the engine did or did not
    # decide — the per-item split between a fill and a correction is stamped on
    # the ROW by the ledger, which is where the learner reads it; this event is
    # the agent's view that a bulk attribution pass happened at all.
    ("POST",   "/api/finance/line-items/assign-project",   "user_override","line_items_attributed","User attributed a batch of line items to a project","medium"),
    ("POST",   "/api/finance/transactions",                "user",        "manual_transaction_created","User recorded a transaction by hand (no receipt)","medium"),
    # The user answering a question the AGENT asked ("there's a pen line through
    # this row — what did you mean?"). The agent must see the answer: it raised
    # the question, the reply is authoritative over its own reading of the
    # image, and the chosen option mutates the draft's line item. Placed BEFORE
    # the generic /api/finance/transactions rows so longest-prefix-match wins.
    ("POST",   "/api/finance/transactions/{txn_id}/annotations/{item_id}/resolve","user","annotation_resolved","User said what a hand-made mark on a receipt row means","medium"),
    # Hand-correct a draft's CORE fields (merchant/date/total/items) — the
    # catch-all for any extraction failure. Placed BEFORE the generic
    # /api/finance/transactions rows so longest-prefix-match wins.
    ("PATCH",  "/api/finance/transactions/{txn_id}/draft",   "user",       "receipt_draft_corrected","User corrected a draft's extracted fields","medium"),
    # Reopen flips a verified row back to draft. user_override because the
    # user is reversing a previous approval — agent should know.
    ("POST",   "/api/finance/transactions/{txn_id}/reopen",  "user_override","transaction_reopened","User reopened a verified transaction","medium"),
    # Move ONE row to a different merchant. user_override because the agent (or
    # the extractor) picked the merchant and the user is overruling that
    # specific call — distinct from `merchants_merged`, which says two RECORDS
    # were one shop. Placed BEFORE the generic /api/finance/transactions rows
    # so longest-prefix-match wins.
    ("PUT",    "/api/finance/transactions/{txn_id}/merchant","user_override","transaction_merchant_reassigned","User moved a transaction to a different merchant","medium"),
    ("PUT",    "/api/finance/transactions",                 "user_override","transaction_updated","User updated a transaction",       "medium"),
    ("DELETE", "/api/finance/transactions",                 "user_override","transaction_deleted","User archived a transaction",      "medium"),
    # Duplicate audit (2026-09-01). Resolve/suppress correct what the system
    # committed, so they are user_override; batch is high — it archives many
    # rows in one act and the agent should notice.
    ("POST",   "/api/finance/duplicates/resolve-batch",     "user_override","duplicate_batch_resolved","User batch-resolved every confirmed duplicate-transaction group","high"),
    ("POST",   "/api/finance/duplicates/{group_id}/resolve","user_override","duplicate_group_resolved","User resolved a duplicate-transaction group (kept one, archived the rest)","medium"),
    ("POST",   "/api/finance/duplicates/{group_id}/suppress","user_override","duplicate_group_suppressed","User marked a flagged transaction group as not a duplicate","medium"),
    ("POST",   "/api/finance/duplicates/{group_id}/read-images","user","duplicate_group_images_read","User asked for the receipt images in a duplicate group to be compared","low"),
    ("DELETE", "/api/finance/duplicates/{group_id}/suppress","user_override","duplicate_suppression_removed","User reopened a group previously marked not a duplicate","low"),
    ("POST",   "/api/finance/ingest/upload",                "user",       "receipt_uploaded",  "User uploaded a receipt",            "medium"),
    ("POST",   "/api/finance/ingest",                       "user",       "receipt_ingested",  "User triggered receipt ingest",      "medium"),
    # Live admin recovery for orphan drafts (markdown on disk but no
    # ledger row). Boot pass already runs this on every restart; this
    # endpoint exists for the case where the user wants to recover NOW
    # without restarting. Closes the 2026-04-29 gap where SQLite lock
    # contention silently produced 8 orphans and the only fix was a
    # restart. Medium importance — surfaces in toaster + dashboard.
    ("POST",   "/api/finance/reconcile",                    "user",       "finance_reconciled","User triggered finance pending reconcile","medium"),
    # Quarantine surface: restoring a quarantined receipt back into the ingest
    # inbox / deleting it for good are deliberate user recovery actions.
    ("POST",   "/api/finance/quarantine",                   "user",       "receipt_unquarantined","User restored a quarantined receipt","medium"),
    ("DELETE", "/api/finance/quarantine",                   "user_override","receipt_quarantine_deleted","User deleted a quarantined receipt","medium"),
    # One-shot VAT backfill over the verified ledger (idempotent admin action).
    ("POST",   "/api/finance/backfill-vat",                 "user",       "vat_backfilled",    "User triggered a VAT backfill",      "medium"),
    # Correcting a merchant's NAME / tax id is retroactive — it re-labels every
    # historical row — so it is user_override at medium, not the "low" of a
    # routine upsert. Placed BEFORE the generic PUT /api/finance/merchants row
    # so longest-prefix-match wins.
    ("PUT",    "/api/finance/merchants/{merchant_slug}/identity","user_override","merchant_identity_corrected","User corrected a merchant's name or tax id","medium"),
    ("PUT",    "/api/finance/merchants",                    "user",       "merchant_upserted", "User updated a merchant",            "low"),
    # Budget CRUD (Phase 2). Specific reconsume row goes BEFORE the generic
    # /budgets row so longest-prefix-match wins.
    ("POST",   "/api/finance/budgets/{budget_id}/reconsume","user",       "budget_reconsumed", "User triggered a budget reconsume",  "medium"),
    ("POST",   "/api/finance/budgets",                      "user",       "budget_created",    "User created a budget",              "medium"),
    ("PUT",    "/api/finance/budgets",                      "user",       "budget_updated",    "User updated a budget",              "medium"),
    ("DELETE", "/api/finance/budgets",                      "user_override","budget_deleted",  "User deleted a budget",              "medium"),
    # Reports (Phase 2 follow-up — list/get/generate/delete period reports).
    ("POST",   "/api/finance/reports",                      "user",       "finance_report_generated","User generated a finance period report","medium"),
    ("DELETE", "/api/finance/reports",                      "user_override","finance_report_deleted",  "User deleted a finance report",     "medium"),
    # Phase 3 — apply merchant defaults to historical transactions ("custom rule"
    # workflow: set default category/project on the merchant + retroactively tag
    # every existing txn with that merchant). Bulk reattribution is a high-trust
    # action so we surface it at medium importance.
    # Merchant de-duplication (2026-08-05). BOTH rows go BEFORE the generic
    # POST/DELETE /api/finance/merchants prefixes so longest-prefix-match wins
    # — otherwise a merge is filed as "applied merchant defaults", which is a
    # different action on a different scale. A merge moves every transaction
    # of one merchant onto another, so the agent must see it as its own event:
    # spend history the agent already reasoned about has just been re-attributed.
    ("POST",   "/api/finance/merchants/merge",              "user_override","merchants_merged", "User merged two merchants",          "medium"),
    ("POST",   "/api/finance/merchants",                    "user",       "merchant_defaults_applied","User applied merchant defaults to history","medium"),
    ("DELETE", "/api/finance/merchants",                    "user_override","merchant_deleted", "User deleted an unused merchant",    "low"),
    # Merchant-suggestion approval — reattribute placeholder-merchant txns to a
    # real merchant inferred from the user's history. Listed BEFORE the generic
    # /api/finance/merchant prefix-less rows; the path is distinct so no shadow.
    ("POST",   "/api/finance/merchant-suggestions/apply",   "user",       "merchant_suggestions_applied","User approved merchant suggestions","medium"),

    # ── Career ──
    # GET routes are read-only and exempt from classification. The six-file
    # facts editor (PUT /api/career/facts/{category}) was retired 2026-08-16 —
    # facts are per-item files (the /items rows below).
    # Phase 2 — listing lifecycle. PATCH /listings/{slug}/status is the pipeline
    # transition signal (saved → applied → ... → offer/rejected/withdrawn); it
    # MUST be classified BEFORE the generic PATCH /listings prefix below so the
    # suffix-override resolves correctly (longer prefix wins per _classify).
    # 2026-08-16 — the three new listing verbs. Segment-wise matching (Rule-13
    # note, 2026-08-05) scores these literal rows above the generic
    # /listings prefix; the {slug} placeholder spans exactly one segment.
    ("POST",   "/api/career/listings/scrape",               "user",       "career_listing_scraped_from_link","User imported a job listing 1:1 from a link","medium"),
    ("POST",   "/api/career/listings/screen",               "user",       "career_listings_screened","User asked the career coach to screen listings","medium"),
    ("POST",   "/api/career/listings/{slug}/screen",        "user",       "career_listing_screened","User asked the career coach to screen a listing","medium"),
    ("POST",   "/api/career/listings/{slug}/refetch",       "user",       "career_listing_refetched","User re-fetched a listing's job description from its link","medium"),
    ("PATCH",  "/api/career/listings/{slug}/screen-verdict","user_override","career_screen_verdict_overridden","User overrode the career coach's screening verdict","medium"),
    ("POST",   "/api/cron/jobs/{name}/run",               "user",       "cron_job_ran_manually","User manually ran a scheduled job","low"),
    ("POST",   "/api/career/listings/{slug}/notes",         "user",       "career_note_added","User added a note to a career listing","low"),
    ("DELETE", "/api/career/listings/{slug}/notes",         "user",       "career_note_deleted","User removed a note from a career listing","low"),
    ("PATCH",  "/api/career/listings",                      "user",       "career_listing_updated","User patched a career listing","low"),
    ("POST",   "/api/career/listings",                      "user",       "career_listing_created","User created a career listing","medium"),
    ("DELETE", "/api/career/listings",                      "user_override","career_listing_deleted","User deleted a career listing","medium"),
    # Phase 3 Slice B — applications (a folder, NOT a status flip on listing).
    # Generic catch-all rows; the suffix-override block below adds a
    # distinct action_name for /status pattern transitions.
    ("POST",   "/api/career/applications",                  "user",       "career_application_created","User created a career application","medium"),
    ("PATCH",  "/api/career/applications",                  "user",       "career_application_updated","User patched a career application","low"),
    ("DELETE", "/api/career/applications",                  "user_override","career_application_deleted","User deleted a career application","medium"),
    # Phase 4 — Item-based career data (modular rebuild). New CRUD surface
    # alongside the legacy facts model. Each row gets a distinct action_name
    # so /decisions + /activity timelines stay legible.
    ("POST",   "/api/career/items/migrate-from-facts",      "user",         "career_legacy_facts_migrated","User imported legacy career facts into items","medium"),
    ("POST",   "/api/career/items",                         "user",         "career_item_created","User created a career item","medium"),
    ("PATCH",  "/api/career/items",                         "user",         "career_item_updated","User updated a career item","low"),
    ("DELETE", "/api/career/items",                         "user_override","career_item_deleted","User deleted a career item","medium"),
    ("POST",   "/api/career/categories",                    "user",         "career_category_registered","User registered a career category","medium"),
    ("DELETE", "/api/career/categories",                    "user_override","career_category_unregistered","User unregistered a career category","medium"),
    ("PUT",    "/api/career/applications",                  "user",         "career_application_items_selected","User updated career application item selection","low"),
    # Phase 4 — Privacy forget-all. Destructive + irreversible; user_override.
    # The route returns dry-run inventory when confirm=False — middleware
    # cannot tell which mode fired from the URL alone, so classify both
    # paths at HIGH importance. The activity logger inside the service
    # only emits the canonical ``career_forget_all`` event when confirm=True,
    # so dry-run requests log this middleware row but do NOT produce a
    # destructive trail. Safe + honest.
    ("POST",   "/api/career/forget-all",                    "user_override","career_forget_all_requested","User requested career forget-all","high"),

    # ── Collections (Phase 1 — user-defined databases with typed properties,
    # 2026-06-11). Item-level routes share the /api/collections prefix; the
    # suffix-override block in _classify() (see "/items" handling) runs
    # BEFORE these rows and gives item mutations distinct action_names.
    # People v3 (2026-08-27) — the person-aware card write from /contacts.
    ("POST",   "/api/people/contacts",                       "user",         "contact_saved","User saved a contact card","medium"),
    ("POST",   "/api/collections",                          "user",         "collection_created","User created a collection","medium"),
    ("PATCH",  "/api/collections",                          "user",         "collection_updated","User updated a collection schema","low"),
    ("DELETE", "/api/collections",                          "user_override","collection_deleted","User deleted a collection","medium"),

    # ── Structured-data import (CSV/Excel/SQLite/Access) ──
    ("POST",   "/api/imports/auto",                         "user",         "data_import_auto","User one-click imported a whole database","high"),
    ("POST",   "/api/imports/apply",                        "user",         "data_import_applied","User applied a data import","high"),
    ("POST",   "/api/imports/plan",                         "user",         "data_import_previewed","User previewed a data import","low"),
    ("POST",   "/api/imports/introspect",                   "user",         "data_import_introspected","User inspected an import source","low"),
    ("POST",   "/api/imports/upload",                       "user",         "data_import_uploaded","User uploaded an import source file","low"),
    ("POST",   "/api/imports/profiles",                     "user",         "data_import_profile_saved","User saved an import mapping profile","low"),

    # ── Cron / autopilot / daily ──
    ("POST",   "/api/cron",                            "user",          "cron_added",        "User added a cron job",              "medium"),
    ("DELETE", "/api/cron",                            "user",          "cron_removed",      "User removed a cron job",            "medium"),
    ("POST",   "/api/autopilot",                       "user",          "autopilot_ran",     "User triggered autopilot",           "medium"),
    ("POST",   "/api/daily",                           "user",          "daily_cycle_ran",   "User triggered daily cycle",         "medium"),

    # ── Work queue ──
    ("POST",   "/api/delegations",                     "user",          "delegation_cancelled", "User cancelled a background delegation", "medium"),
    ("POST",   "/api/work-queue/retry",                "user",          "queue_retried",     "User retried work queue jobs",       "medium"),
    ("POST",   "/api/work-queue/reclaim",              "user",          "queue_reclaimed",   "User triggered zombie reclaim",      "medium"),

    # ── News watcher (global master switch — high importance because it
    # affects the entire subsystem across every KB) ──
    ("PUT",    "/api/news-watch/global",               "user_override", "news_watch_global_toggled", "User flipped news-watch global switch", "high"),

    # ── Async background jobs (JobRegistry — long-running ops) ──
    # GETs are pure reads (not classified). DELETE = cooperative cancel
    # request; user_override because they're stopping in-progress work.
    ("DELETE", "/api/jobs",                            "user_override", "job_cancelled",     "User cancelled a background job",    "medium"),

    # ── Kanban (P0 from plan-performance-roadmap.md, shipped 2026-05-08) ──
    # Boards + tasks CRUD. Sub-action POSTs (/archive on boards, /move on
    # tasks) are resolved by the suffix-override branch in `_classify()`,
    # so the base prefix entries below only need to cover create/update/delete.
    ("POST",   "/api/kanban/boards",                   "user",          "kanban_board_created", "User created a Kanban board",     "medium"),
    ("PATCH",  "/api/kanban/boards",                   "user",          "kanban_board_updated", "User updated a Kanban board",     "low"),
    ("POST",   "/api/kanban/tasks",                    "user",          "kanban_task_action",   "User acted on a Kanban task",     "low"),
    ("PATCH",  "/api/kanban/tasks",                    "user",          "kanban_task_updated",  "User updated a Kanban task",      "low"),
    ("DELETE", "/api/kanban/tasks",                    "user_override", "kanban_task_deleted",  "User deleted a Kanban task",      "medium"),
    # v2 reclaim trigger: not a /boards/* or /tasks/* path, needs its own prefix entry.
    ("POST",   "/api/kanban/reclaim",                  "user",          "kanban_reclaim_triggered", "User triggered a Kanban zombie-reclaim sweep", "medium"),

    # ── Logs (archive/resolve are user curation) ──
    ("POST",   "/api/logs",                            "user",          "log_resolved",      "User resolved an error log",         "low"),
    ("PATCH",  "/api/logs",                            "user",          "log_archived",      "User archived a report",             "low"),
    ("DELETE", "/api/logs",                            "user",          "log_deleted",       "User deleted a log",                 "low"),

    # ── Bibliography ──
    ("POST",   "/api/bibliography",                    "user",          "bib_added",         "User added a bibliography entry",    "low"),
    ("PUT",    "/api/bibliography",                    "user",          "bib_edited",        "User edited a bibliography entry",   "low"),
    ("DELETE", "/api/bibliography",                    "user",          "bib_removed",       "User removed a bibliography entry",  "low"),

    # ── Trust ──
    ("POST",   "/api/trust",                           "user_override", "trust_changed",     "User changed a trust level",         "high"),
    ("PUT",    "/api/trust",                           "user_override", "trust_changed",     "User changed a trust level",         "high"),
    ("PATCH",  "/api/trust",                           "user_override", "trust_changed",     "User changed a trust level",         "high"),

    # ── Vault generic file operations ──
    ("PUT",    "/api/vault/file",                      "user",          "vault_file_edited", "User edited a vault file",           "medium"),
    ("POST",   "/api/vault/file",                      "user",          "vault_file_created","User created a vault file",          "medium"),
    ("DELETE", "/api/vault/file",                      "user",          "vault_file_deleted","User deleted a vault file",          "medium"),

    # ── File browser management (2026-08-15) — the route handlers ALSO
    #    emit a richer `vault_files` event with from/to paths; these rows
    #    are the middleware-level classification so the request is never
    #    silent even if the handler's emit is skipped. Segment-wise
    #    matching: `/trash/restore` and `/trash/{id}` beat `/trash`. ──
    ("POST",   "/api/vault/browse/mkdir",              "user",          "folder_created",    "User created a folder in the vault", "low"),
    ("POST",   "/api/vault/browse/rename",             "user",          "vault_file_renamed","User renamed a vault file or folder","medium"),
    ("POST",   "/api/vault/browse/move",               "user",          "vault_file_moved",  "User moved a vault file or folder",  "medium"),
    ("POST",   "/api/vault/browse/trash/restore",      "user",          "vault_file_restored","User restored a file from the trash","medium"),
    ("POST",   "/api/vault/browse/trash",              "user",          "vault_file_trashed","User moved a vault file to the trash","medium"),
    ("DELETE", "/api/vault/browse/trash/{trash_id}",   "user",          "vault_file_purged", "User permanently deleted a trashed file","high"),
    ("POST",   "/api/vault/browse/upload",             "user",          "vault_file_uploaded","User uploaded a file into the vault","medium"),

    # ── Watcher quarantine (user triage of failed ingests) ──
    ("POST",   "/api/watcher/scan",                    "user",          "watcher_scanned",   "User triggered an inbox scan",       "low"),
    ("POST",   "/api/watcher/quarantine/restore",      "user",          "quarantine_restored","User restored a quarantined file",  "medium"),
    # NOTE longest-prefix-match: /delete-bulk listed BEFORE /delete so it
    # scores higher and the bulk variant gets its own action_name. Without
    # this ordering, bulk-deletes would appear as quarantine_deleted
    # singletons and the activity feed would lie about N-file scope
    # (Task #1, 2026-05-19 night-2).
    ("POST",   "/api/watcher/quarantine/delete-bulk",  "user_override", "quarantine_deleted_bulk","User bulk-deleted quarantined files","medium"),
    ("POST",   "/api/watcher/quarantine/delete",       "user_override", "quarantine_deleted","User deleted a quarantined file",    "medium"),
    ("POST",   "/api/watcher/quarantine",              "user",          "quarantine_action", "User acted on quarantine",           "medium"),

    # ── Pipeline per-file management (user triage from /pipeline page) ──
    # GETs (/summary, /board, /recent) are auto-exempt — middleware skips read methods.
    # Bulk variants listed BEFORE single-file siblings for longest-prefix-match
    # (Task #1, 2026-05-19 night-2).
    ("DELETE", "/api/pipeline/inbox/bulk",             "user_override", "pipeline_inbox_deleted_bulk", "User bulk-removed files from inbox", "medium"),
    ("DELETE", "/api/pipeline/inbox",                  "user_override", "pipeline_inbox_deleted", "User removed a file from inbox", "medium"),
    ("POST",   "/api/pipeline/unsupported/restore",    "user",          "pipeline_unsupported_restored", "User restored an unsupported file", "medium"),
    ("DELETE", "/api/pipeline/unsupported/bulk",       "user_override", "pipeline_unsupported_deleted_bulk", "User bulk-deleted unsupported files", "medium"),
    ("DELETE", "/api/pipeline/unsupported",            "user_override", "pipeline_unsupported_deleted", "User deleted an unsupported file", "medium"),
    ("POST",   "/api/pipeline/queued/ingest-now",      "user",          "pipeline_force_ingest", "User triggered immediate ingest of a queued file", "medium"),
    ("POST",   "/api/pipeline/quarantine-now",         "user_override", "pipeline_quarantined", "User manually quarantined a file from inbox", "medium"),
    ("POST",   "/api/pipeline/dispatch-state",         "user",          "dispatch_state_reset", "User reset dormant dispatch state", "medium"),

    # ── Audit purge ──
    ("POST",   "/api/audit/purge",                     "user_override", "audit_purged",      "User purged the audit log",          "high"),
    ("DELETE", "/api/audit",                           "user_override", "audit_purged",      "User deleted audit entries",         "high"),

    # ── Search reclassify / stale cleanup ──
    ("POST",   "/api/search/reclassify",               "user",          "search_reclassified","User reclassified search index",    "low"),
    ("DELETE", "/api/search/stale",                    "user",          "search_cleanup",    "User cleaned stale search entries",  "low"),

    # ── Onboarding completion ──
    ("POST",   "/api/onboarding/complete",             "user",          "onboarding_done",   "User completed onboarding",          "high"),
    ("POST",   "/api/onboarding",                      "user",          "onboarding_step",   "User advanced onboarding",           "low"),

    # ── Conversation archive/delete (user curation) ──
    # POST entry exists so the static classification-coverage test sees
    # /api/conversations/{cid}/regenerate as classified. The suffix-override
    # branch in _classify() replaces this with chat_regenerated at runtime.
    # PATCH is a truthful generic fallback ONLY — /archive, /unarchive,
    # /title, /pin, /model and message edits are distinguished by the
    # conversation-PATCH suffix-override block in _classify(). This row
    # used to say "conversation_archived", which stamped a FALSE "user
    # archived a conversation" event on every model change / rename / pin
    # (Rule 13: the agent's world model must never be fed fabricated
    # actions — caught 2026-07-14 while tracing the dead-turn incident).
    ("POST",   "/api/conversations",                   "user",          "conversation_action", "User acted on a conversation",      "medium"),
    ("PATCH",  "/api/conversations",                   "user",          "conversation_updated","User updated a conversation",      "low"),
    # B5 group threads: who is in a thread is a user decision the agent sees
    ("POST",   "/api/conversations/{conversation_id}/participants/{agent_key}", "user", "conversation_participant_added",  "User added an agent to a thread",       "low"),
    ("DELETE", "/api/conversations/{conversation_id}/participants/{agent_key}", "user", "conversation_participant_removed","User removed an agent from a thread",   "low"),
    ("DELETE", "/api/conversations",                   "user",          "conversation_deleted","User deleted a conversation",      "medium"),

    # ── Chat TTS playback (Session 8) ──
    # Low importance: this is a per-reply audio fetch, often fired by an
    # autoplay toggle, so the agent doesn't need a high-signal record. The
    # event is still useful to surface in /activity for "how often does the
    # user actually replay agent answers" learning.
    ("POST",   "/api/speak",                           "user",          "tts_played",        "User played a TTS reply",            "low"),

    # ── Settings model tiers ──
    ("PUT",    "/api/settings/model-tiers",            "user",          "model_tiers_changed","User changed model tier routing",   "medium"),

    # ── Canvas snapshots ──
    ("POST",   "/api/canvas/snapshot",                 "user",          "canvas_snapshot",   "User saved a canvas snapshot",       "low"),
    ("DELETE", "/api/canvas/snapshot",                 "user",          "canvas_snap_removed","User deleted a canvas snapshot",    "low"),

    # ── LLM reconcile + local-stack ──
    ("POST",   "/api/llm/reconcile-tiers",             "user",          "llm_reconciled",    "User reconciled LLM tiers",          "medium"),
    ("POST",   "/api/llm/local-stack/test",            "user",          "llm_local_tested",  "User tested a local LLM model",      "low"),
    # Cloud sibling of local-stack/test. The route never persists the key it
    # tests, so the event records only WHICH provider was probed — never the
    # candidate key itself (Rule 7: no credential material in the activity log).
    ("POST",   "/api/llm/cloud/test",                  "user",          "llm_cloud_tested",  "User tested a cloud LLM provider",   "low"),

    # ── Orchestrator plan (generic catch-all, suffix routes above take priority) ──
    ("POST",   "/api/orchestrator/plan",               "user",          "plan_action",       "User acted on the action plan",      "medium"),
    ("DELETE", "/api/orchestrator/plan",               "user",          "plan_cleared",      "User cleared the action plan",       "low"),

    # ── Canvas item sub-actions ──
    ("PATCH",  "/api/canvas/items",                    "user",          "canvas_item_edited","User edited a canvas item",          "low"),
    ("DELETE", "/api/canvas/items",                    "user",          "canvas_item_removed","User removed a canvas item",        "low"),

    # ── Email (user-triggered read/send/triage) ──
    ("POST",   "/api/email/send",                      "user",          "email_sent",        "User sent an email",                 "high"),
    ("POST",   "/api/email/draft",                     "user",          "email_drafted",     "User drafted an email",              "medium"),
    ("DELETE", "/api/email/learning/rules",            "user",          "email_style_rule_removed", "User removed an email style rule", "medium"),
    ("POST",   "/api/email/sync",                      "user",          "email_synced",      "User triggered email sync",          "low"),
    ("POST",   "/api/email/message",                   "user",          "email_triaged",     "User triaged an email message",      "low"),

    # ── Emergency resume (after freeze) ──
    ("POST",   "/api/resume",                          "user_override", "emergency_resumed", "User resumed after emergency stop",  "high"),

    # ── Launch (start background services) ──
    ("POST",   "/api/launch",                          "user",          "systems_launched",  "User launched background services",   "high"),

    # ── Goals (PUT missing) ──
    ("PUT",    "/api/goals",                           "user",          "goal_updated",      "User updated a goal",                "medium"),

    # ── Graph admin actions ──
    ("POST",   "/api/graph/rebuild-registry",          "user",          "graph_registry_rebuilt","User rebuilt the entity registry","medium"),
    ("POST",   "/api/graph/ontology/reload",           "user",          "ontology_reloaded", "User reloaded the ontology",         "medium"),
    ("POST",   "/api/graph/registry/merge",            "user",          "entities_merged",   "User merged entities",               "medium"),
    ("POST",   "/api/graph/propagate",                 "user",          "triple_propagated", "User propagated a triple change",    "medium"),
    ("POST",   "/api/graph/embeddings/backfill",       "user",          "embeddings_backfilled","User backfilled entity embeddings","low"),
    ("POST",   "/api/graph/merge-proposals/apply-batch","user",         "merge_proposals_applied_batch","User approved many duplicate-merge proposals at once","medium"),
    ("POST",   "/api/graph/merge-proposals/apply",     "user",          "merge_proposal_applied","User approved a duplicate-merge proposal","medium"),
    ("POST",   "/api/graph/merge-proposals/dismiss",   "user_override", "merge_proposal_dismissed","User rejected a duplicate-merge proposal","low"),
    ("POST",   "/api/graph/sweep-junk",                "user",          "graph_junk_swept",  "User ran the graph-cleanup sweep",   "high"),
    ("POST",   "/api/graph/unsweep-junk",              "user_override", "graph_sweep_reverted","User reversed a graph-cleanup sweep","medium"),
    # Reversible-merge audit retraction — canonical user_override case
    # (user reversing a prior decision). Path-prefix match; the actual
    # path is /api/graph/merge-audit/{audit_id}/retract.
    ("POST",   "/api/graph/merge-audit",               "user_override", "entity_unmerged",   "User retracted a merge",             "medium"),

    # ── Memory pending approve/reject/unapprove (dated paths) ──
    ("POST",   "/api/memory/pending",                  "user",          "memory_pending_action","User acted on pending memory",    "medium"),

    # ── Orchestrator dispatch / workflow (user-initiated subagent runs) ──
    ("POST",   "/api/orchestrator/dispatch",           "user",          "subagent_dispatched","User dispatched a subagent",        "medium"),
    ("POST",   "/api/workflow-runs",                   "user",          "workflow_ran",      "User started a workflow run",        "medium"),
    ("POST",   "/api/workflow-runs/{run_id}/cancel",   "user",          "workflow_run_cancel_requested", "User cancelled a workflow run", "medium"),
    ("POST",   "/api/workflow-runs/{run_id}/retry",    "user",          "workflow_run_retry_requested",  "User ran a workflow run again from a step", "medium"),
    ("POST",   "/api/orchestrator/workflows",          "user",          "workflow_create_requested", "User authored a workflow",   "medium"),
    ("DELETE", "/api/orchestrator/workflows/{workflow_id}", "user",     "workflow_delete_requested", "User removed a workflow",    "medium"),

    # ── Settings destructive / migration ──
    ("POST",   "/api/settings/migrate-frontmatter",    "user",          "frontmatter_migrated","User migrated frontmatter",        "medium"),
    ("POST",   "/api/update",                           "user_override", "self_update",       "User triggered self-update",         "high"),
    ("POST",   "/api/settings/reset",                  "user_override", "settings_reset",    "User reset settings",                "high"),
    ("POST",   "/api/settings/reset-file",             "user_override", "settings_file_reset","User reset a settings file",        "high"),
    ("POST",   "/api/settings/autostart",              "user",          "autostart_enabled", "User enabled auto-start on boot",    "medium"),
    ("DELETE", "/api/settings/autostart",              "user",          "autostart_disabled","User disabled auto-start on boot",   "medium"),
    # Watcher pause/resume — load-bearing for the agent's world model: when paused,
    # automatic ingestion is OFF, briefings + reflections see no new files, the user
    # has consciously turned off default-on automation. Body-aware classification
    # would require reading {paused: bool}; middleware sees only the route, so we
    # record both flips uniformly and let the response payload distinguish them.
    ("PUT",    "/api/settings/watcher",                "user",          "watcher_toggled",   "User paused or resumed inbox auto-ingestion","medium"),
    ("PUT",    "/api/settings/keep-awake",             "user",          "keepawake_toggled", "User switched keep-awake (hold the computer awake while an agent works) on or off", "medium"),
    # Voice realtime opt-in (cloud speech-to-speech). MEDIUM — a privacy-relevant
    # toggle (enabling sends mic audio to OpenAI), surfaced so the agent knows the
    # voice path changed without needing to read config.toml.
    ("PUT",    "/api/settings/voice-realtime",         "user",          "voice_realtime_toggled","User enabled or disabled cloud realtime voice","medium"),
    ("PUT",    "/api/settings/developer-tools",        "user",          "developer_tools_toggled","User showed or hid the developer tools (Copy prompt for coding agent)","low"),
    ("POST",   "/api/coding-prompt",                   "user",          "coding_prompt_generated","User generated a coding-agent prompt for a code remedy","low"),
    # Process mode (Phase 2 of the process split, Session 2 — 2026-05-15). HIGH
    # importance because it changes how the process boots next time — a
    # deployment-shape decision, not a routine setting tweak. The agent should
    # see it in get_relationship_context() so briefings + reflections know the
    # user has reshaped the runtime topology.
    ("PUT",    "/api/settings/process-mode",           "user_override", "process_mode_set",  "User persisted a new process mode",  "high"),
    ("DELETE", "/api/settings/process-mode",           "user_override", "process_mode_reset","User reset process mode to singleton","medium"),
    # Pipeline freeze is a HIGH-importance user_override — it gates every
    # ingestion path globally. The agent should see it in get_relationship_context()
    # so reflections + briefings know automated work is on hold.
    ("PUT",    "/api/settings/pipeline-freeze",        "user_override", "pipeline_freeze_toggled", "User froze or thawed all ingestion paths", "high"),

    # Sidebar counters. LOW importance — a display preference, not a decision
    # about the work itself. It matters to the agent only as context for a
    # later "why didn't you tell me about X": a user who switched a counter
    # off is not being ignored, they asked not to see it.
    # `user`, not `user_override`: changing a display preference is not the
    # user correcting the agent — Rule 27 reads `user_override` as "the agent
    # was WRONG", and diluting it with UI preferences would teach the trust
    # loop from the wrong signal.
    ("PUT",    "/api/nav-badges/settings",             "user", "nav_badges_configured", "User changed which sidebar counters are shown", "low"),

    # ── Skills admin ──
    ("POST",   "/api/skills/analyze",                  "user",          "skills_analyzed",   "User analyzed skills",               "low"),

    # ── Trust domain delete ──
    ("DELETE", "/api/trust",                           "user_override", "trust_removed",     "User removed a trust entry",         "high"),

    # ── Wiki reclassify / stale cleanup ──
    ("POST",   "/api/wiki/reclassify",                 "user",          "wiki_reclassified", "User reclassified wiki content",     "medium"),
    ("DELETE", "/api/wiki/stale",                      "user",          "wiki_stale_cleaned","User cleaned stale wiki entries",    "low"),

    # ── Taxonomy customization ──
    # Proposals (agent or user) — visible to the user; approval/rejection are
    # user-initiated audit events.
    ("POST",   "/api/wiki/taxonomy/proposals",                            "user",          "taxonomy_proposed", "User submitted a taxonomy proposal", "medium"),
    # Unified-inbox sweep — clears stale pendings + re-runs every detector
    # (taxonomy + 4 capability-gap detectors). The endpoint emits its own
    # high-importance activity event with full per-kind details, so this
    # row is intentionally low to avoid double-toasting.
    ("POST",   "/api/proposals/refresh-all",                              "user",          "proposals_refresh_all", "User cleared stale proposals and re-ran every detector", "low"),
    # Bulk v1 → v2 migration apply — destructive, rewrites frontmatter on
    # every changed wiki article. user_override / high so it's prominent in
    # the audit log; reversible only via git.
    ("POST",   "/api/wiki/taxonomy/migration/apply",                      "user_override", "taxonomy_migration_applied", "User applied v1→v2 taxonomy migration", "high"),
    # The /approve and /reject paths share the /proposals prefix above; the
    # suffix override below distinguishes them so the audit row is honest.
    # `taxonomy_approved` is user / medium because it is an additive accept;
    # `taxonomy_rejected` is user_override / medium because it cancels an
    # agent-proposed change.

    # ── Capability proposals (Rule 21 follow-throughs) ──
    # Three sibling proposal kinds — missing tool / missing agent /
    # missing contract action. The /proposals prefix routes through the
    # generic GET aggregator (read-only, classified-as-read elsewhere).
    # /approve and /reject suffixes distinguish via suffix overrides.
    # The base prefix entries below are placeholders that never fire on
    # their own (no POST goes to the bare /proposals path) — they exist
    # to satisfy the prefix-coverage test by declaring the family.
    ("POST",   "/api/contract-actions/proposals",         "user",          "contract_action_proposal_action",  "User acted on a contract-action proposal", "medium"),
    # Chip task_38b41814 (2026-07-20) — contract-drift proposals (template
    # actions the live CONTRACT.md predates; approve edits the contract).
    ("POST",   "/api/contract-drift/proposals",           "user",          "contract_drift_proposal_action",   "User acted on a contract-drift proposal",  "medium"),
    # 2026-07-20, parallel session 6eb09815 — category-orphan proposals
    # (classified here at push time; the routes landed without Rule-13 rows).
    ("POST",   "/api/category-orphans/proposals",         "user",          "category_orphan_proposal_action",  "User acted on a category-orphan proposal", "medium"),
    ("POST",   "/api/email-style-rules/proposals",        "user",          "email_style_rule_proposal_action", "User acted on an email style-rule proposal", "medium"),
    ("POST",   "/api/video-style-rules/proposals",        "user",          "video_style_rule_proposal_action", "User acted on a video style-rule proposal", "medium"),
    ("POST",   "/api/video-style-studies/proposals",      "user",          "video_style_study_proposal_action", "User acted on proposed video style notes", "medium"),
    # Rule 21 duplicate audit (2026-09-01) — the summary card's ack/dismiss.
    ("POST",   "/api/finance-duplicates/proposals",       "user",          "finance_duplicate_proposal_action", "User acted on the duplicate-transaction audit card", "low"),
    # Rule 21 people v2 (2026-08-27) — evidenced persons with no contact card.
    ("POST",   "/api/contact-candidates/proposals",       "user",          "contact_candidate_proposal_action", "User acted on a contact-candidate proposal", "medium"),
    # Rule 21 (2026-07-29) — duplicate-article proposals. The handlers already
    # self-log, but Rule 13 classification is SEPARATE: without this row the
    # middleware passes the mutation through silently. Note APPROVE here is an
    # acknowledgement, not a merge — the event records a judgement, not a
    # change to any article.
    ("POST",   "/api/duplicate-articles/proposals",       "user",          "duplicate_article_proposal_action", "User reviewed a duplicate-article cluster", "medium"),
    # Rule 21 (2026-11-23) — two subject articles under one slug. Approve
    # folds one into the other, keep-separate gives it its own slug; the
    # handlers log what changed, this row is the Rule 13 classification.
    ("POST",   "/api/shared-slugs/proposals",             "user",          "shared_slug_proposal_action", "User decided a shared-slug article pair", "medium"),
    ("POST",   "/api/library-duplicates/proposals",       "user",          "library_duplicates_proposal_action", "User decided a library duplicate-files card", "medium"),
    # Rule 21 (2026-07-29) — pseudo-entity-stub proposals: wiki pages whose
    # title describes something instead of naming it, so no source can ever
    # fill them. APPROVE is an acknowledgement, not a delete (delete_article
    # is a hard unlink with no archive), so the event records a judgement.
    ("POST",   "/api/pseudo-entity-stubs/proposals",      "user",          "pseudo_entity_stub_action", "User reviewed an unfillable wiki stub", "medium"),
    # Rule 21 (2026-08-04) — market-data gap proposals (investor). APPROVE
    # here genuinely REACHES THE NETWORK and can store a price, which makes
    # this the only proposal verb in the table that changes the user's data
    # via an outbound call — so the Rule-13 row matters more than usual, and
    # the handler's own event is not a substitute for classification.
    ("POST",   "/api/market-data-gaps/proposals",         "user",          "market_data_gap_action", "User acted on a market-data gap proposal", "medium"),
    # Rule 21 (2026-08-04) — the ONLY proposal verbs that write to the
    # financial ledger. `high` importance, unlike its siblings: approving one
    # records a transaction and a split additionally replays every tax lot.
    ("POST",   "/api/corporate-actions/proposals",        "user",          "corporate_action_action", "User acted on a corporate-action proposal", "high"),
    ("POST",   "/api/dividend-events/proposals",          "user",          "dividend_event_action", "User acted on a dividend proposal", "high"),
    # Transaction import (2026-08-04). PREVIEW is a read that happens to be a
    # POST (the CSV goes in the body), so it is `low` — but it is still
    # classified rather than exempt, because "the user looked at importing 40
    # rows and did not commit" is exactly the kind of thing the agent should
    # know happened. COMMIT writes to the ledger: `high`.
    ("POST",   "/api/investor/import/preview",            "user",          "transaction_import_preview", "User previewed a broker CSV import", "low"),
    ("POST",   "/api/investor/import/commit",             "user",          "transaction_import_commit", "User imported broker transactions", "high"),
    # Rule 21 slice 2 (2026-07-25) — ontology-predicate proposals (approve
    # defines the predicate in ontology.yaml + clears its durable gap row).
    # The handlers already self-log, but Rule 13 classification is SEPARATE:
    # without this row the middleware passes the mutation through silently
    # (the 2026-07-24 lesson — a self-logging route still needs its row).
    ("POST",   "/api/ontology-predicates/proposals",      "user",          "ontology_predicate_proposal_action","User acted on an ontology-predicate proposal","medium"),
    # Ontology page (2026-08-13) — hand-curating the graph's vocabulary.
    ("POST",   "/api/ontology/predicates",                "user",          "ontology_predicate_added",  "User defined a new ontology predicate",      "medium"),
    ("PUT",    "/api/ontology/predicates/{name}",         "user",          "ontology_predicate_edited", "User edited an ontology predicate",          "medium"),
    ("DELETE", "/api/ontology/predicates/{name}",         "user",          "ontology_predicate_deleted","User deleted an ontology predicate",         "medium"),
    ("PUT",    "/api/ontology/entity-types/{type_id}",    "user",          "ontology_entity_type_edited","User edited an ontology entity type",       "low"),
    ("POST",   "/api/ontology/inference-rules",           "user",          "ontology_rule_added",       "User added an ontology inference rule",      "medium"),
    ("DELETE", "/api/ontology/inference-rules/{name}",    "user",          "ontology_rule_deleted",     "User deleted an ontology inference rule",    "medium"),
    ("DELETE", "/api/ontology/signals/{predicate}",       "user_override", "ontology_signal_dismissed", "User dismissed an ontology gap signal",      "low"),
    ("POST",   "/api/calendar-promotions/proposals",      "user",          "calendar_promotion_proposal_action","User acted on a calendar-promotion proposal","medium"),
    # Rule 21 (2026-08-05) - falsifier-breach proposals (investor). Added
    # by a DIFFERENT session's commit 779fce70, which shipped the two
    # routes without their Rule-13 row and so red-lit the trunk for
    # everyone. Both handlers self-log; classification is separate (the
    # 2026-07-24 lesson - a self-logging route still needs its row).
    # APPROVE here is an ACKNOWLEDGEMENT, not a repair, per its own
    # docstring - so this records a judgement, like the stub sibling.
    ("POST",   "/api/falsifier-breaches/proposals",       "user",          "falsifier_breach_proposal_action","User acted on a tripped-falsifier proposal","medium"),
    # Calendar v2 P5 (2026-07-27) - over-booking proposals. Approving MOVES a
    # real event, so the agent must see it even though the handler logs its own
    # richer event (the 2026-07-24 lesson: a self-logging route still needs its
    # classification row, and that is exactly what makes it easy to skip).
    # Calendar v2 P4 (2026-07-27) - bulk ICS import. High-importance: it can
    # add hundreds of events at once, which the agent must see.
    # P4 subscribe feeds — covers POST /feeds and POST /feeds/{id}/refresh
    # (prefix match), plus the DELETE below.
    ("POST",   "/api/calendar/feeds",                    "user",          "calendar_feed_action",             "User changed a subscribed calendar feed",  "medium"),
    ("DELETE", "/api/calendar/feeds",                    "user",          "calendar_feed_removed",            "User unsubscribed from a calendar feed",   "medium"),
    ("POST",   "/api/calendar/import.ics",                "user",          "calendar_ics_imported",            "User imported an ICS calendar file",       "high"),
    ("POST",   "/api/calendar-overbookings/proposals",    "user",          "overbooking_proposal_action",      "User acted on a double-booking proposal",  "medium"),
    # Rule 26 (2026-07-27) — a recurring failure whose only fix is code.
    ("POST",   "/api/remediation-gaps/proposals",         "user",          "remediation_gap_proposal_action",  "User acted on a remediation-gap proposal", "medium"),
    ("POST",   "/api/tools/proposals",                    "user",          "tool_proposal_action",             "User acted on a tool proposal",            "medium"),
    ("POST",   "/api/agents/proposals",                   "user",          "agent_proposal_action",            "User acted on an agent proposal",          "medium"),
    ("POST",   "/api/skill-completeness/proposals",       "user",          "skill_completeness_proposal_action","User acted on a skill-completeness proposal","medium"),
    # Rule 21 (2026-07-02) — model-catalog freshness proposals.
    ("POST",   "/api/model-catalog/proposals",            "user",          "model_catalog_proposal_action",    "User acted on a model-catalog proposal",   "medium"),
    # Rule 21 (2026-08-12) — model-health (routed-to model failing) proposals.
    ("POST",   "/api/model-health/proposals",             "user",          "model_health_proposal_action",     "User acted on a model-health proposal",    "medium"),
    ("POST",   "/api/integration-gaps/proposals",         "user",          "integration_gap_proposal_action",  "User acted on an integration-gap proposal", "medium"),
    # Rule 21 (2026-11-19) — the CI lesson loop: a repeated failure with no lesson, a guard that did not hold.
    ("POST",   "/api/lesson-gaps/proposals",              "user",          "lesson_gap_proposal_action",       "User acted on a missing-lesson card", "medium"),
    ("POST",   "/api/guards-not-held/proposals",          "user",          "guard_not_held_proposal_action",   "User acted on a guard-did-not-hold card", "medium"),
    ("POST",   "/api/routine-suggestions/proposals",      "user",          "routine_suggestion_proposal_action", "User acted on a routine suggestion", "medium"),
    ("POST",   "/api/unused-apps/proposals",              "user",          "unused_app_proposal_action", "User acted on an unused-app card", "medium"),
    # Bots B6 (2026-09-07) — a routine the cron engine had to BLOCK because
    # this computer was asleep or off past the catch-up window. APPROVE is an
    # acknowledgement (nothing can un-miss a run); the event records a judgement.
    ("POST",   "/api/routine-blocked-offline/proposals", "user",          "routine_blocked_offline_proposal_action", "User acted on a blocked-routine proposal (this computer was off)", "medium"),
    # Rule 21 (2026-08-12) — local Ollama model-update proposals.
    ("POST",   "/api/ollama-model-update/proposals",      "user",          "ollama_model_update_proposal_action","User acted on a local-model-update proposal","medium"),
    # Rule 21 (2026-09-11) — model-market proposals: a model the daily
    # market screen found that the capability table has never heard of.
    # Approve is an ACKNOWLEDGEMENT — pulling and routing stay the
    # user's, so the event records a judgement, not an install.
    ("POST",   "/api/model-market/proposals",             "user",          "model_market_proposal_action",     "User acted on a model-market proposal",    "medium"),
    # Rule 21 (2026-10-02) — model-release proposals: cloud models a
    # provider lists that the catalog does not name. Both verbs record a
    # judgement per model; nothing is added to the catalog or routed.
    ("POST",   "/api/model-release/proposals",            "user",          "model_release_proposal_action",    "User acted on a cloud model-release proposal", "medium"),
    # Rule 21 (2026-07-15) — feature-liveness (dead-subsystem) proposals.
    ("POST",   "/api/feature-liveness/proposals",         "user",          "feature_liveness_proposal_action", "User acted on a feature-liveness proposal","medium"),
    # Hermes-borrow #3 (2026-05-16 night) — stale-skill proposals.
    # Approve = actual archive move (user_override / high); reject = keep
    # active (user / low). Suffix overrides below disambiguate.
    ("POST",   "/api/stale-skills/proposals",             "user",          "stale_skill_proposal_action",      "User acted on a stale-skill proposal",     "medium"),
    # 2026-06-11 — entity-identity merge proposals. Approve performs a
    # REVERSIBLE entity merge (audit row → retractable); reject cooldowns
    # the pair. Suffix overrides below disambiguate scan/approve/reject.
    ("POST",   "/api/graph/identity-proposals",           "user",          "entity_identity_proposal_action",  "User acted on an entity-identity proposal","medium"),
    # The same merge with the direction reversed: the user agreed the two are
    # one entity and corrected which NAME survives. A table row, not a sixth
    # bespoke `if` — the suffix overrides above match `/approve` exactly, so
    # `/approve-swapped` falls through to here, and a placeholder row beats the
    # generic prefix on segment count. `user_override` because it IS one: the
    # detector proposed a direction and the user overruled it.
    ("POST",   "/api/graph/identity-proposals/{id}/approve-swapped", "user_override", "entity_identity_merged_swapped", "User merged an entity pair the other way (the proposed surviving name was wrong)", "medium"),

    # ── Email mention proposals (Phase 3 second-brain — privacy gate) ──
    # The base prefix is a placeholder declaring the family; the /approve
    # and /reject suffixes are distinguished by the suffix-override map
    # below so the audit row is honest about which way the user voted.
    ("POST",   "/api/email/pending-mentions",             "user",          "email_proposal_action",            "User acted on an email-mention proposal",  "medium"),

    # ── Google integration (Phase 5 second-brain — Calendar + Contacts) ──
    ("POST",   "/api/integrations/google/configure",      "user",          "google_oauth_configured",          "User configured Google OAuth client",      "medium"),
    ("POST",   "/api/integrations/google/oauth/start",    "user",          "google_oauth_started",             "User initiated Google OAuth flow",         "medium"),
    ("POST",   "/api/integrations/google/sync",           "user",          "google_sync_triggered",            "User triggered Google calendar+contacts sync", "medium"),
    ("POST",   "/api/integrations/google/disconnect",     "user_override", "google_disconnected",              "User disconnected Google integration",     "high"),

    # ── Contact proposals (Phase 5 — privacy gate for new contacts) ──
    # Same placeholder/suffix-override pattern as email proposals.
    ("POST",   "/api/contacts/pending",                   "user",          "contact_proposal_action",          "User acted on a contact proposal",         "medium"),

    # ── Work queue admin ──
    ("DELETE", "/api/work-queue",                      "user",          "queue_job_removed", "User removed a queue job",           "low"),

    # ── Language drift batch re-ingest (spec v1.1 item 3) ──
    ("POST",   "/api/kb/language-drift",               "user",          "drift_reingested",  "User re-ingested drifted sources",   "medium"),

    # ── Privacy (right-to-erasure / portability) ──
    ("POST",   "/api/privacy/forget",                  "user_override", "privacy_forget",    "User invoked right-to-erasure",      "high"),

    # ── Decision log admin ──
    ("POST",   "/api/decisions/prune",                 "user",          "decisions_pruned",  "User ran decision-log retention",    "low"),
    ("PUT",    "/api/decisions/retention",             "user",          "retention_changed", "User changed retention policy",      "medium"),
    # Scope revert — rolls back the mutation chain of a correlation_id.
    # High-importance user_override because it undoes the agent's own
    # completed work at a turn-level checkpoint.
    ("POST",   "/api/decisions",                       "user_override", "decision_scope_reverted",
        "User reverted a correlation-scope mutation chain",             "high"),

    # ── Admin endpoints ──
    ("POST",   "/api/admin/rate-limits/reset",         "user_override", "rate_limit_reset",  "User reset a rate-limit bucket",     "medium"),
    # History prune — reclaims .history version-snapshot bloat. user_override
    # because it reverses accumulated agent versioning state; medium so it
    # surfaces in summaries without high-priority flagging. dry-run + apply
    # share this row; the dry_run flag + exact counts live in the response.
    ("POST",   "/api/admin/history-prune",             "user_override", "history_pruned",    "User pruned .history version bloat", "medium"),

    # ── Evolution layer (Phase 4-5 write endpoints) ──
    # Every write reverses or triggers an autonomous decision of the
    # evolution subsystem — classified at high importance so the agent
    # sees every manual intervention in its world model.
    ("POST",   "/api/evolution/promote/run",           "user",          "evolution_promote_ran",
        "User ran the promotion arena",                                  "medium"),
    ("POST",   "/api/evolution/promote",               "user",          "evolution_promote_manual",
        "User manually evaluated a reflex candidate",                    "high"),
    ("POST",   "/api/evolution/rollback",              "user_override", "evolution_rollback",
        "User rolled back a prior promotion",                            "high"),
    ("POST",   "/api/evolution/replay",                "user",          "evolution_replay_requested",
        "User enqueued a replay job",                                    "medium"),
    ("POST",   "/api/evolution/drift/run",             "user",          "evolution_drift_ran",
        "User ran the drift detector",                                   "low"),
    ("POST",   "/api/evolution/mine",                  "user",          "evolution_mine_ran",
        "User ran the reflex miner",                                     "low"),
    ("POST",   "/api/evolution/kill-switch",           "user_override", "evolution_kill_switch",
        "User toggled the evolution selector kill switch",               "high"),
    ("POST",   "/api/evolution/feedback",              "user",          "evolution_feedback_recorded",
        "User recorded feedback on a run",                               "low"),

    # ── Regression capture (2026-04-23) ──
    # A regression test is a user-curated pointer to a correlation chain
    # they want to preserve as expected behavior. Captures land as medium
    # (curation action), replays land as medium (observational), archive
    # toggles + deletes surface so the audit trail stays browseable.
    ("POST",   "/api/regressions/capture",             "user",          "regression_captured",
        "User captured a correlation chain as a regression test",        "medium"),
    ("POST",   "/api/regressions",                     "user",          "regression_replayed",
        "User replayed a regression test",                               "medium"),
    ("PATCH",  "/api/regressions",                     "user",          "regression_archived",
        "User toggled archive on a regression test",                     "low"),
    ("DELETE", "/api/regressions",                     "user_override", "regression_deleted",
        "User deleted a regression test",                                "medium"),

    # ── Turn checkpoint revert (2026-04-23) ──
    # Scope-revert reverses agent or workflow activity on a per-correlation-id
    # basis. Always high importance + user_override — the user is undoing
    # changes the agent or a workflow made. Sub-path /revert-preview is a
    # read-only GET so it's automatically exempt from this classifier.
    ("POST",   "/api/decisions/",                      "user_override", "scope_reverted",
        "User reverted a correlation-scoped batch of writes",            "high"),
]

# Exempt: noisy, automated, or webhook paths that should never log activity.
_EXEMPT_PREFIXES: tuple[str, ...] = (  # arch:deterministic — routes that self-log via dedicated service hooks; protected by tests/e2e/test_classification_coverage.py which enforces justification per entry
    "/api/health",
    "/api/chat",              # has its own logging via Agent
    "/api/transcribe",        # speech-to-text utility, no persistent state
    "/api/onboarding/chat",
    "/api/costs/track",       # cost telemetry — noisy
    "/api/heartbeat",         # background pulse
    "/api/agent/insights",    # read-only awareness (no persistent state)
    "/api/simulate",          # simulation reports are agent-initiated
    "/api/orchestrator/simulate",
    "/api/sync/pick-folder",  # opens the OS folder dialog; no persistent state
    "/api/skills/import/preview",  # read-only validation preview — fires on every keystroke
    "/api/skills/_all/validate",   # bulk read-only validator; safe to poll
    "/api/agent-runs/events",      # coding-agent telemetry — noisy; AgentRunService logs agent_run_finished itself
    "/api/machine-agent/",         # a joined machine's polls and job output — noisy; MachineService logs machine_joined / machine_job_finished itself
)


def _classify(method: str, path: str) -> tuple[str, str, str, str] | None:
    """Match method+path to (category, action, summary, importance).

    Longest prefix match wins so more-specific sub-routes (e.g. /wiki/article/{slug}/rename)
    can override the generic /wiki/article entry by ordering in the classification list.
    """
    # Sub-action match first: inspect trailing path segment for known verbs
    suffix_overrides = {
        "/rename": ("user", "wiki_renamed", "User renamed a wiki article", "medium"),
        "/verify": ("user", "wiki_verified", "User verified a wiki article", "low"),
        "/reject": ("user", "wiki_rejected", "User rejected a wiki article", "medium"),
        "/consolidate": ("user", "wiki_consolidated", "User consolidated a wiki article", "medium"),
        "/repair": ("user", "wiki_repaired", "User ran wiki auto-repair", "low"),
        "/ai-action": ("user", "wiki_ai_action", "User ran an inline AI action on a wiki article", "low"),
        # Phase 8 (2026-04-30) — feedback queue submit. The service emits its
        # own ``wiki_feedback_submitted`` medium event from inside submit() so
        # this row is intentionally LOW (avoid double-toasting). The service
        # event carries the rich payload (kind / severity / id); this one is
        # the user-action breadcrumb.
        "/feedback": ("user", "wiki_feedback_action", "User submitted wiki feedback", "low"),
        "/attachments": ("user", "wiki_file_attached", "User attached a file to a wiki article", "medium"),
    }
    if method == "POST" and path.startswith("/api/wiki/article"):
        for suffix, override in suffix_overrides.items():
            if path.endswith(suffix):
                return override

    # Conversation PATCH sub-actions (2026-07-14). The generic
    # PATCH /api/conversations prefix row used to label EVERY patch under
    # the tree — /model, /title, /pin, /unarchive, message edits — as
    # "conversation_archived", feeding false "user archived a conversation"
    # events into the agent's world model (Rule 13: events must be TRUE;
    # a fabricated action is worse than none). Distinguish by suffix; the
    # generic prefix row remains as an honest "conversation_updated"
    # fallback for any future PATCH sub-route.
    if method == "PATCH" and path.startswith("/api/conversations/"):
        conversation_patch_overrides = {
            "/archive": ("user", "conversation_archived", "User archived a conversation", "low"),
            "/unarchive": ("user", "conversation_unarchived", "User unarchived a conversation", "low"),
            "/title": ("user", "conversation_renamed", "User renamed a conversation", "low"),
            "/pin": ("user", "conversation_pin_toggled", "User pinned or unpinned a conversation", "low"),
            "/model": ("user", "conversation_model_pinned", "User changed the chat model for a conversation", "low"),
            "/agent": ("user", "conversation_agent_bound", "User bound a chat thread to an agent (or handed it back)", "low"),
        }
        for suffix, override in conversation_patch_overrides.items():
            if path.endswith(suffix):
                return override
        if "/messages/" in path:
            return ("user", "chat_message_edited", "User edited a chat message", "low")

    # Error-log state transitions (2026-05-25). Each action gets a distinct
    # classification so the agent's relationship-context can see what the
    # user actually did — the generic POST /api/logs catch-all classifies
    # everything as log_resolved, which loses the discrimination.
    if method == "POST" and path.startswith("/api/logs/"):
        # Audit-stale endpoint — classifies + optionally bulk-resolves
        # stale/transient rows. Read-only mode is low importance;
        # auto-resolve mode is the same architectural shape as
        # resolve-by-fingerprint (closes a class of rows in one call)
        # so it carries the same medium importance. We can't tell from
        # the path alone which mode the caller chose, so we classify
        # as medium uniformly — the activity event's details will carry
        # auto_resolved.count so the agent can see the actual scope.
        if path.endswith("/audit-stale"):
            return ("user", "log_audit_stale_run",
                    "User ran the stale-log audit", "medium")
        # Bulk-resolve-by-fingerprint — checked BEFORE the single-row
        # /resolve suffix so the more-specific path wins. The user is
        # closing a whole bug class in one call (e.g. after a fix ships);
        # medium importance because it's a structurally larger action
        # than resolving one row.
        if "/resolve-by-fingerprint/" in path:
            return ("user", "log_resolved_by_fingerprint",
                    "User bulk-resolved an error class by fingerprint", "medium")
        if path.endswith("/acknowledge"):
            return ("user", "log_acknowledged", "User acknowledged an error", "low")
        if path.endswith("/snooze"):
            return ("user", "log_snoozed", "User snoozed an error", "low")
        if path.endswith("/unsnooze"):
            return ("user", "log_unsnoozed", "User unsnoozed an error", "low")
        if path.endswith("/wontfix"):
            return ("user_override", "log_wontfix",
                    "User marked an error as wontfix", "medium")
        if path.endswith("/note"):
            return ("user", "log_noted", "User added a note to an error", "low")
        if path.endswith("/link"):
            return ("user", "log_linked", "User linked a fix to an error", "low")
        if path.endswith("/resolve"):
            return ("user", "log_resolved", "User resolved an error", "low")

    # Phase 8 (2026-04-30) — feedback resolve route is under
    # /api/wiki/feedback/{id}/resolve, NOT under /api/wiki/article. Match
    # it separately.
    if (
        method == "POST"
        and path.startswith("/api/wiki/feedback/")
        and path.endswith("/resolve")
    ):
        return ("user", "wiki_feedback_resolved_action",
                "User resolved a wiki feedback row", "low")

    # Taxonomy proposal verbs — under /api/wiki/taxonomy/proposals/<id>/...
    if method == "POST" and path.startswith("/api/wiki/taxonomy/proposals/"):
        if path.endswith("/approve"):
            return ("user", "taxonomy_approved",
                    "User approved a taxonomy proposal", "medium")
        if path.endswith("/reject"):
            return ("user_override", "taxonomy_rejected",
                    "User rejected a taxonomy proposal", "medium")

    # Unified-inbox sweep — clears every detector's pending pile and
    # re-runs each. The endpoint emits its own high-importance activity
    # event with full details (cleared/written per kind), so this row
    # is intentionally low to avoid double-toasting.
    if method == "POST" and path == "/api/proposals/refresh-all":
        return ("user", "proposals_refresh_all",
                "User cleared stale proposals and re-ran every detector",
                "low")

    # Phase 6 (2026-04-30) — dispatch-failure proposal dismissal sets a
    # cooldown. Distinct from the /reset action (approve retry) so the
    # decision log + activity stream show which one the user took.
    if (
        method == "POST"
        and path.startswith("/api/pipeline/dispatch-state/")
        and path.endswith("/cooldown")
    ):
        return ("user_override", "dispatch_state_cooldown",
                "User dismissed a stuck-KB proposal (cooldown set)", "medium")

    # Merchant settings edit (2026-05-29) — going-forward defaults +
    # extraction hints from the merchant convergence page. The {slug} is
    # mid-path so this can't be a static-prefix row; match the suffix here
    # BEFORE the generic PUT /api/finance/merchants prefix (which would
    # otherwise classify it as the lower-signal merchant_upserted).
    if (
        method == "PUT"
        and path.startswith("/api/finance/merchants/")
        and path.endswith("/settings")
    ):
        return ("user", "merchant_settings_updated",
                "User updated a merchant's defaults / extraction hints", "low")

    # Career listings — PATCH /listings/{slug}/status is the pipeline
    # transition (saved → applied → interviewing → offer/rejected/...).
    # MEDIUM importance because every transition is a real funnel-state
    # change worth surfacing in the agent's world model. The generic
    # PATCH /listings entry below in _CLASSIFICATION handles non-status
    # field patches at LOW importance — this override runs FIRST.
    if (
        method == "PATCH"
        and path.startswith("/api/career/listings/")
        and path.endswith("/status")
    ):
        return ("user", "career_listing_status_changed",
                "User moved a career listing through the pipeline", "medium")

    # Phase 3 Slice B: application status transitions get a distinct
    # action_name from the generic PATCH /applications (field patches at
    # LOW importance). Status transitions are higher-signal (draft →
    # preparing → submitted → withdrawn) so they surface in the agent's
    # world model at MEDIUM. Same shape as listings status above.
    if (
        method == "PATCH"
        and path.startswith("/api/career/applications/")
        and path.endswith("/status")
    ):
        return ("user", "career_application_status_changed",
                "User moved a career application through the preparation pipeline", "medium")

    # Phase 3 Slice B Part 2: JD gap analysis is a high-signal user
    # action (LLM call + vault write + status auto-promotion). MUST
    # match BEFORE the generic POST /api/career/applications prefix
    # row so it doesn't get classified as ``career_application_created``.
    if (
        method == "POST"
        and path.startswith("/api/career/applications/")
        and path.endswith("/analyze-gaps")
    ):
        return ("user", "career_application_analyzed",
                "User ran JD gap analysis for an application", "medium")

    # Phase 3 Slice C: CV + cover letter builders are similarly
    # high-signal (LLM call + binary vault write + status promotion).
    # Same precedence rationale — match BEFORE the generic POST row.
    if (
        method == "POST"
        and path.startswith("/api/career/applications/")
        and path.endswith("/build-cv")
    ):
        return ("user", "career_application_cv_built",
                "User built a tailored CV for an application", "medium")
    if (
        method == "POST"
        and path.startswith("/api/career/applications/")
        and path.endswith("/build-cover-letter")
    ):
        return ("user", "career_application_cover_letter_built",
                "User built a cover letter for an application", "medium")

    # AI relevance scoring (2026-06-01): one LLM call scores all items
    # against the JD. LOW importance — informational, no user-facing
    # deliverable, just refreshes cached scores.
    if (
        method == "POST"
        and path.startswith("/api/career/applications/")
        and path.endswith("/score-relevance")
    ):
        return ("user", "career_relevance_scored",
                "User ran AI relevance scoring for an application", "low")

    # POST /api/career/listings/from-url is the JD URL import flow (Phase 2.5).
    # Distinct from the generic POST /api/career/listings (manual creation):
    # the user pasted a URL, the agent fetched + LLM-extracted + created the
    # listing in one round-trip. MEDIUM importance — same as manual creation
    # because the outcome (a new listing in the user's pipeline) is identical;
    # the distinct action_name lets analytics tell apart manual vs. imported.
    if method == "POST" and path == "/api/career/listings/from-url":
        return ("user", "career_listing_imported_from_url",
                "User imported a career listing from a URL", "medium")

    # Collections Phase 1 (2026-06-11): item mutations live under
    # /api/collections/{slug}/items[/{item_slug}] — same prefix as the
    # collection-level CRUD rows in _CLASSIFICATION, so these overrides
    # MUST run first to give items distinct action_names. LOW importance:
    # item edits are routine data entry; collection schema changes (the
    # prefix rows) are the structural signal.
    if (
        method == "POST"
        and path.startswith("/api/collections/")
        and path.endswith("/items")
    ):
        return ("user", "collection_item_created",
                "User added an item to a collection", "low")
    if (
        method == "PATCH"
        and path.startswith("/api/collections/")
        and "/items/" in path
    ):
        return ("user", "collection_item_updated",
                "User updated a collection item", "low")
    if (
        method == "DELETE"
        and path.startswith("/api/collections/")
        and "/items/" in path
    ):
        return ("user_override", "collection_item_deleted",
                "User deleted a collection item", "low")

    # CV import — Word/PDF → preview → commit. Preview is read-only
    # (LOW importance — informational, no vault mutation). Commit creates
    # N items in one call (MEDIUM — bulk mutation, visible in the agent's
    # world model alongside individual item creations).
    if method == "POST" and path == "/api/career/items/import-cv/preview":
        return ("user", "career_cv_import_previewed",
                "User uploaded a CV for preview", "low")
    if method == "POST" and path == "/api/career/items/import-cv/commit":
        return ("user", "career_cv_import_committed",
                "User imported career items from a CV", "medium")

    # Stale-skill proposal verbs (Hermes-borrow #3, 2026-05-16 night).
    # SPECIAL CASE before the generic capability-proposal loop: approve
    # is HIGH importance (real vault mutation — archives the skill
    # directory), distinct from the other approve handlers which are
    # acknowledgment-only.
    if method == "POST" and path.startswith("/api/stale-skills/proposals/"):
        if path.endswith("/approve"):
            return ("user", "stale_skill_archived",
                    "User approved a stale-skill proposal (archived)",
                    "high")
        if path.endswith("/reject"):
            return ("user_override", "stale_skill_proposal_rejected",
                    "User kept a stale-skill (rejected archive proposal)",
                    "low")

    # Entity-identity proposal verbs (2026-06-11). SPECIAL CASE before the
    # generic capability-proposal loop: approve performs an actual graph
    # merge (reversible via the merge-audit panel) so it gets a distinct
    # action name; scan is a manual detector re-run (the service emits its
    # own detailed event — low here avoids double-toasting).
    if method == "POST" and path.startswith("/api/graph/identity-proposals"):
        if path.endswith("/scan"):
            return ("user", "entity_identity_scanned",
                    "User ran an entity-identity scan", "low")
        if path.endswith("/approve"):
            return ("user", "entity_identity_merged",
                    "User approved an entity-identity merge", "medium")
        if path.endswith("/reject"):
            return ("user_override", "entity_identity_rejected",
                    "User rejected an entity-identity merge proposal", "low")

    # Merchant-hint proposal verbs (Phase 2 self-learning, 2026-06-16).
    # SPECIAL CASE before the generic capability-proposal loop: approve
    # writes a per-merchant ``extraction_hints`` entry via MerchantResolver
    # (a real merchant mutation that the conditional re-extraction path
    # picks up on the next receipt from that merchant), distinct from the
    # acknowledgment-only approve handlers. Lives under
    # /api/finance/hint-proposals/<id>/{approve,reject} so it never collides
    # with the /api/finance/transactions rows in _CLASSIFICATION.
    if method == "POST" and path.startswith("/api/finance/hint-proposals/"):
        if path.endswith("/approve"):
            return ("user", "merchant_hint_approved",
                    "User approved a learned merchant extraction hint", "medium")
        if path.endswith("/reject"):
            return ("user_override", "merchant_hint_rejected",
                    "User rejected a learned merchant extraction hint", "low")

    # Receipt-exemplar proposal verbs (buyer-vs-seller self-learning,
    # 2026-06-28). SPECIAL CASE like merchant-hint above: approve appends a
    # lesson to the injectable approved store (read by the re-extraction
    # path); reject cooldowns the pattern. Lives under
    # /api/finance/exemplar-proposals/<id>/{approve,reject}.
    if method == "POST" and path.startswith("/api/finance/exemplar-proposals/"):
        if path.endswith("/approve"):
            return ("user", "receipt_exemplar_approved",
                    "User approved a learned buyer-vs-seller exemplar", "medium")
        if path.endswith("/reject"):
            return ("user_override", "receipt_exemplar_rejected",
                    "User rejected a learned buyer-vs-seller exemplar", "low")
    # Prune a previously-approved exemplar from the Finance Learning dashboard.
    if (method == "DELETE"
            and path.startswith("/api/finance/learning/exemplars/")):
        return ("user_override", "receipt_exemplar_pruned",
                "User pruned a learned buyer-vs-seller exemplar", "low")

    # Capability-gap proposal verbs (Rule 21 follow-throughs) — under
    # /api/{contract-actions,tools,agents}/proposals/<id>/{approve,reject}.
    # Approve = user decision (medium); reject = user_override (low).
    cap_proposal_prefixes = {
        "/api/contract-actions/proposals/":   "contract_action",
        "/api/contract-drift/proposals/":     "contract_drift",
        "/api/category-orphans/proposals/":   "category_orphan",
        "/api/email-style-rules/proposals/":  "email_style_rule",
        "/api/video-style-rules/proposals/":  "video_style_rule",
        "/api/video-style-studies/proposals/": "video_style_study",
        "/api/finance-duplicates/proposals/": "finance_duplicate",
        # Rule 21 people v2 (2026-08-27) — evidenced persons with no card.
        "/api/contact-candidates/proposals/": "contact_candidate",
        "/api/duplicate-articles/proposals/": "duplicate_article",
        "/api/shared-slugs/proposals/":       "shared_slug",
        "/api/library-duplicates/proposals/": "library_duplicates",
        "/api/pseudo-entity-stubs/proposals/": "pseudo_entity_stub",
        "/api/market-data-gaps/proposals/":   "market_data_gap",
        "/api/corporate-actions/proposals/":  "corporate_action",
        "/api/dividend-events/proposals/":    "dividend_event",
        "/api/ontology-predicates/proposals/": "ontology_predicate",
        "/api/calendar-promotions/proposals/": "calendar_promotion",
        "/api/calendar-overbookings/proposals/": "calendar_overbooking",
        "/api/remediation-gaps/proposals/":   "remediation_gap",
        "/api/tools/proposals/":              "tool",
        "/api/agents/proposals/":             "agent",
        "/api/skill-completeness/proposals/": "skill_completeness",
        "/api/model-catalog/proposals/":      "model_catalog",
        "/api/model-health/proposals/":       "model_health",
        "/api/integration-gaps/proposals/":   "integration_gap",
        "/api/lesson-gaps/proposals/":        "lesson_gap",
        "/api/guards-not-held/proposals/":    "guard_not_held",
        "/api/routine-suggestions/proposals/": "routine_suggestion",
        "/api/unused-apps/proposals/":        "unused_app",
        "/api/routine-blocked-offline/proposals/": "routine_blocked_offline",
        "/api/ollama-model-update/proposals/": "ollama_model_update",
        "/api/model-market/proposals/":       "model_market",
        "/api/model-release/proposals/":      "model_release",
        "/api/feature-liveness/proposals/":   "feature_liveness",
    }
    if method == "POST":
        for prefix, kind in cap_proposal_prefixes.items():
            if path.startswith(prefix):
                if path.endswith("/approve"):
                    return ("user", f"{kind}_proposal_approved",
                            f"User approved a {kind.replace('_', ' ')} proposal",
                            "medium")
                if path.endswith("/reject"):
                    return ("user_override", f"{kind}_proposal_rejected",
                            f"User rejected a {kind.replace('_', ' ')} proposal",
                            "low")
                if kind == "lesson_gap" and path.endswith("/expected"):
                    return ("user", "lesson_gap_proposal_marked_expected",
                            "User marked a repeated failure as expected, not a mistake",
                            "medium")
                # /refresh is a manual re-run of the detector — clears
                # stale entries + re-detects. User-initiated routine
                # action; the detector itself emits its own activity
                # event with details, so this row is "low" importance
                # to avoid double-toasting.
                if path.endswith("/refresh"):
                    return ("user", f"{kind}_proposals_refreshed",
                            f"User refreshed {kind.replace('_', ' ')} proposals",
                            "low")

    # Phase 3 — email-mention proposal verbs under
    # /api/email/pending-mentions/<id>/{approve,reject}. Approve emits
    # ``references`` triples (privacy-sensitive — user explicitly opted in).
    if method == "POST" and path.startswith("/api/email/pending-mentions/"):
        if path.endswith("/approve"):
            return ("user", "email_mentions_approved",
                    "User approved email-mention triples", "medium")
        if path.endswith("/reject"):
            return ("user_override", "email_mentions_rejected",
                    "User rejected email-mention proposal", "low")

    # Phase 5 — contact proposal verbs under
    # /api/contacts/pending/<id>/{approve,reject}. Approve registers the
    # contact as a `person` entity (explicit authority). Reject writes a
    # rejection marker so future Google syncs skip re-proposing.
    if method == "POST" and path.startswith("/api/contacts/pending/"):
        if path.endswith("/approve"):
            return ("user", "contact_approved",
                    "User approved contact as person entity", "medium")
        if path.endswith("/reject"):
            return ("user_override", "contact_rejected",
                    "User rejected contact proposal", "low")

    # Pass-3 — research_update apply path. Distinct from approve / reject
    # / dismiss (which are the triage verbs already classified by the
    # /api/research/proposal prefix row). Apply dispatches the editor
    # agent to mutate the vault, so it gets HIGH importance and a
    # dedicated action name so the agent sees it as a major user act.
    # Order matters: more-specific suffixes first (skip-apply,
    # retry-apply) so they don't fall through to the /apply branch.
    if (
        method == "POST"
        and path.startswith("/api/research/proposal/")
    ):
        if path.endswith("/skip-apply"):
            return ("user", "research_update_skip_applied",
                    "User marked a research update complete without dispatch",
                    "medium")
        if path.endswith("/retry-apply"):
            return ("user_override", "research_update_retry_applied",
                    "User reset an apply_failed proposal back to approved",
                    "medium")
        if path.endswith("/apply"):
            return ("user", "research_update_applied",
                    "User dispatched the editor to apply a research update", "high")

    # KB pipeline sub-actions: /api/kb/{slug}/{verb}. We want these to
    # register as specific knowledge events, not inherit the generic
    # "kb_created" classification from the /api/kb prefix row.
    kb_verb_overrides = {
        "/ingest":      ("knowledge", "kb_ingest_requested",  "User triggered ingest",       "medium"),
        "/compile":     ("knowledge", "kb_compile_requested", "User triggered compile",      "medium"),
        "/reflect":     ("knowledge", "kb_reflect_requested", "User triggered reflect",      "medium"),
        "/lint":        ("knowledge", "kb_lint_requested",    "User triggered lint",         "low"),
        "/job":         ("knowledge", "kb_wiki_job",          "User ran wiki job",           "medium"),
        "/snapshot":    ("knowledge", "kb_snapshot",          "User snapshotted KB",         "low"),
        "/repair":      ("knowledge", "kb_repaired",          "User ran KB repair",          "low"),
        "/repair-citations": ("knowledge", "kb_citations_repaired", "User ran citation repair", "medium"),
        "/repair-classifications": ("knowledge", "kb_classifications_repaired", "User ran classification repair", "medium"),
        "/repair-library-paths": ("knowledge", "kb_library_paths_repaired", "User ran library path repair", "medium"),
        "/migrate-wiki-articles": ("knowledge", "kb_wiki_migrated", "User migrated wiki to taxonomy layout", "medium"),
        "/migrate-to-taxonomy": ("knowledge", "kb_taxonomy_migration", "User ran full scope-2 taxonomy migration", "high"),
        "/scrape":      ("knowledge", "kb_scrape_requested",  "User triggered scrape",       "medium"),
        "/synthesize":  ("knowledge", "kb_synthesize",        "User triggered synthesis",    "medium"),
        "/sync-projects": ("knowledge", "kb_sync_projects",   "User synced KB with projects","low"),
        "/library/reorganize": ("knowledge", "kb_library_reorganized", "User reorganized KB library", "medium"),
        # News watcher — manual tick + config writes
        "/news-watch":       ("knowledge", "news_watch_configured", "User configured news watcher", "medium"),
        "/news-watch/tick":  ("knowledge", "news_watch_ticked",     "User triggered news watcher tick", "medium"),
    }
    if method == "POST" and path.startswith("/api/kb/") and not path.startswith("/api/kb/inbox"):
        for suffix, override in kb_verb_overrides.items():
            if path.endswith(suffix):
                return override

    # Phase 6 (2026-04-28) — `/api/skills/<name>/export` is a per-skill
    # tarball stream. The user actively shares a skill out of their
    # vault to the agentskills.io ecosystem; low-importance because
    # nothing in the vault changes (read-only export of one skill's
    # current frontmatter + body), but it IS a user action with
    # downstream visibility (someone else may consume the artifact).
    if (
        method == "POST"
        and path.startswith("/api/skills/")
        and path.endswith("/export")
        and not path.endswith("/_all/export")  # reserved for a future bulk-export
    ):
        return ("user", "skill_exported", "User exported a skill", "low")

    # Entity retype (Phase 1b) — /api/graph/entity/{slug}/retype. The user
    # corrects a mistyped entity_type (the write-once person-default residue).
    # user_override because it overrides the type the extraction pipeline
    # assigned; medium because it reshapes graph inference for that entity.
    if (
        method == "POST"
        and path.startswith("/api/graph/entity/")
        and path.endswith("/retype")
    ):
        return ("user_override", "entity_retyped", "User corrected an entity's type", "medium")

    # PUT overrides under /api/kb/{slug}/library/ — config changes, not renames.
    if method == "PUT" and path.endswith("/library/layout") and path.startswith("/api/kb/"):
        return ("knowledge", "kb_library_layout_changed",
                "User changed KB library layout", "medium")

    # §9.4 MCP review flow — security-relevant trust decisions. These need
    # specific classifiers so they don't inherit the generic `mcp_toggled`
    # from the `/api/mcp/servers` prefix row. Approve is a user decision;
    # reject is a user_override (the user said no to something previously
    # connected or pending).
    if method == "POST" and path.startswith("/api/mcp/servers/"):
        if path.endswith("/review/approve"):
            return ("user", "mcp_server_reviewed",
                    "User approved MCP server tools after review", "high")
        if path.endswith("/review/reject"):
            return ("user_override", "mcp_server_review_rejected",
                    "User rejected MCP server at review gate", "high")
        # Layer 4 — manual circuit-breaker reset. The user has decided the
        # upstream issue is resolved and is overriding the auto-recovery
        # wait. Classed as user_override so it appears in the agent's
        # world model alongside other "user reversed an automated decision"
        # events.
        if path.endswith("/reset-circuit"):
            return ("user_override", "mcp_circuit_reset",
                    "User manually reset MCP circuit breaker", "medium")

    # Chat sub-actions: edit a user message OR regenerate the assistant
    # reply. Both are user mutations of agent output that need to be
    # visible in /activity AND /decisions — Rule #13. Without these the
    # generic PATCH /api/conversations prefix would mis-classify the
    # message edit as an archive event, and POST /regenerate would fall
    # through entirely.
    if (
        method == "PATCH"
        and path.startswith("/api/conversations/")
        and "/messages/" in path
    ):
        return ("user", "chat_message_edited",
                "User edited a chat message", "medium")
    if (
        method == "POST"
        and path.startswith("/api/conversations/")
        and path.endswith("/regenerate")
    ):
        return ("user", "chat_regenerated",
                "User regenerated assistant reply", "medium")
    # Switch between sibling replies (message branching). Must precede the
    # generic POST /api/conversations prefix row, which would mis-classify
    # this as a generic conversation_action.
    if (
        method == "POST"
        and path.startswith("/api/conversations/")
        and "/messages/" in path
        and path.endswith("/branch")
    ):
        return ("user", "chat_branch_switched",
                "User switched to a different reply branch", "low")

    # Task PUT disambiguation: /api/tasks/{slug}/project = reassign (existing),
    # /api/tasks/{slug} (no suffix) = description/body update (new). The prefix
    # row "PUT /api/tasks → task_reassigned" classifies both alike, so override
    # the no-suffix variant here as a body-update event.
    if method == "PUT" and path.startswith("/api/tasks/") and not path.endswith("/project") and not path.endswith("/agent"):
        return ("user", "task_updated", "User edited task body", "low")

    # Focus-session sub-actions: the prefix row "POST /api/focus" classifies
    # everything alike; split by trailing segment so the agent's world model
    # distinguishes starting a timer from stopping one. All low — the rich
    # medium-importance completion event comes from FocusService itself.
    if method == "POST" and path.startswith("/api/focus/"):
        for suffix, action, summary in (
            ("/start", "focus_session_started", "User started a focus session"),
            ("/pause", "focus_session_paused", "User paused a focus session"),
            ("/resume", "focus_session_resumed", "User resumed a focus session"),
            ("/stop", "focus_session_stopped", "User stopped a focus session"),
        ):
            if path.endswith(suffix):
                return ("user", action, summary, "low")

    # Kanban sub-actions (P0 from plan-performance-roadmap.md, 2026-05-08).
    # /archive on a board (toggle archived state); /move on a task (column
    # transition). Both need their own action_type so the agent's world
    # model + decision log distinguish them from create/update.
    if method == "POST" and path.startswith("/api/kanban/boards/") and path.endswith("/archive"):
        return ("user", "kanban_board_archived",
                "User archived or restored a Kanban board", "medium")
    if method == "POST" and path.startswith("/api/kanban/tasks/") and path.endswith("/move"):
        return ("user", "kanban_task_moved",
                "User moved a Kanban task to a new column", "low")
    # v2 (2026-05-11 evening) — worker-loop sub-actions. Each suffix gets its
    # own action_type so /decisions can tell claim from heartbeat from
    # complete from fail. claim/heartbeat/complete/fail are typically agent-
    # initiated (the agent's worker poll loop) so we tag actor "user" but
    # importance varies — complete is medium (real progress), fail is
    # medium (interesting), heartbeat is low (noisy), claim is low.
    kanban_v2_overrides = {
        "/claim":     ("user",          "kanban_task_claimed",       "Worker claimed a Kanban task",          "low"),
        "/heartbeat": ("user",          "kanban_task_heartbeated",   "Worker heartbeated a Kanban task",      "low"),
        "/complete":  ("user",          "kanban_task_completed",     "Worker completed a Kanban task",        "medium"),
        "/fail":      ("user",          "kanban_task_failed",        "Worker failed a Kanban task",           "medium"),
        "/retry":     ("user_override", "kanban_task_retry_requested","User retried a dead-lettered task",    "medium"),
    }
    if method == "POST" and path.startswith("/api/kanban/"):
        for suffix, override in kanban_v2_overrides.items():
            if path.endswith(suffix):
                return override
        if path == "/api/kanban/reclaim":
            return ("user", "kanban_reclaim_triggered",
                    "User triggered a Kanban zombie-reclaim sweep", "medium")

    # Goal pursuit sub-actions: /api/goals/{slug}/pursuit/{verb}. The route
    # handlers log their own richer events via ActivityLogger; these entries
    # exist so the symmetry test doesn't flag the paths as inheriting the
    # generic /api/goals `goal_created` classification.
    goal_pursuit_overrides = {
        "/pursuit/raise-trust": ("user_override", "goal_trust_raised",    "User raised trust for a goal",       "high"),
        "/pursuit/override":    ("user_override", "goal_trust_override",  "User toggled goal trust override",   "high"),
        "/pursuit/reset":       ("user_override", "goal_pursuit_reset",   "User reset goal pursuit",            "medium"),
        "/pursuit/start":       ("user",          "goal_pursuit_started", "User started goal pursuit",          "medium"),
        "/pursuit/pause":       ("user",          "goal_pursuit_paused",  "User paused goal pursuit",           "medium"),
        "/pursuit/dispatch-now":("user",          "goal_pursuit_dispatched","User dispatched goal pursuit immediately","medium"),
        "/shape":               ("user",          "goal_shape_requested", "User requested shape proposals",     "low"),
    }
    if method == "POST" and path.startswith("/api/goals/"):
        for suffix, override in goal_pursuit_overrides.items():
            if path.endswith(suffix):
                return override
        # Pending-questions routes (Ship 3). Answer is a user action;
        # POST /questions is the manual/debug path that also covers
        # the agent's own writes (though those are inside a skill
        # correlation, not an API request).
        if path.endswith("/answer"):
            return ("user", "goal_question_answered", "User answered agent's question", "medium")
        if path.endswith("/questions"):
            return ("system", "goal_question_asked", "Question queued on goal", "medium")
        # Ship 4 PDCA routes
        if path.endswith("/metric/observation"):
            return ("user", "metric_observation_recorded", "Metric observation recorded", "low")
        if path.endswith("/retrospectives"):
            return ("system", "retrospective_submitted", "Retrospective submitted", "medium")
        if path.endswith("/apply"):
            return ("user", "retrospective_applied", "Owner applied retrospective decision", "medium")
        if path.endswith("/milestones"):
            return ("user", "milestone_added", "Milestone added to goal", "low")
        if path.endswith("/complete"):
            return ("user", "milestone_completed", "Milestone completed", "medium")
    if method == "DELETE" and path.startswith("/api/goals/") and "/milestones/" in path:
        return ("user", "milestone_deleted", "Milestone deleted", "low")
    if method == "PATCH" and path.startswith("/api/goals/"):
        if path.endswith("/pursuit/domain"):
            return ("user", "goal_domain_changed", "User changed goal trust domain", "medium")
        if path.endswith("/pursuit"):
            return ("user", "goal_pursuit_config", "User updated goal pursuit config", "medium")

    if method == "POST" and path.startswith("/api/agent-executions/"):
        if path.endswith("/cancel"):
            return (
                "user_override",
                "agent_execution_cancelled",
                "User cancelled an external agent",
                "high",
            )
        if path.endswith("/continue"):
            return (
                "user",
                "agent_execution_continued",
                "User resumed or switched an external agent",
                "medium",
            )
        if path.endswith("/patch-proposal/request-review"):
            return (
                "user",
                "agent_patch_review_requested",
                "Owner requested review of an exact agent patch",
                "high",
            )
        if path.endswith("/patch-proposal/apply"):
            return (
                "user",
                "agent_patch_applied",
                "Owner applied an exact approved agent patch",
                "high",
            )

    best: tuple[tuple[int, int], tuple[str, str, str, str]] | None = None
    for m, prefix, category, action, summary, importance in _CLASSIFICATION:
        if m != method:
            continue
        score = _prefix_score(prefix, path)
        if score is None:
            continue
        if best is None or score > best[0]:
            best = (score, (category, action, summary, importance))
    return best[1] if best else None


@lru_cache(maxsize=4096)
def _split(value: str) -> tuple[str, ...]:
    return tuple(seg for seg in value.split("/") if seg)


def _prefix_score(prefix: str, path: str) -> tuple[int, int] | None:
    """Segment-wise prefix match. Returns a specificity score, or None.

    ``{placeholder}`` segments match any ONE segment, which is what makes rows
    like ``/api/finance/transactions/{txn_id}/approve`` able to fire at all.
    Before this, matching was a literal ``path.startswith(prefix)`` and every
    row carrying a brace was DEAD — 14 of them, and not harmlessly: approving
    a draft fell through to the generic ``POST /api/finance/transactions`` row
    and was recorded as "User recorded a transaction by hand (no receipt)".
    A fabricated action in the agent's world model is worse than no event
    (Rule 13), and the same reasoning is already written into the
    conversation-PATCH override above.

    Matching is on SEGMENT boundaries, so ``/api/finance/merchants`` no longer
    matches a hypothetical ``/api/finance/merchants-archive``. Every real route
    is segment-aligned, and the differential test pins that this changed no
    existing classification.

    Score is ``(segments matched, literal segments matched)`` so a longer rule
    beats a shorter one, and at equal length a literal beats a placeholder —
    ``/transactions/{id}/approve`` loses to a hypothetical static row for the
    same shape, which is the ordering the bespoke ``if`` blocks above encode
    by hand.
    """
    rule = _split(prefix)
    actual = _split(path)
    if len(rule) > len(actual):
        return None
    literals = 0
    # strict=False is deliberate: `rule` is a PREFIX of `actual` (the length
    # guard above allows it to be shorter), so pairing must stop at the rule's
    # end rather than demand equal lengths.
    for want, got in zip(rule, actual, strict=False):
        if want.startswith("{") and want.endswith("}"):
            continue
        if want != got:
            return None
        literals += 1
    return (len(rule), literals)


class ActivityMiddleware(BaseHTTPMiddleware):
    """Log every successful mutating user action to ActivityLogger.

    Runs AFTER the request handler so we only log successful (2xx) outcomes.
    Non-mutating methods (GET/HEAD/OPTIONS) are bypassed immediately. Webhooks,
    exempt paths, and unclassified routes pass through without logging.
    """

    async def dispatch(self, request: Request, call_next) -> Response:  # noqa: ANN001
        method = request.method

        # Only mutating methods
        if method not in ("POST", "PUT", "PATCH", "DELETE"):
            return await call_next(request)

        path = request.url.path

        # Exempt prefixes
        if any(path.startswith(p) for p in _EXEMPT_PREFIXES):
            return await call_next(request)

        # Webhooks / incoming channel traffic — not user actions
        if "/webhook" in path or "/incoming" in path:
            return await call_next(request)

        # Run the handler first — we only log successful outcomes
        response = await call_next(request)

        if response.status_code >= 300:
            return response

        activity = getattr(request.app.state, "activity_logger", None)
        if activity is None:
            return response

        # A handler that recorded its OWN event (with the details only it knows —
        # a token id, the certificate names) sets this flag; the generic row for
        # the same path would be a second copy of the same action, and at high
        # importance a second heads-up. The row stays in the table (it is the
        # Rule-13 map and the reachability guard reads it); only the emit is skipped.
        if getattr(request.state, "activity_recorded", False):
            return response

        classification = _classify(method, path)
        if classification is None:
            return response

        category, action, summary, importance = classification
        try:
            activity.log(
                category=category,
                action=action,
                summary=summary,
                details={"method": method, "path": path, "status": response.status_code},
                importance=importance,
            )
            activity.record_user_activity("api")
        except Exception:
            log.debug("Failed to record activity for %s %s", method, path, exc_info=True)

        return response
