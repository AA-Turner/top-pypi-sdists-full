from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

import rich_click as click
from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte.cli import _common as common

from flyteplugins.union.cli import edit_with_retry
from flyteplugins.union.utils._node_groups import (
    node_groups_from_yaml,
    node_groups_to_yaml,
    tpu_topology_warnings,
    unknown_field_paths,
)

if TYPE_CHECKING:
    from flyteplugins.union.remote import NodeGroups

# Errors that editing the YAML again cannot fix: leave the editor loop instead of offering a retry.
# A generation conflict is one of them, since every retry would resend the same stale generation.
_FATAL_CODES = {
    Code.PERMISSION_DENIED,
    Code.UNAUTHENTICATED,
    Code.UNIMPLEMENTED,
    Code.NOT_FOUND,
    Code.FAILED_PRECONDITION,
    Code.ABORTED,
}


class _Outcome(Enum):
    """How an update ended without a write."""

    NO_CHANGES = "no_changes"
    DECLINED = "declined"
    # The removal prompt got EOF or Ctrl-C: nothing was confirmed, so the command fails.
    ABORTED = "aborted"


def _header(cluster: str, org: str) -> str:
    return (
        f"# Node groups for cluster '{cluster}' in org '{org}'.\n"
        "# This is the cluster's complete set: saving replaces it. A group deleted\n"
        "# here is removed from the cluster, and an empty list declares no node groups.\n"
        "# Fields follow cloudidl.cluster.NodeGroup (cluster/managed_definition.proto).\n"
        "# Optional: weight (1-100, Karpenter NodePool weight); max_pods (pod slots per node,\n"
        "# 0 = not recorded); limits (Karpenter NodePool spec.limits, resource name to a quoted\n"
        "# quantity, e.g. cpu: '20000'). max_nodes 0 means no node-count bound.\n"
        "# capacity_types: CAPACITY_TYPE_ON_DEMAND, CAPACITY_TYPE_SPOT, CAPACITY_TYPE_RESERVED.\n"
    )


def _diff(old, new) -> tuple[list[str], list[str], list[str]]:
    """Names of node groups added, removed and changed between two lists of NodeGroup protos."""
    old_by_name = {g.name: g for g in old}
    new_by_name = {g.name: g for g in new}
    added = [n for n in new_by_name if n not in old_by_name]
    removed = [n for n in old_by_name if n not in new_by_name]
    changed = [n for n in new_by_name if n in old_by_name and new_by_name[n] != old_by_name[n]]
    return added, removed, changed


def _print_diff(console, added: list[str], removed: list[str], changed: list[str]):
    if added:
        console.print(f"  [green]+ added:[/green] {', '.join(added)}")
    if removed:
        console.print(f"  [red]- removed:[/red] {', '.join(removed)}")
    if changed:
        console.print(f"  [yellow]~ changed:[/yellow] {', '.join(changed)}")


def _describe_error(cluster: str, e: Exception, *, write: bool = False, sent_generation: bool = False) -> str:
    if not isinstance(e, ConnectError):
        return str(e)
    if e.code == Code.UNIMPLEMENTED and write:
        return "this control plane does not accept node group writes yet"
    if e.code in (Code.FAILED_PRECONDITION, Code.ABORTED) and sent_generation:
        return f"node groups changed since they were read: {e.message}. Re-run to edit the current set"
    if e.code == Code.NOT_FOUND:
        return f"cluster '{cluster}' not found: {e.message}"
    return f"{e.code.value}: {e.message}"


def _refuse_unknown_fields(node_groups: NodeGroups):
    """Refuse to edit groups carrying fields this plugin can't represent; a replace would drop them."""
    paths = [p for g in node_groups.pb2.node_groups for p in unknown_field_paths(g, g.name)]
    if paths:
        raise click.ClickException(
            "the control plane returned node group fields this version of flyteplugins-union does not know "
            f"({', '.join(paths)}). Writing would drop them. Upgrade flyteplugins-union and try again."
        )


@click.command("node-groups")
@click.argument("cluster", type=str)
@click.option(
    "--export",
    is_flag=True,
    help="Print the node groups as YAML in the format `flyte update node-groups -f` reads.",
)
@click.pass_obj
def get_node_groups(cfg: common.CLIConfig, cluster: str, export: bool):
    """Show a cluster's declared node groups.

    Node groups are the node shapes a cluster can schedule onto. This shows them
    as stored, including every label and taint, with no display filtering.

    Examples:

        $ flyte get node-groups my-cluster

        $ flyte -of json get node-groups my-cluster

        $ flyte get node-groups my-cluster --export > node-groups.yaml
    """
    from flyteplugins.union.remote import NodeGroups

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        node_groups = NodeGroups.get(cluster)
    except Exception as e:
        raise click.ClickException(f"Unable to get node groups: {_describe_error(cluster, e)}") from e

    if export:
        paths = [p for g in node_groups.pb2.node_groups for p in unknown_field_paths(g, g.name)]
        if paths:
            # stderr, so stdout stays a clean YAML file.
            click.echo(
                f"Warning: fields this version of flyteplugins-union does not know are left out of the export "
                f"({', '.join(paths)}). Upgrade flyteplugins-union to keep them.",
                err=True,
            )
        # Plain stdout, so the output can be redirected to a file unchanged.
        click.echo(node_groups_to_yaml(list(node_groups.pb2.node_groups)), nl=False)
        return
    if cfg.output_format == "json-raw":
        # Plain stdout: flyte's console forces terminal styling and wraps at its width,
        # which would put escape codes and line breaks into JSON meant for jq or a file.
        click.echo(common.format(f"Node groups {cluster}", [node_groups], cfg.output_format))
        return
    if cfg.output_format == "json":
        console.print(common.format(f"Node groups {cluster}", [node_groups], cfg.output_format))
        return
    if not node_groups.groups:
        console.print(f"[yellow]Cluster '{cluster}' declares no node groups.[/yellow]")
        return
    console.print(common.format(f"Node groups: {cluster}", node_groups.groups, cfg.output_format))
    if node_groups.generation:
        console.print(f"[dim]generation {node_groups.generation}[/dim]")


