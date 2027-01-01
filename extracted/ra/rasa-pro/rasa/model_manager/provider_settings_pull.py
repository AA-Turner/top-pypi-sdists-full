"""Keep the provider settings of this service in step with Studio.

Studio holds the model provider keys an admin saved. This service asks for
the current set when it starts and every few seconds after that. Studio
never calls the service. A changed set is applied to the process in memory,
and the running bots are restarted so they pick it up.

Whatever goes wrong with a call, the service keeps the values it has and
asks again on the next round.
"""

import asyncio
import dataclasses
import os
import subprocess
from collections import Counter
from http import HTTPStatus
from typing import Any, Dict, Mapping, Optional, Tuple

import aiohttp
import structlog
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rasa.api.brokers.v1.http import (
    _STUDIO_TOKEN_PATH,
    _TOKEN_REFUSAL_COOLDOWN_IN_SECONDS,
    PermanentDeliveryError,
    TransientDeliveryError,
    _StudioToken,
)
from rasa.model_manager import config
from rasa.model_manager.runner_service import BotSession, restart_running_bots
from rasa.utils.provider_settings import (
    ProviderSetting,
    applied_fingerprint,
    apply_provider_settings,
)

structlogger = structlog.get_logger()

PULL_INTERVAL_SECONDS = 5.0
# Shorter than the interval. The first round runs before the server accepts
# requests, and it is two calls when a token is needed, so an unreachable
# Studio delays a start by at most twice this.
PULL_TIMEOUT = aiohttp.ClientTimeout(total=3, sock_connect=1)
# Pause before bots that did not move to the applied set are restarted
# again. It doubles with every attempt that leaves some behind.
RESTART_RETRY_PAUSE_SECONDS = 5.0
MAX_RESTART_RETRY_PAUSE_SECONDS = 60.0
_MAX_PAUSE_DOUBLINGS = 10
# Pause before Studio is asked for a token again after it had none to give.
# It doubles with every attempt, up to the pause that follows a refused
# credential. The token source logs every attempt, so this bounds its lines.
TOKEN_RETRY_PAUSE_SECONDS = 5.0
PROVIDER_SETTINGS_PATH = "/api/provider-settings"
# Carries the fingerprint of the set the service holds. A header, so the
# fingerprint stays out of the access logs that record URLs.
FINGERPRINT_HEADER = "X-Provider-Settings-Fingerprint"
# The fingerprint is sent back as a header value, so it must be safe as one.
_FINGERPRINT_PATTERN = r"^[A-Za-z0-9._:+/=-]{1,256}$"


class PulledProviderSettings(BaseModel):
    """The answer of Studio when the set differs from the one the caller holds."""

    # A validation error would otherwise quote the provider keys it was
    # given.
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)

    fingerprint: str = Field(pattern=_FINGERPRINT_PATTERN)
    settings: Dict[str, ProviderSetting]


@dataclasses.dataclass(frozen=True)
class StudioRequest:
    """Where to ask for the provider settings, and with which headers."""

    url: str
    headers: Mapping[str, str]


def studio_request(
    fingerprint: Optional[str], access_token: Optional[str] = None
) -> Optional[StudioRequest]:
    """Describe the call that asks Studio for the current provider settings.

    This is the only place that knows the address and the headers of the
    call.

    Args:
        fingerprint: Fingerprint of the set this service applied last, if
            any. Studio answers "no change" when it is still the current one.
        access_token: The token Studio issued to this service, if it has a
            credential. Sent as a Bearer token.

    Returns:
        The request, or None when no Studio address is configured.
    """
    if not config.STUDIO_AUTH_URL:
        return None
    headers = {}
    if fingerprint:
        headers[FINGERPRINT_HEADER] = fingerprint
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    return StudioRequest(
        url=config.STUDIO_AUTH_URL.rstrip("/") + PROVIDER_SETTINGS_PATH,
        headers=headers,
    )


def studio_token() -> Optional[_StudioToken]:
    """Create the source of the token this service signs in to Studio with.

    The credential is the one the preview bots send their events with. Its
    secret is named, not read, so it is taken from the environment each time
    a token is requested and is not held here.

    Returns:
        The token source, or None when no Studio address or no secret is set
        at the time of the call.
    """
    secret_variable = config.STUDIO_EVENTS_CLIENT_SECRET_ENV_VAR
    if not config.STUDIO_AUTH_URL or not os.environ.get(secret_variable):
        return None
    return _StudioToken(
        config.STUDIO_PREVIEW_CLIENT_ID,
        "${" + secret_variable + "}",
        config.STUDIO_AUTH_URL.rstrip("/") + _STUDIO_TOKEN_PATH,
    )


