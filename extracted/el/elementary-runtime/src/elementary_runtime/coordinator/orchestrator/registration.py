import logging

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.coordinator.orchestrator.lifecycle import StopSignal
from elementary_runtime.protocol.instances import RegisterInstanceRequest

logger = logging.getLogger(__name__)


async def register_until_accepted(
    api: CloudApi,
    request: RegisterInstanceRequest,
    *,
    stop: StopSignal,
    backoff: BackoffPolicy,
) -> bool:
    retry = backoff.create_backoff()
    while True:
        try:
            await api.register_instance(request)
        except ApiRequestError as error:
            if not error.retryable:
                raise
            logger.warning(
                "registration failed, retrying",
                extra={
                    "status_code": error.status_code,
                    "error_code": None if error.code is None else error.code.value,
                },
            )
            if await stop.sleep(retry.get_next_delay(error)):
                return False
            continue
        logger.info("registered with cloud")
        return True
