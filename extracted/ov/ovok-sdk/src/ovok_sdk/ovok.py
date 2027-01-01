"""The `Ovok` client, the entry point to every API namespace."""

from __future__ import annotations

from ovok_sdk.auth.client_credentials import ClientCredentials
from ovok_sdk.auth.saved_accounts_store import SavedAccountsStore
from ovok_sdk.auth.session_store import SessionStore
from ovok_sdk.auth.token_endpoint import TokenEndpoint
from ovok_sdk.auth.user_session import UserSession
from ovok_sdk.config import (
    DEFAULT_FHIR_PATH,
    DEFAULT_MAX_NETWORK_RETRIES,
    DEFAULT_OUTBOX_REQUEST_BUDGET,
    DEFAULT_TIMEOUT_SECONDS,
    OnUnauthenticated,
    OvokSettings,
    read_settings,
)
from ovok_sdk.http.client import HttpClient, HttpContext
from ovok_sdk.http.retry import RetryPolicy
from ovok_sdk.http.transport import Transport
from ovok_sdk.outbox.store import OutboxStore
from ovok_sdk.outbox.triggers import OutboxConnectivity, OutboxLifecycle
from ovok_sdk.resources.ai import AiResource
from ovok_sdk.resources.auth import AuthResource
from ovok_sdk.resources.bots import BotsResource
from ovok_sdk.resources.chat import ChatResource
from ovok_sdk.resources.cms import CmsResource
from ovok_sdk.resources.consent import ConsentResource
from ovok_sdk.resources.content import ContentResource
from ovok_sdk.resources.documents import DocumentsResource
from ovok_sdk.resources.fhir import FhirResource
from ovok_sdk.resources.health import HealthResource
from ovok_sdk.resources.invites import InvitesResource
from ovok_sdk.resources.measurements import MeasurementsResource
from ovok_sdk.resources.omnichannel_alerts import OmnichannelAlertsResource
from ovok_sdk.resources.patient import PatientResource
from ovok_sdk.resources.patient_billing import PatientBillingResource
from ovok_sdk.resources.platform import (
    AccountsResource,
    EmailResource,
    LocalesResource,
    LocalizationsResource,
    ProjectsResource,
)
from ovok_sdk.resources.push import PushResource
from ovok_sdk.resources.questionnaires import (
    QuestionnaireResponsesResource,
    QuestionnairesResource,
)
from ovok_sdk.resources.realtime import RealtimeResource
from ovok_sdk.resources.session import SessionResource
from ovok_sdk.resources.sharing import SharingResource
from ovok_sdk.resources.signals import SignalsResource
from ovok_sdk.resources.slim import SlimResource
from ovok_sdk.resources.video_calls import VideoCallsResource
from ovok_sdk.resources.wearables import WearablesResource
from ovok_sdk.storage import OvokStorage

SignInCredentials = ClientCredentials | UserSession


