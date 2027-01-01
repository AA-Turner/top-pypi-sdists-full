"""Whether the ``complete`` tool belongs in this turn's offer."""

from __future__ import annotations

from typing import Optional

from rasa.mantle.skills.catalog import (
    SkillCatalog,
    is_ordered_block_target_id,
    skill_has_prose,
)


def should_offer_complete(
    skill_catalog: SkillCatalog,
    active_target_id: Optional[str],
) -> bool:
    """Return whether the LLM ``complete`` tool belongs in this turn's schema.

    Offered when the active target is prose. Withheld while an ordered block is
    active because blocks finish via ``END`` before returning to parent prose.
    """
    if active_target_id is None:
        return False
    skill = skill_catalog.owning_skill_for_target_id(active_target_id)
    if skill is None:
        return False
    if is_ordered_block_target_id(skill.id, active_target_id):
        return False
    return skill_has_prose(skill)
