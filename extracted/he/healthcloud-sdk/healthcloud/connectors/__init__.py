"""Connector clients, re-exported lazily so importing one imports one module.

This package used to import all 32 vendor client modules eagerly, so reaching for
a single connector *model* -- ``from healthcloud.connectors.models import
ConnectorResponse``, which is how ``healthcloud`` re-exports it -- paid for the
whole vendor graph (~0.6s of CPU inside an ``hc`` process that only needed a
model). Every name still resolves exactly as before, ``__all__`` is unchanged and
``import *`` / ``dir()`` advertise the same surface; only the import order
changed.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

# exported name -> submodule that defines it
_LAZY_EXPORTS: dict[str, str] = {
    "ConnectorsNamespace": ".namespace",
    "ConnectorClient": ".base",
    "ConnectorResponse": ".models",
    "ConnectorListResponse": ".models",
    "AnthropicClient": ".anthropic.client",
    "AppleAuthClient": ".apple_auth.client",
    "AthenaHealthClient": ".athena_health.client",
    "CalClient": ".cal.client",
    "CareQualityClient": ".carequality.client",
    "CMSClient": ".cms.client",
    "ConnectureClient": ".connecture.client",
    "ElevenLabsClient": ".elevenlabs.client",
    "FedexClient": ".fedex.client",
    "GoogleAIClient": ".google_ai.client",
    "GooglePlacesClient": ".google_places.client",
    "GrokClient": ".grok.client",
    "HealthieClient": ".healthie.client",
    "ImpiloClient": ".impilo.client",
    "JunctionClient": ".junction.client",
    "NPPESClient": ".nppes.client",
    "OpenAIClient": ".openai.client",
    "OuraClient": ".oura.client",
    "PlaidClient": ".plaid.client",
    "QuestClient": ".quest.client",
    "SalesforceClient": ".salesforce.client",
    "ScrapflyClient": ".scrapfly.client",
    "SenaiteClient": ".senaite.client",
    "SendgridClient": ".sendgrid.client",
    "SteadyMDClient": ".steadymd.client",
    "StediClient": ".stedi.client",
    "StripeClient": ".stripe.client",
    "TwilioClient": ".twilio.client",
    "UberClient": ".uber.client",
    "WhoopClient": ".whoop.client",
    "ZocdocClient": ".zocdoc.client",
    "ZusClient": ".zus.client",
}

# Submodules the eager package always bound as attributes (``connectors.models``,
# ``connectors.cal``, ...). Importing the package used to import all of them, so
# every one was reachable by name; resolving them on demand keeps that true
# without paying for the vendor graph.
_SUBMODULES = frozenset({path.split(".")[1] for path in _LAZY_EXPORTS.values()} | {"factory"})

__all__ = list(_LAZY_EXPORTS)


def __getattr__(name: str) -> Any:
    """Import the defining module on first access, then cache the value."""
    module_path = _LAZY_EXPORTS.get(name)
    if module_path is not None:
        value = getattr(import_module(module_path, __name__), name)
    elif name in _SUBMODULES:
        value = import_module(f".{name}", __name__)
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__) | _SUBMODULES)
