import asyncio
import concurrent.futures
import contextlib
import multiprocessing
import os
import threading
import traceback
import urllib
import warnings
from collections import defaultdict
from functools import reduce, wraps
from http import HTTPStatus
from inspect import isawaitable
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Coroutine,
    DefaultDict,
    Dict,
    Iterator,
    List,
    NoReturn,
    Optional,
    Text,
    Tuple,
    Union,
)

import aiohttp
import jsonschema
import structlog
from sanic import Sanic, response
from sanic.request import Request
from sanic.response import HTTPResponse
from sanic_jwt import Initialize, exceptions

import rasa
import rasa.core.utils
import rasa.nlu.test
import rasa.shared.core.events
import rasa.shared.nlu.training_data.schemas.data_schema
import rasa.shared.utils.common
import rasa.shared.utils.io
import rasa.utils.common
import rasa.utils.endpoints
import rasa.utils.io
from rasa.api.channels._collector import CollectingOutputChannelMarker
from rasa.api.tracker._exceptions import MissingMandatoryEventPropertiesError
from rasa.api.tracker._storage_context import (
    require_stored_event_identity,
    without_identity_guard,
)
from rasa.constants import MINIMUM_COMPATIBLE_VERSION
from rasa.core._tracker_store_outage import log_unsolicited_turn_dropped
from rasa.core.agent import Agent
from rasa.core.async_task_execution.async_task_result_processor import (
    AsyncTaskResultProcessor,
    InvalidAsyncTaskUpdateError,
)
from rasa.core.available_agents import AvailableAgents
from rasa.core.channels.channel import (
    CollectingOutputChannel,
    OutputChannel,
    UserMessage,
)
from rasa.core.config.available_endpoints import AvailableEndpoints
from rasa.core.constants import DEFAULT_RESPONSE_TIMEOUT
from rasa.core.persistor import parse_remote_storage
from rasa.core.test import test
from rasa.core.tracker_stores.tracker_store import serialise_events_for_broker
from rasa.events.v1.broker_event_mapper import (
    UNSERIALIZED_EVENT_TYPE_NAMES,
    InvalidBrokerEventError,
    require_broker_event_dict,
)
from rasa.exceptions import DetailedRasaException, TrackerStoreUnavailable
from rasa.nlu.emulators.emulator import Emulator
from rasa.nlu.emulators.no_emulator import NoEmulator
from rasa.nlu.test import CVEvaluationResult
from rasa.shared.constants import (
    DEFAULT_MODELS_PATH,
    DEFAULT_SENDER_ID,
    DOCS_URL_FLOWS,
    DOCS_URL_HTTP_API,
    DOCS_URL_HTTP_API_SECURITY,
    DOCS_URL_TRACKER_STORES,
    DOCS_URL_TRAINING_DATA,
    TEST_STORIES_FILE_PREFIX,
)
from rasa.shared.core.domain import Domain, InvalidDomain
from rasa.shared.core.event_identity import EVENT_ID_KEY, new_event_id
from rasa.shared.core.events import ConversationInactive, Event, SessionEnded
from rasa.shared.core.flows.yaml_flows_io import YAMLFlowsReader
from rasa.shared.core.trackers import (
    DialogueStateTracker,
    EventVerbosity,
)
from rasa.shared.core.training_data.story_writer.yaml_story_writer import (
    YAMLStoryWriter,
)
from rasa.shared.exceptions import RasaException, YamlException
from rasa.shared.importers.importer import (
    TrainingDataImporter,
)
from rasa.shared.nlu.training_data.formats import RasaYAMLReader
from rasa.shared.utils.schemas.events import EVENT_SCHEMA
from rasa.shared.utils.yaml import validate_training_data
from rasa.utils.common import TempDirectoryPath, get_temp_dir_name
from rasa.utils.cors import configure_cors
from rasa.utils.endpoints import EndpointConfig
from rasa.utils.feature_flags import FeatureFlag, is_enabled
from rasa.utils.sanic_error_handler import register_custom_sanic_error_handler

if TYPE_CHECKING:
    from multiprocessing.sharedctypes import Synchronized
    from ssl import SSLContext

    from a2a.types import AgentCard
    from mypy_extensions import Arg, KwArg, VarArg

    from rasa.core.a2a_server.config import A2AServerSettings
    from rasa.core.processor import MessageProcessor
    from rasa.shared.core.flows.flow import Flow

    SanicResponse = Union[
        response.HTTPResponse, Coroutine[Any, Any, response.HTTPResponse]
    ]
    SanicView = Callable[
        [Arg(Request, "request"), VarArg(), KwArg()],
        Coroutine[Any, Any, SanicResponse],
    ]


logger = structlog.getLogger(__name__)

JSON_CONTENT_TYPE = "application/json"
YAML_CONTENT_TYPE = "application/x-yaml"

OUTPUT_CHANNEL_QUERY_KEY = "output_channel"
USE_LATEST_INPUT_CHANNEL_AS_OUTPUT_CHANNEL = "latest"
EXECUTE_SIDE_EFFECTS_QUERY_KEY = "execute_side_effects"

_ACTIVE_TRAINING_PROCESSES_ATTR = "active_training_processes"
_lazy_training_counter_lock = threading.Lock()


class ErrorResponse(Exception):
    """Common exception to handle failing API requests."""

    def __init__(
        self,
        status: Union[int, HTTPStatus],
        reason: Text,
        message: Text,
        details: Any = None,
        help_url: Optional[Text] = None,
    ) -> None:
        """Creates error.

        Args:
            status: The HTTP status code to return.
            reason: Short summary of the error.
            message: Detailed explanation of the error.
            details: Additional details which describe the error. Must be serializable.
            help_url: URL where users can get further help (e.g. docs).
        """
        self.error_info = {
            "version": rasa.__version__,
            "status": "failure",
            "message": message,
            "reason": reason,
            "details": details or {},
            "help": help_url,
            "code": status,
        }
        self.status = status
        logger.error("error_response_exception", message=message)
        super(ErrorResponse, self).__init__()


def ensure_loaded_agent(
    app: Sanic, require_core_is_ready: bool = False
) -> Callable[[Callable], Callable[..., Any]]:
    """Wraps a request handler ensuring there is a loaded and usable agent.

    Require the agent to have a loaded Core model if `require_core_is_ready` is
    `True`.
    """

    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated(*args: Any, **kwargs: Any) -> Any:
            # noinspection PyUnresolvedReferences
            if not app.ctx.agent or not app.ctx.agent.is_ready():
                raise ErrorResponse(
                    HTTPStatus.CONFLICT,
                    "Conflict",
                    "No agent loaded. To continue processing, a "
                    "model of a trained agent needs to be loaded.",
                    help_url=DOCS_URL_HTTP_API,
                )

            return f(*args, **kwargs)

        return decorated

    return decorator


def ensure_conversation_exists(
    include_archived: bool = False,
) -> Callable[["SanicView"], "SanicView"]:
    """Wraps a request handler ensuring the conversation exists.

    Args:
        include_archived: Also accept a conversation whose only stored copy was
            set aside after it became unreadable. Only a handler that removes
            data can act on such a copy.
    """

    def decorator(f: "SanicView") -> "SanicView":
        @wraps(f)
        async def decorated(
            request: Request, *args: Any, **kwargs: Any
        ) -> "SanicResponse":
            conversation_id = kwargs["conversation_id"]
            tracker_store = request.app.ctx.agent.tracker_store
            if await tracker_store.exists(conversation_id) or (
                include_archived
                and await tracker_store.archived_conversation_exists(conversation_id)
            ):
                return await f(request, *args, **kwargs)
            else:
                raise ErrorResponse(
                    HTTPStatus.NOT_FOUND, "Not found", "Conversation ID not found."
                )

        return decorated

    return decorator


def _tracker_store_outage_behind(
    error: BaseException,
) -> Optional[TrackerStoreUnavailable]:
    """Return the ``TrackerStoreUnavailable`` that ``error`` is or was raised for."""
    seen: set[int] = set()
    current: Optional[BaseException] = error
    while current is not None and id(current) not in seen:
        if isinstance(current, TrackerStoreUnavailable):
            return current
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    return None


def answers_tracker_store_outage(f: "SanicView") -> "SanicView":
    """Wrap a request handler so a tracker store outage is answered with 503.

    A handler's own ``except Exception`` turns any error into a 500 response.
    This decorator raises the ``TrackerStoreUnavailable`` behind such an error
    again, so the app's exception handler answers it.
    """

    @wraps(f)
    async def decorated(request: Request, *args: Any, **kwargs: Any) -> "SanicResponse":
        try:
            return await f(request, *args, **kwargs)
        except Exception as error:
            outage = _tracker_store_outage_behind(error)
            if outage is None or outage is error:
                raise
            raise outage from outage.__cause__

    return decorated


def requires_auth(
    app: Sanic, token: Optional[Text] = None
) -> Callable[["SanicView"], "SanicView"]:
    """Wraps a request handler with token authentication."""

    def decorator(f: "SanicView") -> "SanicView":
        def conversation_id_from_args(args: Any, kwargs: Any) -> Optional[Text]:
            argnames = rasa.shared.utils.common.arguments_of(f)

            try:
                sender_id_arg_idx = argnames.index("conversation_id")
                if "conversation_id" in kwargs:  # try to fetch from kwargs first
                    return kwargs["conversation_id"]
                if sender_id_arg_idx < len(args):
                    return args[sender_id_arg_idx]
                return None
            except ValueError:
                return None

        def user_id_from_args(args: Any, kwargs: Any) -> Optional[Text]:
            argnames = rasa.shared.utils.common.arguments_of(f)

            try:
                user_id_arg_idx = argnames.index("user_id")
                if "user_id" in kwargs:  # try to fetch from kwargs first
                    return kwargs["user_id"]
                if user_id_arg_idx < len(args):
                    return args[user_id_arg_idx]
                return None
            except ValueError:
                return None

        def endpoint_is_user_trackers(request: Request) -> bool:
            argnames = rasa.shared.utils.common.arguments_of(f)
            return (
                "user_id" in argnames
                and request.path.startswith("/users/")
                and request.path.endswith("/trackers")
            )

        def get_identifier(
            request: Request, *args: Any, **kwargs: Any
        ) -> Optional[Text]:
            if endpoint_is_user_trackers(request):
                return user_id_from_args(args, kwargs)
            else:
                return conversation_id_from_args(args, kwargs)

        async def sufficient_scope(
            request: Request, *args: Any, **kwargs: Any
        ) -> Optional[bool]:
            # This is a coroutine since `sanic-jwt==1.6`
            jwt_data = await rasa.utils.common.call_potential_coroutine(
                request.app.ctx.auth.extract_payload(request)
            )

            user = jwt_data.get("user", {})

            username = user.get("username", None)
            role = user.get("role", None)

            if role == "admin":
                return True
            elif role == "user":
                identifier = get_identifier(request, *args, **kwargs)
                return identifier is not None and username == identifier
            else:
                return False

        @wraps(f)
        async def decorated(
            request: Request, *args: Any, **kwargs: Any
        ) -> Union[response.HTTPResponse, Coroutine[Any, Any, response.HTTPResponse]]:
            provided = request.args.get("token", None)

            # noinspection PyProtectedMember
            if token is not None and provided == token:
                result = f(request, *args, **kwargs)
                return await result if isawaitable(result) else result
            elif app.config.get(
                "USE_JWT"
            ) and await rasa.utils.common.call_potential_coroutine(
                # This is a coroutine since `sanic-jwt==1.6`
                request.app.ctx.auth.is_authenticated(request)
            ):
                if await sufficient_scope(request, *args, **kwargs):
                    result = f(request, *args, **kwargs)
                    return await result if isawaitable(result) else result
                raise ErrorResponse(
                    HTTPStatus.FORBIDDEN,
                    "NotAuthorized",
                    "User has insufficient permissions.",
                    help_url=DOCS_URL_HTTP_API_SECURITY,
                )
            elif token is None and app.config.get("USE_JWT") is None:
                # authentication is disabled
                result = f(request, *args, **kwargs)
                return await result if isawaitable(result) else result
            raise ErrorResponse(
                HTTPStatus.UNAUTHORIZED,
                "NotAuthenticated",
                "User is not authenticated. ",
                "Please make sure the use of token is supported and that "
                "the supplied token is valid.",
                help_url=DOCS_URL_HTTP_API_SECURITY,
            )

        return decorated

    return decorator