class Ovok:
    """One client per tenant; each namespace mirrors an area of the Ovok API.

    Without `client_secret` the client acts for a signed-in user (see `auth`); with
    `client_id` and `client_secret` it authenticates as a machine client.

    Args:
        base_url: Absolute http(s) URL of the Ovok API, such as `https://api.sandbox.ovok.com`.
        tenant_code: Tenant every request is scoped to.
        fhir_path: Path of the FHIR API under `base_url`.
        storage: Where the user session is kept; defaults to `MemoryStorage`.
        client_id: App client ID, used for social sign-in, password resets and machine auth.
        client_secret: Machine client secret; requires `client_id`.
        transport: Sends HTTP requests; defaults to `UrllibTransport`.
        timeout: Request timeout in seconds.
        max_network_retries: Retries for safe requests that fail on the network.
        on_unauthenticated: Called with an `UnauthenticatedReason` when the user is signed out.
        cms_api_key: The tenant's CMS public API key, for server-side reads of content the tenant
            did not mark public; keep it out of client apps.
        outbox_store: Where the outbox keeps measurements until the server accepts them;
            defaults to `MemoryOutboxStore`, which loses them when the process ends.
        connectivity: Tells the outbox when the network returns, so it sends at once; its
            `subscribe` takes a callback and returns a function that stops the calls.
        lifecycle: Tells the outbox when the app comes to the foreground, as `connectivity` does.
        outbox_request_budget: Requests the outbox may make in 30 seconds, to stay under the
            rate limit.

    Raises:
        OvokConfigError: An option is missing or invalid.

    Examples:
        >>> from ovok_sdk import Ovok
        >>> ovok = Ovok("https://api.sandbox.ovok.com", "your-tenant")
        >>> page = ovok.slim.patients.list({"count": 20})
    """

    def __init__(
        self,
        base_url: str,
        tenant_code: str,
        *,
        fhir_path: str = DEFAULT_FHIR_PATH,
        storage: OvokStorage | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        transport: Transport | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_network_retries: int = DEFAULT_MAX_NETWORK_RETRIES,
        on_unauthenticated: OnUnauthenticated | None = None,
        cms_api_key: str | None = None,
        outbox_store: OutboxStore | None = None,
        connectivity: OutboxConnectivity | None = None,
        lifecycle: OutboxLifecycle | None = None,
        outbox_request_budget: int = DEFAULT_OUTBOX_REQUEST_BUDGET,
    ) -> None:
        settings = read_settings(
            base_url,
            tenant_code,
            fhir_path=fhir_path,
            storage=storage,
            client_id=client_id,
            client_secret=client_secret,
            transport=transport,
            timeout=timeout,
            max_network_retries=max_network_retries,
            on_unauthenticated=on_unauthenticated,
            cms_api_key=cms_api_key,
            outbox_store=outbox_store,
            connectivity=connectivity,
            lifecycle=lifecycle,
            outbox_request_budget=outbox_request_budget,
        )
        credentials = _credentials_for(settings)
        http = HttpClient(
            HttpContext(
                settings, credentials, RetryPolicy(settings.max_network_retries)
            )
        )
        session = credentials if isinstance(credentials, UserSession) else None

        self.auth = AuthResource(
            http, settings.tenant_code, session, settings.client_id
        )
        self.session = SessionResource(http, session)
        fhir_http = http.under(settings.fhir_path)
        self.fhir = FhirResource(fhir_http)
        self.realtime = RealtimeResource(fhir_http, self.fhir, settings.base_url, self.session)
        self.patient = PatientResource(http, self.fhir)
        self.measurements = MeasurementsResource(http, self.fhir, session, settings)
        self.outbox = self.measurements.outbox
        self.health = HealthResource(http.anonymous())
        self.consent = ConsentResource(http)
        self.signals = SignalsResource(http)
        self.slim = SlimResource(http, session)
        self.projects = ProjectsResource(http)
        self.accounts = AccountsResource(http)
        self.locales = LocalesResource(http)
        self.localizations = LocalizationsResource(http)
        self.email = EmailResource(http)
        self.invites = InvitesResource(http, session)
        self.sharing = SharingResource(http)
        self.cms = CmsResource(http, settings.tenant_code, settings.cms_api_key)
        self.content = ContentResource(http)
        self.documents = DocumentsResource(http, settings.base_url)
        self.video_calls = VideoCallsResource(http)
        self.ai = AiResource(http)
        self.wearables = WearablesResource(http)
        self.bots = BotsResource(http)
        self.push = PushResource(http)
        self.omnichannel_alerts = OmnichannelAlertsResource(http)
        self.questionnaires = QuestionnairesResource(http)
        self.questionnaire_responses = QuestionnaireResponsesResource(http, self.fhir)
        self.chat = ChatResource(http, settings)
        self.patient_billing = PatientBillingResource(http)


def _credentials_for(settings: OvokSettings) -> SignInCredentials:
    endpoint = TokenEndpoint(settings)
    if settings.machine_client is None:
        return UserSession(
            SessionStore.for_tenant(settings.storage, settings.tenant_code),
            endpoint,
            settings,
            saved_accounts=SavedAccountsStore.for_tenant(settings.storage, settings.tenant_code),
        )
    return ClientCredentials(endpoint, settings.machine_client)
