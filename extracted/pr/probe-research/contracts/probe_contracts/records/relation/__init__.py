"""A relation: the link between two records, and the words it may carry."""

from .relation import Relation
from .vocabulary import LineageEntityType, LineageProvenance, LineageRelation, RelationEnd, UseRole

__all__ = ["LineageEntityType", "LineageProvenance", "LineageRelation", "Relation", "RelationEnd", "UseRole"]