def configure_channel_auth(
    app: Sanic,
    auth_token: Optional[Text],
    jwt_secret: Optional[Text] = None,
    jwt_private_key: Optional[Text] = None,
    jwt_method: Optional[Text] = None,
    jwt_auth_mode: bool = True,
) -> None:
    """Configure the shared authentication check used by HTTP channels."""
    if jwt_secret and jwt_method:
        app.config["USE_JWT"] = True
        _call_with_event_loop(
            lambda: Initialize(
                app,
                secret=jwt_secret,
                private_key=jwt_private_key,
                authenticate=authenticate,
                algorithm=jwt_method,
                user_id="username",
                auth_mode=jwt_auth_mode,
            )
        )

    @requires_auth(app, auth_token)
    async def authenticate_channel_request(
        request: Request, conversation_id: Optional[Text]
    ) -> HTTPResponse:
        return response.text("")

    app.ctx.channel_authenticator = authenticate_channel_request


def register_error_response_handler(app: Sanic) -> None:
    """Register the standard API error response for channel authentication."""

    @app.exception(ErrorResponse)
    async def handle_error_response(
        request: Request, exception: ErrorResponse
    ) -> HTTPResponse:
        return response.json(exception.error_info, status=exception.status)


def event_verbosity_parameter(
    request: Request, default_verbosity: EventVerbosity
) -> EventVerbosity:
    """Create `EventVerbosity` object using request params if present."""
    event_verbosity_str = request.args.get(
        "include_events", default_verbosity.name
    ).upper()
    try:
        return EventVerbosity[event_verbosity_str]
    except KeyError:
        enum_values = ", ".join([e.name for e in EventVerbosity])
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            "Invalid parameter value for 'include_events'. Should be one of {}".format(
                enum_values
            ),
            {"parameter": "include_events", "in": "query"},
        )


async def get_test_stories(
    processor: "MessageProcessor",
    conversation_id: Text,
    until_time: Optional[float],
    fetch_all_sessions: bool = False,
) -> Text:
    """Retrieves test stories for all conversation sessions for `conversation_id`.

    Uses `processor` to get the conversations.

    Args:
        processor: An instance of `MessageProcessor`.
        conversation_id: Conversation ID to fetch stories for.
        until_time: Timestamp up to which to include events.
        fetch_all_sessions: Whether to fetch stories for all conversation sessions.
            If `False`, only the last conversation session is retrieved.

    Returns:
        The stories for `conversation_id` in test format.
    """
    if fetch_all_sessions:
        trackers = await processor.get_trackers_for_all_conversation_sessions(
            conversation_id
        )
    else:
        trackers = [await processor.get_tracker(conversation_id)]

    if until_time is not None:
        trackers = [tracker.travel_back_in_time(until_time) for tracker in trackers]
        # keep only non-empty trackers
        trackers = [tracker for tracker in trackers if len(tracker.events)]

    story_steps = []

    more_than_one_story = len(trackers) > 1

    for i, tracker in enumerate(trackers, 1):
        tracker.sender_id = conversation_id

        if more_than_one_story:
            tracker.sender_id += f", story {i}"

        story_steps += tracker.as_story().story_steps

    return YAMLStoryWriter().dumps(story_steps, is_test_story=True)


async def update_conversation_with_events(
    conversation_id: Text,
    processor: "MessageProcessor",
    domain: Domain,
    events: List[Event],
) -> DialogueStateTracker:
    """Fetches or creates a tracker for `conversation_id` and appends `events` to it.

    Args:
        conversation_id: The ID of the conversation to update the tracker for.
        processor: An instance of `MessageProcessor`.
        domain: The domain associated with the current `Agent`.
        events: The events to append to the tracker.

    Returns:
        The tracker for `conversation_id` with the updated events.
    """
    if rasa.shared.core.events.do_events_begin_with_session_start(events):
        tracker = await processor.get_tracker(conversation_id)
    else:
        tracker = await processor.fetch_tracker_with_initial_session(conversation_id)

    # Gracefully handle events sent to terminated conversations
    if tracker.terminated:
        logger.warning(
            "update_conversation_with_events.tracker.terminated",
            message=f"Attempting to add {len(events)} event(s) "
            f"to terminated conversation "
            f"'{conversation_id}'. Events will be ignored.",
        )
    else:
        for event in events:
            tracker.update(event, domain)

    return tracker


def validate_request_body(request: Request, error_message: Text) -> None:
    """Check if `request` has a body."""
    if not request.body:
        raise ErrorResponse(HTTPStatus.BAD_REQUEST, "BadRequest", error_message)


def tracker_state_for_http(
    tracker: DialogueStateTracker,
    verbosity: EventVerbosity,
    use_proto_json: bool,
    include_event_identity: bool = False,
) -> Dict[Text, Any]:
    """Return tracker state for an HTTP response.

    The flag comes from the tracker store's ``uses_proto_json``. Mantle
    serializes each event as broker ProtoJSON, which always carries
    ``event_id`` and ``sequence``. CALM keeps the classic ``event`` field.
    Legacy events with no ProtoJSON payload are left out of a Mantle
    response, and that skip is logged. An event type Mantle should map but
    cannot raises, so the route returns 500 instead of a body that dropped
    it.

    Args:
        tracker: Conversation tracker being read.
        verbosity: Which events to include.
        use_proto_json: Whether the loaded store speaks Mantle ProtoJSON.
        include_event_identity: Add ``event_id`` and ``sequence`` to each
            classic event. Mantle events already carry them.

    Returns:
        The tracker state dictionary for the HTTP response.
    """
    if not use_proto_json:
        return tracker.current_state(
            verbosity, include_event_identity=include_event_identity
        )

    state = tracker.current_state(EventVerbosity.NONE)
    selected_events = tracker.events_for_verbosity(verbosity)
    if selected_events is None:
        return state

    state["events"] = serialise_events_for_broker(
        selected_events,
        tracker.sender_id,
        tracker.user_id,
    )
    return state


async def authenticate(_: Request) -> NoReturn:
    """Callback for authentication failed."""
    raise exceptions.AuthenticationFailed(
        "Direct JWT authentication not supported. You should already have "
        "a valid JWT from an authentication provider, Rasa will just make "
        "sure that the token is valid, but not issue new tokens."
    )


def create_ssl_context(
    ssl_certificate: Optional[Text],
    ssl_keyfile: Optional[Text],
    ssl_ca_file: Optional[Text] = None,
    ssl_password: Optional[Text] = None,
) -> Optional["SSLContext"]:
    """Create an SSL context if a proper certificate is passed.

    Args:
        ssl_certificate: path to the SSL client certificate
        ssl_keyfile: path to the SSL key file
        ssl_ca_file: path to the SSL CA file for verification (optional)
        ssl_password: SSL private key password (optional)

    Returns:
        SSL context if a valid certificate chain can be loaded, `None` otherwise.

    """
    if ssl_certificate:
        import ssl

        ssl_context = ssl.create_default_context(
            purpose=ssl.Purpose.CLIENT_AUTH, cafile=ssl_ca_file
        )
        ssl_context.load_cert_chain(
            ssl_certificate, keyfile=ssl_keyfile, password=ssl_password
        )
        return ssl_context
    else:
        return None


def _create_emulator(mode: Optional[Text]) -> Emulator:
    """Create emulator for specified mode.

    If no emulator is specified, we will use the Rasa NLU format.
    """
    if mode is None:
        return NoEmulator()
    elif mode.lower() == "wit":
        from rasa.nlu.emulators.wit import WitEmulator

        return WitEmulator()
    elif mode.lower() == "luis":
        from rasa.nlu.emulators.luis import LUISEmulator

        return LUISEmulator()
    elif mode.lower() == "dialogflow":
        from rasa.nlu.emulators.dialogflow import DialogflowEmulator

        return DialogflowEmulator()
    else:
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            "Invalid parameter value for 'emulation_mode'. "
            "Should be one of 'WIT', 'LUIS', 'DIALOGFLOW'.",
            {"parameter": "emulation_mode", "in": "query"},
        )


async def _load_agent(
    model_path: Optional[Text] = None,
    model_server: Optional[EndpointConfig] = None,
    remote_storage: Optional[Text] = None,
    endpoints: Optional[AvailableEndpoints] = None,
    *,
    validate_a2a_server: bool = True,
) -> Agent:
    try:
        loaded_agent = await rasa.core.agent.load_agent(
            model_path=model_path,
            model_server=model_server,
            remote_storage=remote_storage,
            endpoints=endpoints,
            validate_a2a_server=validate_a2a_server,
        )
    except Exception as e:
        logger.debug(
            "_load_agent.internal_server_error", message=traceback.format_exc()
        )
        raise ErrorResponse(
            HTTPStatus.INTERNAL_SERVER_ERROR,
            "LoadingError",
            f"An unexpected error occurred. Error: {e}",
        )

    if not loaded_agent.is_ready():
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            f"Agent with name '{model_path}' could not be loaded.",
            {"parameter": "model", "in": "query"},
        )

    return loaded_agent


INSPECTOR_PAGE_NAME = "inspect.html"
INSPECTOR_CHANNEL_NAME = "inspector"
DEFAULT_INSPECTOR_PAGE_PATH = f"webhooks/{INSPECTOR_CHANNEL_NAME}/{INSPECTOR_PAGE_NAME}"


