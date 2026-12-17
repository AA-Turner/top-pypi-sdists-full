# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
import time
from functools import cached_property, lru_cache

import contrast
import contrast_rewriter
from contrast.agent import agent_state, request_state
from contrast.agent import scope as scope_
from contrast.agent.asgi import (
    ASGIRequest,
    ASGIResponse,
    track_scope_sources,
)
from contrast.agent.assess.rules.response.analyze import ResponseAnalyzer
from contrast.agent.context import ContrastContext
from contrast.agent.framework import UNKNOWN_FRAMEWORK
from contrast.agent.middlewares.base_middleware import (
    BaseMiddleware,
)
from contrast.agent.policy.trigger_node import TriggerNode
from contrast.utils.assess.duck_utils import safe_getattr_list
from contrast.utils.decorators import fail_loudly
from contrast.utils.safe_import import safe_import_list
from contrast_vendor import structlog as logging

logger = logging.getLogger("contrast")

DEFAULT_ASGI_NAME = "asgi_app"


@lru_cache(maxsize=1)
def _get_quart_types():
    return tuple(safe_import_list("quart.Quart"))


class ASGIMiddleware(BaseMiddleware):
    @scope_.contrast_scope()
    def __init__(
        self,
        app,
        app_name=None,
        original_app=None,
        *,
        framework_name: str = UNKNOWN_FRAMEWORK.name,
    ):
        """
        Contrast middleware - ASGI 3.0

        The `app` argument here must be named "app" exactly to support FastAPI's
        middleware system, which uses the kwarg when calling this method.

        We need to keep the `original_app` kwarg for now to prevent a breaking API
        change.
        """
        del original_app

        # TODO: PYT-2852 Revisit application name detection
        self.app_name = (
            app_name
            if app_name is not None
            else safe_getattr_list(
                app,
                [
                    "__name__",
                    "name",
                    "title",
                ],
                DEFAULT_ASGI_NAME,
            )
        )
        self.framework_name = framework_name
        agent_state.set_detected_framework(self.framework_name)

        super().__init__()

        if not agent_state.in_automatic_middleware() and isinstance(
            app, _get_quart_types()
        ):
            # we need this to prevent a breaking API change when wrapping Quart apps
            app = app.asgi_app

        self.asgi_app = app

    async def __call__(self, scope, receive, send) -> None:
        start_time = time.perf_counter()

        with scope_.contrast_scope():
            if request_state.get_request_id() is not None:
                # This can happen if a single app is wrapped by multiple instances of
                # the middleware (usually caused by automatic instrumentation)
                logger.debug("Detected preexisting request_id - passing through")
                with scope_.pop_contrast_scope():
                    await self.asgi_app(scope, receive, send)
                return

            contrast_rewriter.stop_profiler("start_asgi_middleware_call")

            request_path = scope.get("path", "")
            request_method = scope.get("method", "")

            if scope.get("type") != "http":
                logger.debug("Detected non-http request - cannot analyze", scope=scope)
                await self.call_without_agent_async(scope, receive, send)
                return

            with self.context_stack(request_method, request_path) as context_stack:
                request = ASGIRequest(scope, receive)
                environ = await request.to_wsgi_environ()

                context, web_context = self.should_analyze_request(
                    environ, start_time=start_time
                )
                if context is not None:
                    self.enter_agent_call_contexts(context_stack, context, web_context)
                    await self.call_with_agent(context, web_context, request, send)
                    return

                await self.call_without_agent_async(
                    scope, request.contrast__receive, send
                )

    async def call_with_agent(
        self, context: ContrastContext, web_context, request, send
    ) -> None:
        track_scope_sources(context, request.scope)

        try:
            self.prefilter(context)

            response = ASGIResponse(
                send,
                analyzer_factory=(
                    self._create_response_analyzer if context.assess_enabled else None
                ),
            )
            with scope_.pop_contrast_scope():
                try:
                    await self.asgi_app(
                        request.scope,
                        request.contrast__receive,
                        response.contrast__send,
                    )
                    # The body has already been sent and analyzed chunk by chunk, so
                    # unlike other middlewares there is nothing to extract here.
                    web_context.response = response
                except Exception as exc:
                    web_context.response_exception = exc
                    raise

            self.postfilter(context, web_context)
            self.check_for_blocked(context)
        finally:
            if context.assess_enabled:
                contrast.STRING_TRACKER.ageoff()

    def _create_response_analyzer(self, status_code, headers) -> ResponseAnalyzer:
        return ResponseAnalyzer(status_code, headers, trigger_node=self.trigger_node)

    @fail_loudly("Unable to do assess response analysis")
    def response_analysis(self, context, web_context) -> None:
        """
        Body chunks were analyzed as the application sent them. All that remains is to
        evaluate the response rules against what was collected.
        """
        logger.debug("ASSESS: Running response analysis")

        analyzer = web_context.response.analyzer
        if analyzer is not None:
            analyzer.finish(context)

    async def call_without_agent_async(self, scope, receive, send) -> None:
        await self.asgi_app(scope, receive, send)

    @cached_property
    def trigger_node(self):
        """
        trigger node used by reflected xss postfilter rule
        """
        method_name = self.app_name

        module, class_name, args, instance_method = self._process_trigger_handler(
            self.asgi_app
        )

        return (
            TriggerNode(module, class_name, instance_method, method_name, "RETURN"),
            args,
        )

    @cached_property
    def name(self):
        return "asgi"
