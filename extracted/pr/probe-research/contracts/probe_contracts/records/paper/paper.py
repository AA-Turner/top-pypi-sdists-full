"""Paper: a paper a project keeps, what was read from it and why it matters."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, FieldFacts, Key, ValueType
from ..records import Record
from .vocabulary import PaperLineageState


class Paper(Record):
    """A paper of a project. A field typed by a person wins over the one read from the paper (`extracted_*`)."""

    table: ClassVar[str] = "papers"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID, FieldFacts("Project", ValueType.LINK)]
    title: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    authors: Annotated[str | None, FieldFacts("Authors", ValueType.TEXT, is_public=True)] = None
    source_url: Annotated[str | None, FieldFacts("Source", ValueType.LINK, is_public=True, public_cut="app.accounts.sharing.schemas:to_public_link")] = None
    repo_url: Annotated[str | None, FieldFacts("Repository", ValueType.LINK, is_public=True, public_cut="app.accounts.sharing.schemas:to_public_link")] = None
    summary_md: Annotated[str | None, FieldFacts("Summary", ValueType.TEXT, is_public=True)] = None
    discrepancies_md: Annotated[str | None, FieldFacts("What does not match", ValueType.TEXT, is_public=True)] = None
    relevance: Annotated[str | None, FieldFacts("Relevance note", ValueType.TEXT)] = None
    tags: Annotated[list[str], FieldFacts("Tags", ValueType.TEXT, is_list=True)] = Field(default_factory=list)
    extracted_title: Annotated[str | None, FieldFacts("Title in the paper", ValueType.NAME, is_public=True)] = None
    extracted_abstract: Annotated[str | None, FieldFacts("Abstract", ValueType.TEXT, is_public=True)] = None
    extracted_authors: Annotated[list[str], FieldFacts("Authors in the paper", ValueType.TEXT, is_list=True)] = Field(default_factory=list)
    extracted_venue: Annotated[str | None, FieldFacts("Venue", ValueType.TEXT)] = None
    extracted_published_at: Annotated[str | None, FieldFacts("Published", ValueType.TIME)] = None
    extracted_categories: Annotated[list[str], FieldFacts("Topics", ValueType.TEXT, is_list=True)] = Field(default_factory=list)
    title_customized: Annotated[bool, FieldFacts("Name typed by a person", ValueType.YES_NO)] = False
    authors_customized: Annotated[bool, FieldFacts("Authors typed by a person", ValueType.YES_NO)] = False
    lineage_state: Annotated[PaperLineageState | None, FieldFacts("Where it was found", ValueType.STATUS)] = None
    created_at: Annotated[datetime, FieldFacts("Added", ValueType.TIME, is_public=True)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME, is_public=True)]
    extraction_metadata: Annotated[dict | None, OPEN_FIELD] = None
    # Keys of `extraction_metadata` our code reads. The database copies `status` into the column (0783).
    extraction_status: Annotated[str | None, FieldFacts("Reading", ValueType.STATUS)] = None
    identifiers: Annotated[dict | None, FieldFacts("Paper IDs", ValueType.BLOCK, home=Key("extraction_metadata", "identifiers"))] = None
    extraction_provenance: Annotated[list[dict], FieldFacts("Read by", ValueType.BLOCK, is_list=True, home=Key("extraction_metadata", "provenance"))] = Field(default_factory=list)
    extraction_warnings: Annotated[list[str], FieldFacts("Problems while reading", ValueType.TEXT, is_list=True, home=Key("extraction_metadata", "warnings"))] = Field(default_factory=list)
    dates: Annotated[dict | None, FieldFacts("Dates", ValueType.BLOCK, home=Key("extraction_metadata", "dates"))] = None
    canonical_url: Annotated[str | None, FieldFacts("Address of the paper", ValueType.LINK, home=Key("extraction_metadata", "canonical_url"))] = None
    source_content_hash: Annotated[str | None, FieldFacts("Fingerprint of the text", ValueType.TEXT, home=Key("extraction_metadata", "source_content_hash"))] = None