def _inspector_page_path(app: Sanic) -> Text:
    """Return the path of the Inspector page that the root page redirects to.

    Every channel wrapped for inspection serves its own Inspector page, so the
    page of the `inspector` channel only exists when that channel is configured.
    `rasa run --inspect` with, for example, only `socketio` serves the page under
    that channel instead.

    Args:
        app: The Sanic app with the input channels registered.

    Returns:
        The path of the `inspector` channel's page if it is registered, else the
        first registered Inspector page, else the default `inspector` page path.
    """
    inspector_page_paths = [
        route.path
        for route in app.router.routes
        if route.path.endswith(f"/{INSPECTOR_PAGE_NAME}")
    ]
    if DEFAULT_INSPECTOR_PAGE_PATH in inspector_page_paths:
        return DEFAULT_INSPECTOR_PAGE_PATH
    if inspector_page_paths:
        return inspector_page_paths[0]
    return DEFAULT_INSPECTOR_PAGE_PATH


def _inspector_page_url(app: Sanic) -> Text:
    """Return the URL of the Inspector page that the root page redirects to.

    The Inspector connects to the `inspector` channel unless the `channel` query
    parameter names another one, so a page served under another channel gets
    that channel's name in the query.

    Args:
        app: The Sanic app with the input channels registered.

    Returns:
        The page path from `_inspector_page_path`, with `?channel=<name>` added
        when the page belongs to a channel other than `inspector`.
    """
    page_path = _inspector_page_path(app)
    channel_name = page_path.split("/")[-2]
    if channel_name == INSPECTOR_CHANNEL_NAME:
        return page_path
    return f"{page_path}?{urllib.parse.urlencode({'channel': channel_name})}"


def add_root_route(app: Sanic, is_inspector_enabled: bool = False) -> None:
    """Add '/' route to return hello."""

    @app.get("/")
    async def hello(request: Request) -> HTTPResponse:
        """Check if the server is running and responds with the version."""
        if not is_inspector_enabled:
            return response.text("Hello from Rasa: " + rasa.__version__)

        inspector_page_url = _inspector_page_url(request.app)
        html_content = f"""
        <html>
            <body>
                <p>Hello from Rasa: {rasa.__version__}</p>
                <a href="./{inspector_page_url}">Go to the inspector</a>
                <script>
                    window.location.replace("./{inspector_page_url}");
                </script>
            </body>
        </html>
        """
        return response.html(html_content)

    @app.get("/license")
    async def license(request: Request) -> HTTPResponse:
        """Respond with the license expiration date."""
        from rasa.utils.licensing import (
            get_license_expiration_date,
            property_of_active_license,
        )

        body = {
            "id": property_of_active_license(lambda active_license: active_license.jti),
            "company": property_of_active_license(
                lambda active_license: active_license.company
            ),
            "scope": property_of_active_license(
                lambda active_license: active_license.scope
            ),
            "email": property_of_active_license(
                lambda active_license: active_license.email
            ),
            "expires": get_license_expiration_date(),
        }
        return response.json(
            body=body,
            headers={"Content-Type": "application/json"},
        )


def async_if_callback_url(f: Callable[..., Coroutine]) -> Callable:
    """Decorator to enable async request handling.

    If the incoming HTTP request specified a `callback_url` query parameter, the request
    will return immediately with a 204 while the actual request response will
    be sent to the `callback_url`. If an error happens, the error payload will also
    be sent to the `callback_url`.

    Args:
        f: The request handler function which should be decorated.

    Returns:
        The decorated function.
    """

    @wraps(f)
    async def decorated_function(
        request: Request, *args: Any, **kwargs: Any
    ) -> HTTPResponse:
        callback_url = request.args.get("callback_url")
        # Only process request asynchronously if the user specified a `callback_url`
        # query parameter.
        if not callback_url:
            return await f(request, *args, **kwargs)

        async def wrapped() -> None:
            try:
                result: HTTPResponse = await f(request, *args, **kwargs)
                payload: Dict[Text, Any] = dict(
                    data=result.body, headers={"Content-Type": result.content_type}
                )
                logger.debug(
                    "async_if_callback_url.wrapped",
                    message="Asynchronous processing of request was successful. "
                    "Sending result to callback URL.",
                )

            except Exception as e:
                if not isinstance(e, ErrorResponse):
                    logger.error(
                        "async_if_callback_url.wrapped.unexpected_error", error=e
                    )
                    e = ErrorResponse(
                        HTTPStatus.INTERNAL_SERVER_ERROR,
                        "UnexpectedError",
                        f"An unexpected error occurred. Error: {e}",
                    )
                # If an error happens, we send the error payload to the `callback_url`
                payload = dict(json=e.error_info)
                logger.error(
                    "async_if_callback_url.wrapped.error_on_async_request_processing",
                    message="Error happened when processing request asynchronously. "
                    "Sending error to callback URL.",
                )
            async with aiohttp.ClientSession() as session:
                await session.post(callback_url, raise_for_status=True, **payload)

        # Run the request in the background on the event loop
        request.app.add_task(wrapped())

        # The incoming request will return immediately with a 204
        return response.empty()

    return decorated_function


def run_in_thread(f: Callable[..., Coroutine]) -> Callable:
    """Decorator which runs request on a separate thread.

    Some requests (e.g. training or cross-validation) are computional intense requests.
    This means that they will block the event loop and hence the processing of other
    requests. This decorator can be used to process these requests on a separate thread
    to avoid blocking the processing of incoming requests.

    Args:
        f: The request handler function which should be decorated.

    Returns:
        The decorated function.
    """

    @wraps(f)
    async def decorated_function(
        request: Request, *args: Any, **kwargs: Any
    ) -> HTTPResponse:
        # Use a sync wrapper for our `async` function as `run_in_executor` only supports
        # sync functions
        def run() -> HTTPResponse:
            return asyncio.run(f(request, *args, **kwargs))

        with concurrent.futures.ThreadPoolExecutor() as pool:
            return await request.app.loop.run_in_executor(pool, run)

    return decorated_function


def inject_temp_dir(f: Callable[..., Coroutine]) -> Callable:
    """Decorator to inject a temporary directory before a request and clean up after.

    Args:
        f: The request handler function which should be decorated.

    Returns:
        The decorated function.
    """

    @wraps(f)
    async def decorated_function(
        *args: Any, **kwargs: Any
    ) -> Union[HTTPResponse, Coroutine[Any, Any, HTTPResponse]]:
        with TempDirectoryPath(get_temp_dir_name()) as directory:
            # Decorated request handles need to have a parameter `temporary_directory`
            return await f(*args, temporary_directory=Path(directory), **kwargs)

    return decorated_function


def register_a2a_server(
    app: Sanic,
    a2a_config: "A2AServerSettings",
    a2a_agent_card: Optional["AgentCard"] = None,
) -> None:
    """Register the A2A blueprint on a Sanic app."""
    from rasa.core.a2a_server.auth import A2ABearerAuthValidator
    from rasa.core.a2a_server.bootstrap import resolve_agent_card
    from rasa.core.a2a_server.sanic_app import agent_card_payload, create_a2a_blueprint

    initial_agent_card = a2a_agent_card or resolve_agent_card(a2a_config)
    app.ctx.a2a_agent_card_payload = agent_card_payload(initial_agent_card)
    app.ctx.a2a_bearer_auth_validator = (
        A2ABearerAuthValidator(a2a_config.auth) if a2a_config.auth else None
    )
    app.blueprint(create_a2a_blueprint())


# Retirements detached from a cancelled request. The loop also holds these
# tasks; the set keeps them from being garbage-collected before they finish.
_detached_agent_tasks: set[asyncio.Task[None]] = set()


def _detach_agent_task(work: Coroutine[Any, Any, None]) -> asyncio.Task[None]:
    """Run *work* independently of the request that scheduled it."""
    task = asyncio.create_task(work)
    _detached_agent_tasks.add(task)
    task.add_done_callback(_detached_agent_tasks.discard)
    return task


async def _release_agent(agent: Agent) -> None:
    """Close *agent* and stop its privacy manager.

    The privacy manager is stopped even when ``close`` fails, so a retired
    agent cannot leave that background thread running.
    """
    try:
        await agent.close()
    finally:
        agent.stop_privacy_manager()


async def _retire_replaced_agent(agent: Agent, pending: list[asyncio.Event]) -> None:
    """Close *agent* once the A2A turns that still hold it have finished."""
    try:
        await _wait_for_retired_a2a_turns(pending)
    finally:
        await _release_agent(agent)


async def _await_agent_retirement(agent: Agent, pending: list[asyncio.Event]) -> None:
    """Wait until *agent* has been retired.

    Cancelling the caller does not cancel the retirement. Turns already in
    ``execute()`` still finish on *agent*, and it is closed after that.
    """
    await asyncio.shield(_detach_agent_task(_retire_replaced_agent(agent, pending)))


async def _rebind_or_release(app: Sanic, agent: Agent) -> list[asyncio.Event]:
    """Rebind A2A to *agent*, releasing it when it is not installed.

    Any error means the card or the startup checks failed and the caller
    keeps the current agent. ``RasaException`` is what the handler maps to
    409. Cancellation during the rebuild schedules the same release, because
    this request will not reach its own cleanup.
    """
    try:
        return await _rebind_a2a_server(app, agent)
    except asyncio.CancelledError:
        _detach_agent_task(_release_agent(agent))
        raise
    except Exception:
        await _release_agent(agent)
        raise


def _a2a_swap_rejected(
    action: str, model_file: str | None, error: RasaException
) -> ErrorResponse:
    """409 for a swap the bound A2A server will not serve."""
    if isinstance(error, DetailedRasaException):
        message = error.info
        details: Any = {"code": error.code, **error.ctx}
    else:
        message = str(error)
        details = {}
    return ErrorResponse(
        HTTPStatus.CONFLICT,
        "Conflict",
        f"The A2A server cannot {action} model '{model_file}': {message}",
        details,
    )


async def _rebind_a2a_server(app: Sanic, agent: Agent) -> list[asyncio.Event]:
    """Rebind a bound A2A server to *agent* and return in-flight turn events.

    Does nothing when ``rasa run`` never bound A2A to a model. The returned
    events are set when turns that started on the retired agent finish. The
    caller closes that agent only after they are set. The published agent
    card is rebuilt from *agent*.
    """
    if getattr(app.ctx, "a2a_startup", None) is None:
        return []
    from rasa.core.a2a_server.startup import rebind_a2a_server_to_swapped_model

    return await rebind_a2a_server_to_swapped_model(app, agent)


async def _wait_for_retired_a2a_turns(pending: list[asyncio.Event]) -> None:
    """Block model retirement until in-flight A2A turns on that agent finish."""
    if pending:
        await asyncio.gather(*(event.wait() for event in pending))


