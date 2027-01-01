"""Apply a legacy credentials mapping through ``connect``."""

from __future__ import annotations

import sys

from rasa.api.channels.v1.types import ChannelSettings


def peer_class(owner: object, published: type) -> type:
    """Use the compatibility subclass defined beside ``owner`` when one exists.

    Compatibility wrappers live in ``rasa.core.channels`` and subclass the
    published class. Methods on the published class name their sibling output
    channel directly; looking that name up on the owner's module keeps wrapper
    instances and test patches on the wrapper.
    """
    module = sys.modules.get(type(owner).__module__)
    candidate = (
        getattr(module, published.__name__, None) if module is not None else None
    )
    if isinstance(candidate, type) and issubclass(candidate, published):
        return candidate
    return published


class CredentialsConnectMixin:
    """Configure a builtin from Mantle ``ChannelSettings``.

    Published builtins still build themselves from a credentials mapping.
    ``connect`` runs that same path so a subclass can be loaded by class path
    and only override the method it wants to change.
    """

    def connect(self, settings: ChannelSettings) -> None:
        # The credentials constructor lives on the concrete channel, not here.
        build = getattr(type(self), "from_credentials")
        configured = build(dict(settings.params))
        self.__dict__.update(configured.__dict__)
