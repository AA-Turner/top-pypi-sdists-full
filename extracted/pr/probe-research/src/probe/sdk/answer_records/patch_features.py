"""The run PATCH fields an older server drops without a word (it answers 200), and how to tell it did. One check for every
such field, asked of a queued body: by `probe sync` before it delivers, and by whoever delivers any other queue."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..client.client import Client


@dataclass(frozen=True, slots=True)
class PatchFeature:
    """``field`` of a run PATCH, stored only by a server that declares ``name`` (`GET /v1/server/features`)."""

    field: str
    name: str
    #: What `probe sync` says of ``{count}`` of them it delivered to a server without it.
    sync_words: str
    #: The answer's own proof the field was read: absent or null, it was dropped. None: only ``name`` tells.
    answer_field: str | None = None


CONFIG_MERGE = PatchFeature(
    "config_merge", "run_config_merge",
    "this server cannot merge a run's config after it started (feature run_config_merge): {count} config update(s) "
    "recorded offline are not stored; the run keeps the config it was created with. Upgrade the server to keep them.",
)
TEXT_IF_ABSENT = PatchFeature(
    "text_if_absent", "run_text_if_absent",
    "this server cannot add a script's description or intent to a run its launcher opened (feature "
    "run_text_if_absent): {count} recorded offline are not stored. Give them at launch: probe exec --name 'TITLE' "
    "--description 'TEXT' --intent 'TEXT' -- CMD",
    answer_field="text_outcomes",
)
_FEATURES = (CONFIG_MERGE, TEXT_IF_ABSENT)


def find_untaken(client: "Client", bodies: Iterable[object], *, answer: object = None) -> dict[PatchFeature, int]:
    """The features ``bodies`` need and the server lacks, each with how many need it. ``answer``: what the server
    replied to the one body given. Raises what asking the server raised."""
    needed = [feature for body in bodies if isinstance(body, dict) for feature in _FEATURES if body.get(feature.field)]
    untaken: dict[PatchFeature, int] = {}
    for feature in needed:
        if not _is_taken(client, feature, answer):
            untaken[feature] = untaken.get(feature, 0) + 1
    return untaken


def _is_taken(client: "Client", feature: PatchFeature, answer: object) -> bool:
    if feature.answer_field is not None and isinstance(answer, dict):
        return answer.get(feature.answer_field) is not None
    return client.supports_feature(feature.name)
