"""DigestResource (client.digest, typed reads) and DigestMixin, Client's methods: the team's research
directions (the digest's tree and one direction's card). Twin: app/generation/directions."""

from __future__ import annotations

from probe.generated.api_paths import DIRECTION, DIRECTIONS

from .....generated.sdk_models import DirectionCard, DirectionTree
from ...resource import Resource


class DigestMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def get_direction_tree(self) -> dict:
        """``GET /v1/directions``: the team's research directions, as the digest groups its work."""
        return self.transport.get(DIRECTIONS)

    def get_direction(self, direction_id: str) -> dict:
        """``GET /v1/directions/{id}``: one direction's card (its work, findings and next steps)."""
        return self.transport.get(DIRECTION.format(direction_id=direction_id))


class DigestResource(Resource):
    """`client.digest`: typed directions reads."""

    __slots__ = ()

    def get_directions(self) -> DirectionTree:
        """`Client.get_direction_tree` as a `DirectionTree`."""
        return self._to_model(DirectionTree, self._client.get_direction_tree())

    def get_direction(self, direction_id: str) -> DirectionCard:
        """`Client.get_direction` as a `DirectionCard`."""
        return self._to_model(DirectionCard, self._client.get_direction(direction_id))