def _call_with_event_loop(func: Callable[[], None]) -> None:
    """Call func, creating a temporary event loop if no running loop exists.

    Sanic uses fork-based multi-worker mode. Any event loop created here must be
    closed before app.run() forks workers — open kqueue/epoll fds are inherited by
    forked workers and cause random crashes (ENG-2606).
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            func()
        finally:
            loop.close()
            asyncio.set_event_loop(None)
    else:
        func()


async def _ensure_async_task_processor(app: Sanic) -> AsyncTaskResultProcessor:
    agent = app.ctx.agent
    current = getattr(app.ctx, "async_task_processor", None)

    if (
        current is not None
        and current.processor is agent.processor
        and current.tracker_store is agent.tracker_store
        and current.lock_store is agent.lock_store
    ):
        return current

    if current is not None:
        await current.stop()

    processor = AsyncTaskResultProcessor(
        lock_store=agent.lock_store,
        tracker_store=agent.tracker_store,
        processor=agent.processor,
        on_task_updated=lambda conversation_id, task_id: (
            _notify_input_channels_of_async_task_update(app, conversation_id, task_id)
        ),
    )
    app.ctx.async_task_processor = processor
    return processor


async def _notify_input_channels_of_async_task_update(
    app: Sanic, conversation_id: str, task_id: str
) -> None:
    agent = getattr(app.ctx, "agent", None)
    processor = getattr(agent, "processor", None)
    if processor is None:
        return

    input_channels = getattr(app.ctx, "input_channels", None) or []
    for input_channel in input_channels:
        try:
            legacy_handler = getattr(input_channel, "on_async_task_update", None)
            if legacy_handler is not None:
                # Keep CALM custom-channel overrides working while the published
                # channel API leaves task orchestration in the host runtime.
                delivered = await legacy_handler(
                    conversation_id=conversation_id,
                    task_id=task_id,
                    processor=processor,
                )
            else:
                output_channel = input_channel.get_output_channel_for_conversation(
                    conversation_id
                )
                delivered = (
                    False
                    if output_channel is None
                    else await processor.deliver_pending_async_update(
                        conversation_id=conversation_id,
                        output_channel=output_channel,
                        input_channel=input_channel.name(),
                    )
                )
        except TrackerStoreUnavailable as error:
            log_unsolicited_turn_dropped("async_task_update", conversation_id, error)
            continue
        except Exception:
            logger.exception(
                "async_task_result.notify_input_channel.error",
                input_channel=input_channel.name(),
                conversation_id=conversation_id,
                task_id=task_id,
            )
            continue

        if delivered:
            logger.debug(
                "async_task_result.notify_input_channel.delivered",
                input_channel=input_channel.name(),
                conversation_id=conversation_id,
                task_id=task_id,
            )
            return


async def _start_async_task_processor(app: Sanic, _: asyncio.AbstractEventLoop) -> None:
    if getattr(app.ctx, "agent", None) and app.ctx.agent.processor:
        await _ensure_async_task_processor(app)


async def _stop_async_task_processor(app: Sanic, _: asyncio.AbstractEventLoop) -> None:
    processor = getattr(app.ctx, "async_task_processor", None)
    if processor is not None:
        await processor.stop()


def _init_shared_training_counter(app: Sanic) -> None:
    """Create the shared training-job counter after Sanic pins the start method.

    ``multiprocessing.Value`` must not be created in ``create_app``: that pins
    the default context and Sanic 25's worker manager then fails with
    ``RuntimeError: context has already been set`` when ``workers > 1``.
    """
    app.shared_ctx.active_training_processes = multiprocessing.Value("I", 0)


def _active_training_jobs(app: Sanic) -> "Synchronized[int]":
    """Return the process-shared training-job counter, creating it if needed.

    Prefers ``app.shared_ctx`` (populated by ``main_process_start`` under the
    worker manager). Under ``single_process=True`` that listener never runs, so
    the counter is created lazily on ``app.ctx`` under a lock — ``/model/train``
    runs on a thread-pool thread while ``/status`` may read concurrently.
    """
    shared = getattr(app.shared_ctx, _ACTIVE_TRAINING_PROCESSES_ATTR, None)
    if shared is not None:
        return shared

    existing = getattr(app.ctx, _ACTIVE_TRAINING_PROCESSES_ATTR, None)
    if existing is not None:
        return existing

    with _lazy_training_counter_lock:
        existing = getattr(app.ctx, _ACTIVE_TRAINING_PROCESSES_ATTR, None)
        if existing is not None:
            return existing
        counter = multiprocessing.Value("I", 0)
        setattr(app.ctx, _ACTIVE_TRAINING_PROCESSES_ATTR, counter)
        return counter


def _num_active_training_jobs(app: Sanic) -> int:
    """Return the training-job count without allocating a counter for reads."""
    shared = getattr(app.shared_ctx, _ACTIVE_TRAINING_PROCESSES_ATTR, None)
    if shared is not None:
        return int(shared.value)

    existing = getattr(app.ctx, _ACTIVE_TRAINING_PROCESSES_ATTR, None)
    if existing is not None:
        return int(existing.value)

    return 0


@contextlib.contextmanager
def _track_training_job(app: Sanic) -> Iterator[None]:
    """Increment the training-job counter for the duration of a train request."""
    counter = _active_training_jobs(app)
    with counter.get_lock():
        counter.value += 1
    try:
        yield
    finally:
        with counter.get_lock():
            counter.value -= 1


def create_app(
    agent: Optional["Agent"] = None,
    cors_origins: Union[Text, List[Text], None] = "*",
    auth_token: Optional[Text] = None,
    response_timeout: int = DEFAULT_RESPONSE_TIMEOUT,
    jwt_secret: Optional[Text] = None,
    jwt_private_key: Optional[Text] = None,
    jwt_method: Text = "HS256",
    endpoints: Optional[AvailableEndpoints] = None,
    sub_agents: Optional[AvailableAgents] = None,
    is_inspector_enabled: bool = False,
) -> Sanic:
    """Class representing a Rasa HTTP server."""
    app = Sanic("rasa_server")
    app.config.RESPONSE_TIMEOUT = response_timeout
    configure_cors(app, cors_origins)
    register_custom_sanic_error_handler(app)

    # Reset Sanic warnings filter that allows the triggering of Sanic warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning, module=r"sanic.*")

    configure_channel_auth(app, auth_token, jwt_secret, jwt_private_key, jwt_method)

    app.ctx.sub_agents = sub_agents
    app.ctx.agent = agent
    app.ctx.async_task_processor = None
    app.register_listener(_init_shared_training_counter, "main_process_start")
    app.register_listener(_start_async_task_processor, "before_server_start")
    app.register_listener(_stop_async_task_processor, "after_server_stop")

    register_error_response_handler(app)

    add_root_route(app, is_inspector_enabled)

    @app.get("/version")
    async def version(request: Request) -> HTTPResponse:
        """Respond with the version number of the installed Rasa."""
        return response.json(
            {
                "version": rasa.__version__,
                "minimum_compatible_version": MINIMUM_COMPATIBLE_VERSION,
            }
        )

    @app.get("/status")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    async def status(request: Request) -> HTTPResponse:
        """Respond with the model name and the fingerprint of that model."""
        return response.json(
            {
                "model_file": app.ctx.agent.processor.model_filename,
                "model_id": app.ctx.agent.model_id,
                "num_active_training_jobs": _num_active_training_jobs(app),
                "worker_pid": os.getpid(),
                "engine_version": app.ctx.agent.processor.engine_version,
            }
        )

    def _uses_proto_json() -> bool:
        """Return whether the loaded tracker store speaks Mantle ProtoJSON."""
        return app.ctx.agent.tracker_store.uses_proto_json()

    def _tracker_http_state(
        tracker: DialogueStateTracker,
        verbosity: EventVerbosity,
        include_event_identity: bool = False,
    ) -> Dict[Text, Any]:
        """Serialize ``tracker`` in the store's event format."""
        return tracker_state_for_http(
            tracker,
            verbosity,
            _uses_proto_json(),
            include_event_identity=include_event_identity,
        )

    @app.get("/conversations/<conversation_id:path>/tracker")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def retrieve_tracker(request: Request, conversation_id: Text) -> HTTPResponse:
        """Get a dump of a conversation's tracker including its events.

        With ``include_spans=true`` the response also replays the engine span
        history the running Inspector channels persisted for the conversation
        under ``spans`` (empty when none is persisted), and each event dict
        carries its ``event_id`` and ``sequence`` when set, so spans can be
        joined to the events they list in ``rasa.event.ids``.
        """
        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)
        until_time = rasa.utils.endpoints.float_arg(request, "until")
        should_start_session = rasa.utils.endpoints.bool_arg(
            request, "start_session", default=True
        )
        include_spans = rasa.utils.endpoints.bool_arg(
            request, "include_spans", default=False
        )

        processor = app.ctx.agent.processor
        # Starting a session continues the conversation, which is refused for a
        # conversation that lost its event identity. Serving the stored events is
        # still safe, so fall back to a read-only fetch.
        try:
            if should_start_session:
                tracker = await processor.fetch_full_tracker_with_initial_session(
                    conversation_id,
                    output_channel=CollectingOutputChannel(),
                )
            else:
                tracker = await processor.get_tracker(conversation_id)
        except MissingMandatoryEventPropertiesError:
            with without_identity_guard():
                tracker = await processor.get_tracker(conversation_id)

        try:
            if until_time is not None:
                tracker = tracker.travel_back_in_time(until_time)

            state = _tracker_http_state(
                tracker, verbosity, include_event_identity=include_spans
            )
            if include_spans:
                from rasa.core.channels.inspector_spans import (
                    SPANS_KEY,
                    read_active_span_history,
                )

                state[SPANS_KEY] = await read_active_span_history(conversation_id)
            return response.json(state)
        except Exception as e:
            logger.debug(
                "create_app.retrieve_tracker.conversation_error",
                message=traceback.format_exc(),
            )
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.get("/conversations/<conversation_id:path>/capabilities")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def retrieve_capabilities(
        request: Request, conversation_id: Text
    ) -> HTTPResponse:
        """Get the capabilities available to the assistant for a given conversation.

        Returns all user-defined flows, partitioned into startable (guard conditions
        satisfied for this conversation) and all flows. Useful for building dynamic
        "what can you do?" responses in custom actions without hard-coding the list.
        """
        processor = app.ctx.agent.processor if app.ctx.agent else None
        if not processor:
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                "An unexpected error occurred. Error: No processor found on agent.",
            )

        try:
            tracker = await processor.get_tracker(conversation_id)
            flows = await processor.get_flows()
            user_flows = flows.user_flows

            startable = tracker.get_startable_flows(user_flows)
            startable_ids = {f.id for f in startable.underlying_flows}

            def _serialize_flow(flow: "Flow", *, is_startable: bool) -> Dict[Text, Any]:
                return {
                    "id": flow.id,
                    "name": flow.custom_name or flow.id,
                    "description": flow.description,
                    "guard_condition": flow.guard_condition,
                    "startable": is_startable,
                    "always_include_in_prompt": flow.always_include_in_prompt,
                    "trigger_intents": sorted(flow.get_trigger_intents()),
                }

            capabilities = [
                _serialize_flow(f, is_startable=f.id in startable_ids)
                for f in user_flows.underlying_flows
            ]

            return response.json({"flows": capabilities})
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.delete("/conversations/<conversation_id:path>/tracker")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @ensure_conversation_exists(include_archived=True)
    @answers_tracker_store_outage
    async def delete_tracker(request: Request, conversation_id: Text) -> HTTPResponse:
        """Delete a conversation's tracker."""
        try:
            async with app.ctx.agent.lock_store.lock(conversation_id):
                await app.ctx.agent.tracker_store.delete(conversation_id)
                from rasa.tracing.engine_token_usage import pop_engine_token_usage
                from rasa.tracing.voice_usage import pop_voice_usage

                pop_engine_token_usage(conversation_id)
                pop_voice_usage(conversation_id)
                logger.info(
                    "server.delete_tracker.complete",
                    message=f"Tracker for conversation '{conversation_id}' deleted.",
                )
            return response.empty(status=HTTPStatus.NO_CONTENT)
        except Exception as e:
            logger.debug("server.delete_tracker.error", message=traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    if is_enabled(FeatureFlag.SIM_EVAL_EXTENDED):

        @app.get("/conversations/<conversation_id:path>/engine_tokens")
        @requires_auth(app, auth_token)
        @ensure_loaded_agent(app)
        async def retrieve_engine_tokens(
            request: Request, conversation_id: Text
        ) -> HTTPResponse:
            """Return accumulated engine LLM token usage for a conversation."""
            from rasa.tracing.engine_token_usage import get_engine_token_usage

            return response.json(get_engine_token_usage(conversation_id))

        @app.get("/conversations/<conversation_id:path>/voice_usage")
        @requires_auth(app, auth_token)
        @ensure_loaded_agent(app)
        async def retrieve_voice_usage(
            request: Request, conversation_id: Text
        ) -> HTTPResponse:
            """Return accumulated ASR and TTS usage for a conversation."""
            from rasa.tracing.voice_usage import get_voice_usage

            return response.json(get_voice_usage(conversation_id))

    @app.get("/users/<user_id:path>/trackers")
    @requires_auth(app, auth_token)
    @run_in_thread
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def get_trackers_by_user_id(request: Request, user_id: str) -> HTTPResponse:
        """Get all conversations (trackers) for a given user ID.

        This endpoint should be used as a proxy or in a backend
        service to manage what data is exposed to the client.
        Admin users can access trackers for any user.
        Regular users can access trackers only for the
        user_id that matches their authenticated username (as enforced by
        `requires_auth`).

        Query Parameters:
            limit: Maximum number of trackers to return (for pagination).
            offset: Number of trackers to skip (for pagination).

        Returns:
            JSON response with:
            - conversations: List of serialized trackers
            - limit: The limit used (if provided)
            - offset: The offset used (if provided)

        Status Codes:
            200: Successfully retrieved trackers
            400: Invalid user_id or query parameters
            500: Internal server error
        """
        valid_user_id = _validate_user_id(user_id)
        limit, offset = _parse_pagination_query_params(request)

        try:
            # Retrieve serialized trackers directly from tracker store —
            # no event replay or current_state() call needed.
            serialized_trackers = (
                await app.ctx.agent.tracker_store.get_trackers_by_user_id(
                    valid_user_id, limit=limit, skip=offset
                )
            )

            # Build response
            response_data = _build_user_query_response(
                serialized_trackers, limit, offset
            )

            logger.debug(
                f"Retrieved {len(serialized_trackers)} trackers "
                f"for user {valid_user_id}."
            )

            return response.json(response_data)

        except NotImplementedError:
            raise ErrorResponse(
                HTTPStatus.NOT_IMPLEMENTED,
                "NotImplemented",
                "The configured tracker store does not support querying by user_id. "
                "Please upgrade your tracker store or use a different implementation.",
                help_url=DOCS_URL_TRACKER_STORES,
            )
        except Exception as exc:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "TrackerRetrievalError",
                f"An unexpected error occurred while retrieving trackers. Error: {exc}",
            )

    @app.post("/conversations/<conversation_id:path>/tracker/events")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def append_events(request: Request, conversation_id: Text) -> HTTPResponse:
        """Append a list of events to the state of a conversation."""
        events = _load_events_from_request_body(
            request,
            conversation_id,
            accept_protojson=_uses_proto_json(),
        )

        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)

        try:
            # Cancel background tasks before acquiring the lock if the
            # request contains a terminal event.  This mirrors what
            # handle_session_timeout does for ConversationInactive and
            # prevents the lock acquisition from blocking until the
            # ticket expires when A2A polling/streaming is in progress.
            if any(isinstance(e, (SessionEnded, ConversationInactive)) for e in events):
                app.ctx.agent.cancel_background_tasks(conversation_id)

            async with app.ctx.agent.lock_store.lock(conversation_id):
                processor = app.ctx.agent.processor

                tracker = await update_conversation_with_events(
                    conversation_id, processor, app.ctx.agent.domain, events
                )

                # Always handle session timer events (e.g. cancel timer on
                # SessionEnded) regardless of whether execute_side_effects is
                # requested.
                await processor._handle_session_timer_events(events, tracker)

                output_channel = _get_output_channel(request, tracker)

                if rasa.utils.endpoints.bool_arg(
                    request, EXECUTE_SIDE_EFFECTS_QUERY_KEY, False
                ):
                    await processor.execute_side_effects(
                        events, tracker, output_channel
                    )
                await app.ctx.agent.tracker_store.save(tracker)
            return response.json(_tracker_http_state(tracker, verbosity))
        except MissingMandatoryEventPropertiesError as e:
            raise _unreadable_conversation_conflict(conversation_id, e)
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    def _load_events_from_request_body(
        request: Request, conversation_id: Text, *, accept_protojson: bool
    ) -> List[Event]:
        events = _events_from_request_for_conversation(
            request,
            conversation_id,
            accept_protojson=accept_protojson,
            reuse_event_ids=False,
        )

        if not events:
            rasa.shared.utils.io.raise_warning(
                "Append event called, but could not extract a valid event."
            )
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Couldn't extract a proper event from the request body.",
                {"parameter": "", "in": "body"},
            )

        return events

    @app.put("/conversations/<conversation_id:path>/tracker/events")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def replace_events(request: Request, conversation_id: Text) -> HTTPResponse:
        """Use a list of events to set a conversations tracker to a state."""
        events = _events_from_request_for_conversation(
            request,
            conversation_id,
            accept_protojson=_uses_proto_json(),
            reuse_event_ids=True,
            require_event_id=_uses_proto_json(),
        )

        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)

        try:
            async with app.ctx.agent.lock_store.lock(conversation_id):
                if _uses_proto_json():
                    await _refuse_unreadable_protojson_replace(
                        app.ctx.agent, conversation_id
                    )

                tracker = DialogueStateTracker.from_events(
                    conversation_id,
                    events,
                    app.ctx.agent.domain.slots,
                )

                # will override an existing tracker with the same id!
                await app.ctx.agent.tracker_store.save(tracker)

            return response.json(_tracker_http_state(tracker, verbosity))
        except ErrorResponse:
            raise
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.get("/conversations/<conversation_id:path>/story")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def retrieve_story(request: Request, conversation_id: Text) -> HTTPResponse:
        """Get an end-to-end story corresponding to this conversation."""
        until_time = rasa.utils.endpoints.float_arg(request, "until")
        fetch_all_sessions = rasa.utils.endpoints.bool_arg(
            request, "all_sessions", default=False
        )

        try:
            stories = await get_test_stories(
                app.ctx.agent.processor,
                conversation_id,
                until_time,
                fetch_all_sessions=fetch_all_sessions,
            )
            return response.text(stories)
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.post("/conversations/<conversation_id:path>/execute")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @ensure_conversation_exists()
    @answers_tracker_store_outage
    async def execute_action(request: Request, conversation_id: Text) -> HTTPResponse:
        rasa.shared.utils.io.raise_warning(
            'The "POST /conversations/<conversation_id>/execute"'
            " endpoint is deprecated. Inserting actions to the tracker externally"
            " should be avoided. Actions should be predicted by the policies only.",
            category=FutureWarning,
        )
        request_params = request.json

        action_to_execute = request_params.get("name", None)

        if not action_to_execute:
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Name of the action not provided in request body.",
                {"parameter": "name", "in": "body"},
            )

        policy = request_params.get("policy", None)
        confidence = request_params.get("confidence", None)
        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)

        try:
            async with app.ctx.agent.lock_store.lock(conversation_id):
                tracker = await (
                    app.ctx.agent.processor.fetch_tracker_and_update_session(
                        conversation_id
                    )
                )

                output_channel = _get_output_channel(request, tracker)
                await app.ctx.agent.execute_action(
                    conversation_id,
                    action_to_execute,
                    output_channel,
                    policy,
                    confidence,
                )

        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

        state = _tracker_http_state(tracker, verbosity)

        response_body: Dict[Text, Any] = {"tracker": state}

        if isinstance(output_channel, CollectingOutputChannelMarker):
            response_body["messages"] = output_channel.messages

        return response.json(response_body)

    @app.post("/conversations/<conversation_id:path>/trigger_intent")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def trigger_intent(request: Request, conversation_id: Text) -> HTTPResponse:
        request_params = request.json

        intent_to_trigger = request_params.get("name")
        entities = request_params.get("entities", [])

        if not intent_to_trigger:
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Name of the intent not provided in request body.",
                {"parameter": "name", "in": "body"},
            )

        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)

        try:
            async with app.ctx.agent.lock_store.lock(conversation_id):
                tracker = await (
                    app.ctx.agent.processor.fetch_tracker_and_update_session(
                        conversation_id
                    )
                )
                output_channel = _get_output_channel(request, tracker)
                if intent_to_trigger not in app.ctx.agent.domain.intents:
                    raise ErrorResponse(
                        HTTPStatus.NOT_FOUND,
                        "NotFound",
                        f"The intent {trigger_intent} does not exist in the domain.",
                    )
                await app.ctx.agent.trigger_intent(
                    intent_name=intent_to_trigger,
                    entities=entities,
                    output_channel=output_channel,
                    tracker=tracker,
                )
        except ErrorResponse:
            raise
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

        state = _tracker_http_state(tracker, verbosity)

        response_body: Dict[Text, Any] = {"tracker": state}

        if isinstance(output_channel, CollectingOutputChannelMarker):
            response_body["messages"] = output_channel.messages

        return response.json(response_body)

    @app.post("/conversations/<conversation_id:path>/predict")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @ensure_conversation_exists()
    @answers_tracker_store_outage
    async def predict(request: Request, conversation_id: Text) -> HTTPResponse:
        try:
            # Fetches the appropriate bot response in a json format
            responses = await app.ctx.agent.predict_next_for_sender_id(conversation_id)
            responses["scores"] = sorted(
                responses["scores"], key=lambda k: (-k["score"], k["action"])
            )
            return response.json(responses)
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.post("/conversations/<conversation_id:path>/messages")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    @answers_tracker_store_outage
    async def add_message(request: Request, conversation_id: Text) -> HTTPResponse:
        validate_request_body(
            request,
            "No message defined in request body. Add a message to the request body in "
            "order to add it to the tracker.",
        )

        request_params = request.json

        message = request_params.get("text")
        sender = request_params.get("sender")
        parse_data = request_params.get("parse_data")

        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)

        # TODO: implement for agent / bot
        if sender != "user":
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Currently, only user messages can be passed to this endpoint. "
                "Messages of sender '{}' cannot be handled.".format(sender),
                {"parameter": "sender", "in": "body"},
            )

        user_message = UserMessage(message, None, conversation_id, parse_data)

        try:
            async with app.ctx.agent.lock_store.lock(conversation_id):
                # cf. processor.handle_message (ignoring prediction loop run)
                tracker = await app.ctx.agent.processor.log_message(
                    user_message, should_save_tracker=False
                )
                tracker = await app.ctx.agent.processor.run_action_extract_slots(
                    user_message.output_channel, tracker
                )
                await app.ctx.agent.processor.save_tracker(tracker)

            return response.json(_tracker_http_state(tracker, verbosity))
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.post("/model/train")
    @requires_auth(app, auth_token)
    @async_if_callback_url
    @run_in_thread
    @inject_temp_dir
    async def train(request: Request, temporary_directory: Path) -> HTTPResponse:
        validate_request_body(
            request,
            "You must provide training data in the request body in order to "
            "train your model.",
        )

        training_payload = _training_payload_from_yaml(request, temporary_directory)

        try:
            with _track_training_job(app):
                from rasa.model_training import train

                # pass `None` to run in default executor
                training_result = await train(**training_payload)

                if training_result.model:
                    filename = os.path.basename(training_result.model)

                    return await response.file(
                        training_result.model,
                        filename=filename,
                        headers={"filename": filename},
                    )
                raise ErrorResponse(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    "TrainingError",
                    "Ran training, but it finished without a trained model.",
                )
        except ErrorResponse as e:
            raise e
        except InvalidDomain as e:
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "InvalidDomainError",
                f"Provided domain file is invalid. Error: {e}",
            )
        except Exception as e:
            logger.error(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "TrainingError",
                f"An unexpected error occurred during training. Error: {e}",
            )
        finally:
            rasa.shared.utils.common.display_research_study_prompt()

    @app.post("/model/test/stories")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app, require_core_is_ready=True)
    @inject_temp_dir
    async def evaluate_stories(
        request: Request, temporary_directory: Path
    ) -> HTTPResponse:
        """Evaluate stories against the currently loaded model."""
        validate_request_body(
            request,
            "You must provide some stories in the request body in order to "
            "evaluate your model.",
        )

        test_data = _test_data_file_from_payload(request, temporary_directory)

        e2e = rasa.utils.endpoints.bool_arg(request, "e2e", default=False)

        try:
            evaluation = await test(
                test_data, app.ctx.agent, e2e=e2e, disable_plotting=True
            )
            return response.json(evaluation)
        except Exception as e:
            logger.error(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "TestingError",
                f"An unexpected error occurred during evaluation. Error: {e}",
            )

    @app.post("/model/test/intents")
    @requires_auth(app, auth_token)
    @async_if_callback_url
    @run_in_thread
    @inject_temp_dir
    async def evaluate_intents(
        request: Request, temporary_directory: Path
    ) -> HTTPResponse:
        """Evaluate intents against a Rasa model."""
        validate_request_body(
            request,
            "You must provide some nlu data in the request body in order to "
            "evaluate your model.",
        )

        cross_validation_folds = request.args.get("cross_validation_folds")
        is_yaml_payload = request.headers.get("Content-type") == YAML_CONTENT_TYPE
        test_coroutine = None

        if is_yaml_payload:
            payload = _training_payload_from_yaml(request, temporary_directory)
            config_file = payload.get("config")
            test_data = payload.get("training_files")

            if cross_validation_folds:
                test_coroutine = _cross_validate(
                    test_data, config_file, int(cross_validation_folds)
                )
        else:
            payload = _nlu_training_payload_from_json(request, temporary_directory)
            test_data = payload.get("training_files")

            if cross_validation_folds:
                raise ErrorResponse(
                    HTTPStatus.BAD_REQUEST,
                    "TestingError",
                    "Cross-validation is only supported for YAML data.",
                )

        if not cross_validation_folds:
            test_coroutine = _evaluate_model_using_test_set(
                request.args.get("model"), test_data
            )

        try:
            if test_coroutine is not None:
                evaluation = await test_coroutine
            return response.json(evaluation)
        except Exception as e:
            logger.error(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "TestingError",
                f"An unexpected error occurred during evaluation. Error: {e}",
            )

    async def _evaluate_model_using_test_set(
        model_path: Text, test_data_file: Text
    ) -> Dict:
        logger.info("Starting model evaluation using test set.")

        eval_agent = app.ctx.agent

        if model_path:
            model_server = app.ctx.agent.model_server
            if model_server is not None:
                model_server = model_server.copy()
                model_server.url = model_path
                # Set wait time between pulls to `0` so that the agent does not schedule
                # a job to pull the model from the server
                model_server.kwargs["wait_time_between_pulls"] = 0
            eval_agent = await _load_agent(
                model_path=model_path,
                model_server=model_server,
                remote_storage=app.ctx.agent.remote_storage,
            )

        try:
            data_path = os.path.abspath(test_data_file)

            if not eval_agent.is_ready():
                raise ErrorResponse(
                    HTTPStatus.CONFLICT, "Conflict", "Loaded model file not found."
                )

            return await rasa.nlu.test.run_evaluation(
                data_path,
                eval_agent.processor,
                disable_plotting=True,
                report_as_dict=True,
            )
        finally:
            # If a temporary agent was loaded for this evaluation, stop its privacy
            # manager background thread. The guard avoids stopping the live agent
            # when no separate model was loaded (``eval_agent is app.ctx.agent``).
            if eval_agent is not app.ctx.agent:
                await eval_agent.close()
                eval_agent.stop_privacy_manager()

    async def _cross_validate(data_file: Text, config_file: Text, folds: int) -> Dict:
        logger.info(f"Starting cross-validation with {folds} folds.")
        importer = TrainingDataImporter.load_from_dict(
            config=None, config_path=config_file, training_data_paths=[data_file]
        )
        config = importer.get_config()
        nlu_data = importer.get_nlu_data()

        evaluations = await rasa.nlu.test.cross_validate(
            data=nlu_data,
            n_folds=folds,
            nlu_config=config,
            disable_plotting=True,
            errors=True,
            report_as_dict=True,
        )
        evaluation_results = _get_evaluation_results(*evaluations)

        return evaluation_results

    def _get_evaluation_results(
        intent_report: CVEvaluationResult,
        entity_report: CVEvaluationResult,
        response_selector_report: CVEvaluationResult,
    ) -> Dict[Text, Any]:
        eval_name_mapping = {
            "intent_evaluation": intent_report,
            "entity_evaluation": entity_report,
            "response_selection_evaluation": response_selector_report,
        }

        result: DefaultDict[Text, Any] = defaultdict(dict)
        for evaluation_name, evaluation in eval_name_mapping.items():
            report = evaluation.evaluation.get("report", {})
            averages = report.get("weighted avg", {})
            result[evaluation_name]["report"] = report
            result[evaluation_name]["precision"] = averages.get("precision")
            result[evaluation_name]["f1_score"] = averages.get("1-score")
            result[evaluation_name]["errors"] = evaluation.evaluation.get("errors", [])

        return result

    @app.post("/model/predict")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app, require_core_is_ready=True)
    async def tracker_predict(request: Request) -> HTTPResponse:
        """Given a list of events, predicts the next action."""
        events = _events_from_request_for_conversation(
            request,
            DEFAULT_SENDER_ID,
            accept_protojson=_uses_proto_json(),
            reuse_event_ids=True,
        )

        verbosity = event_verbosity_parameter(request, EventVerbosity.AFTER_RESTART)
        try:
            tracker = DialogueStateTracker.from_events(
                DEFAULT_SENDER_ID,
                events,
                app.ctx.agent.domain.slots,
            )
        except Exception as error:
            logger.warning(
                "server.predict.replay_failed",
                error_type=type(error).__name__,
            )
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Supplied events are not valid.",
                {"parameter": "", "in": "body"},
            ) from error

        try:
            result = await app.ctx.agent.predict_next_with_tracker(tracker, verbosity)
            if isinstance(result, dict):
                result["tracker"] = _tracker_http_state(tracker, verbosity)

            return response.json(result)
        except NotImplementedError as error:
            raise ErrorResponse(
                HTTPStatus.NOT_IMPLEMENTED,
                "NotImplemented",
                f"An unexpected error occurred. Error: {error}",
            )
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "PredictionError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.post("/model/parse")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    async def parse(request: Request) -> HTTPResponse:
        validate_request_body(
            request,
            "No text message defined in request_body. Add text message to request body "
            "in order to obtain the intent and extracted entities.",
        )
        emulation_mode = request.args.get("emulation_mode")
        emulator = _create_emulator(emulation_mode)

        try:
            data = emulator.normalise_request_json(request.json)
            try:
                parsed_data = await app.ctx.agent.parse_message(data.get("text"))
            except Exception as e:
                logger.debug(traceback.format_exc())
                raise ErrorResponse(
                    HTTPStatus.BAD_REQUEST,
                    "ParsingError",
                    f"An unexpected error occurred. Error: {e}",
                )
            response_data = emulator.normalise_response_json(parsed_data)

            return response.json(response_data)

        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ParsingError",
                f"An unexpected error occurred. Error: {e}",
            )

    @app.put("/model")
    @requires_auth(app, auth_token)
    async def load_model(request: Request) -> HTTPResponse:
        validate_request_body(request, "No path to model file defined in request_body.")

        model_path = request.json.get("model_file", None)
        model_server = request.json.get("model_server", None)

        remote_storage_argument = request.json.get("remote_storage", None)
        remote_storage = (
            parse_remote_storage(remote_storage_argument)
            if remote_storage_argument
            else None
        )

        if model_server:
            try:
                model_server = EndpointConfig.from_dict(model_server)
            except TypeError as e:
                logger.debug(traceback.format_exc())
                raise ErrorResponse(
                    HTTPStatus.BAD_REQUEST,
                    "BadRequest",
                    f"Supplied 'model_server' is not valid. Error: {e}",
                    {"parameter": "model_server", "in": "body"},
                )

        # Skip the load-time A2A read. ``rasa run`` already bound the settings
        # this server is serving. Rebind checks the new model against those
        # and returns 409, releasing the agent. Validating here would turn
        # that into a 500 and would also reject a swap when A2A was never bound.
        new_agent = await _load_agent(
            model_path=model_path,
            model_server=model_server,
            remote_storage=remote_storage,
            endpoints=endpoints,
            validate_a2a_server=False,
        )
        new_agent.lock_store = app.ctx.agent.lock_store
        # Rebind only when ``rasa run`` already bound A2A to a loaded model.
        # A server that never started leaves the swap on ``app.ctx.agent``.
        pending_turns: list[asyncio.Event] = []
        if getattr(app.ctx, "a2a_startup", None) is not None:
            try:
                pending_turns = await _rebind_or_release(app, new_agent)
            except RasaException as e:
                raise _a2a_swap_rejected("serve", model_path, e) from e
        # Capture the retired agent immediately before the swap (no await in
        # between) so its privacy manager background thread can be stopped.
        # In-flight A2A turns still hold it; close it only after they finish.
        # The HTTP response waits for that close.
        old_agent = app.ctx.agent
        app.ctx.agent = new_agent
        # Only the installed agent's broker may receive spans; a swap
        # rejected above leaves the Studio sink on the serving agent.
        try:
            await rasa.core.agent.attach_studio_span_sink(new_agent)
        finally:
            if old_agent is not new_agent:
                await _await_agent_retirement(old_agent, pending_turns)

        logger.debug(f"Successfully loaded model '{model_path}'.")
        return response.json(None, status=HTTPStatus.NO_CONTENT)

    @app.delete("/model")
    @requires_auth(app, auth_token)
    async def unload_model(request: Request) -> HTTPResponse:
        lock_store = app.ctx.agent.lock_store
        empty_agent = Agent(lock_store=lock_store)
        # Same gate as ``PUT /model``: skip A2A when it was never bound.
        pending_turns: list[asyncio.Event] = []
        if getattr(app.ctx, "a2a_startup", None) is not None:
            try:
                pending_turns = await _rebind_or_release(app, empty_agent)
            except RasaException as e:
                raise _a2a_swap_rejected("unload", app.ctx.agent.model_name, e) from e
        # Capture after rebind returns, with no await before the install. A
        # ``PUT /model`` that commits during the rebuild is the agent this
        # request retires. Capturing earlier would close that agent twice and
        # drop the one ``PUT`` installed.
        old_agent = app.ctx.agent
        model_file = old_agent.model_name
        app.ctx.agent = empty_agent
        if old_agent is not empty_agent:
            await _await_agent_retirement(old_agent, pending_turns)

        logger.debug(f"Successfully unloaded model '{model_file}'.")
        return response.json(None, status=HTTPStatus.NO_CONTENT)

    @app.get("/flows")
    @requires_auth(app, auth_token)
    async def get_flows(request: Request) -> HTTPResponse:
        """Get all the flows currently stored by the agent."""
        processor = app.ctx.agent.processor
        flows = await processor.get_flows()
        return response.json(flows.as_json_list())

    @app.get("/data")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    async def get_data(request: Request) -> HTTPResponse:
        """Return the engine's static project data (domain, flows, skills)."""
        # The payload shape is engine-specific (skill-based engines add a
        # `skills` key), so its assembly lives on the processor.
        return response.json(await app.ctx.agent.processor.inspector_data())

    @app.get("/sub-agents")
    @requires_auth(app, auth_token)
    async def get_sub_agents(request: Request) -> HTTPResponse:
        """Get all the sub-agents currently stored by the agent."""
        sub_agents = app.ctx.sub_agents
        return response.json(sub_agents.as_json_list())

    @app.get("/domain")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    async def get_domain(request: Request) -> HTTPResponse:
        """Get current domain in yaml or json format."""
        # FIXME: this is a false positive mypy error after upgrading to 0.931
        accepts = request.headers.get("Accept", default=JSON_CONTENT_TYPE)
        if accepts.endswith("json"):
            domain = app.ctx.agent.domain.as_dict()
            return response.json(domain)
        elif accepts.endswith("yml") or accepts.endswith("yaml"):
            domain_yaml = app.ctx.agent.domain.as_yaml()
            return response.text(
                domain_yaml, status=HTTPStatus.OK, content_type=YAML_CONTENT_TYPE
            )
        else:
            raise ErrorResponse(
                HTTPStatus.NOT_ACCEPTABLE,
                "NotAcceptable",
                f"Invalid Accept header. Domain can be "
                f"provided as "
                f'json ("Accept: {JSON_CONTENT_TYPE}") or'
                f'yml ("Accept: {YAML_CONTENT_TYPE}"). '
                f"Make sure you've set the appropriate Accept "
                f"header.",
            )

    @app.post("/agent/task_update")
    @requires_auth(app, auth_token)
    @ensure_loaded_agent(app)
    async def update_agent_task(request: Request) -> HTTPResponse:
        """Receive and queue an update on the agent's task."""
        validate_request_body(
            request,
            "No task update defined in request body. Add a task payload to the "
            "request body in order to update the conversation state.",
        )

        logger.debug(
            "http.post.agent.task_update",
            message="Received agent task update",
            request_body=request.json,
        )

        processor = await _ensure_async_task_processor(request.app)

        try:
            await processor.process_push_notification(request.json)
        except InvalidAsyncTaskUpdateError as e:
            raise ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                str(e),
                {"parameter": "", "in": "body"},
            ) from e
        except ErrorResponse:
            raise
        except Exception as e:
            logger.debug(traceback.format_exc())
            raise ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "ConversationError",
                f"An unexpected error occurred. Error: {e}",
            ) from e

        return HTTPResponse(status=HTTPStatus.NO_CONTENT)

    return app


