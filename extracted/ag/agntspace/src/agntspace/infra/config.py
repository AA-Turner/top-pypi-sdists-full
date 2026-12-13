"""Application settings — split app home from vault data.

Two distinct locations:
  ~/.agntspace/                       ← app_dir (FIXED — config, credentials, logs, db)
  │   ├── config.toml
  │   ├── credentials.json
  │   ├── agntspace.db
  │   └── logs/

  User's Folder/                      ← root_dir (user's choice — vault data)
  ├── agntspace-inbox/                ← drop zone
  ├── agntspace-journal/              ← user journal + agent observations
  ├── agntspace-knowledge/            ← knowledge bases
  ├── agntspace-projects/             ← projects + tasks + goals
  ├── agntspace/                      ← vault_dir (agent internals)
  │   ├── system/                     ← identity, skills, agents, security
  │   └── memory/                     ← MEMORY.md, graph, summaries
  ├── User's Notes/                   ← UNTOUCHED
  └── anything else/                  ← UNTOUCHED

When root_dir is an external folder, config stays at home, data goes there.
"""

from __future__ import annotations

import logging
import os
import tomllib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger(__name__)

# Warn-once state for the retired [storage].search_backend knob. Config is
# re-read on hot-reload, so an unguarded warning would repeat forever.
_warned_search_backend = False


def _warn_retired_search_backend(value: str) -> None:
    """Tell the operator their `[storage] search_backend` setting does nothing.

    Retired 2026-07-23 with the legacy search substrate. Silence would be worse
    than noise here: someone who set ``"legacy"`` believes a fallback store is
    armed, and it no longer exists.
    """
    global _warned_search_backend
    if _warned_search_backend:
        return
    _warned_search_backend = True
    log.warning(
        "config.toml sets [storage] search_backend = %r — that setting is "
        "RETIRED and ignored. vault_search.db is the only search store since "
        "2026-07-23; remove the line to silence this.", value,
    )


class ScheduleSettings(BaseModel):
    """Background automation intervals and timing."""

    heartbeat_seconds: int = 900
    # Minimum seconds between autonomous goal-pursuit dispatches. Independent
    # of heartbeat cadence so the heartbeat can run faster (fresher insights,
    # faster LLM-health checks, quicker SkillSchool learning) without turning
    # goal pursuit into a busy worker.
    #
    # Cadence dial-back (2026-06-15 cosmic-voice): goal-pursuit is the single
    # heaviest RECURRING background LLM job during waking hours — it dispatches
    # an agent (a full capable-tier turn). On a single local Ollama model
    # shared across web/worker/scheduler in multiplexed mode, an already-STARTED
    # inference cannot be preempted, so a voice turn that arrives mid-dispatch
    # eats that spike. The cross-process user-active marker defers goal-pursuit
    # BEFORE it starts (and leaves the timestamp so it retries when idle), but
    # the unpreemptable window is one inference per fire. Doubling 900 -> 1800
    # halves that window at zero functional cost (goals still get pursued, just
    # paced at one dispatch per 30 min). Tune via [schedule] in config.toml.
    goal_pursuit_seconds: int = 1800
    scheduler_seconds: int = 180
    morning_hour: int = 7
    evening_hour: int = 21
    weekly_compaction_day: int = 6
    auto_launch: bool = False  # auto-start background services on server boot
    timezone: str = ""  # IANA timezone (e.g. "Europe/Stockholm"); empty = auto-detect


class I18nSettings(BaseModel):
    """Internationalization settings."""

    locale: str = "en"  # en, sv, etc.


class LLMSettings(BaseModel):
    """LLM provider configuration."""

    mode: str = "cloud"
    cloud_provider: str = "anthropic"
    cloud_model: str = "claude-sonnet-4-20250514"
    quality_profile: str = "balanced"  # quality, balanced, economy
    local_provider: str = "ollama"
    local_model: str = "llama3"
    fallback_model: str = ""  # e.g. "openai/gpt-5.4" — used when primary fails


