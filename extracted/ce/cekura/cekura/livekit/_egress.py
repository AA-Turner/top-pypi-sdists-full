"""
LiveKit egress recording management for Cekura observability.
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("cekura")

EGRESS_CREDENTIALS_ENDPOINT = "/observability/v1/livekit/egress-credentials"
EGRESS_START_TIMEOUT_SECONDS = 3.0
EGRESS_STOP_TIMEOUT_SECONDS = 2.0
EGRESS_CLIENT_CLOSE_TIMEOUT_SECONDS = 0.5


class EgressCredentials:
    """Container for egress credentials."""

    def __init__(
        self,
        livekit_url: str,
        livekit_api_key: str,
        livekit_api_secret: str,
        access_key: str,
        secret_key: str,
        session_token: str,
        bucket: str,
        region: str,
        key: str
    ):
        self.livekit_url = livekit_url
        self.livekit_api_key = livekit_api_key
        self.livekit_api_secret = livekit_api_secret
        self.access_key = access_key
        self.secret_key = secret_key
        self.session_token = session_token
        self.bucket = bucket
        self.region = region
        self.key = key


@dataclass
class EgressResult:
    """Result of starting an egress recording."""
    success: bool
    egress_id: Optional[str] = None
    s3_key: Optional[str] = None
    credentials: Optional[EgressCredentials] = None
    credentials_duration_ms: Optional[float] = None
    livekit_duration_ms: Optional[float] = None
    setup_duration_ms: Optional[float] = None


class EgressManager:
    """Manages LiveKit egress recording lifecycle."""

    def __init__(self, api_client, agent_id: int):
        """
        Args:
            api_client: CekuraApiClient instance
            agent_id: Cekura agent ID
        """
        self._api = api_client
        self.agent_id = agent_id
        self._cleanup_tasks = set()

    def _schedule_start_cleanup(self, task) -> None:
        async def cleanup():
            task.cancel()
            try:
                await asyncio.wait_for(
                    asyncio.gather(task, return_exceptions=True),
                    timeout=EGRESS_CLIENT_CLOSE_TIMEOUT_SECONDS,
                )
            except Exception:
                pass
        cleanup_task = asyncio.create_task(cleanup())
        self._cleanup_tasks.add(cleanup_task)
        cleanup_task.add_done_callback(self._cleanup_tasks.discard)

    async def fetch_credentials(self) -> Optional[EgressCredentials]:
        """
        Fetch and validate egress credentials from Cekura API.

        Returns:
            EgressCredentials object if successful and valid, None otherwise
        """
        endpoint = f"{EGRESS_CREDENTIALS_ENDPOINT}?agent_id={self.agent_id}"
        result = await self._api.make_request(
            'GET',
            endpoint,
            timeout=EGRESS_START_TIMEOUT_SECONDS,
            max_retries=0,
        )

        if not result.get('success'):
            logger.error(f"Failed to fetch egress credentials: {result.get('error')}")
            return None

        data = result.get('data', {})

        required_fields = [
            'livekit_url', 'livekit_api_key', 'livekit_api_secret',
            'access_key', 'secret_key', 'session_token',
            'bucket', 'region', 'key'
        ]

        missing_fields = [field for field in required_fields if not data.get(field)]
        if missing_fields:
            logger.error(f"Missing required credentials: {', '.join(missing_fields)}")
            return None

        try:
            credentials = EgressCredentials(
                livekit_url=data['livekit_url'],
                livekit_api_key=data['livekit_api_key'],
                livekit_api_secret=data['livekit_api_secret'],
                access_key=data['access_key'],
                secret_key=data['secret_key'],
                session_token=data['session_token'],
                bucket=data['bucket'],
                region=data['region'],
                key=data['key']
            )
            logger.debug("Successfully fetched and validated egress credentials from Cekura")
            return credentials
        except Exception as e:
            logger.error(f"Failed to create credentials object: {e}")
            return None

    async def start(
        self,
        session_id: str,
        ctx,
        on_started=None,
        timeout: float = EGRESS_START_TIMEOUT_SECONDS,
    ) -> EgressResult:
        """Start egress within a hard deadline and contain provider failures."""
        started_result = None

        def capture(result: EgressResult) -> None:
            nonlocal started_result
            started_result = result
            if on_started is not None:
                try:
                    on_started(result)
                except Exception as e:
                    logger.debug("Egress start callback failed: %s", e)

        task = asyncio.create_task(self._start(session_id, ctx, capture))
        try:
            return await asyncio.wait_for(asyncio.shield(task), timeout=timeout)
        except asyncio.TimeoutError:
            logger.error(
                "Timed out starting egress for session %s after %.1fs",
                session_id,
                timeout,
            )
            # If StartEgress already succeeded, return its identity immediately;
            # the caller now owns the normal stop lifecycle. Only client cleanup
            # continues in the background.
            self._schedule_start_cleanup(task)
            return started_result or EgressResult(success=False)
        except asyncio.CancelledError:
            task.cancel()
            try:
                await asyncio.wait_for(
                    asyncio.gather(task, return_exceptions=True),
                    timeout=EGRESS_CLIENT_CLOSE_TIMEOUT_SECONDS,
                )
            except Exception:
                pass
            if started_result and started_result.success:
                await self._bounded_best_effort_stop(session_id, started_result)
            raise
        except Exception as e:
            logger.error("Unexpected egress startup failure for session %s: %s", session_id, e)
            if started_result and started_result.success:
                await self._bounded_best_effort_stop(session_id, started_result)
            return started_result or EgressResult(success=False)

    async def _bounded_best_effort_stop(
        self,
        session_id: str,
        result: EgressResult,
    ) -> None:
        try:
            await asyncio.wait_for(
                asyncio.shield(
                    self.stop(session_id, result.egress_id, result.credentials)
                ),
                timeout=EGRESS_STOP_TIMEOUT_SECONDS + EGRESS_CLIENT_CLOSE_TIMEOUT_SECONDS,
            )
        except BaseException as e:
            logger.debug("Best-effort egress cleanup failed for %s: %s", session_id, e)

    async def _start(self, session_id: str, ctx, on_started) -> EgressResult:
        """
        Start dual channel audio egress recording to S3 for a session.

        Args:
            session_id: Session ID
            ctx: LiveKit JobContext to get room information

        Returns:
            EgressResult with success status and egress details
        """
        try:
            from livekit import api
        except ImportError:
            logger.error("livekit-api not installed, cannot start egress")
            return EgressResult(success=False)

        room_name = None
        if hasattr(ctx, 'room') and ctx.room:
            try:
                room_name = ctx.room.name
            except Exception:
                pass

        if not room_name:
            logger.warning(f"Cannot start egress: room name not available for session {session_id}")
            return EgressResult(success=False)

        setup_started_at = time.perf_counter()
        credentials_started_at = time.perf_counter()
        try:
            credentials = await self.fetch_credentials()
        finally:
            credentials_duration_ms = (
                time.perf_counter() - credentials_started_at
            ) * 1000
            logger.debug(
                "Cekura egress credentials request finished in %.1f ms for "
                "session %s, room %s",
                credentials_duration_ms,
                session_id,
                room_name,
            )

        if not credentials:
            return EgressResult(
                success=False,
                credentials_duration_ms=credentials_duration_ms,
                setup_duration_ms=(time.perf_counter() - setup_started_at) * 1000,
            )

        lkapi = None
        livekit_duration_ms = None
        try:
            lkapi = api.LiveKitAPI(
                url=credentials.livekit_url,
                api_key=credentials.livekit_api_key,
                api_secret=credentials.livekit_api_secret,
            )

            request = api.RoomCompositeEgressRequest(
                room_name=room_name,
                audio_only=True,
                audio_mixing=api.AudioMixing.DUAL_CHANNEL_AGENT,
                file_outputs=[
                    api.EncodedFileOutput(
                        filepath=credentials.key,
                        s3=api.S3Upload(
                            access_key=credentials.access_key,
                            secret=credentials.secret_key,
                            session_token=credentials.session_token,
                            bucket=credentials.bucket,
                            region=credentials.region,
                            endpoint=f"https://s3.{credentials.region}.amazonaws.com",
                        ),
                    )
                ],
            )

            livekit_started_at = time.perf_counter()
            try:
                info = await lkapi.egress.start_room_composite_egress(request)
            finally:
                livekit_duration_ms = (
                    time.perf_counter() - livekit_started_at
                ) * 1000

            setup_duration_ms = (time.perf_counter() - setup_started_at) * 1000
            logger.debug(
                "LiveKit egress setup completed in %.1f ms for session %s, "
                "room %s (credentials=%.1f ms, start_egress=%.1f ms)",
                setup_duration_ms,
                session_id,
                room_name,
                credentials_duration_ms,
                livekit_duration_ms,
            )
            logger.info(
                "Dual channel egress started: %s for session %s, room %s, "
                "S3 key: %s (LiveKit egress API: %.1f ms)",
                info.egress_id,
                session_id,
                room_name,
                credentials.key,
                livekit_duration_ms,
            )
            result = EgressResult(
                success=True,
                egress_id=info.egress_id,
                s3_key=credentials.key,
                credentials=credentials,
                credentials_duration_ms=credentials_duration_ms,
                livekit_duration_ms=livekit_duration_ms,
                setup_duration_ms=setup_duration_ms,
            )
            on_started(result)
            return result

        except Exception as e:
            logger.error(f"Failed to start egress for session {session_id}: {e}")
            return EgressResult(
                success=False,
                credentials_duration_ms=credentials_duration_ms,
                livekit_duration_ms=livekit_duration_ms,
                setup_duration_ms=(time.perf_counter() - setup_started_at) * 1000,
            )
        finally:
            if lkapi:
                try:
                    await asyncio.wait_for(
                        lkapi.aclose(),
                        timeout=EGRESS_CLIENT_CLOSE_TIMEOUT_SECONDS,
                    )
                except asyncio.TimeoutError:
                    logger.debug("Timed out closing LiveKit egress client")
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    logger.debug("Failed to close LiveKit egress client: %s", e)

    async def stop(self, session_id: str, egress_id: str, credentials: EgressCredentials) -> None:
        """
        Stop egress recording for a session.

        Args:
            session_id: Session ID
            egress_id: Egress ID to stop
            credentials: EgressCredentials used to start this egress
        """
        try:
            from livekit import api
        except ImportError:
            logger.error("livekit-api not installed, cannot stop egress")
            return

        lkapi = None
        try:
            lkapi = api.LiveKitAPI(
                url=credentials.livekit_url,
                api_key=credentials.livekit_api_key,
                api_secret=credentials.livekit_api_secret,
            )

            request = api.StopEgressRequest(egress_id=egress_id)
            await asyncio.wait_for(
                lkapi.egress.stop_egress(request),
                timeout=EGRESS_STOP_TIMEOUT_SECONDS,
            )
            logger.info(f"Egress stopped: {egress_id} for session {session_id}")

        except Exception as e:
            logger.error(f"Failed to stop egress {egress_id} for session {session_id}: {e}")
        finally:
            if lkapi:
                try:
                    await asyncio.wait_for(
                        lkapi.aclose(),
                        timeout=EGRESS_CLIENT_CLOSE_TIMEOUT_SECONDS,
                    )
                except BaseException as e:
                    logger.debug("Failed to close LiveKit egress client: %s", e)
