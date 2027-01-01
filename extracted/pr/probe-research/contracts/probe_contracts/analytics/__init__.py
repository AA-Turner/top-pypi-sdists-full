"""The product-analytics catalogs (events.json, surfaces.json) and their checked loaders, the mark on email links, and
the first visit (first_visit.json)."""

from .analytics import (
    CATALOG_PATH,
    SURFACE_CATALOG_PATH,
    CatalogError,
    CatalogEvent,
    CatalogGroup,
    CatalogSurface,
    EventCatalog,
    Runtime,
    SurfaceCatalog,
)
from .email_link import EMAIL_LINKS_PATH, FROM_EMAIL
from .first_visit import (
    FIRST_VISIT,
    FIRST_VISIT_PATH,
    FirstVisitError,
    FirstVisitFormat,
    FoundViaGap,
    SignupSource,
)

__all__ = [
    "CATALOG_PATH",
    "EMAIL_LINKS_PATH",
    "FIRST_VISIT",
    "FIRST_VISIT_PATH",
    "FROM_EMAIL",
    "SURFACE_CATALOG_PATH",
    "CatalogError",
    "CatalogEvent",
    "CatalogGroup",
    "CatalogSurface",
    "EventCatalog",
    "FirstVisitError",
    "FirstVisitFormat",
    "FoundViaGap",
    "Runtime",
    "SignupSource",
    "SurfaceCatalog",
]
