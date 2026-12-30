"""A relation: the link between two records, and the words it may carry."""

from .relation import Relation
from .vocabulary import LineageEntityType, LineageRelation, RelationEnd, UseRole

__all__ = ["LineageEntityType", "LineageRelation", "Relation", "RelationEnd", "UseRole"]
