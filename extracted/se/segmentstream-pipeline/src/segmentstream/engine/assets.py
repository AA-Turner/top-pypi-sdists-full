"""Asset reads: each asset's partitions, latest materialization and runs, from the ledger.

The platform forwards the console's asset, partition and lineage reads here for deployments on the
engine, as it forwards run reads; it stores nothing about them. Every read is bounded and
indexed: a daily asset shows its newest :data:`MAX_PARTITIONS` days, each read by key from the
ledger's newest attempt and materialization of that day; an asset's newest run is the run of its
newest step attempt, one index probe per executable asset; and the lineage carries at most
:data:`MAX_EXECUTION_RUNS` runs and :data:`MAX_EXECUTION_STEPS` steps, chosen from run rows and
their recorded step counts before any run's log is replayed, within the byte budget of the
service's large answers (:mod:`segmentstream.engine.budget`).

Check results come from the ledger's newest result per check and partition, never from a run's log.
A read carries at most :data:`MAX_CHECKS` checks of an asset, the first by name, as the platform
shows no more. A daily asset's days each carry every such check's newest result there, read by key
for those days alone; an asset's latest result of each check is one index probe per check, without
its text except in the partition read, where at most :data:`MAX_CHECKS_WITH_TEXT` carry their
description and metadata. A result is ``current`` while it speaks for the table as it is: the newest
materialization of its partition (or of the unpartitioned table) is the one its own run made, as a
Dagster evaluation targets the materialization of its run, or the ledger records none. A result from
before the partition was built again is not current; the reader says what that means (not evaluated
for the table as it is now), as it does for a check with no result.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from segmentstream.authoring._declarations import AssetDeclaration
from segmentstream.authoring._options import Partitioning
from segmentstream.engine import budget, orchestration
from segmentstream.engine.core import Asset, Graph
from segmentstream.engine.ledger import CheckRecord, MaterializationRecord, RunRecord
from segmentstream.engine.limits import READ_BUDGET_BYTES
from segmentstream.engine.runtime import Runtime

#: The days of a daily asset a partition read covers, newest last: what the console shows and
#: the platform accepts.
MAX_PARTITIONS = 90
#: The most checks of one asset a read carries, the first by name: the platform shows no more.
MAX_CHECKS = 100
#: Of those, the most whose latest result a partition read carries with its text: failed ones
#: first, then passed ones, each in name order.
MAX_CHECKS_WITH_TEXT = 40
#: The most checks, over all assets, whose latest result the lineage carries; more make it
#: incomplete (see :func:`_lineage_checks`).
MAX_EXECUTION_CHECKS = 2_000
#: Active runs the lineage shows; more make its activity incomplete.
MAX_ACTIVE_RUNS = 20
#: Runs and steps the lineage carries at most, active and latest runs together.
MAX_EXECUTION_RUNS = 80
MAX_EXECUTION_STEPS = 10_000

#: A day's status by the state of the newest step attempt that covered it.
_ATTEMPT_STATUS = {
    "running": "materializing",
    "retrying": "materializing",
    "failed": "failed",
    "succeeded": "materialized",
}


class AssetNotFound(LookupError):
    pass


async def assets_view(runtime: Runtime) -> dict[str, object]:
    """Every asset with its newest materialization and the run of its newest step attempt."""
    graph = runtime.graph
    keys = sorted(graph.assets)
    executable = _executable(graph, keys)
    materialized = await runtime.ledger.latest_materializations(executable)
    latest = await runtime.ledger.latest_runs(executable)
    return {
        "observedAt": runtime.clock().isoformat(),
        "assets": [
            _asset_summary(graph.assets[key], materialized.get(key), latest.get(key))
            for key in keys
        ],
    }


async def asset_view(runtime: Runtime, key: str) -> dict[str, object]:
    """One asset with its declared schema, its newest materialization and its newest run."""
    asset = _asset(runtime, key)
    executable = _executable(runtime.graph, [key])
    materialized = await runtime.ledger.latest_materializations(executable)
    latest = await runtime.ledger.latest_runs(executable)
    return {
        "observedAt": runtime.clock().isoformat(),
        "asset": {
            **_asset_summary(asset, materialized.get(key), latest.get(key)),
            "schema": declared_schema(runtime, key),
        },
    }


async def partitions_view(runtime: Runtime, key: str) -> dict[str, object]:
    """A daily asset's newest days, each materialized, materializing, failed or missing, with
    its checks' results; and the asset's latest result of each of its checks.

    The newest step attempt that covered a day decides it, however many runs came since:
    materializing while it runs or waits to retry, failed when it failed for good, materialized
    when it succeeded. A day no attempt covered, or none since the ledger began recording
    attempts, is materialized when the ledger records its materialization, else missing.

    ``checks`` lists the asset's declared checks in name order, at most :data:`MAX_CHECKS`,
    each with its newest result of any day (``latest``) or None. Each day's ``checks`` answers
    for the same checks in the same order: True or False for the day's current result, None
    for a day without one (no result, or one from before the day was built again).

    Its worst case stays far below the 8 MiB the platform accepts from the service: at most
    :data:`MAX_CHECKS_WITH_TEXT` results carry their text, each under 66 KiB (a description of
    8,000 characters is at most 48,000 bytes of JSON with every character escaped, metadata at
    most 16 KiB), so under 2.6 MiB; the other latest results are a few hundred bytes each; and
    90 days of at most 100 answers of at most 6 bytes are 54 KB; each check's name, an
    identifier the manifest declares, is written once, and once more in its result's step id.
    """
    asset = _asset(runtime, key)
    materialized = (
        await runtime.ledger.latest_materializations(_executable(runtime.graph, [key]))
    ).get(key)
    names = _check_names(runtime.graph, key)
    latest = await _latest_checks(runtime, [key], {key: names}, text=True)
    view: dict[str, object] = {
        "observedAt": runtime.clock().isoformat(),
        "assetKey": key,
        "partitioning": "unpartitioned" if asset.calendar is None else "daily",
        "partitions": [],
        "latestMaterialization": _materialization(materialized),
        "checks": [{"name": name, "latest": latest.get((key, name))} for name in names],
    }
    if asset.calendar is None:
        return view
    now = runtime.clock()
    window = asset.calendar.latest(MAX_PARTITIONS, now)
    keys = () if window is None else asset.calendar.keys(window[0], window[1], now)
    if not keys:
        return view
    attempts = {
        row.partition_key: row.state for row in await runtime.ledger.partition_attempts(key, keys)
    }
    recorded = {
        row.partition_key: row for row in await runtime.ledger.asset_materializations(key, keys)
    }
    results = {
        (row.check, row.partition_key): row
        for row in await runtime.ledger.check_results(key, names, keys)
    }
    view["partitions"] = [
        {
            "key": day,
            "status": _status(attempts.get(day), day in recorded),
            "checks": [_day_answer(results.get((name, day)), recorded.get(day)) for name in names],
        }
        for day in keys
    ]
    return view


async def execution_view(runtime: Runtime) -> dict[str, object]:
    """What the lineage shows: active runs and each asset's newest run, with their steps, and
    each asset's latest result of each of its checks, without description and metadata.

    Runs come with the step projection of ``GET /runs/{id}``, without step attempts. Which runs
    the answer carries is decided from run rows and their recorded step counts, active runs
    first, before any log is replayed; only those runs are replayed. The answer then fits
    within :data:`~segmentstream.engine.limits.READ_BUDGET_BYTES`, which every ordinary
    lineage does whole: otherwise steps lose their outputs and error, first those that did not
    fail from the last run's last step to the first run's first, then those that did; if the
    slim steps still do not fit, steps and then their runs are left out from the last, and only
    then assets' checks, each asset's all together, from the last asset. Each run says whether
    it carries all its steps whole (``complete``). The answer's ``complete`` is false when its
    count caps or its budget left something out, or a step's partition ranges are not all
    listed.
    """
    graph = runtime.graph
    keys = sorted(graph.assets)
    executable = _executable(graph, keys)
    materialized = await runtime.ledger.latest_materializations(executable)
    active = await runtime.ledger.active_runs(MAX_ACTIVE_RUNS + 1)
    latest = await runtime.ledger.latest_runs(executable)
    chosen, complete = _chosen_runs(active, [latest[key] for key in keys if key in latest])
    runs = await orchestration.run_parts(runtime, chosen)
    if len(runs) < len(chosen):
        complete = False
    checks = _lineage_checks(graph, keys)
    if sum(len(names) for names in checks.values()) < len(graph.checks):
        complete = False
    results = await _latest_checks(runtime, list(checks), checks, text=False)
    summaries = {
        key: _asset_summary(graph.assets[key], materialized.get(key), latest.get(key))
        for key in keys
    }
    lists: dict[str, list[dict[str, object]]] = {
        key: [{"name": name, "latest": results.get((key, name))} for name in checks[key]]
        for key in keys
        if key in checks
    }
    answer: dict[str, object] = {
        "observedAt": runtime.clock().isoformat(),
        "assets": list(summaries.values()),
        "runs": [],
        "complete": False,
    }
    whole = _fit_lineage(answer, summaries, lists, runs)
    answer["complete"] = complete and whole and all(part.listed for part in runs)
    return answer


def _chosen_runs(
    active: Sequence[RunRecord], latest: Sequence[RunRecord]
) -> tuple[list[RunRecord], bool]:
    """The runs the lineage carries, active ones first, by the count caps and run rows' step
    counts alone; and whether none was left out."""
    complete = len(active) <= MAX_ACTIVE_RUNS
    chosen: dict[str, RunRecord] = {}
    steps = 0
    for record in [*active[:MAX_ACTIVE_RUNS], *latest]:
        if record.id in chosen:
            continue
        count = record.steps or 0
        if len(chosen) >= MAX_EXECUTION_RUNS or steps + count > MAX_EXECUTION_STEPS:
            complete = False
            continue
        steps += count
        chosen[record.id] = record
    return list(chosen.values()), complete


def _fit_lineage(
    answer: dict[str, object],
    summaries: Mapping[str, dict[str, object]],
    lists: Mapping[str, list[dict[str, object]]],
    runs: Sequence[orchestration.RunParts],
) -> bool:
    """Fills the lineage's runs and assets' checks within the budget; whether all are whole.

    Each asset's checks come first and each run before its steps: the budget leaves pieces out
    from the last, so checks go last and a run's steps before the run itself.
    """
    pieces = [budget.Piece((budget.member_size("checks", value),)) for value in lists.values()]
    shares: list[tuple[int, list[dict[str, object]] | None]] = []
    for index, part in enumerate(runs):
        pieces.append(budget.Piece((budget.json_size(part.view) + 1,)))
        shares.append((index, None))
        for step in part.steps:
            piece, variants = orchestration.step_piece(step)
            pieces.append(piece)
            shares.append((index, variants))
    levels, whole = budget.fit(budget.json_size(answer), pieces, READ_BUDGET_BYTES)
    for key, level in zip(lists, levels, strict=False):
        if level is not None:
            summaries[key]["checks"] = lists[key]
    answer["runs"] = _carried_runs(runs, shares, levels[len(lists) :])
    return whole


def _carried_runs(
    runs: Sequence[orchestration.RunParts],
    shares: Sequence[tuple[int, list[dict[str, object]] | None]],
    levels: Sequence[int | None],
) -> list[dict[str, object]]:
    """The runs the budget kept, each with the variants of its steps it kept, in order; a run
    is ``complete`` when it lists all its partition ranges and kept every step whole."""
    carried: dict[int, list[dict[str, object]]] = {}
    for (index, variants), level in zip(shares, levels, strict=True):
        view = runs[index].view
        if variants is None and level is not None:
            carried[index] = []
            view["complete"] = runs[index].listed
        elif variants is not None and index in carried:
            if level is not None:
                carried[index].append(variants[level])
            view["complete"] = view["complete"] and level == 0
    for index, steps in carried.items():
        runs[index].view["steps"] = steps
    return [runs[index].view for index in carried]


def declared_schema(runtime: Runtime, key: str) -> dict[str, object] | None:
    """The columns the asset's definition declares, as the warehouse names their types.

    A model's schema and an ingestion's declared schema are known before any run; an ingestion
    whose schema comes from the table it returns, a destination and an external table have none.
    """
    project = runtime.project
    declared = None if project is None else project.assets.get(key)
    declaration = None if declared is None else declared.declaration
    if not isinstance(declaration, AssetDeclaration):
        return None
    schema = declaration.model_schema
    if schema is None and declaration.ingestion is not None:
        schema = declaration.ingestion.schema
    if schema is None:
        return None
    choice = declaration.options.partitioning
    return {
        "columns": [{"name": name, "type": str(dtype)} for name, dtype in schema.items()],
        "partitionColumn": choice.column if isinstance(choice, Partitioning.Daily) else None,
    }


def _executable(graph: Graph, keys: Sequence[str]) -> list[str]:
    """The keys of assets a run can materialize; an external asset never has a run."""
    return [key for key in keys if (asset := graph.assets.get(key)) and asset.executable]


def _lineage_checks(graph: Graph, keys: Sequence[str]) -> dict[str, list[str]]:
    """The checks the lineage carries, by asset: every asset's in key order, each asset's whole,
    until :data:`MAX_EXECUTION_CHECKS` checks; an asset beyond them carries none, and the answer
    reads as incomplete.

    Each check's entry is its latest result without its text: about 150 bytes of JSON beside
    its name twice, its asset's key and the result's partition key, so under 600 bytes with
    names and keys of 100 characters, and the total under 1.2 MB. The lineage's byte budget
    leaves an asset's checks out, all together, only once no run is left to leave out (see
    :func:`execution_view`).
    """
    carried: dict[str, list[str]] = {}
    total = 0
    for key in keys:
        names = _check_names(graph, key)
        if not names:
            continue
        if total + len(names) > MAX_EXECUTION_CHECKS:
            break
        carried[key] = names
        total += len(names)
    return carried


def _check_names(graph: Graph, key: str) -> list[str]:
    """The asset's declared checks a read carries: the first :data:`MAX_CHECKS` by name."""
    return sorted({check.name for check in graph.checks_of(key)})[:MAX_CHECKS]