def _get_output_channel(
    request: Request, tracker: Optional[DialogueStateTracker]
) -> OutputChannel:
    """Returns the `OutputChannel` which should be used for the bot's responses.

    Args:
        request: HTTP request whose query parameters can specify which `OutputChannel`
                 should be used.
        tracker: Tracker for the conversation. Used to get the latest input channel.

    Returns:
        `OutputChannel` which should be used to return the bot's responses to.
    """
    requested_output_channel = request.args.get(OUTPUT_CHANNEL_QUERY_KEY)

    if (
        requested_output_channel == USE_LATEST_INPUT_CHANNEL_AS_OUTPUT_CHANNEL
        and tracker
    ):
        requested_output_channel = tracker.get_latest_input_channel()

    # Interactive training does not set `input_channels`, hence we have to be cautious
    registered_input_channels = getattr(request.app.ctx, "input_channels", None) or []
    matching_channels = [
        channel
        for channel in registered_input_channels
        if channel.name() == requested_output_channel
    ]

    # Check if matching channels can provide a valid output channel,
    # otherwise use `CollectingOutputChannel`
    return reduce(
        lambda output_channel_created_so_far, input_channel: (
            input_channel.get_output_channel() or output_channel_created_so_far
        ),
        matching_channels,
        CollectingOutputChannel(),
    )


