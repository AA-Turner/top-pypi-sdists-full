"""The identity-preserving Dagster API supported by the SegmentStream platform.

Every export is the original object from the pinned Dagster dependency. This
module defines a supported compatibility surface; it does not wrap or alter
Dagster behavior. Its executable definitions and resources (native assets, checks,
resources, IO managers) run only on Dagster, which a project declares with
``s.definitions(engine=s.Engine.Dagster)``; the value types the SDK's own declarations
take, such as ``Config``, ``Output``, ``RetryPolicy`` and ``AssetCheckResult``, are used on
both engines.

@legacy pipeline.dagster-engine
"""

from dagster import (
    AssetCheckResult,
    AssetExecutionContext,
    AssetIn,
    AssetKey,
    AssetSelection,
    BackfillPolicy,
    Backoff,
    Config,
    DailyPartitionsDefinition,
    Definitions,
    Jitter,
    Output,
    RetryPolicy,
    asset,
    asset_check,
    define_asset_job,
)

__all__ = [
    "AssetCheckResult",
    "AssetExecutionContext",
    "AssetIn",
    "AssetKey",
    "AssetSelection",
    "Backoff",
    "BackfillPolicy",
    "Config",
    "DailyPartitionsDefinition",
    "Definitions",
    "Jitter",
    "Output",
    "RetryPolicy",
    "asset",
    "asset_check",
    "define_asset_job",
]