async def _latest_checks(
    runtime: Runtime,
    keys: Sequence[str],
    names: Mapping[str, Sequence[str]],
    *,
    text: bool,
) -> dict[tuple[str, str], dict[str, object]]:
    """Each ``(asset, check)``'s newest result as a read carries it, and whether it is current.

    One index probe per check, and one primary-key read of the materializations of the
    partitions the results are of. With ``text``, a second probe reads the whole result of at
    most :data:`MAX_CHECKS_WITH_TEXT` checks: those whose result failed first, then those that
    passed, each in name order.
    """
    pairs = [(key, name) for key in keys for name in names.get(key, ())]
    latest = await runtime.ledger.latest_check_results(pairs)
    if text:
        chosen = sorted(latest, key=lambda pair: (latest[pair].passed, pair))
        whole = await runtime.ledger.latest_check_results(chosen[:MAX_CHECKS_WITH_TEXT], whole=True)
        latest = {**latest, **whole}
    built = await runtime.ledger.materializations_of(
        sorted({(row.asset, row.partition_key) for row in latest.values()})
    )
    return {
        pair: _check_view(row, _current(row, built.get((row.asset, row.partition_key))))
        for pair, row in latest.items()
    }


def _current(row: CheckRecord, built: MaterializationRecord | None) -> bool:
    """Whether a result speaks for its partition as it is: the partition's newest
    materialization is the one the result's own run made, or the ledger records none."""
    return built is None or built.run_id == row.run_id