def _test_data_file_from_payload(request: Request, temporary_directory: Path) -> Text:
    return str(
        _training_payload_from_yaml(
            request,
            temporary_directory,
            # test stories have to prefixed with `test_`
            file_name=f"{TEST_STORIES_FILE_PREFIX}data.yml",
        )["training_files"]
    )


def _training_payload_from_yaml(
    request: Request, temp_dir: Path, file_name: Text = "data.yml"
) -> Dict[Text, Any]:
    logger.debug("Extracting YAML training data from request body.")

    decoded = request.body.decode(rasa.shared.utils.io.DEFAULT_ENCODING)
    _validate_yaml_training_payload(decoded)

    training_data = temp_dir / file_name
    rasa.shared.utils.io.write_text_file(decoded, training_data)

    model_output_directory = str(temp_dir)
    if rasa.utils.endpoints.bool_arg(request, "save_to_default_model_directory", True):
        model_output_directory = DEFAULT_MODELS_PATH

    return dict(
        domain=str(training_data),
        config=str(training_data),
        training_files=str(temp_dir),
        output=model_output_directory,
        force_training=rasa.utils.endpoints.bool_arg(request, "force_training", False),
        core_additional_arguments=_extract_core_additional_arguments(request),
        nlu_additional_arguments=_extract_nlu_additional_arguments(request),
    )


