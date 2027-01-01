# @scry.bind impl~c9ca2154a spec.benchmark-record-schemas~0462dd01
# @scry.bind impl~bmk3init1  spec.benchmark-category-taxonomy~e49798e3
# @scry.bind impl~bmk4init1  spec.benchmark-version-stamps~4d5aa281
# @scry.bind impl~bmk8init1  spec.benchmark-estimation-engine~af1f9cb6
# @scry.bind impl~bmk5init1  spec.benchmark-cost-aggregator-v2~f4f658c4
# @scry.bind impl~bmk6init1  spec.benchmark-set-and-box~5e14ef5c
# @scry.bind impl~bmk9init1  spec.benchmark-planning-pass~47f7c8b0
"""agent.runtime.benchmark — S-BMK1–S-BMK6 + S-BMK8 + S-BMK9 utilities.

Implements:
  spec.benchmark-set-and-box~5e14ef5c (S-BMK6):
    FR3  — run_benchmark (serial dispatch loop)
    FR5  — provision_box, teardown_box (DO droplet lifecycle)
    FR6  — copy_back (scry DB + wake reports)
    FR7  — dispatch_deliverable, stamp_benchmark_id (benchmark identity)
    FR8  — failure handling in run_benchmark
    FR9  — timeout_for (version comparison math helper)

  spec.benchmark-record-schemas~0462dd01 (S-BMK1):
    FR1 — deliverable extras shape
    FR2 — task extras shape
    FR3 — ambient task variant
    FR4 — estimate fields immutable after declaration
    FR5 — planning_cost_usd separate from actual_cost_usd
    FR6 — wake_ids append-only

  spec.benchmark-category-taxonomy~e49798e3 (S-BMK3):
    FR1 — 8-value category enum (enforced inline in S-BMK1 validators)
    FR3 — ambient restriction
    FR4 — benchmark restriction
    FR5 — enum closed; no ad-hoc additions

  spec.benchmark-version-stamps~4d5aa281 (S-BMK4):
    FR4 — compute_mixed_versions
    FR5 — assert_estimate_version_immutable
    FR6 — WAKES_TSV_VERSION_COLUMNS constant

  spec.benchmark-cost-aggregator-v2~f4f658c4 (S-BMK5):
    FR2 — attribute_task_cost_to_extras (task cost attribution)
    FR3 — rollup_deliverable_from_tasks (deliverable rollup)
    FR4 — planning_cost_usd isolation (structural in rollup function)
    FR5 — check_daily_constraint, update_last_run_timestamp
    FR6 — NULL propagation for unknown models

  spec.benchmark-estimation-engine~af1f9cb6 (S-BMK8):
    FR1 — analog corpus definition (closed records with non-null actuals)
    FR2 — query_analogs (category + model → AnalogResult)
    FR3 — sparsity handling (matches=0 → all medians None)
    FR4 — compute_eta (declared_at + queue wait + wall_clock → ETAResult)
    FR5 — planner-facing grounding output (AnalogResult + ETAResult)
    FR6 — improvement loop documentation

  spec.benchmark-planning-pass~47f7c8b0 (S-BMK9):
    FR1 — is_item_linked (linkage detection from scry DB)
    FR2 — open-vs-attach judgment via injectable model_fn
    FR3 — task decomposition for each new deliverable
    FR4 — acceptance check authoring
    FR5 — estimation via S-BMK8 query_analogs + compute_eta
    FR6 — planning_cost_usd accumulation
    FR7 — inbox linkage recording via bmk2_lifecycle
    FR8 — worker wake briefing assembly
    FR9 — no-anchoring directive verbatim in every briefing

Public surface:
  validate_deliverable_extras(extras)  — raises ConformanceError on violation
  validate_task_extras(extras)         — raises ConformanceError on violation
  read_active_task(state_dir)          — returns task_id str or None
  ACTIVE_TASK_SCHEMA                   — schema docstring for active-task.yaml
  VALID_CATEGORIES                     — frozenset of 8 valid category values
  validate_category(cat, ...)          — standalone category check (S-BMK3)
  WAKES_TSV_VERSION_COLUMNS            — tuple of 4 version column names (S-BMK4)
  compute_mixed_versions(...)          — detect multi-version runs (S-BMK4)
  assert_estimate_version_immutable(...)  — guard estimate fields (S-BMK4)
  attribute_task_cost_to_extras(...)   — task cost attribution (S-BMK5 FR2)
  rollup_deliverable_from_tasks(...)   — deliverable rollup (S-BMK5 FR3)
  check_daily_constraint(...)          — daily run constraint (S-BMK5 FR5)
  update_last_run_timestamp(...)       — update last-run stamp (S-BMK5 FR5)
  DailyConstraintViolation             — raised by check_daily_constraint
  AnalogResult                         — dataclass for analog query result (S-BMK8)
  ETAResult                            — dataclass for ETA computation (S-BMK8)
  query_analogs(...)                   — analog corpus query (S-BMK8)
  compute_eta(...)                     — ETA computation (S-BMK8)
  ProvisionedBox                       — dataclass: running benchmark DO droplet (S-BMK6)
  ProvisionTimeout                     — raised on 3-min provision poll timeout (S-BMK6)
  TeardownError                        — raised when DELETE poll fails (S-BMK6)
  provision_box(...)                   — create + setup + verify benchmark box (S-BMK6)
  teardown_box(...)                    — delete + poll + check leaks (S-BMK6)
  BenchmarkDeliverable                 — dataclass for one corpus item (S-BMK6)
  BenchmarkRun                         — dataclass for run configuration (S-BMK6)
  RunResult                            — dataclass for run outcome (S-BMK6)
  run_benchmark(...)                   — full benchmark run lifecycle (S-BMK6)
  dispatch_deliverable(...)            — send directive to box track inbox (S-BMK6)
  wait_for_verified_done(...)          — poll box scry DB for close (S-BMK6)
  copy_back(...)                       — rsync scry DB + reports (S-BMK6)
  timeout_for(...)                     — per-deliverable timeout computation (S-BMK6)
  stamp_benchmark_id(...)              — post-dispatch benchmark identity stamp (S-BMK6)
  NO_ANCHORING_DIRECTIVE               — verbatim no-anchoring directive text (S-BMK9 FR9)
  InboxItemRef                         — reference to an inbox message file (S-BMK9)
  TaskPlan                             — model's proposed task plan (S-BMK9)
  PlanningJudgment                     — open-vs-attach decision for one item (S-BMK9 FR2)
  PlannedTask                          — fully-specified task with extras dict (S-BMK9 FR3)
  PlannedDeliverable                   — fully-specified deliverable with extras (S-BMK9 FR2)
  AttachedDeliverable                  — existing deliverable updated by correction (S-BMK9)
  PlanningPassOutput                   — full output of one planning pass run (S-BMK9)
  ModelFn                              — type alias for injectable model call (S-BMK9)
  is_item_linked(...)                  — FR1: check if inbox item is linked (S-BMK9)
  run_planning_pass(...)               — FR1–FR9: main planning pass entry point (S-BMK9)
  assemble_briefing(...)               — FR8+FR9: worker wake briefing assembly (S-BMK9)
  write_deliverable_to_disk(...)       — write @scry.entry file for deliverable (S-BMK9)
  write_task_to_disk(...)              — write @scry.entry file for task (S-BMK9)
  write_briefing_to_state(...)         — write briefing to state/bmk9-briefing.md (S-BMK9)
"""

