"""Immutable event identifiers shared by the importer and the client checker."""

import json
import uuid
from uuid import UUID

#: Ids are uuid5 of (run, call[, event]) in this namespace, so a resend rewrites the same rows.
IMPORT_NAMESPACE = UUID("fd2cff5f-bc85-58c4-a3bb-fe7632f4ccdc")


def make_rollout_id(run_id: UUID, external_rollout_id: str) -> UUID:
    """A retry for this run and external ID must always find the same rollout."""
    return uuid.uuid5(IMPORT_NAMESPACE, json.dumps([str(run_id), external_rollout_id]))


def make_event_id(run_id: UUID, external_rollout_id: str, timeline_event_id: str) -> UUID:
    return uuid.uuid5(IMPORT_NAMESPACE, json.dumps([str(run_id), external_rollout_id, timeline_event_id]))
