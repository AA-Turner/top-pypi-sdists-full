"""The per-connector client factories.

These classes subclass ``ConnectorFactory[<Vendor>Client]``, which needs the
concrete client class at class-definition time, so this module imports all 32
vendor clients. It is therefore imported by
:class:`healthcloud.connectors.namespace.ConnectorsNamespace` when a namespace is
*constructed*, never when a module is merely imported -- that keeps
``import healthcloud.connectors`` and ``from healthcloud.connectors.namespace
import ConnectorsNamespace`` free of the vendor import graph.
"""

from __future__ import annotations

from typing import Literal

from .anthropic.client import AnthropicClient
from .apple_auth.client import AppleAuthClient
from .athena_health.client import AthenaHealthClient
from .cal.client import CalClient
from .carequality.client import CareQualityClient
from .cms.client import CMSClient
from .connecture.client import ConnectureClient
from .elevenlabs.client import ElevenLabsClient
from .factory import ConnectorFactory
from .fedex.client import FedexClient
from .google_ai.client import GoogleAIClient
from .google_places.client import GooglePlacesClient
from .grok.client import GrokClient
from .healthie.client import HealthieClient
from .impilo.client import ImpiloClient
from .junction.client import JunctionClient
from .nppes.client import NPPESClient
from .openai.client import OpenAIClient
from .oura.client import OuraClient
from .plaid.client import PlaidClient
from .quest.client import QuestClient
from .salesforce.client import SalesforceClient
from .scrapfly.client import ScrapflyClient
from .senaite.client import SenaiteClient
from .sendgrid.client import SendgridClient
from .steadymd.client import SteadyMDClient
from .stedi.client import StediClient
from .stripe.client import StripeClient
from .twilio.client import TwilioClient
from .uber.client import UberClient
from .whoop.client import WhoopClient
from .zocdoc.client import ZocdocClient
from .zus.client import ZusClient