# The app home — config, credentials, logs. FIXED at ~/.agntspace on a
# person's own machine; AGNTSPACE_HOME overrides it, which is the documented
# input for a container (bots B6 half 2, 2026-09-07): a bind-mounted /data
# is the only thing that outlives the container, so everything the app
# must keep goes there. Every reader of the app home goes through this
# function — a second `Path.home() / ".agntspace"` is a second place for
# the container to lose its config (bind.py had one; the image never booted).
APP_HOME_ENV = "AGNTSPACE_HOME"


def app_home() -> Path:
    raw = os.environ.get(APP_HOME_ENV, "").strip()
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".agntspace"


class Settings(BaseSettings):
    """Root application settings.

    app_dir:   ~/.agntspace/ — FIXED, never moves with the vault. Config, creds,
               logs. AGNTSPACE_HOME overrides it (containers; see app_home()).
    root_dir:  user's chosen folder (may == home, or an external vault).
    vault_dir: root_dir/agntspace/ — identity, journal, wiki, KB, etc.
    """

    model_config = SettingsConfigDict(
        env_prefix="AGNTSPACE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Root directory — the user's chosen folder for vault data
    root_dir: Path = Field(default_factory=lambda: Path.home())
    host: str = "127.0.0.1"
    port: int = 8000
    # Remote access (2026-09-07). trust_proxy: a reverse proxy sits in front —
    # uvicorn trusts X-Forwarded-* from ANY peer and the access gate stops
    # exempting loopback (the proxy's own address). client_url: where the CLI
    # on THIS machine should talk to, when that is another node ([client] url
    # / AGNTSPACE_URL); empty = this server's own bind address.
    trust_proxy: bool = False
    client_url: str = ""
    # Half 2 (D8): the names the HTTPS listener's certificate carries besides
    # loopback — `[server] tls_names = ["nas.local", "192.168.1.10"]`. Non-empty
    # = this node serves TLS itself, and a remote credential over plain HTTP
    # is refused. client_ca_cert: the PEM this machine's CLI trusts for the
    # node it talks to (`agntspace remote set --ca`), `[client] ca_cert`.
    tls_names: list[str] = Field(default_factory=list)
    # Remote-node N2 (2026-09-08): this AgntSpace PARKED — its vault moved to
    # `moved_to` at `moved_at`; channels, routines and watchers stay off here
    # until Roll back (process_mode.set_parked). `pending_import`: a staged
    # vault the next start swaps in (vault_move.apply_pending_import).
    parked: bool = False
    moved_to: str = ""
    moved_at: str = ""
    pending_import: str = ""
    client_ca_cert: str = ""
    llm: LLMSettings = Field(default_factory=LLMSettings)
    schedule: ScheduleSettings = Field(default_factory=ScheduleSettings)
    i18n: I18nSettings = Field(default_factory=I18nSettings)

    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    xai_api_key: str = Field(default="", alias="XAI_API_KEY")

    # Whether root_dir was explicitly configured (vs home default)
    root_explicit: bool = False

    # ── Outlook add-in ────────────────────────────────────────────────
    # Outlook refuses to load an add-in served over plain HTTP, so the web
    # process runs a second TLS listener over the SAME app (see the lifespan
    # in main.py and infra/tls.py). Enabled by default because the cost when
    # unused is one idle socket, while the cost of it being off is an add-in
    # that cannot be installed and no obvious reason why.
    addin_https_enabled: bool = True
    addin_https_port: int = 8443

    # Allow the agntspace.com-hosted copy of the add-in to POST to this local
    # server. OFF by default and it should stay off for local installs: the
    # server has no authentication, so trusting a remote origin for a
    # state-changing route means any page on that origin can reach every
    # user's vault. Only the single email-capture route is ever exempted, and
    # only when this is true — see api/websocket/origin.py.
    addin_allow_hosted_origin: bool = False

    # ── Agent-mediated flows (Rule #17) ──
    # When true, background flows (watcher, heartbeat, cron, webhooks) route
    # their work through ``Agent.invoke_skill()`` instead of calling service
    # methods directly. The agent dispatches to the right specialist via the
    # orchestrator, and the mutation counter verifies real work happened.
    # When false, background flows fall back to direct service calls — this
    # is the legacy path, kept as a safety valve during migration.
    # Default: true — the migration is staged, new callers should assume on.
    agent_mediated_flows: bool = True

    # Narrow the tool list a CLOUD model is offered on a main-agent turn to the
    # namespaces the turn is about, plus request_tools to ask for the rest
    # (agent/cloud_tools.py). Off by default until measured; config.toml
    # [agent] narrow_cloud_tools = true turns it on.
    narrow_cloud_tools: bool = False

    # Subscription-backed vendor runtimes are additive and explicitly opt-in.
    # Turning this off blocks new starts/failovers but retains run history,
    # account metadata and every native API/local workflow.
    subscription_agents_enabled: bool = False
    subscription_agent_backends: list[str] = Field(default_factory=lambda: ["codex"])

    # ── Process mode (Phase 2 of the process split, 2026-05-11) ─────────
    # Which kind of process is this? The default ``singleton`` means one
    # Python process per vault serving HTTP + draining the work queue +
    # running cron + polling watchers (the only behavior the codebase
    # supports today). The future ``web`` / ``worker`` / ``scheduler``
    # modes restrict THIS process to a subset of those responsibilities;
    # the others run as sibling processes.
    #
    # Resolved through ``infra.process_mode.current_mode()`` which gives
    # the env-var ``AGNTSPACE_PROCESS_MODE`` precedence over this field
    # so the future ``agntspace worker`` CLI entry point can override
    # at spawn time without rewriting config.
    process_mode: str = "singleton"

    # [storage].graph_backend — SQL-primary storage Phase 1.
    # "sqlite" → the in-memory KnowledgeGraph loads from graph.db (SQL is the
    #           source of truth); triples.json/entities.json are an EXPORT of
    #           it and the fail-open fallback. DEFAULT since 2026-09-07: the
    #           owner-vault soak (config-pinned sqlite since 2026-08-23) held
    #           exact parity on the day of the flip (3,075 = 3,075 rows), and
    #           under the json default a multiplexed stack was last-writer-wins
    #           on triples.json itself. An install upgrading with an empty
    #           graph.db is seeded from the JSON once at boot (main.py).
    # "json"   → the legacy read path; still selectable, retained per
    #           Requirement #1 (never retire the old substrate in the release
    #           that flips the read). See tasks/plan-sql-primary-storage.md.
    graph_backend: str = "sqlite"

    # NOTE — there is deliberately no `search_backend` field any more. The
    # legacy substrate it selected (vault_fts / vault_index / vault_embeddings
    # + the hnswlib blend) was retired after its soak gate passed 2026-07-23;
    # vault_search.db is the only search store, so the knob had exactly one
    # meaningful value. A config that still sets it gets a one-time warning
    # from `_apply_toml` rather than a silent no-op.

    # [storage].articles_backend — SQL-primary storage Phase 3 slice 3.3 read-flip.
    # "files"  → wiki reads walk markdown files / the in-memory article cache
    #            (current default — zero behavior change).
    # "sqlite" → wiki reads hit articles.db (metadata + article_links edges) when
    #            that substrate is live. Falls back to the file path on any miss.
    #            Default flips after a soak (later slice).
    articles_backend: str = "files"

    # [storage].journal_backend — SQL-primary storage Phase 4 slice 4.3 read-flip.
    # "files"  → journal/memory reads walk markdown files (current default — zero
    #            behavior change).
    # "sqlite" → journal/memory reads hit journal.db (entries / notes / daily /
    #            summaries / pending) when that substrate is live. Falls back to
    #            the file path on any miss. Default flips after a soak (later slice).
    journal_backend: str = "files"

    # [storage].input_index — the Recall Floor (input-awareness, 2026-06-24).
    # When True, chat + channel messages from the `messages` table are indexed
    # into vault_fts (and, later, the embeddings tier) so chat-time retrieval
    # can reach past conversation turns — not just the rolling in-context
    # buffer. Default False (additive, opt-in) until the floor is wired
    # end-to-end and soaked. Strangler-fig: flag → soak → flip → retain.
    input_index: bool = False

    # ── App home: FIXED at ~/.agntspace/ — config, credentials, logs ──

    @property
    def app_dir(self) -> Path:
        """The app home: ~/.agntspace/, or AGNTSPACE_HOME when set (containers)."""
        return app_home()

    @property
    def config_path(self) -> Path:
        return self.app_dir / "config.toml"

    @property
    def db_path(self) -> Path:
        """Database lives INSIDE the vault — each vault owns its data.

        Conversations, decisions, dispatch logs, canvas items are vault-
        specific content and must travel with the vault folder. Switching
        vaults naturally switches databases — no purge logic needed.

        The old location (~/agntspace/agntspace.db) is migrated on first
        boot via ``_migrate_shared_db()`` in main.py.
        """
        return self.vault_dir / "agntspace.db"

    @property
    def shared_db_path(self) -> Path:
        """Legacy shared DB path. Used only for one-time migration."""
        return self.app_dir / "agntspace.db"

    @property
    def decisions_db_path(self) -> Path:
        """DecisionLogger lives in its OWN SQLite file (split from agntspace.db
        on 2026-04-30) so KB-pipeline writers can't lock the audit trail.

        Same vault folder, separate file. Each SQLite db has its own writer
        lock — sibling files don't contend. Idempotent boot-time migration in
        ``_migrate_decision_log_to_audit_db()`` copies any rows still living
        in ``agntspace.db`` over (INSERT OR IGNORE keyed on the original id).
        """
        return self.vault_dir / "audit.db"

    @property
    def finance_db_path(self) -> Path:
        """FinanceLedger + MerchantResolver live in their OWN SQLite file
        (split from agntspace.db on 2026-05-05, third-pass after audit.db
        and automation.db) so receipt ingest + ledger commits don't share
        a writer lock with the KB pipeline.

        Receipt ingest is bursty — Telegram photo intercept + OCR/vision
        LLM + ledger commit runs in a tight critical path. While the KB
        pipeline is mid-compile and holding the agntspace.db writer lock,
        the ledger commit was timing out at 30s busy_timeout and the
        receipt was silently lost (the canonical 2026-04-29 BAUHAUS
        incident). Splitting it off gives finance its own independent
        writer lock.

        Idempotent boot-time migration via
        ``infra.finance_db.migrate_finance_to_finance_db`` walks all five
        finance_* tables parents-first.
        """
        return self.vault_dir / "finance.db"

    @property
    def investor_db_path(self) -> Path:
        """The Investor subsystem lives in its OWN SQLite file.

        Price and FX ingestion is the burstiest writer in the product — a daily
        bar append across every held instrument, or a multi-year backfill when a
        symbol is added, is thousands of rows in one pass. On agntspace.db that
        would queue behind the KB pipeline's writer lock exactly as the ledger
        commit used to before the finance split (the 2026-04-29 BAUHAUS
        incident). It is also *append-mostly timeseries*, the opposite shape to
        agntspace.db's read-modify-write state.

        Three processes write it: scheduler (refresh crons), worker (backfill
        via the work queue) and web (routes + agent tools), so an independent
        writer lock is what keeps a backfill from stalling a portfolio page.

        No boot-time migration: nothing has ever written an ``investor_*`` table
        elsewhere, so unlike finance.db / audit.db / automation.db there is no
        legacy copy to move. See ``infra/investor_db.py``.
        """
        return self.vault_dir / "investor.db"

    @property
    def automation_db_path(self) -> Path:
        """WorkQueue lives in its OWN SQLite file (split from agntspace.db
        on 2026-04-30, second-pass after audit.db) so KB-pipeline writers
        can't starve job dispatches.

        ``work_queue`` is a medium-frequency mutating table — every job
        firing UPDATEs status from pending → running, then later again to
        completed/failed/dead_letter. On heavy vaults the KB compile +
        entity_registry + graph saves on agntspace.db were holding the
        write lock long enough that work_queue UPDATEs timed out at the
        30 s busy_timeout, and the queue never made progress. Splitting
        it off gives the pipeline its own independent writer lock.

        Idempotent boot-time migration via
        ``infra.automation_db.migrate_work_queue_to_automation_db``.
        """
        return self.vault_dir / "automation.db"

    @property
    def graph_db_path(self) -> Path:
        """The knowledge graph lives in its OWN SQLite file (SQL-primary
        storage Phase 1, see ``tasks/plan-sql-primary-storage.md``).

        First substrate of the markdown-to-SQL inversion: ``entities.json``
        + ``triples.json`` materialize into ``entities`` / ``entity_aliases``
        / ``triples`` tables here. Sibling file = independent writer lock, so
        KB-pipeline contention on ``agntspace.db`` cannot starve graph writes.

        Backfill via ``infra.graph_db.backfill_graph_to_sqlite`` (TRUNCATE-
        then-load from the JSON source of truth during the Phase 1 dual-write
        soak, before reads flip).
        """
        return self.vault_dir / "graph.db"

    @property
    def search_db_path(self) -> Path:
        """Unified vector + FTS store (SQL-primary storage Phase 2).

        `sqlite-vec` `vec0` vectors (+ FTS5 mirror in a later slice) in their
        OWN file → independent writer lock, per the per-substrate-lock
        convention that gave the graph its own `graph.db`. Schema in
        `infra/search_db.py`. ADDITIVE in slice 2.1 — nothing reads from it yet;
        search still runs through the legacy 70/30 blend until the read-flip.
        """
        return self.vault_dir / "vault_search.db"

    @property
    def articles_db_path(self) -> Path:
        """Wiki article metadata + backlinks (SQL-primary storage Phase 3).

        Article metadata (typed columns + markdown body + lossless `data` JSON)
        and `[[wikilink]]` edges in their OWN file → independent writer lock,
        per the per-substrate-lock convention (same as `graph.db`). Schema in
        `infra/articles_db.py`. ADDITIVE in slice 3.1 — nothing reads from it
        yet; the wiki API still reads markdown files until the read-flip (3.3).
        """
        return self.vault_dir / "articles.db"

    @property
    def journal_db_path(self) -> Path:
        """Journal + memory prose (SQL-primary storage Phase 4).

        Journal entries / per-note files / daily memory / rolling summaries +
        archives / pending memory updates (typed columns + body + lossless
        `frontmatter_json`) in their OWN file → independent writer lock, per the
        per-substrate-lock convention (same as `graph.db` / `articles.db`). The
        tight daily-cycle read-write loop over journal+memory can't be starved by
        an unrelated writer on `agntspace.db`. Schema in `infra/journal_db.py`.
        ADDITIVE in slice 4.1 — nothing reads from it yet; the journal/memory API
        still reads markdown files until the read-flip (4.3).
        """
        return self.vault_dir / "journal.db"

    @property
    def collections_db_path(self) -> Path:
        """Collections item INDEX (Collections Phase 2, 2026-06-11).

        DERIVED projection of the markdown items under
        ``agntspace-collections/`` — markdown stays source of truth
        (deliberately NOT an SQL-primary inversion; see
        ``infra/collections_db.py`` for the posture). Sibling file =
        independent writer lock per the db-split discipline.
        """
        return self.vault_dir / "collections.db"

    @property
    def calendar_db_path(self) -> Path:
        """Calendar events + reminders + links (Calendar v2, 2026-07-27).

        Split off ``agntspace.db`` because v2 turns a read-mostly view cache
        into a substrate written from THREE processes — the external-calendar
        sync cron and the reminder dispatcher (scheduler) plus routes and
        agent tools (web). Sibling file = independent writer lock, so a
        KB-pipeline compile can't stall a reminder firing at its due minute.

        Idempotent boot-time migration via
        ``infra.calendar_db.migrate_calendar_to_calendar_db``.
        """
        return self.vault_dir / "calendar.db"

    # ── Legacy app_dir paths — read-only, used only for one-time migrations ──

    @property
    def legacy_whatsapp_dir(self) -> Path:
        """Pre-2026-04-19 WhatsApp session location at ``~/.agntspace/``.

        Bridge used this as its ``AGNTSPACE_HOME``; session creds +
        state file + bridge log all lived underneath.
        """
        return self.app_dir

    @property
    def legacy_plugin_data_dir(self) -> Path:
        """Pre-2026-04-19 plugin data dir.

        This path also served as the plugin discovery root for
        user-installed (non-bundled) plugins. Discovery stays; only
        the per-plugin runtime data moves.
        """
        return self.app_dir / "plugins"

    @property
    def legacy_mcp_config_path(self) -> Path:
        """Pre-2026-04-19 MCP client config location."""
        return self.app_dir / "mcp-servers.json"

    @property
    def credentials_path(self) -> Path:
        return self.app_dir / "credentials.json"

    @property
    def log_dir(self) -> Path:
        return self.app_dir / "logs"

    # ── Vault: root_dir/agntspace/ — agent internals ──

    @property
    def vault_dir(self) -> Path:
        """The agntspace/ folder inside root_dir. Agent internals live here."""
        return self.root_dir / "agntspace"

    @property
    def vault_paths(self) -> "VaultPaths":  # noqa: F821, UP037
        """Path resolver mapping logical paths to physical locations."""
        from agntspace.vault.paths import VaultPaths
        return VaultPaths(self.root_dir)

    @property
    def skills_dir(self) -> Path:
        return self.vault_dir / "system" / "skills"

    @property
    def identity_dir(self) -> Path:
        return self.vault_dir / "system" / "identity"

    # ── Per-vault channel / plugin / MCP state (moved from app_dir 2026-04-19) ──

    @property
    def whatsapp_dir(self) -> Path:
        """Per-vault WhatsApp session + bridge state.

        Bridge uses this as its ``AGNTSPACE_HOME`` and writes:
          - ``data/whatsapp-session/``        (Baileys auth state)
          - ``data/whatsapp-bridge-state.json`` (connect/disconnect events)
          - ``whatsapp-bridge.log``             (bridge log)

        Switching vaults = different identity = re-pair via QR scan.
        """
        return self.vault_dir / "channels" / "whatsapp"

    @property
    def plugin_data_dir(self) -> Path:
        """Per-vault plugin runtime state.

        Separate from plugin DISCOVERY (which still scans bundled/
        ``~/.agntspace/plugins/``/``<vault>/plugins/``). Plugins write
        their data under ``<plugin_data_dir>/<plugin_name>/data/`` so
        state doesn't leak across vaults.
        """
        return self.vault_dir / "plugin-data"

    @property
    def plugin_state_path(self) -> Path:
        """Per-vault plugin enable/disable registry.

        Enabling a plugin in one vault doesn't enable it in another.
        Matches the per-vault semantic of ``plugin_data_dir`` — splitting
        data from enablement across vaults created weird states.
        """
        return self.vault_dir / "plugins.json"

    @property
    def legacy_plugin_state_path(self) -> Path:
        """Pre-2026-04-19 plugin enable state. One-time migration source."""
        return self.app_dir / "plugins.json"

    @property
    def mcp_config_path(self) -> Path:
        """Per-vault MCP client config (external servers to auto-connect).

        Each vault has its own server registry — a vault for work and
        a vault for personal can point at different MCP sets.
        """
        return self.vault_dir / "mcp-servers.json"

    # ── User-facing directories at root level ──

    @property
    def inbox_dir(self) -> Path:
        return self.root_dir / "agntspace-inbox"

    @property
    def journal_dir(self) -> Path:
        return self.root_dir / "agntspace-journal"

    @property
    def knowledge_dir(self) -> Path:
        return self.root_dir / "agntspace-knowledge"

    @property
    def projects_dir(self) -> Path:
        return self.root_dir / "agntspace-projects"

    # ── Backwards compat ──

    @property
    def home_dir(self) -> Path:
        return self.app_dir

    @property
    def data_dir(self) -> Path:
        return self.vault_dir

    @property
    def system_dir(self) -> Path:
        return self.app_dir

    # ── LLM helpers ──

    @property
    def active_api_key(self) -> str:
        if self.llm.mode == "local":
            return "ollama"
        if self.llm.cloud_provider == "anthropic":
            return self.anthropic_api_key
        if self.llm.cloud_provider in ("gemini", "google"):
            return self.gemini_api_key
        if self.llm.cloud_provider == "xai":
            return self.xai_api_key
        return self.openai_api_key

    @property
    def active_model(self) -> str:
        if self.llm.mode == "local":
            return self.llm.local_model
        return self.llm.cloud_model


def load_config_toml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def load_settings() -> Settings:
    """Load settings from env vars, then overlay with config.toml.

    Config is always read from ~/.agntspace/config.toml (fixed location).
    Vault data location is determined by root_dir in the config.
    """
    base = Settings()

    # Config is ALWAYS at ~/.agntspace/config.toml
    toml_data = load_config_toml(base.app_dir / "config.toml")

    # Legacy search if not found at standard location
    if not toml_data:
        for legacy in [
            Path.home() / ".agntspace" / "vault" / "config.toml",  # arch:app-dir-allowed — legacy config.toml fallback (read-only)
            Path.home() / "agntspace" / "vault" / "config.toml",
        ]:
            toml_data = load_config_toml(legacy)
            if toml_data:
                break

    if not toml_data:
        return base

    # Overlay TOML values
    llm_data = toml_data.get("llm", {})
    if llm_data:
        base.llm = LLMSettings(**{**base.llm.model_dump(), **llm_data})

    # UI writes to [daily], config schema uses [schedule] — accept both,
    # with [daily] winning on conflict (it's the user-facing surface).
    schedule_data = {**toml_data.get("schedule", {}), **toml_data.get("daily", {})}
    if schedule_data:
        base.schedule = ScheduleSettings(**{**base.schedule.model_dump(), **schedule_data})

    server_data = toml_data.get("server", {})
    if "host" in server_data:
        base.host = server_data["host"]
    if "port" in server_data:
        base.port = server_data["port"]
    if "trust_proxy" in server_data:
        base.trust_proxy = bool(server_data["trust_proxy"])
    if "parked" in server_data:
        base.parked = bool(server_data["parked"])
    if "moved_to" in server_data:
        base.moved_to = str(server_data["moved_to"] or "")
    if "moved_at" in server_data:
        base.moved_at = str(server_data["moved_at"] or "")
    if "pending_import" in server_data:
        base.pending_import = str(server_data["pending_import"] or "")
    if "tls_names" in server_data:
        raw_names = server_data["tls_names"]
        parts = raw_names if isinstance(raw_names, list) else str(raw_names).split(",")
        base.tls_names = [str(n).strip() for n in parts if str(n).strip()]
    client_data = toml_data.get("client", {})
    if isinstance(client_data, dict) and client_data.get("url"):
        base.client_url = str(client_data["url"]).strip()
    if isinstance(client_data, dict) and client_data.get("ca_cert"):
        base.client_ca_cert = str(client_data["ca_cert"]).strip()

    # [system].process_mode — Phase 2 of the process split. Env var
    # AGNTSPACE_PROCESS_MODE overrides this at run time (handled inside
    # ``infra.process_mode.current_mode``). Unknown values fall through
    # to "singleton" with a logged warning; boot is never blocked.
    # [agent] narrow_cloud_tools. Only this key is read here: the section was
    # not read at all before, and agent_mediated_flows stays as it was rather
    # than change behaviour for an install that set it.
    agent_data = toml_data.get("agent", {})
    if isinstance(agent_data, dict) and "narrow_cloud_tools" in agent_data:
        raw = agent_data["narrow_cloud_tools"]
        base.narrow_cloud_tools = raw is True or (
            isinstance(raw, str) and raw.strip().lower() in ("true", "1", "yes", "on")
        )

    system_data = toml_data.get("system", {})
    if "process_mode" in system_data:
        base.process_mode = str(system_data["process_mode"])

    subscription_data = toml_data.get("subscription_agents", {})
    if isinstance(subscription_data, dict):
        if "enabled" in subscription_data:
            raw = subscription_data["enabled"]
            base.subscription_agents_enabled = raw is True or (
                isinstance(raw, str)
                and raw.strip().lower() in ("true", "1", "yes", "on")
            )
        if "backends" in subscription_data:
            raw_backends = subscription_data["backends"]
            values = (
                raw_backends
                if isinstance(raw_backends, list)
                else str(raw_backends).split(",")
            )
            normalized = list(dict.fromkeys(
                str(value).strip().lower()
                for value in values
                if str(value).strip()
            ))
            base.subscription_agent_backends = normalized

    # [storage].graph_backend — SQL-primary read-flip (Phase 1 slice 4b).
    # Unknown values fall through to the default ("sqlite"); boot never blocked.
    storage_data = toml_data.get("storage", {})
    if "graph_backend" in storage_data:
        val = str(storage_data["graph_backend"]).strip().lower()
        base.graph_backend = val if val in ("json", "sqlite") else "sqlite"
    # [storage].search_backend — RETIRED 2026-07-23. Warn rather than ignore:
    # an install pinned to "legacy" is asking for a substrate that no longer
    # exists, and a silent no-op would leave the operator believing a fallback
    # is armed. Warn-once (module-level flag) so a hot-reload can't spam.
    if "search_backend" in storage_data:
        _warn_retired_search_backend(str(storage_data["search_backend"]).strip().lower())
    # [storage].articles_backend — SQL-primary read-flip (Phase 3 slice 3.3).
    # Unknown values fall through to "files" (safe default); boot never blocked.
    if "articles_backend" in storage_data:
        val = str(storage_data["articles_backend"]).strip().lower()
        base.articles_backend = val if val in ("files", "sqlite") else "files"
    # [storage].journal_backend — SQL-primary read-flip (Phase 4 slice 4.3).
    # Unknown values fall through to "files" (safe default); boot never blocked.
    if "journal_backend" in storage_data:
        val = str(storage_data["journal_backend"]).strip().lower()
        base.journal_backend = val if val in ("files", "sqlite") else "files"
    # [storage].input_index — the Recall Floor (input-awareness, 2026-06-24).
    # Truthy bool / string enables; anything else (or absent) stays False.
    if "input_index" in storage_data:
        raw = storage_data["input_index"]
        base.input_index = raw is True or (
            isinstance(raw, str) and raw.strip().lower() in ("true", "1", "yes", "on")
        )

    # root_dir override
    if "root_dir" in toml_data:
        base.root_dir = Path(toml_data["root_dir"])
        base.root_explicit = True
    elif "vault_dir" in toml_data:
        base.root_dir = Path(toml_data["vault_dir"]).parent
        base.root_explicit = True
    elif "home_dir" in toml_data:
        base.root_dir = Path(toml_data["home_dir"]).parent
        base.root_explicit = True

    # Sync direct mode: vault data goes to external folder
    sync_data = toml_data.get("sync", {})
    if sync_data.get("mode") == "direct" and sync_data.get("external_path"):
        direct_path = Path(sync_data["external_path"])
        if direct_path.is_dir():
            base.root_dir = direct_path
            base.root_explicit = True

    # If a vault exists at root_dir AND it's not the home directory, enable
    # root scanning. Home always has ~/.agntspace/ (app_dir) so it's a false
    # positive — only external folders with agntspace/ prove user choice.
    if not base.root_explicit and base.root_dir != Path.home():
        if (base.root_dir / "agntspace").is_dir():
            base.root_explicit = True

    return base


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings


def reset_settings() -> None:
    global _settings
    _settings = None