class _RoundFailure(Exception):
    """One round of the pull did not go through.

    `problem` names what went wrong and `details` adds to it. Neither ever
    holds a value of a setting or a message of another error.
    """

    def __init__(self, problem: str, **details: Any) -> None:
        super().__init__(problem)
        self.problem = problem
        self.details = details


class _BotsStillRunning(Dict[str, BotSession]):
    """Some of the running bots, looked up in the live mapping.

    The restart asks this mapping whether a bot is still the one deployed
    before it moves it to a new process. A plain copy would keep answering
    yes for a bot that was removed or redeployed while the restart waited,
    and the new process would then run with no session pointing at it.
    """

    def __init__(
        self, bots: Dict[str, BotSession], running_bots: Dict[str, BotSession]
    ) -> None:
        super().__init__(bots)
        self._running_bots = running_bots

    def get(self, deployment_id: str, default: Any = None) -> Any:
        """Return the bot if the live mapping still holds this very session."""
        bot = super().get(deployment_id)
        if bot is not None and self._running_bots.get(deployment_id) is bot:
            return bot
        return default


class ProviderSettingsPuller:
    """Pull the provider settings from Studio and apply what changed."""

    def __init__(self, running_bots: Dict[str, BotSession]) -> None:
        """Create a puller that restarts `running_bots` after a change.

        Args:
            running_bots: The live mapping of deployment IDs to bot sessions.
        """
        self._running_bots = running_bots
        self._http: Optional[aiohttp.ClientSession] = None
        self._task: Optional[asyncio.Task] = None
        self._token: Optional[_StudioToken] = None
        # Studio is not asked for a token before this time. Set when it
        # issues none, so the request is not repeated every round. Until
        # then the rounds fail with the problem the last request had.
        self._next_token_request_at = 0.0
        self._token_problem = ""
        self._token_attempts = 0
        # What the previous round failed with. A problem is logged when it
        # appears, changes or goes away, not on every round.
        self._problem: Optional[Tuple[str, Dict[str, Any]]] = None
        # Fingerprint of the set the bots were last asked to move to.
        self._bots_fingerprint: Optional[str] = None
        # Bots that still run with an older set, by deployment id, each with
        # the process it had when the set was applied. A restart moves the
        # session to another process, a redeploy puts another session in its
        # place: either way the bot then holds the applied set.
        self._lagging_bots: Dict[str, Tuple[BotSession, subprocess.Popen]] = {}
        self._restart_attempts = 0
        self._next_restart_at = 0.0

    async def start(self) -> None:
        """Pull once and wait for the result, then keep pulling in the background.

        Call before anything is started from the process environment, such
        as the warm processes, so nothing starts with older values. Returns
        normally when Studio does not answer: the service then runs with the
        values it started with.
        """
        if studio_request(None) is None:
            structlogger.info(
                "provider_settings_pull.disabled",
                event_info="No Studio address is set, provider settings "
                "stay as the service started with them.",
            )
            return
        self._http = aiohttp.ClientSession(timeout=PULL_TIMEOUT)
        self._token = studio_token()
        if self._token is None:
            structlogger.info(
                "provider_settings_pull.no_credential",
                event_info="No secret for the Studio credential is set, "
                "provider settings are asked for without a token.",
                secret_variable=config.STUDIO_EVENTS_CLIENT_SECRET_ENV_VAR,
            )
        failure = await self._pull_and_apply()
        # No bot runs yet, so none holds older values and none is restarted.
        self._bots_fingerprint = applied_fingerprint()
        self._log_change_of(failure)
        self._task = asyncio.create_task(self._pull_forever())

    async def stop(self) -> None:
        """Stop pulling and close the connection to Studio.

        A restart of the bots that is under way is abandoned: a bot whose
        new process was not taken over yet stays on its old one.
        """
        task, self._task = self._task, None
        http, self._http = self._http, None
        try:
            if task is not None:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    current_task = asyncio.current_task()
                    if current_task is not None and current_task.cancelling():
                        # This call was cancelled, not only the pulling.
                        raise
        finally:
            # Also when this call is itself cancelled while it waits.
            if http is not None:
                await http.close()

    async def _pull_forever(self) -> None:
        """Pull on every interval until cancelled.

        A round runs to its end before the next one is timed, so a restart
        of the bots that takes longer than the interval is never cut short
        and never overlaps the next one.
        """
        while True:
            await asyncio.sleep(PULL_INTERVAL_SECONDS)
            await self._pull_once()

    async def _pull_once(self) -> None:
        """Run one round: pull, apply a changed set and restart the bots.

        Never raises, so one failed round does not end the pulling. The
        bots are looked at even when the pull failed, to retry a restart
        that an earlier round did not finish.
        """
        failure = await self._pull_and_apply()
        try:
            await self._restart_lagging_bots()
        except _RoundFailure as bots_left_behind:
            failure = failure or bots_left_behind
        except Exception as error:
            failure = failure or _RoundFailure(
                "bot_restart_failed", error_type=type(error).__name__
            )
        self._log_change_of(failure)

    async def _pull_and_apply(self) -> Optional[_RoundFailure]:
        """Pull the set and apply it when it changed.

        Returns:
            What went wrong, or None. Nothing is raised and nothing is
            applied on a failure.
        """
        try:
            pulled = await self._pull()
        except _RoundFailure as failure:
            return failure
        except Exception as error:
            return _RoundFailure("pull_failed", error_type=type(error).__name__)
        if pulled is None:
            return None
        try:
            # No await between the answer and this call: it runs on the
            # event loop, like the code that reads the settings.
            apply_provider_settings(pulled.fingerprint, pulled.settings)
        except Exception as error:
            return _RoundFailure("apply_failed", error_type=type(error).__name__)
        return None

    async def _pull(self) -> Optional[PulledProviderSettings]:
        """Ask Studio for the provider settings.

        Returns:
            The current set, or None when Studio says the set this service
            holds is still the current one.

        Raises:
            _RoundFailure: If Studio issues no token, cannot be reached,
                answers with another status (404 from a Studio that has no
                such route yet), or sends a body that is not a valid set.
        """
        if self._http is None:
            return None
        access_token = await self._access_token(self._http)
        request = studio_request(applied_fingerprint(), access_token)
        if request is None:
            return None
        try:
            # A redirect is not followed: the call and its token go to the
            # configured address only.
            async with self._http.get(
                request.url, headers=request.headers, allow_redirects=False
            ) as response:
                if (
                    response.status == HTTPStatus.UNAUTHORIZED
                    and self._token is not None
                    and access_token is not None
                ):
                    # The next round asks for a new token. This one is not
                    # repeated, so a Studio that refuses every token is
                    # called once per round.
                    self._token.discard(access_token)
                if response.status == HTTPStatus.NO_CONTENT:
                    return None
                if response.status != HTTPStatus.OK:
                    raise _RoundFailure("unexpected_status", status=response.status)
                body = await response.read()
        except (aiohttp.ClientError, asyncio.TimeoutError) as error:
            raise _RoundFailure(
                "studio_unreachable", error_type=type(error).__name__
            ) from None
        try:
            return PulledProviderSettings.model_validate_json(body)
        except ValidationError as error:
            raise _RoundFailure(
                "invalid_response", **_safe_validation_details(error)
            ) from None

    async def _access_token(self, http: aiohttp.ClientSession) -> Optional[str]:
        """Get the token to send to Studio, a cached one while it is valid.

        Returns:
            The token, or None when the service has no credential.

        Raises:
            _RoundFailure: If Studio issues no token. The token source logs
                the reason. Studio is then not asked again for a while:
                the cooldown of the token source after a refused credential,
                a pause that doubles up to that cooldown otherwise.
        """
        if self._token is None:
            return None
        loop = asyncio.get_running_loop()
        if loop.time() < self._next_token_request_at:
            raise _RoundFailure(self._token_problem)
        try:
            access_token = await self._token.bearer(http)
        except PermanentDeliveryError:
            self._token_problem = "token_refused"
            pause = _TOKEN_REFUSAL_COOLDOWN_IN_SECONDS
        except TransientDeliveryError:
            self._token_problem = "token_unavailable"
            pause = min(
                TOKEN_RETRY_PAUSE_SECONDS
                * 2 ** min(self._token_attempts, _MAX_PAUSE_DOUBLINGS),
                _TOKEN_REFUSAL_COOLDOWN_IN_SECONDS,
            )
            self._token_attempts += 1
        except aiohttp.ClientError as error:
            raise _RoundFailure(
                "studio_unreachable", call="token", error_type=type(error).__name__
            ) from None
        else:
            self._token_attempts = 0
            return access_token
        # Timed from the answer, so the pause never ends before the cooldown
        # of the token source does.
        self._next_token_request_at = loop.time() + pause
        raise _RoundFailure(self._token_problem)

    async def _restart_lagging_bots(self) -> None:
        """Restart the bots that still run with an older set than the applied one.

        When a new set was applied, that is every bot alive at that moment.
        A bot that moved to a new process is not restarted again. The ones
        that did not, because their restart failed or the whole call raised,
        are tried again after a pause that doubles with every attempt.

        Raises:
            _RoundFailure: If bots are left on an older set after this round.
        """
        fingerprint = applied_fingerprint()
        if fingerprint != self._bots_fingerprint:
            self._bots_fingerprint = fingerprint
            self._lagging_bots = {
                bot.deployment_id: (bot, bot.process)
                for bot in self._running_bots.values()
                if bot.is_status_indicating_alive()
            }
            self._restart_attempts = 0
            self._next_restart_at = 0.0
        self._forget_bots_no_longer_lagging()
        now = asyncio.get_running_loop().time()
        if self._lagging_bots and now >= self._next_restart_at:
            await self._restart_once()
        if self._lagging_bots:
            raise _RoundFailure("bots_on_older_settings", bots=len(self._lagging_bots))

    async def _restart_once(self) -> None:
        """Make one attempt to restart the lagging bots and time the next one."""
        lagging_bots = _BotsStillRunning(
            {
                deployment_id: bot
                for deployment_id, (bot, _) in self._lagging_bots.items()
            },
            self._running_bots,
        )
        try:
            outcomes = await restart_running_bots(lagging_bots)
            structlogger.info(
                "provider_settings_pull.bots_restarted",
                **Counter(outcome.value for outcome in outcomes.values()),
            )
        except Exception as error:
            # Bots restarted before the error have moved and are not lagging.
            structlogger.warning(
                "provider_settings_pull.bot_restart_raised",
                error_type=type(error).__name__,
            )
        finally:
            self._forget_bots_no_longer_lagging()
            # The exponent is bounded: after enough attempts the power would
            # no longer fit a float and raise.
            pause = min(
                RESTART_RETRY_PAUSE_SECONDS
                * 2 ** min(self._restart_attempts, _MAX_PAUSE_DOUBLINGS),
                MAX_RESTART_RETRY_PAUSE_SECONDS,
            )
            self._restart_attempts += 1
            self._next_restart_at = asyncio.get_running_loop().time() + pause

    def _forget_bots_no_longer_lagging(self) -> None:
        """Keep only the bots that still run on the process they had."""
        self._lagging_bots = {
            deployment_id: (bot, process)
            for deployment_id, (bot, process) in self._lagging_bots.items()
            if self._running_bots.get(deployment_id) is bot
            and bot.process is process
            and bot.is_status_indicating_alive()
        }

    def _log_change_of(self, failure: Optional[_RoundFailure]) -> None:
        """Log a failure when it differs from the one of the previous round."""
        problem = (failure.problem, failure.details) if failure is not None else None
        if problem == self._problem:
            return
        self._problem = problem
        if failure is None:
            structlogger.info("provider_settings_pull.recovered")
        else:
            structlogger.warning(
                "provider_settings_pull.failed",
                problem=failure.problem,
                **failure.details,
            )


def _safe_validation_details(error: ValidationError) -> Dict[str, Any]:
    """Describe a validation error without anything taken from the response.

    The error holds the rejected input, and its location can hold a value
    that was sent where a name belongs. Only the kinds of error, the fields
    of the answer they are in and the number of settings are passed on.
    """
    # `include_input=False` leaves the provider keys out of the list.
    errors = error.errors(include_input=False, include_url=False)
    locations = [item["loc"] for item in errors if item["loc"]]
    return {
        "error_types": sorted({item["type"] for item in errors}),
        "invalid_fields": sorted(
            {
                location[0]
                for location in locations
                if location[0] in PulledProviderSettings.model_fields
            }
        ),
        "invalid_setting_count": len(
            {location[1] for location in locations if len(location) > 1}
        ),
    }