def _day_answer(row: CheckRecord | None, built: MaterializationRecord | None) -> bool | None:
    """A day's answer of one check: whether its current result passed; None without one."""
    return None if row is None or not _current(row, built) else row.passed


def _check_view(row: CheckRecord, current: bool) -> dict[str, object]:
    """A check's newest result: of which day, from which step, when, whether it passed and
    whether it is current; with its description, metadata and cut flag when the read asked for
    the whole result."""
    view: dict[str, object] = {
        "partition": row.partition_key or None,
        "passed": row.passed,
        "severity": row.severity,
        "current": current,
        "runId": row.run_id,
        "stepId": row.step_id,
        "evaluatedAt": row.evaluated_at.isoformat(),
    }
    if row.result is not None:
        view.update(
            description=row.result.description,
            metadata=dict(row.result.metadata),
            truncated=row.result.truncated,
        )
    return view


def _status(attempt: str | None, recorded: bool) -> str:
    if attempt in _ATTEMPT_STATUS:
        return _ATTEMPT_STATUS[attempt]
    return "materialized" if recorded else "missing"


def _asset(runtime: Runtime, key: str) -> Asset:
    asset = runtime.graph.assets.get(key)
    if asset is None:
        raise AssetNotFound(key)
    return asset


def _asset_summary(
    asset: Asset, materialized: MaterializationRecord | None, latest: RunRecord | None
) -> dict[str, object]:
    return {
        "key": asset.key,
        "kind": asset.kind,
        "partitioning": "unpartitioned" if asset.calendar is None else "daily",
        "latestMaterialization": _materialization(materialized),
        "latestRun": None
        if latest is None
        else {
            "id": latest.id,
            "job": latest.job,
            "state": latest.state,
            "createdAt": latest.created_at.isoformat(),
        },
    }


def _materialization(row: MaterializationRecord | None) -> dict[str, object] | None:
    if row is None:
        return None
    return {
        "partition": row.partition_key or None,
        "runId": row.run_id,
        "stepId": row.step_id,
        "recordedAt": row.recorded_at.isoformat(),
    }
