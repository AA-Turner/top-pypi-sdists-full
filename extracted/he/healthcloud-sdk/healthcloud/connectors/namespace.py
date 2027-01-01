"""Typed factories for all HealthCloud connector clients.

The factories themselves live in :mod:`healthcloud.connectors._factories`,
because declaring one (``ConnectorFactory[<Vendor>Client]``) needs its client
class at class-definition time. Keeping them there means importing *this* module
no longer imports all 32 vendor clients: the vendor graph is pulled in when a
:class:`ConnectorsNamespace` is constructed, which is the first moment a
connector can actually be used.

The factory classes stay importable from here (``from
healthcloud.connectors.namespace import AnthropicConnector``); ``__getattr__``
resolves them through the factory module on first use. The names this module used
to bind as a side effect of its eager imports -- the vendor client classes and
``ConnectorFactory`` -- stay resolvable too, one module at a time.

``__all__`` is spelled out rather than inherited from the parent package. The
eager module had no ``__all__``, so ``import *`` exported its 68 public globals
(the 32 factories, the 32 vendor clients, ``ConnectorFactory``,
``ConnectorsNamespace``, ``Literal`` and the ``__future__`` binding
``annotations``). A star import cannot reach a PEP 562 ``__getattr__``, so
without ``__all__`` the module's own factory classes would silently disappear
from ``import *``; an explicit ``__all__`` is looked up with ``getattr`` and
therefore does go through ``__getattr__``, importing nothing until it is asked.
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any, Literal

from . import _LAZY_EXPORTS

if TYPE_CHECKING:
    from .factory import ConnectorFactory

# Factory classes defined in ``._factories`` that used to be module-level names here.
_FACTORY_NAMES = frozenset(
    {
        "AnthropicConnector",
        "AppleAuthConnector",
        "AthenaHealthConnector",
        "CalConnector",
        "CareQualityConnector",
        "CMSConnector",
        "ConnectureConnector",
        "ElevenLabsConnector",
        "FedexConnector",
        "GoogleAIConnector",
        "GooglePlacesConnector",
        "GrokConnector",
        "HealthieConnector",
        "ImpiloConnector",
        "JunctionConnector",
        "NPPESConnector",
        "OpenAIConnector",
        "OuraConnector",
        "PlaidConnector",
        "QuestConnector",
        "SalesforceConnector",
        "ScrapflyConnector",
        "SenaiteConnector",
        "SendgridConnector",
        "SteadyMDConnector",
        "StediConnector",
        "StripeConnector",
        "TwilioConnector",
        "UberConnector",
        "WhoopConnector",
        "ZocdocConnector",
        "ZusConnector",
    }
)


# Vendor client classes the eager module bound by importing each ``.client`` module.
# Derived from the package's lazy map so there is one source of truth, and filtered
# to ``*.client`` entries: ``namespace`` never bound ``ConnectorClient``,
# ``ConnectorResponse`` or ``ConnectorListResponse``, so those must not resolve here.
_CLIENT_NAMES = frozenset(name for name, path in _LAZY_EXPORTS.items() if path.endswith(".client"))

# What ``import *`` exported before this module went lazy (the eager module had no
# ``__all__``, so this is its public globals, in the order it bound them).
__all__ = [
    *sorted(_CLIENT_NAMES),
    "ConnectorFactory",
    "ConnectorsNamespace",
    *sorted(_FACTORY_NAMES),
    "Literal",
    "annotations",
]


def __getattr__(name: str) -> Any:
    """Resolve a name this module used to bind on first use, then cache it."""
    if name in _FACTORY_NAMES:
        value = getattr(import_module("._factories", __package__), name)
    elif name == "ConnectorFactory":
        value = getattr(import_module(".factory", __package__), name)
    elif name in _CLIENT_NAMES:
        # ``from .<vendor>.client import <Vendor>Client`` also bound the class here.
        # The vendor client class is named after its module, so resolve it from there.
        source = _LAZY_EXPORTS[name]
        value = getattr(import_module(source, __package__), name)
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | _FACTORY_NAMES | _CLIENT_NAMES | {"ConnectorFactory"})


class ConnectorsNamespace:
    """Typed factories for all HealthCloud connector clients.

    The parent :class:`HCSDK` resolves the connector gateway URL and passes
    its bearer token here. Applications provide connector-specific secrets
    explicitly to ``create_client``; the SDK never reads hidden ``HC_*``
    environment variables.
    """

    def __init__(
        self,
        gateway_url: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        # Imported here, not at module scope: the factory classes carry their
        # client types as generic parameters, so importing them imports every
        # vendor client. Constructing a namespace is the point where that cost
        # is due; importing the namespace module is not.
        from ._factories import (
            AnthropicConnector,
            AppleAuthConnector,
            AthenaHealthConnector,
            CalConnector,
            CareQualityConnector,
            CMSConnector,
            ConnectureConnector,
            ElevenLabsConnector,
            FedexConnector,
            GoogleAIConnector,
            GooglePlacesConnector,
            GrokConnector,
            HealthieConnector,
            ImpiloConnector,
            JunctionConnector,
            NPPESConnector,
            OpenAIConnector,
            OuraConnector,
            PlaidConnector,
            QuestConnector,
            SalesforceConnector,
            ScrapflyConnector,
            SenaiteConnector,
            SendgridConnector,
            SteadyMDConnector,
            StediConnector,
            StripeConnector,
            TwilioConnector,
            UberConnector,
            WhoopConnector,
            ZocdocConnector,
            ZusConnector,
        )

        self._gateway_url = gateway_url
        self._access_token = access_token
        self._timeout = timeout
        self.anthropic = AnthropicConnector(gateway_url, access_token, timeout)
        self.apple_auth = AppleAuthConnector(gateway_url, access_token, timeout)
        self.athena_health = AthenaHealthConnector(gateway_url, access_token, timeout)
        self.cal = CalConnector(gateway_url, access_token, timeout)
        self.carequality = CareQualityConnector(gateway_url, access_token, timeout)
        self.cms = CMSConnector(gateway_url, access_token, timeout)
        self.connecture = ConnectureConnector(gateway_url, access_token, timeout)
        self.elevenlabs = ElevenLabsConnector(gateway_url, access_token, timeout)
        self.fedex = FedexConnector(gateway_url, access_token, timeout)
        self.google_ai = GoogleAIConnector(gateway_url, access_token, timeout)
        self.google_places = GooglePlacesConnector(gateway_url, access_token, timeout)
        self.grok = GrokConnector(gateway_url, access_token, timeout)
        self.healthie = HealthieConnector(gateway_url, access_token, timeout)
        self.impilo = ImpiloConnector(gateway_url, access_token, timeout)
        self.junction = JunctionConnector(gateway_url, access_token, timeout)
        self.nppes = NPPESConnector(gateway_url, access_token, timeout)
        self.openai = OpenAIConnector(gateway_url, access_token, timeout)
        self.oura = OuraConnector(gateway_url, access_token, timeout)
        self.plaid = PlaidConnector(gateway_url, access_token, timeout)
        self.quest = QuestConnector(gateway_url, access_token, timeout)
        self.salesforce = SalesforceConnector(gateway_url, access_token, timeout)
        self.scrapfly = ScrapflyConnector(gateway_url, access_token, timeout)
        self.senaite = SenaiteConnector(gateway_url, access_token, timeout)
        self.sendgrid = SendgridConnector(gateway_url, access_token, timeout)
        self.steadymd = SteadyMDConnector(gateway_url, access_token, timeout)
        self.stedi = StediConnector(gateway_url, access_token, timeout)
        self.stripe = StripeConnector(gateway_url, access_token, timeout)
        self.twilio = TwilioConnector(gateway_url, access_token, timeout)
        self.uber = UberConnector(gateway_url, access_token, timeout)
        self.whoop = WhoopConnector(gateway_url, access_token, timeout)
        self.zocdoc = ZocdocConnector(gateway_url, access_token, timeout)
        self.zus = ZusConnector(gateway_url, access_token, timeout)

    def set_access_token(self, token: str | None) -> None:
        """Propagate a new HealthCloud bearer token to all live clients."""
        self._access_token = token
        for factory in self._all_factories():
            factory.set_access_token(token)

    def close(self) -> None:
        """Close all connector clients created by this namespace."""
        for factory in self._all_factories():
            factory.close()

    def _all_factories(self) -> list[ConnectorFactory]:
        from .factory import ConnectorFactory

        return [value for value in vars(self).values() if isinstance(value, ConnectorFactory)]
