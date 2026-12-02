"""People routes — the person-aware write path for contact cards.

One deliberate route: creating a card from the UI MUST go through
``PeopleService.upsert_contact`` (ensures the contacts collection, links
the entity-registry person, keeps ONE card per person) — raw collection
item CRUD would mint cards with no ``entity`` value, which the
contact-candidate detector's "already carded" check reads, setting up
double-proposals. Edits and deletes of an EXISTING card stay on the
generic ``/api/collections/contacts/items/*`` routes (the card already
carries its entity; ``values`` merge per-key).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

log = logging.getLogger(__name__)

router = APIRouter(tags=["people"])


class ContactUpsertRequest(BaseModel):
    name: str
    email: str = ""
    phone: str = ""
    company: str = ""
    role: str = ""
    birthday: str = ""
    category: str = ""
    nickname: str = ""
    pronouns: str = ""
    relationship: str = ""
    address: str = ""
    website: str = ""
    notes: str = ""
    force_new: bool = False


@router.post("/people/contacts")
async def upsert_contact_route(request: Request, body: ContactUpsertRequest) -> dict:
    """Create or update the one card for a person, entity-linked.

    Same engine the agent's ``upsert_contact`` tool and the proposal
    approvals use (Rule 25 shared-path — one writer, one card shape).
    """
    people = getattr(request.app.state, "people", None)
    if people is None:
        raise HTTPException(status_code=503, detail="People service not wired")
    import asyncio

    result = await asyncio.to_thread(
        people.upsert_contact,
        body.name,
        email=body.email,
        phone=body.phone,
        company=body.company,
        role=body.role,
        birthday=body.birthday,
        category=body.category,
        nickname=body.nickname,
        pronouns=body.pronouns,
        relationship=body.relationship,
        address=body.address,
        website=body.website,
        notes=body.notes,
        source="manual",
        force_new=body.force_new,
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=str(result.get("error") or "invalid contact"))
    return result


@router.get("/people/others")
async def list_other_people_route(
    request: Request, limit: int = 100, offset: int = 0
) -> dict:
    """People the knowledge graph knows who have no contact card — the
    /contacts page's "Other people" section. Pure read; ``total`` is the
    true filtered count (Rule 20), evidence-sorted strongest first."""
    people = getattr(request.app.state, "people", None)
    if people is None:
        raise HTTPException(status_code=503, detail="People service not wired")
    import asyncio

    return await asyncio.to_thread(
        people.list_other_people, limit=limit, offset=offset
    )