@click.command("node-groups")
@click.argument("cluster", type=str)
@click.option(
    "--file",
    "-f",
    "file_path",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Apply node groups from a YAML file instead of opening an editor.",
)
@click.option("--yes", is_flag=True, help="Skip the confirmation prompt when node groups are removed.")
@click.pass_obj
def update_node_groups(cfg: common.CLIConfig, cluster: str, file_path: str | None, yes: bool):
    """Update a cluster's node groups.

    Opens the cluster's node groups in your $EDITOR as YAML, or applies them from
    --file. Either way the result replaces the cluster's complete set: a group
    left out is removed.

    When the control plane tracks a generation for the node groups, an edit is
    refused if they changed between the read and the write. Otherwise, and
    always for --file, the last write wins.

    Whether you may write a cluster's node groups is decided by the control
    plane: node groups of a Union-provisioned cluster are managed by
    provisioning.

    Examples:

        $ flyte update node-groups my-cluster

        $ flyte get node-groups my-cluster --export > node-groups.yaml

        $ flyte update node-groups my-cluster -f node-groups.yaml
    """
    from flyteplugins.union.remote import NodeGroups

    cfg.init(project="", domain="")
    console = common.get_console()

    try:
        current = NodeGroups.get(cluster)
    except Exception as e:
        raise click.ClickException(f"Unable to get node groups: {_describe_error(cluster, e)}") from e
    _refuse_unknown_fields(current)
    old = list(current.pb2.node_groups)

    def _write(new, expected_generation: int | None):
        """Show what changes, confirm removals and write. Returns the new generation, or DECLINED."""
        added, removed, changed = _diff(old, new)
        console.print(f"Node groups for cluster [cyan]{cluster}[/cyan]:")
        _print_diff(console, added, removed, changed)
        touched = set(added) | set(changed)
        for warning in [w for g in new if g.name in touched for w in tpu_topology_warnings(g)]:
            console.print(f"  [yellow]⚠ {warning}[/yellow]")
        if removed and not yes:
            try:
                confirmed = click.confirm(f"Remove {len(removed)} node group(s) from cluster '{cluster}'?")
            except click.Abort:
                return _Outcome.ABORTED
            if not confirmed:
                return _Outcome.DECLINED
        return NodeGroups.set(cluster, new, expected_generation=expected_generation)

    if file_path:
        with open(file_path) as f:
            text = f.read()
        try:
            new = node_groups_from_yaml(text)
        except ValueError as e:
            raise click.ClickException(f"Invalid node groups in {file_path}: {e}") from e
        if new == old:
            console.print("[yellow]No changes detected.[/yellow]")
            return
        try:
            result = _write(new, None)
        except Exception as e:
            raise click.ClickException(
                f"Unable to update node groups: {_describe_error(cluster, e, write=True)}"
            ) from e
    else:
        sent_generation = bool(current.generation)
        if not sent_generation:
            console.print(
                "[dim]This control plane does not track node group generations, so a concurrent edit "
                "is not detected: the last write wins.[/dim]"
            )
        yaml_text = _header(cluster, current.org) + "\n" + node_groups_to_yaml(old)

        def _apply(edited_yaml):
            new = node_groups_from_yaml(edited_yaml)
            if new == old:
                return _Outcome.NO_CHANGES
            try:
                return _write(new, current.generation)
            except ConnectError as e:
                if e.code in _FATAL_CODES:
                    return e
                raise click.ClickException(
                    _describe_error(cluster, e, write=True, sent_generation=sent_generation)
                ) from e

        result = edit_with_retry(yaml_text, _apply, console=console, noun="node-groups")
        if result is None:
            return  # edit cancelled or saved to a file; edit_with_retry already said so
        if isinstance(result, ConnectError):
            reason = _describe_error(cluster, result, write=True, sent_generation=sent_generation)
            raise click.ClickException(f"Unable to update node groups: {reason}")

    if result is _Outcome.NO_CHANGES:
        console.print("[yellow]No changes detected.[/yellow]")
        return
    if result is _Outcome.ABORTED:
        raise click.ClickException("removal of node groups not confirmed; pass --yes to apply non-interactively")
    if result is _Outcome.DECLINED:
        console.print("[yellow]Node groups not modified.[/yellow]")
        return
    if current.generation and result == current.generation:
        console.print(f"[yellow]No change[/yellow]: node groups are still at generation {result}.")
        return
    console.print(
        f"[green]✓[/green] Updated node groups for cluster [cyan]{cluster}[/cyan]"
        + (f" (generation {result})" if result else "")
    )
