"""Resolve a complete, explicitly registered graph without executing author code."""

from collections.abc import Iterable
from dataclasses import dataclass, field

import dagster as dg

from segmentstream.authoring._allow_failure import AllowFailure
from segmentstream.authoring._declarations import (
    AllPartitions,
    AssetDeclaration,
    AssetReference,
    ExternalTable,
)
from segmentstream.authoring._errors import AuthoringError, AuthoringIssue
from segmentstream.authoring._options import native_partitions, native_policy
from segmentstream.authoring._partitioning import daily_dependency_error

type RegisteredAsset = (
    AssetDeclaration | ExternalTable | dg.AssetsDefinition | dg.AssetSpec | dg.SourceAsset
)


@dataclass
class AssetNode:
    key: dg.AssetKey
    registered: RegisteredAsset
    partitions: dg.PartitionsDefinition | None
    policy: dg.BackfillPolicy | None
    executable: bool
    deps: set[str] = field(default_factory=set)
    inputs: dict[str, str] = field(default_factory=dict)
    partition_mappings: dict[str, dg.PartitionMapping] = field(default_factory=dict)
    full_history_inputs: set[str] = field(default_factory=set)
    #: Upstream keys this asset runs after even when they failed (``s.AllowFailure``).
    allow_failure: set[str] = field(default_factory=set)

    @property
    def name(self) -> str:
        return self.key.to_user_string()


class Registry:
    def __init__(self, assets: Iterable[RegisteredAsset]) -> None:
        self.nodes: dict[str, AssetNode] = {}
        self.issues: list[AuthoringIssue] = []
        self.assets = tuple(assets)
        for asset in self.assets:
            for node in _nodes(asset):
                if node.name in self.nodes:
                    self.issue(
                        "duplicate_key", "Asset key is registered more than once.", asset=node.name
                    )
                else:
                    self.nodes[node.name] = node

    def issue(
        self,
        code: str,
        message: str,
        *,
        asset: str | None = None,
        parameter: str | None = None,
        candidates: tuple[str, ...] = (),
    ) -> None:
        node = self.nodes.get(asset or "")
        source = (
            node.registered.source
            if node and isinstance(node.registered, AssetDeclaration)
            else None
        )
        self.issues.append(AuthoringIssue(code, message, asset, parameter, source, candidates))

    def raise_errors(self) -> None:
        if self.issues:
            raise AuthoringError(self.issues)

    def reference(
        self, value: AssetReference, *, asset: str | None = None, parameter: str | None = None
    ) -> str | None:
        key = _reference_key(value)
        if key is None:
            self.issue(
                "invalid_option",
                "Reference requires a single registered asset or exact "
                "'tier/table' key; multi-assets require a qualified key.",
                asset=asset,
                parameter=parameter,
            )
        elif key not in self.nodes:
            self.issue(
                "missing_input",
                f"Asset {key!r} is not registered in s.definitions(assets=...).",
                asset=asset,
                parameter=parameter,
            )
            key = None
        return key

    def infer(self, name: str, *, asset: str) -> str | None:
        candidates = tuple(
            sorted(key for key, node in self.nodes.items() if node.key.path[-1] == name)
        )
        if len(candidates) == 1:
            return candidates[0]
        if candidates:
            self.issue(
                "ambiguous_input",
                f"Ambiguous input {name!r}. Candidates: "
                f'{", ".join(candidates)}. Set inputs={{"{name}": "{candidates[0]}"}}.',
                asset=asset,
                parameter=name,
                candidates=candidates,
            )
        else:
            self.issue(
                "missing_input",
                f"No registered asset matches input {name!r}. Register it or "
                f"set an explicit inputs override.",
                asset=asset,
                parameter=name,
            )
        return None

    def resolve(self) -> None:
        for name, node in sorted(self.nodes.items()):
            if isinstance(node.registered, AssetDeclaration):
                self._resolve_inputs(node, node.registered)
            for dependency in sorted(node.deps):
                if dependency not in self.nodes:
                    self.issue(
                        "missing_input", f"Dependency {dependency!r} is not registered.", asset=name
                    )
                elif isinstance(node.registered, AssetDeclaration):
                    self._validate_edge(self.nodes[dependency], node)
        self._validate_cycles()
        self.raise_errors()

    def _resolve_inputs(self, node: AssetNode, declaration: AssetDeclaration) -> None:
        # Per upstream, whether each argument and deps entry naming it allows its failure.
        tolerance: dict[str, set[bool]] = {}
        for parameter in declaration.signature.inputs:
            reference = declaration.options.inputs.get(parameter, "")
            if isinstance(reference, AllPartitions):
                reference = reference.asset
                node.full_history_inputs.add(parameter)
            target = (
                self.reference(reference, asset=node.name, parameter=parameter)
                if parameter in declaration.options.inputs
                else self.infer(parameter, asset=node.name)
            )
            if target is not None and self._readable(target, asset=node.name, parameter=parameter):
                node.inputs[parameter] = target
                node.deps.add(target)
                tolerance.setdefault(target, set()).add(
                    parameter in declaration.signature.allow_failure
                )
        for dependency in declaration.options.deps:
            tolerant = isinstance(dependency, AllowFailure)
            target = self.reference(
                dependency.asset if isinstance(dependency, AllowFailure) else dependency,
                asset=node.name,
                parameter="deps",
            )
            if target is not None and self._readable(target, asset=node.name, parameter="deps"):
                node.deps.add(target)
                tolerance.setdefault(target, set()).add(tolerant)
        for target, marks in sorted(tolerance.items()):
            if True in marks:
                self._allow_failure(node, target, consistent=len(marks) == 1)

    def _allow_failure(self, node: AssetNode, target: str, *, consistent: bool) -> None:
        if not consistent:
            self.issue(
                "invalid_option",
                f"{target} is named both with and without s.AllowFailure; mark every argument "
                f"and deps entry that names it the same way.",
                asset=node.name,
            )
        elif not self.nodes[target].executable:
            self.issue(
                "invalid_option",
                f"{target} is not built by this pipeline, so it cannot fail in a run; remove "
                f"s.AllowFailure.",
                asset=node.name,
            )
        else:
            node.allow_failure.add(target)

    def _readable(self, target: str, *, asset: str, parameter: str) -> bool:
        registered = self.nodes[target].registered
        if isinstance(registered, AssetDeclaration) and registered.concept == "destination":
            self.issue(
                "invalid_option",
                f"{target} is a destination: it sends rows to a connection and stores no "
                f"table to read.",
                asset=asset,
                parameter=parameter,
            )
            return False
        return True

    def _validate_edge(self, upstream: AssetNode, downstream: AssetNode) -> None:
        all_inputs = {
            name
            for name, key in downstream.inputs.items()
            if key == upstream.name and name in downstream.full_history_inputs
        }
        if all_inputs:
            # Dagster maps dependencies per asset key, so mixed scopes for the same
            # upstream must be rejected instead of silently widening one input.
            other_inputs = {
                name
                for name, key in downstream.inputs.items()
                if key == upstream.name and name not in all_inputs
            }
            if other_inputs:
                self.issue(
                    "incompatible_partitioning",
                    "One upstream cannot use both all-partition and same-day inputs.",
                    asset=downstream.name,
                )
            elif upstream.partitions is not None:
                downstream.partition_mappings[upstream.name] = dg.AllPartitionMapping()
            return
        if upstream.partitions is None:
            return
        error = daily_dependency_error(upstream.partitions, downstream.partitions)
        if error is not None:
            self.issue(
                "incompatible_partitioning",
                f"Dependency {upstream.name} {error}.",
                asset=downstream.name,
                parameter="partitioning",
            )
            return
        downstream.partition_mappings[upstream.name] = dg.TimeWindowPartitionMapping(
            start_offset=0, end_offset=0, allow_nonexistent_upstream_partitions=False
        )

    def _validate_cycles(self) -> None:
        visited: set[str] = set()
        active: list[str] = []

        def visit(key: str) -> None:
            if key in active:
                cycle = active[active.index(key) :] + [key]
                self.issue("dependency_cycle", "Dependency cycle: " + " -> ".join(cycle), asset=key)
                return
            if key in visited or key not in self.nodes:
                return
            visited.add(key)
            active.append(key)
            for dependency in sorted(self.nodes[key].deps):
                visit(dependency)
            active.pop()

        for key in sorted(self.nodes):
            visit(key)

    def upstream(self, keys: set[str]) -> set[str]:
        result = set(keys)
        pending = list(keys)
        while pending:
            for dependency in self.nodes[pending.pop()].deps:
                if dependency not in result:
                    result.add(dependency)
                    pending.append(dependency)
        return {key for key in result if self.nodes[key].executable}


