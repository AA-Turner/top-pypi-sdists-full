"""Decorators and context managers for custom spans."""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any, TypeVar

from . import context, exporter, models
from .trace_lifecycle import OpenSpan

F = TypeVar("F", bound=Callable[..., Any])


def trace(
    name: str | None = None,
    span_type: models.SpanType = models.SpanType.MODULE,
    capture_inputs: bool = True,
    capture_outputs: bool = True,
    tags: dict[str, str] | None = None,
) -> Callable[[F], F]:
    """
    Decorator to create a traced span around a function.

    Args:
        name: Span name. Defaults to function name.
        span_type: Type of span for categorization.
        capture_inputs: Whether to capture function arguments.
        capture_outputs: Whether to capture return value.
        tags: Additional tags for the span.

    Example:
        >>> @cmpnd.trace(name="my_retrieval", span_type=SpanType.RETRIEVE)
        ... def retrieve_docs(query: str) -> list[str]:
        ...     return search(query)
    """

    def decorator(fn: F) -> F:
        span_name = name or fn.__name__

        if inspect.iscoroutinefunction(fn):

            @functools.wraps(fn)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                with start_span(span_name, span_type=span_type, tags=tags) as span:
                    if capture_inputs:
                        span.set_inputs(_extract_inputs(fn, args, kwargs))
                    try:
                        result = await fn(*args, **kwargs)
                        if capture_outputs:
                            span.set_outputs(result)
                        return result
                    except Exception as e:
                        span.set_error(e)
                        raise

            return async_wrapper  # pyright: ignore[reportReturnType]
        else:

            @functools.wraps(fn)
            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                with start_span(span_name, span_type=span_type, tags=tags) as span:
                    if capture_inputs:
                        span.set_inputs(_extract_inputs(fn, args, kwargs))
                    try:
                        result = fn(*args, **kwargs)
                        if capture_outputs:
                            span.set_outputs(result)
                        return result
                    except Exception as e:
                        span.set_error(e)
                        raise

            return sync_wrapper  # pyright: ignore[reportReturnType]

    return decorator


@contextmanager
def start_span(
    name: str,
    span_type: models.SpanType = models.SpanType.UNKNOWN,
    parent: OpenSpan | None = None,
    tags: dict[str, str] | None = None,
) -> Generator[OpenSpan, None, None]:
    """
    Context manager to create a span within the current trace.

    The span joins the trace open in the current context, or the trace of
    ``parent`` when one is given, so a thread that does not carry the caller's
    context can still add a span under a span the caller hands it. With no trace
    in context and no ``parent``, the enclosing span stands in for ``parent``, so
    spans nested inside such a span join its trace too. When there is no trace
    to join, the span is still yielded, but it is not exported, because serve
    would keep it as a one-span trace that never starts, and the SDK warns once.
    That happens when there is no trace in context and no ``parent`` or enclosing
    span, or when the ``parent`` itself joined no trace.

    Args:
        name: Name of the span.
        span_type: Type of span for categorization.
        parent: Parent span (defaults to current span in context). The span takes
            its trace.
        tags: Additional tags for the span.

    Example:
        >>> with cmpnd.start_span("embedding_lookup") as span:
        ...     span.set_attribute("model", "text-embedding-3-small")
        ...     embeddings = get_embeddings(texts)
        ...     span.set_outputs({"count": len(embeddings)})
    """
    # With no trace in context, the enclosing span gives the span its trace: on a
    # thread that does not carry the caller's context, a span nested in
    # ``start_span(parent=...)`` joins the trace its enclosing span joined.
    if parent is None and context.get_current_trace() is None:
        parent = context.get_current_span()
    span = context.create_child_span(name, span_type, parent=parent)
    traced = parent.in_started_trace if parent is not None else context.get_current_trace() is not None
    span.in_started_trace = traced
    if not traced:
        context.warn_untraced_once("cmpnd.start_span or @cmpnd.trace span")

    if tags:
        span.attributes.update(tags)

    context.push_span(span)

    try:
        yield span
    except Exception as e:
        span.set_error(e)
        raise
    finally:
        context.pop_span()
        closed = span.close()
        exp = exporter.get_exporter() if traced else None
        if exp:
            exp.export_span(closed)


def _extract_inputs(fn: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    """Extract function inputs as a dictionary."""
    try:
        sig = inspect.signature(fn)
        bound = sig.bind_partial(*args, **kwargs)
        bound.apply_defaults()
        # Remove 'self' if present
        arguments = dict(bound.arguments)
        arguments.pop("self", None)
        return arguments
    except Exception:
        # Fallback if signature inspection fails
        return {"args": args, "kwargs": kwargs}
