"""GenAI semantic convention helpers for spans."""

import functools
from contextlib import contextmanager
from typing import Any, Callable, Iterator, TypeVar

from opentelemetry import trace
from opentelemetry.trace import Span

F = TypeVar("F", bound=Callable[..., Any])

tracer = trace.get_tracer(__name__)


@contextmanager
def create_span(name: str) -> Iterator[Span]:
    """Create a span with GenAI operation name convention.

    Args:
        name: The operation name, will be set as gen_ai.operation.name

    Yields:
        The active span
    """

    with tracer.start_as_current_span(name) as span:
        span.set_attribute("gen_ai.system.name", "mistral-search-toolkit")
        span.set_attribute("gen_ai.operation.name", name)
        yield span


def traced_pipeline_method(operation_name: str) -> Callable[[F], F]:
    """Decorator for Pipeline methods that creates a span for tracing.

    Args:
        operation_name: The operation name for the span.

    Returns:
        A decorator that wraps the function with span tracing.
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            with create_span(operation_name):
                return await func(*args, **kwargs)

        return async_wrapper  # type: ignore[return-value]

    return decorator
