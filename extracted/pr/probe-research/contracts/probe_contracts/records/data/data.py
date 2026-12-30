"""Data: a dataset, an environment or a base model, wherever its bytes are."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, Column, FieldFacts, Key, Unit, ValueType, Worked
from ..records import Record
from .vocabulary import IdentityStrength, SourceKind, SourceProvider


class Data(Record):
    """A dataset, environment, eval or base model as the Data page reads it: a source outside Probe, or a file inside it."""

    table: ClassVar[str] = "external_sources"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    kind: Annotated[SourceKind, FieldFacts("Kind", ValueType.CHOICE, is_public=True)]
    provider: Annotated[SourceProvider | None, FieldFacts("Kept at", ValueType.CHOICE)] = None
    # The name a person gave it, else the source's title, else its address.
    name: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True, public_cut="app.files.catalog.display:get_public_name", home=Column("display_name", table="artifacts"))]
    title: Annotated[str | None, FieldFacts("Title", ValueType.NAME)] = None
    uri: Annotated[str, FieldFacts("Address", ValueType.LINK)]
    canonical_key: Annotated[str, FieldFacts("Address in one spelling", ValueType.TEXT)]
    revision: Annotated[str | None, FieldFacts("Version", ValueType.TEXT)] = None
    description: Annotated[str | None, FieldFacts("Description", ValueType.TEXT)] = None
    license: Annotated[str | None, FieldFacts("License", ValueType.TEXT)] = None
    homepage: Annotated[str | None, FieldFacts("Homepage", ValueType.LINK)] = None
    citation: Annotated[str | None, FieldFacts("Citation", ValueType.TEXT)] = None
    retrieved_at: Annotated[datetime | None, FieldFacts("Fetched", ValueType.TIME)] = None
    content_hash: Annotated[str | None, FieldFacts("Fingerprint", ValueType.TEXT)] = None
    rows: Annotated[int | None, FieldFacts("Rows", ValueType.COUNT, is_public=True, home=Column("rows", table="dataset_manifests"))] = None
    files: Annotated[int | None, FieldFacts("Files", ValueType.COUNT, home=Column("files", table="dataset_manifests"))] = None
    size_bytes: Annotated[int | None, FieldFacts("Size", ValueType.NUMBER, unit=Unit.BYTE, is_public=True, home=Column("bytes", table="dataset_manifests"))] = None
    # `managed`, `held` or outside Probe.
    stored: Annotated[str | None, FieldFacts("Stored in", ValueType.CHOICE, home=Worked("app.files.catalog.datasets.listed:get_dataset_stored_sql"))] = None
    runs_using: Annotated[int | None, FieldFacts("Used by", ValueType.COUNT, home=Worked("app.files.catalog.sources.sources:source_counts"))] = None
    created_by: Annotated[UUID | None, FieldFacts("Created by", ValueType.PERSON)] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
    meta: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
    # Keys of `meta` our code reads: an environment, then an eval.
    readme: Annotated[dict | None, FieldFacts("Readme", ValueType.BLOCK, home=Key("meta", "readme"))] = None
    tags: Annotated[list[str], FieldFacts("Tags", ValueType.TEXT, is_list=True, home=Key("meta", "tags"))] = Field(default_factory=list)
    tasks: Annotated[dict | None, FieldFacts("Tasks", ValueType.BLOCK, home=Key("meta", "tasks"))] = None
    package: Annotated[str | None, FieldFacts("Package", ValueType.TEXT, home=Key("meta", "package"))] = None
    harness: Annotated[dict | None, FieldFacts("Run with", ValueType.BLOCK, home=Key("meta", "harness"))] = None
    dataset: Annotated[dict | None, FieldFacts("Dataset", ValueType.LINK, home=Key("meta", "dataset"))] = None
    scorer: Annotated[str | None, FieldFacts("Scored by", ValueType.TEXT, home=Key("meta", "scorer"))] = None
    prompt_sha256: Annotated[str | None, FieldFacts("Fingerprint of the prompt", ValueType.TEXT, home=Key("meta", "prompt_sha256"))] = None
    # Keys of a stored version.
    identity: Annotated[IdentityStrength | None, FieldFacts("How sure we are of the version", ValueType.CHOICE, home=Key("meta", "identity", table="artifact_versions"))] = None
    change: Annotated[dict | None, FieldFacts("What changed", ValueType.BLOCK, home=Key("meta", "change", table="artifact_versions"))] = None
    step: Annotated[dict | None, FieldFacts("Step", ValueType.BLOCK, home=Key("meta", "step", table="artifact_versions"))] = None
    made_at: Annotated[str | None, FieldFacts("Made", ValueType.TIME, home=Key("meta", "made_at", table="artifact_versions"))] = None
    composition: Annotated[list[dict], FieldFacts("Made of", ValueType.LINK, is_list=True, home=Key("meta", "composition", table="artifact_versions"))] = Field(default_factory=list)
    hosted: Annotated[bool | None, FieldFacts("Held by Probe", ValueType.YES_NO, home=Key("meta", "hosted", table="artifact_versions"))] = None
    version_rows: Annotated[int | None, FieldFacts("Rows as declared", ValueType.COUNT, home=Key("meta", "rows", table="artifact_versions"))] = None
