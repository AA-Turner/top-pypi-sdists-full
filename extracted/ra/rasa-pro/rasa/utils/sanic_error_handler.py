from sanic import Sanic, response
from sanic.exceptions import ServerError
from sanic.handlers import ErrorHandler
from sanic.request import Request
from sanic.response import HTTPResponse

from rasa.exceptions import TrackerStoreUnavailable

TRACKER_STORE_UNAVAILABLE_STATUS = 503


# TODO: remove custom handler when upgrading to sanic >= 24
#       the underlying issue https://github.com/sanic-org/sanic/issues/2572
#       has been fixed in sanic 24
class IgnoreWSServerErrorHandler(ErrorHandler):
    @staticmethod
    def log(request: Request, exception: Exception) -> None:
        try:
            if (
                request.url.startswith("ws")
                and isinstance(exception, ServerError)
                and exception.args
                and (
                    exception.args[0]
                    == "Invalid response type None (need HTTPResponse)"
                )
            ):
                # in case we are in a websocket connection, we don't want to log the
                # the error, as this is a bug in sanic
                return
        except Exception:
            pass
        ErrorHandler.log(request, exception)


def register_custom_sanic_error_handler(app: Sanic) -> None:
    app.error_handler = IgnoreWSServerErrorHandler()
    register_tracker_store_unavailable_handler(app)


def register_tracker_store_unavailable_handler(app: Sanic) -> None:
    """Answer ``TrackerStoreUnavailable`` with 503 and a stable error code.

    This answers a request that reads or writes a conversation outside a turn,
    such as the tracker routes of the HTTP API. A message sent through a
    channel does not get here: ``Agent.handle_message`` answers the outage.
    """

    @app.exception(TrackerStoreUnavailable)
    async def handle_tracker_store_unavailable(
        request: Request, exception: TrackerStoreUnavailable
    ) -> HTTPResponse:
        return response.json(
            {"error": TrackerStoreUnavailable.error_code},
            status=TRACKER_STORE_UNAVAILABLE_STATUS,
        )