class AnthropicConnector(ConnectorFactory[AnthropicClient]):
    def create_client(
        self,
        *,
        api_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> AnthropicClient:
        return self._build(AnthropicClient, api_key=api_key, mode=mode)


class AppleAuthConnector(ConnectorFactory[AppleAuthClient]):
    def create_client(
        self,
        *,
        team_id: str,
        client_id: str,
        key_id: str,
        redirect_uri: str,
        private_key: str,
    ) -> AppleAuthClient:
        return self._build(
            AppleAuthClient,
            team_id=team_id,
            client_id=client_id,
            key_id=key_id,
            redirect_uri=redirect_uri,
            private_key=private_key,
        )


class AthenaHealthConnector(ConnectorFactory[AthenaHealthClient]):
    def create_client(
        self,
        *,
        secret_key: str,
        practice_id: str,
        department_id: str,
        provider_id: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> AthenaHealthClient:
        return self._build(
            AthenaHealthClient,
            secret_key=secret_key,
            practice_id=practice_id,
            department_id=department_id,
            provider_id=provider_id,
            mode=mode,
        )


class CalConnector(ConnectorFactory[CalClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> CalClient:
        return self._build(CalClient, api_key=api_key)


class CareQualityConnector(ConnectorFactory[CareQualityClient]):
    def create_client(
        self,
        *,
        api_key: str,
        initiator_url: str,
    ) -> CareQualityClient:
        return self._build(CareQualityClient, api_key=api_key, initiator_url=initiator_url)


class CMSConnector(ConnectorFactory[CMSClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> CMSClient:
        return self._build(CMSClient, api_key=api_key)


class ConnectureConnector(ConnectorFactory[ConnectureClient]):
    def create_client(
        self,
        *,
        basic_token: str,
        client_key: str,
        client_secret: str,
    ) -> ConnectureClient:
        return self._build(
            ConnectureClient, basic_token=basic_token, client_key=client_key, client_secret=client_secret
        )


class ElevenLabsConnector(ConnectorFactory[ElevenLabsClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> ElevenLabsClient:
        return self._build(ElevenLabsClient, api_key=api_key)


class FedexConnector(ConnectorFactory[FedexClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        account_number: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> FedexClient:
        return self._build(
            FedexClient, client_id=client_id, client_secret=client_secret, account_number=account_number, mode=mode
        )


class GoogleAIConnector(ConnectorFactory[GoogleAIClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> GoogleAIClient:
        return self._build(GoogleAIClient, api_key=api_key)


class GooglePlacesConnector(ConnectorFactory[GooglePlacesClient]):
    def create_client(
        self,
        *,
        api_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> GooglePlacesClient:
        return self._build(GooglePlacesClient, api_key=api_key, mode=mode)


class GrokConnector(ConnectorFactory[GrokClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> GrokClient:
        return self._build(GrokClient, api_key=api_key)


class HealthieConnector(ConnectorFactory[HealthieClient]):
    def create_client(
        self,
        *,
        secret_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        shard_id: str | None = None,
    ) -> HealthieClient:
        return self._build(HealthieClient, secret_key=secret_key, mode=mode, shard_id=shard_id)


class ImpiloConnector(ConnectorFactory[ImpiloClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> ImpiloClient:
        return self._build(ImpiloClient, api_key=api_key)


class JunctionConnector(ConnectorFactory[JunctionClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> JunctionClient:
        return self._build(JunctionClient, api_key=api_key)


class NPPESConnector(ConnectorFactory[NPPESClient]):
    def create_client(
        self,
    ) -> NPPESClient:
        return self._build(NPPESClient)


class OpenAIConnector(ConnectorFactory[OpenAIClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> OpenAIClient:
        return self._build(OpenAIClient, api_key=api_key)


class OuraConnector(ConnectorFactory[OuraClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> OuraClient:
        return self._build(OuraClient, client_id=client_id, client_secret=client_secret, mode=mode)


class PlaidConnector(ConnectorFactory[PlaidClient]):
    def create_client(
        self,
        *,
        client_id: str,
        secret: str,
        template_id: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> PlaidClient:
        return self._build(PlaidClient, client_id=client_id, secret=secret, template_id=template_id, mode=mode)


class QuestConnector(ConnectorFactory[QuestClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> QuestClient:
        return self._build(QuestClient, client_id=client_id, client_secret=client_secret, mode=mode)


class SalesforceConnector(ConnectorFactory[SalesforceClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        username: str,
        password: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> SalesforceClient:
        return self._build(
            SalesforceClient,
            client_id=client_id,
            client_secret=client_secret,
            username=username,
            password=password,
            mode=mode,
        )


class ScrapflyConnector(ConnectorFactory[ScrapflyClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> ScrapflyClient:
        return self._build(ScrapflyClient, api_key=api_key)


class SenaiteConnector(ConnectorFactory[SenaiteClient]):
    def create_client(
        self,
        *,
        username: str,
        password: str,
        base_url: str,
    ) -> SenaiteClient:
        return self._build(SenaiteClient, username=username, password=password, base_url=base_url)


class SendgridConnector(ConnectorFactory[SendgridClient]):
    def create_client(
        self,
        *,
        api_key: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> SendgridClient:
        return self._build(SendgridClient, api_key=api_key, mode=mode)


class SteadyMDConnector(ConnectorFactory[SteadyMDClient]):
    def create_client(
        self,
        *,
        api_key: str | None = None,
        token: str | None = None,
        mode: Literal["sandbox", "live"] = "sandbox",
        api_url: str | None = None,
    ) -> SteadyMDClient:
        return self._build(SteadyMDClient, api_key=api_key, token=token, mode=mode, api_url=api_url)


class StediConnector(ConnectorFactory[StediClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> StediClient:
        return self._build(StediClient, api_key=api_key)


class StripeConnector(ConnectorFactory[StripeClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> StripeClient:
        return self._build(StripeClient, api_key=api_key)


class TwilioConnector(ConnectorFactory[TwilioClient]):
    def create_client(
        self,
        *,
        account_sid: str,
        auth_token: str,
        from_number: str,
    ) -> TwilioClient:
        return self._build(TwilioClient, account_sid=account_sid, auth_token=auth_token, from_number=from_number)


class UberConnector(ConnectorFactory[UberClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        customer_id: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> UberClient:
        return self._build(
            UberClient, client_id=client_id, client_secret=client_secret, customer_id=customer_id, mode=mode
        )


class WhoopConnector(ConnectorFactory[WhoopClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> WhoopClient:
        return self._build(WhoopClient, client_id=client_id, client_secret=client_secret, mode=mode)


class ZocdocConnector(ConnectorFactory[ZocdocClient]):
    def create_client(
        self,
        *,
        api_key: str,
    ) -> ZocdocClient:
        return self._build(ZocdocClient, api_key=api_key)


class ZusConnector(ConnectorFactory[ZusClient]):
    def create_client(
        self,
        *,
        client_id: str,
        client_secret: str,
        mode: Literal["sandbox", "live"] = "sandbox",
    ) -> ZusClient:
        return self._build(ZusClient, client_id=client_id, client_secret=client_secret, mode=mode)
