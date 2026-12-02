"""Collections subsystem — user-defined databases with typed properties.

Phase 1 (2026-06-11): schema primitives + service CRUD + REST API + UI
rendered through the shared DatabaseViews components. Phase 2 adds
relation/rollup/formula property types, agent tools + skill, CSV import.
"""
from agntspace.collections.schemas import (
    PROPERTY_TYPES,
    derive_slug,
    normalize_properties,
    validate_item_values,
    validate_value,
)
from agntspace.collections.service import CollectionsService

__all__ = [
    "PROPERTY_TYPES",
    "CollectionsService",
    "derive_slug",
    "normalize_properties",
    "validate_item_values",
    "validate_value",
]
