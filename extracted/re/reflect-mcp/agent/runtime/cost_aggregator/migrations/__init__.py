# @scry.entry
# id: internal.cost-aggregator-migrations~3a4b5c6d
# kind: internal
# status: active
# weight: 0.4
# tags: ["scope:cost-aggregator", "cost-aggregator", "topic:db-migrations", "db-migrations", "topic:wake-cost", "wake-cost", "topic:schema-versioning", "schema-versioning"]
# summary: >
#   One-shot db migration scripts for the cost_aggregator's
#   wake_cost ledger schema. Each migration is its own module
#   with a stable name (m001_compound_pk.py, m002_…, etc.) and a
#   ``main()`` callable invoked as
#   ``python -m agent.runtime.cost_aggregator.migrations.m001_compound_pk``.
#   Migrations are idempotent — re-running over a DB already at
#   the target schema is a no-op. Also: cost-aggregator migrations,
#   wake_cost compound PK migration, schema versioning, m001,
#   migration runner, ledger schema history.
# rationale: >
#   Without a dedicated migrations module, schema fixes leak into
#   ad-hoc scripts under reports/ or into the ledger module itself.
#   Putting them here makes the schema-history navigable in one
#   place and gives every migration a uniform CLI shape.
# applies: changing the wake_cost schema, fixing a ledger column,
#   needing to rebuild the cost ledger from raw transcripts,
#   recovering from a schema bug that silently dropped rows
# seeded_questions:
#   - "Where do cost_aggregator db migrations live?"
#   - "How do I migrate wake_cost to compound PK?"
#   - "wake_cost schema history"
#   - "ledger migration runner"
# @scry.entry.end
"""One-shot db migrations for the cost_aggregator's wake_cost ledger.

Each migration is a module of the form ``mNNN_<slug>`` with a
``main(argv=None) -> int`` callable invoked as

  python -m agent.runtime.cost_aggregator.migrations.mNNN_<slug>

The runner is intentionally stdlib-only and per-migration; there
is no global migrations table because the cost_aggregator's
schema is small and each migration carries its own pre/post
verification.
"""