def _nlu_training_payload_from_json(
    request: Request, temp_dir: Path, file_name: Text = "data.json"
) -> Dict[Text, Any]:
    logger.debug("Extracting JSON training data from request body.")

    validate_training_data(
        request.json,
        rasa.shared.nlu.training_data.schemas.data_schema.rasa_nlu_data_schema(),
    )
    training_data = temp_dir / file_name
    rasa.shared.utils.io.dump_obj_as_json_to_file(training_data, request.json)

    model_output_directory = str(temp_dir)
    if rasa.utils.endpoints.bool_arg(request, "save_to_default_model_directory", True):
        model_output_directory = DEFAULT_MODELS_PATH

    return dict(
        domain=str(training_data),
        config=str(training_data),
        training_files=str(temp_dir),
        output=model_output_directory,
        force_training=rasa.utils.endpoints.bool_arg(request, "force_training", False),
        core_additional_arguments=_extract_core_additional_arguments(request),
        nlu_additional_arguments=_extract_nlu_additional_arguments(request),
    )


def _validate_nlu_training_data_payload(yaml_text: str) -> None:
    """Validate the NLU training data payload of the request body."""
    try:
        RasaYAMLReader().validate(yaml_text)
    except Exception as e:
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            f"The request body does not contain valid YAML. Error: {e}",
            help_url=DOCS_URL_TRAINING_DATA,
        )


def _validate_flows_payload(yaml_text: str) -> None:
    """Validate the flows payload of the request body."""
    try:
        YAMLFlowsReader().read_from_string(yaml_text)
    except (YamlException, RasaException) as exc:
        # if the payload does not contain any flows, we can ignore the error
        if (
            hasattr(exc, "validation_errors")
            and exc.validation_errors is not None
            and any(
                [
                    "'flows' is a required property" in error.message
                    for error in exc.validation_errors
                ]
            )
        ):
            return None

        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            f"The request body does not contain valid YAML. Error: {exc}",
            help_url=DOCS_URL_FLOWS,
        )


def _validate_yaml_training_payload(yaml_text: str) -> None:
    """Validate the YAML training payload of the request body."""
    _validate_nlu_training_data_payload(yaml_text)
    _validate_flows_payload(yaml_text)


def _extract_core_additional_arguments(request: Request) -> Dict[Text, Any]:
    return {
        "augmentation_factor": rasa.utils.endpoints.int_arg(request, "augmentation", 50)
    }


def _extract_nlu_additional_arguments(request: Request) -> Dict[Text, Any]:
    return {"num_threads": rasa.utils.endpoints.int_arg(request, "num_threads", 1)}


