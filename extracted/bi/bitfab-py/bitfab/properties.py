from __future__ import annotations

from typing import Literal, TypedDict
from urllib.parse import quote, urlencode

from bitfab.http import HttpClient

PROPERTIES_PATH = "/api/sdk/properties"

PropertyKind = Literal["metric", "classification"]
"""What a property holds. ``"metric"``: a finite number. ``"classification"``:
one of a fixed list of options. A property's kind is set when it is created and
never changes."""


class SavePropertyParams(TypedDict, total=False):
    """What to send to ``client.properties.save``. Without ``id`` it creates a
    property; with ``id`` it edits that property.

    Creating: ``traceFunctionKey``, ``name`` and ``kind`` are required. A new
    classification must list its ``options``, and a metric takes none. A name
    the trace function already has is refused, and the error names its id. The
    same name on another trace function is a separate property.

    Editing: ``traceFunctionKey`` is refused. ``name`` renames the property, and
    every trace's value keeps pointing at it. ``options`` replaces a
    classification's whole list, and dropping an option a trace still holds is
    refused. ``kind`` cannot change: sending a different one is refused.
    """

    id: str
    traceFunctionKey: str
    name: str
    kind: PropertyKind
    options: list[str]


class TraceProperty(TypedDict):
    """A property defined on a trace function.

    ``options`` is the full list of options for a ``"classification"`` and
    empty for a ``"metric"``. ``source`` is always ``"external"``: the property
    was defined from outside Bitfab.
    """

    id: str
    traceFunctionKey: str
    name: str
    kind: PropertyKind
    options: list[str]
    source: Literal["external"]
    createdAt: str
    updatedAt: str


class PropertiesClient:
    """Properties defined on a trace function, which traces of that function can then hold values for."""

    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client

    def save(self, property: SavePropertyParams) -> TraceProperty:
        """Create a property, or edit one by ``id``.

        Creating needs ``traceFunctionKey``, ``name`` and ``kind``. A new
        classification must list its ``options``, a metric takes none, and a
        name the trace function already has is refused.

        Editing refuses ``traceFunctionKey``. ``name`` renames the property and
        every trace's value keeps pointing at it. ``options`` replaces a
        classification's whole list, and dropping an option a trace still holds
        is refused. ``kind`` cannot change.

        A refused save is a 400 and raises ``requests.HTTPError``. Returns the
        property as stored after the save.
        """
        return self._http_client.request(PROPERTIES_PATH, dict(property))["property"]

    def get(self, property_id: str) -> TraceProperty:
        """Read one property. An unknown id is a 400 and raises ``requests.HTTPError``."""
        return self._http_client.get(
            f"{PROPERTIES_PATH}/{quote(property_id, safe='')}"
        )["property"]

    def list(self, trace_function_key: str) -> list[TraceProperty]:
        """List the properties defined on one trace function, ordered by name."""
        query = urlencode({"traceFunctionKey": trace_function_key})
        return list(self._http_client.get(f"{PROPERTIES_PATH}?{query}")["properties"])

    def delete(self, property_id: str) -> TraceProperty:
        """Delete a property and every trace's value for it, and return the deleted property.

        An unknown id is a 400 and raises ``requests.HTTPError``.
        """
        return self._http_client.request(
            f"{PROPERTIES_PATH}/{quote(property_id, safe='')}", {}, method="DELETE"
        )["property"]
