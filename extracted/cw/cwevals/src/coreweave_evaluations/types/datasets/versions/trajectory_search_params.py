# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import TypedDict

__all__ = ["TrajectorySearchParams"]


class TrajectorySearchParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    filter: str
    """
    Selects trajectories using comparisons on name, depth, parent_trajectory_id, and
    trajectory_variant joined with AND, OR, and NOT. A top-level trajectory's
    parent_trajectory_id is null. trajectory_variant is the trajectory's own
    variant, not its root case's, and is null for a trajectory created without one.
    Compare parent_trajectory_id with null or a whole trajectory ID in either letter
    case. Any other string, including a wildcard pattern, returns 400. Parentheses
    group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
    at one level needs parentheses. Parentheses nest at most 32 deep.

    For name and trajectory_variant comparisons with = or !=, use these patterns:

        *    matches zero or more characters

    - matches a literal asterisk \\ matches a literal backslash

    A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
    literals in total.

    Example:

        depth = 0
    """

    limit: int
    """Maximum number of results to return in one page."""

    order_by: str
    """
    name, depth, parent_trajectory_id, or trajectory_variant, optionally followed by
    desc for descending order. Without desc, sorting is ascending. Omit to list
    trajectories in the order they were created.
    """