def _validate_user_id(user_id: Optional[str]) -> str:
    """Validate the user_id parameter."""
    # null is an invalid user_id which should be treated as None
    user_id = None if user_id == "null" else user_id

    if user_id is not None:
        user_id = urllib.parse.unquote(user_id)

    if user_id is None or not user_id.strip():
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            "Invalid user_id parameter. user_id cannot be empty.",
            {"parameter": "user_id", "in": "path"},
        )

    return user_id


def _parse_pagination_query_params(
    request: Request,
) -> Tuple[Optional[int], Optional[int]]:
    """Parse and validate pagination query parameters from the request."""
    limit = rasa.utils.endpoints.int_arg(request, "limit", None)
    offset = rasa.utils.endpoints.int_arg(request, "offset", None)

    # Validate pagination parameters
    if limit is not None and limit <= 0:
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            "Invalid limit parameter. Limit must be positive.",
            {"parameter": "limit", "in": "query"},
        )

    if offset is not None and offset <= 0:
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            "Invalid offset parameter. Offset must be positive.",
            {"parameter": "offset", "in": "query"},
        )

    return limit, offset


def _build_user_query_response(
    serialized_trackers: List[Dict[str, Any]],
    limit: Optional[int],
    offset: Optional[int],
) -> Dict[str, Any]:
    """Build the response data for user query with pagination info."""
    response_data: Dict[str, Any] = {
        "conversations": serialized_trackers,
    }
    if limit is not None:
        response_data["limit"] = limit
    if offset is not None:
        response_data["offset"] = offset

    return response_data


def _event_validation_summary(error: Exception, index: int) -> str:
    """Return a validation reason that omits the rejected event.

    ``ValidationError.message`` repeats the event body, including user text.
    A ProtoJSON parse error can quote the bad value. ``ErrorResponse`` logs
    its message, so the HTTP error uses this text too.

    ``index`` is the position of the event in the request body. A classic
    event is validated alone, so its schema path is relative to that event.
    """
    if isinstance(error, jsonschema.ValidationError):
        location = ".".join(str(part) for part in (index, *error.absolute_path))
        return f"{error.validator} at {location}"
    if isinstance(error, _ClassicEventOnMantleError):
        return _MANTLE_PROTOJSON_ONLY
    if isinstance(error, _MissingEventIdError):
        return _EVENT_ID_REQUIRED
    if isinstance(error, _RepeatedEventIdError):
        return _EVENT_ID_REPEATED
    return type(error).__name__


def _event_validation_log_fields(error: Exception) -> Dict[str, Any]:
    """Return schema coordinates for a classic-event rejection.

    Empty for ProtoJSON failures. Their exception text can quote the bad
    value, so the log keeps only the exception type.
    """
    if not isinstance(error, jsonschema.ValidationError):
        return {}
    return {
        "validator": str(error.validator),
        "event_path": [str(part) for part in error.absolute_path],
        "schema_path": [str(part) for part in error.schema_path],
    }


def _events_from_request_for_conversation(
    request: Request,
    conversation_id: Text,
    *,
    accept_protojson: bool,
    reuse_event_ids: bool,
    require_event_id: bool = False,
) -> List[Event]:
    """Validate and load tracker events in one pass.

    ProtoJSON is parsed once here. Validating it first and deserialising it
    again would map the same body twice on append, replace, and predict.

    An append never keeps the id from the body. Posting one export twice
    would otherwise store the same ``event_id`` twice, and the broker
    deduplicates on that id. A ProtoJSON replace requires each ``event_id``
    and stores that value unchanged, so the same body identifies the same
    events. Predict keeps an id when the envelope names this conversation
    or omits ``conversation_id``. An envelope that names another conversation
    gets a new id.

    Args:
        request: Incoming tracker write or predict request.
        conversation_id: Conversation the events are being loaded into.
        accept_protojson: When true, every item must be Mantle ProtoJSON.
            A classic event is rejected so a CALM tracker is not continued.
            CALM leaves this false.
        reuse_event_ids: When false, every ProtoJSON item gets a new id.
            When true, an item keeps its id when ``conversation_id`` is
            missing or matches ``conversation_id``. A different value gets
            a new id. Ignored when ``require_event_id`` is true.
        require_event_id: When true, every loaded ProtoJSON event must carry
            a non-empty ``event_id``, each value may appear once, and that
            value is stored as given.

    Returns:
        Tracker events. Broker-only payloads are left out.

    Raises:
        ErrorResponse: An item is not valid for the loaded engine.
    """
    loaded: List[Event] = []
    seen_event_ids: set[str] = set()
    for index, item in enumerate(_events_from_request_body(request)):
        try:
            event = _event_from_request_item(item, accept_protojson=accept_protojson)
        except (jsonschema.ValidationError, InvalidBrokerEventError) as error:
            _reject_request_event(request, index, error, accept_protojson)
        if event is None:
            continue
        if require_event_id:
            event_id = _request_event_id(item)
            if event_id is None:
                _reject_request_event(
                    request,
                    index,
                    _MissingEventIdError(_EVENT_ID_REQUIRED),
                    accept_protojson,
                )
            if event_id in seen_event_ids:
                _reject_request_event(
                    request,
                    index,
                    _RepeatedEventIdError(_EVENT_ID_REPEATED),
                    accept_protojson,
                )
            seen_event_ids.add(event_id)
            event.event_id = event_id
            loaded.append(event)
            continue
        envelope_conversation_id = (
            item.get("conversation_id") if isinstance(item, dict) else None
        )
        names_another_conversation = (
            envelope_conversation_id is not None
            and envelope_conversation_id != conversation_id
        )
        drop_event_id = (
            isinstance(item, dict)
            and "event" not in item
            and (not reuse_event_ids or names_another_conversation)
        )
        if drop_event_id:
            event.event_id = new_event_id()
        loaded.append(event)
    return loaded


def _reject_request_event(
    request: Request,
    index: int,
    error: Exception,
    accept_protojson: bool,
) -> NoReturn:
    """Log a tracker-body rejection and respond with 400.

    ``ErrorResponse`` logs its message, and ``ValidationError.message``
    repeats the event body. The response uses a summary that omits it.
    """
    reason = _event_validation_summary(error, index)
    logger.warning(
        "server.validate_events.rejected",
        http_method=request.method,
        path=request.path,
        protojson=accept_protojson,
        error_type=type(error).__name__,
        event_index=index,
        reason=reason,
        **_event_validation_log_fields(error),
    )
    raise ErrorResponse(
        HTTPStatus.BAD_REQUEST,
        "BadRequest",
        "Failed to validate the events format. "
        "For more information about the format visit the docs. "
        f"Error: {reason}",
        help_url=DOCS_URL_HTTP_API,
    ) from error


def _events_from_request_body(request: Request) -> List[Any]:
    """Return the tracker events in ``request``, as a list.

    A single event object is accepted, matching the append route.
    """
    body = request.json
    if isinstance(body, list):
        return body
    return [body]


_LEGACY_EVENTS_BLOCK_REPLACE = (
    "This conversation has legacy events that a ProtoJSON replace would drop. "
    "Append to it instead."
)


def _has_legacy_events(tracker: DialogueStateTracker) -> bool:
    """Return whether the stored tracker has events ProtoJSON cannot carry."""
    return any(
        event.type_name in UNSERIALIZED_EVENT_TYPE_NAMES for event in tracker.events
    )


def _unreadable_conversation_conflict(
    conversation_id: Text, error: MissingMandatoryEventPropertiesError
) -> ErrorResponse:
    """Build the 409 for a write to a conversation whose stored events lost identity."""
    return ErrorResponse(
        HTTPStatus.CONFLICT,
        "Conflict",
        f"Conversation '{conversation_id}' cannot take new events because its "
        "stored events lost their event identity. Send the conversation a new user "
        f"message to restart it, or use a new conversation ID. Error: {error}",
    )


async def _refuse_unreadable_protojson_replace(
    agent: Agent, conversation_id: Text
) -> None:
    """Refuse a ProtoJSON replace of a conversation whose stored events lost identity.

    The stored events are read as they are, so the legacy check sees them. A
    replace cannot repair a conversation whose latest session lost identity: an
    append-backed store keeps the broken session and saves only events past the
    ones it already holds, so the replacement would be lost without an error.

    Only the latest session is checked. After a restart, the identity-less rows
    of an append-backed store sit in an earlier session, so the replace is
    treated like one on a healthy conversation.

    Raises:
        ErrorResponse: 400 if the stored conversation has legacy events a replace
            would drop, 409 if its stored events lost their identity.
    """
    with without_identity_guard():
        stored = await agent.tracker_store.retrieve(conversation_id)
    if stored is None:
        return
    if _has_legacy_events(stored):
        raise ErrorResponse(
            HTTPStatus.BAD_REQUEST,
            "BadRequest",
            _LEGACY_EVENTS_BLOCK_REPLACE,
        )
    try:
        require_stored_event_identity(agent.tracker_store, stored)
    except MissingMandatoryEventPropertiesError as error:
        raise _unreadable_conversation_conflict(conversation_id, error)


_MANTLE_PROTOJSON_ONLY = "Mantle tracker writes accept ProtoJSON only."
_EVENT_ID_REQUIRED = f"ProtoJSON replace requires an {EVENT_ID_KEY}."
_EVENT_ID_REPEATED = f"ProtoJSON replace {EVENT_ID_KEY} must be unique."


class _ClassicEventOnMantleError(InvalidBrokerEventError):
    """A classic event was sent to a Mantle tracker write."""


class _MissingEventIdError(InvalidBrokerEventError):
    """A ProtoJSON replace item has no event_id."""


class _RepeatedEventIdError(InvalidBrokerEventError):
    """A ProtoJSON replace body uses the same event_id twice."""


def _request_event_id(item: Any) -> Optional[str]:
    """Return the event_id from a ProtoJSON object, if it is non-empty."""
    if not isinstance(item, dict):
        return None
    event_id = item.get(EVENT_ID_KEY)
    if isinstance(event_id, str) and event_id.strip():
        return event_id
    return None


def _event_from_request_item(item: Any, *, accept_protojson: bool) -> Optional[Event]:
    """Return one tracker event, or ``None`` for a broker-only notice.

    Args:
        item: One object from the request body.
        accept_protojson: When true, every item must be Mantle ProtoJSON.
            A classic event is rejected so a CALM tracker is not continued.
            CALM leaves this false.

    Returns:
        The loaded event, or ``None`` when the item is a recording notice.

    Raises:
        _ClassicEventOnMantleError: ``accept_protojson`` is true and ``item``
            is not ProtoJSON.
        InvalidBrokerEventError: ``item`` is not loadable ProtoJSON.
        jsonschema.ValidationError: ``item`` is not a classic event.
    """
    if accept_protojson:
        if isinstance(item, dict) and "event" not in item:
            return require_broker_event_dict(item)
        raise _ClassicEventOnMantleError(_MANTLE_PROTOJSON_ONLY)
    jsonschema.validate(item, EVENT_SCHEMA)
    loaded = rasa.shared.core.events.deserialise_events([item])
    if not loaded:
        return None
    return loaded[0]
