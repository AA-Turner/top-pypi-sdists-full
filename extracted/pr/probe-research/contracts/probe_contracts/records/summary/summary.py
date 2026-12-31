"""Summary: the page Probe or an agent wrote about a project or an experiment."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..experiment.vocabulary import FieldSource
from ..field_facts import FieldFacts, Key, ValueType, Worked
from ..records import Record


class Summary(Record):
    """A written page. Some of it is copied to the project's and experiment's `metadata.overview`; this is the source."""

    table: ClassVar[str] = "entity_overviews"

    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    anchor_type: Annotated[str, FieldFacts("About a", ValueType.CHOICE, is_public=True)]
    anchor_id: Annotated[UUID, FieldFacts("About", ValueType.LINK, is_public=True)]
    bullets: Annotated[list[str], FieldFacts("Bullets", ValueType.TEXT, is_list=True, home=Worked("app.generation.overviews.derive:get_first_bullets"))] = Field(default_factory=list)
    html: Annotated[str | None, FieldFacts("Page", ValueType.TEXT, is_public=True, public_cut="app.accounts.sharing.public.artifact_links:link_public_files")] = None
    plan: Annotated[str | None, FieldFacts("Plan of the page", ValueType.TEXT)] = None
    blurb: Annotated[str | None, FieldFacts("In one line", ValueType.TEXT)] = None
    series: Annotated[dict | None, FieldFacts("Charts", ValueType.BLOCK, is_public=True, public_cut="app.shared.blocks.visuals:page_series_for_wire")] = None
    visuals: Annotated[dict | None, FieldFacts("Charts it draws", ValueType.BLOCK, home=Key("series", "visuals"))] = None
    source: Annotated[FieldSource | None, FieldFacts("Written by a", ValueType.CHOICE, is_public=True)] = None
    model: Annotated[str | None, FieldFacts("Written by", ValueType.TEXT, is_public=True)] = None
    prompt_version: Annotated[str | None, FieldFacts("Prompt version", ValueType.TEXT)] = None
    generated_at: Annotated[datetime | None, FieldFacts("Written", ValueType.TIME, is_public=True)] = None
    version: Annotated[int, FieldFacts("Version", ValueType.NUMBER, is_public=True)] = 0
    basis: Annotated[dict | None, FieldFacts("Made from", ValueType.BLOCK)] = None
    # Keys of `basis` our code reads.
    recorder: Annotated[dict | None, FieldFacts("Written by the daemon", ValueType.BLOCK, home=Key("basis", "recorder"))] = None
    fingerprints: Annotated[dict | None, FieldFacts("Fingerprints of its sources", ValueType.BLOCK, home=Key("basis", "fingerprints"))] = None
    sessions: Annotated[list[str], FieldFacts("Sessions read", ValueType.LINK, is_list=True, home=Key("basis", "sessions"))] = Field(default_factory=list)
    erased_sessions: Annotated[list[str], FieldFacts("Sessions erased since", ValueType.LINK, is_list=True, home=Key("basis", "erased_sessions"))] = Field(default_factory=list)
    erased_at: Annotated[str | None, FieldFacts("Erased", ValueType.TIME, home=Key("basis", "erased_at"))] = None
    erased_version: Annotated[int | None, FieldFacts("Version erased", ValueType.NUMBER, home=Key("basis", "erased_version"))] = None
    failed_reason: Annotated[str | None, FieldFacts("Failed because", ValueType.TEXT)] = None
    skip_reason: Annotated[str | None, FieldFacts("Not written because", ValueType.TEXT)] = None
    last_attempt_at: Annotated[datetime | None, FieldFacts("Last tried", ValueType.TIME)] = None
    created_at: Annotated[datetime | None, FieldFacts("Created", ValueType.TIME)] = None
    updated_at: Annotated[datetime | None, FieldFacts("Updated", ValueType.TIME)] = None
