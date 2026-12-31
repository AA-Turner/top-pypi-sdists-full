"""Computer: a person's machine with Probe on it, and what it last reported."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from ...transcript_switch import SwitchedBy, TranscriptState
from ..field_facts import Column, FieldFacts, Key, ValueType, Worked
from ..records import Record


class Computer(Record):
    """A computer a person paired with Probe."""

    table: ClassVar[str] = "client_devices"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    user_id: Annotated[UUID, FieldFacts("Person", ValueType.PERSON)]
    name: Annotated[str, FieldFacts("Name", ValueType.NAME)]
    device_instance_id: Annotated[str, FieldFacts("ID on the computer", ValueType.TEXT)]
    mcp_installed: Annotated[bool | None, FieldFacts("Agents set up", ValueType.YES_NO)] = None
    skills_installed: Annotated[bool | None, FieldFacts("Skills installed", ValueType.YES_NO)] = None
    capture_installed: Annotated[bool | None, FieldFacts("Recording installed", ValueType.YES_NO)] = None
    auto_update_enabled: Annotated[bool | None, FieldFacts("Updates itself", ValueType.YES_NO)] = None
    version: Annotated[str | None, FieldFacts("Version", ValueType.TEXT, home=Column("version", table="client_device_versions"))] = None
    last_seen_at: Annotated[datetime | None, FieldFacts("Last heard", ValueType.TIME)] = None
    last_upload_at: Annotated[datetime | None, FieldFacts("Last upload", ValueType.TIME, home=Worked("app.capture.clients.installations.captures:fetch_last_uploads"))] = None
    # What its upload key says about it: `ingest_tokens.device_metadata`.
    label: Annotated[str | None, FieldFacts("Name at sign-in", ValueType.NAME, home=Key("device_metadata", "label", table="ingest_tokens"))] = None
    hostname: Annotated[str | None, FieldFacts("Hostname", ValueType.TEXT, home=Key("device_metadata", "hostname", table="ingest_tokens"))] = None
    os: Annotated[str | None, FieldFacts("System", ValueType.TEXT, home=Key("device_metadata", "os", table="ingest_tokens"))] = None
    source: Annotated[str | None, FieldFacts("Agent", ValueType.CHOICE, home=Key("device_metadata", "source", table="ingest_tokens"))] = None
    transcript_state: Annotated[TranscriptState | None, FieldFacts("Transcripts", ValueType.CHOICE)] = None
    transcript_off_by: Annotated[SwitchedBy | None, FieldFacts("Transcripts turned off by", ValueType.CHOICE)] = None
    transcript_off_at: Annotated[datetime | None, FieldFacts("Transcripts turned off", ValueType.TIME)] = None
    capabilities_reported_at: Annotated[datetime | None, FieldFacts("Reported", ValueType.TIME)] = None
    install_completed_at: Annotated[datetime | None, FieldFacts("Set up", ValueType.TIME)] = None
    retired_at: Annotated[datetime | None, FieldFacts("Removed", ValueType.TIME)] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