def _reference_key(value: AssetReference) -> str | None:
    if isinstance(value, str):
        parts = value.split("/")
        return value if len(parts) == 2 and all(parts) else None
    if isinstance(value, dg.AssetsDefinition):
        return value.key.to_user_string() if len(value.keys) == 1 else None
    if isinstance(value, (AssetDeclaration, ExternalTable, dg.AssetSpec, dg.SourceAsset)):
        return value.key.to_user_string()
    return None


def _nodes(asset: RegisteredAsset) -> list[AssetNode]:
    if isinstance(asset, AssetDeclaration):
        return [
            AssetNode(
                asset.key,
                asset,
                native_partitions(asset.options.partitioning),
                native_policy(asset.options.partitioning, asset.concept),
                True,
            )
        ]
    if isinstance(asset, ExternalTable):
        return [AssetNode(asset.key, asset, native_partitions(asset.partitioning), None, False)]
    if isinstance(asset, dg.SourceAsset):
        return [AssetNode(asset.key, asset, asset.partitions_def, None, False)]
    if isinstance(asset, dg.AssetSpec):
        return [
            AssetNode(
                asset.key,
                asset,
                asset.partitions_def,
                None,
                False,
                {dep.asset_key.to_user_string() for dep in asset.deps},
            )
        ]
    if isinstance(asset, dg.AssetsDefinition):
        return [
            AssetNode(
                spec.key,
                asset,
                spec.partitions_def,
                asset.backfill_policy,
                asset.is_executable,
                {dep.asset_key.to_user_string() for dep in spec.deps},
                {
                    name: key.to_user_string()
                    for name, key in asset.keys_by_input_name.items()
                    if key in asset.asset_deps[spec.key]
                    and not asset.node_def.input_def_named(name).dagster_type.is_nothing
                },
            )
            for spec in asset.specs
        ]
    raise AuthoringError(
        [
            AuthoringIssue(
                "invalid_option",
                "assets must contain authoring declarations or native asset definitions.",
            )
        ]
    )