from agent.runtime.benchmark.bmk1_schema import (  # noqa: F401
    ACTIVE_TASK_SCHEMA,
    VALID_CATEGORIES,
    ConformanceError,
    read_active_task,
    validate_deliverable_extras,
    validate_task_extras,
)
from agent.runtime.benchmark.bmk3_category import (  # noqa: F401
    validate_category,
)
from agent.runtime.benchmark.bmk4_versions import (  # noqa: F401
    WAKES_TSV_VERSION_COLUMNS,
    assert_estimate_version_immutable,
    compute_mixed_versions,
)
from agent.runtime.benchmark.bmk5_aggregator import (  # noqa: F401
    DailyConstraintViolation,
    attribute_task_cost_to_extras,
    check_daily_constraint,
    rollup_deliverable_from_tasks,
    update_last_run_timestamp,
)
from agent.runtime.benchmark.bmk8_estimation import (  # noqa: F401
    AnalogResult,
    ETAResult,
    compute_eta,
    query_analogs,
)
from agent.runtime.benchmark.bmk6_provisioner import (  # noqa: F401
    ProvisionTimeout,
    ProvisionedBox,
    TeardownError,
    provision_box,
    teardown_box,
)
from agent.runtime.benchmark.bmk6_run_controller import (  # noqa: F401
    BenchmarkDeliverable,
    BenchmarkRun,
    RunResult,
    copy_back,
    dispatch_deliverable,
    run_benchmark,
    stamp_benchmark_id,
    timeout_for,
    wait_for_verified_done,
)
from agent.runtime.benchmark.bmk9_planning_pass import (  # noqa: F401
    NO_ANCHORING_DIRECTIVE,
    AttachedDeliverable,
    InboxItemRef,
    ModelFn,
    PlanningJudgment,
    PlanningPassOutput,
    PlannedDeliverable,
    PlannedTask,
    TaskPlan,
    assemble_briefing,
    is_item_linked,
    run_planning_pass,
    write_briefing_to_state,
    write_deliverable_to_disk,
    write_task_to_disk,
)
