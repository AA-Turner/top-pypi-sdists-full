from __future__ import annotations

import functools
import inspect
import logging
from collections.abc import Callable, Generator, Iterator
from contextlib import contextmanager
from typing import Any, Concatenate, ParamSpec, Protocol, TypeVar, cast

from elementary_runtime.warehouses.exceptions import WarehouseError

logger = logging.getLogger(__name__)


class ErrorClassifier(Protocol):
    def _classify_error(self, error: Exception) -> Exception | None: ...


ClassifierT = TypeVar("ClassifierT", bound=ErrorClassifier)
ParamsT = ParamSpec("ParamsT")
ReturnT = TypeVar("ReturnT")


@contextmanager
def classification_context(
    classifier: ErrorClassifier, operation: str
) -> Generator[None, None, None]:
    try:
        yield
    except (WarehouseError, NotImplementedError):
        raise
    except Exception as error:
        logger.debug(
            "Warehouse call %s failed before classification", operation, exc_info=True
        )
        classified = classifier._classify_error(error)
        if classified is not None:
            raise classified from error
        raise


def classify_errors(
    func: Callable[Concatenate[ClassifierT, ParamsT], ReturnT],
) -> Callable[Concatenate[ClassifierT, ParamsT], ReturnT]:
    """
    Decorator that catches exceptions and re-raises them as classified warehouse errors.
    """
    if inspect.isgeneratorfunction(func):

        @functools.wraps(func)
        def generator_wrapper(
            classifier: ClassifierT, /, *args: ParamsT.args, **kwargs: ParamsT.kwargs
        ) -> ReturnT:
            def iterate() -> Iterator[Any]:
                with classification_context(classifier, func.__name__):
                    yield from cast(Iterator[Any], func(classifier, *args, **kwargs))

            return cast(ReturnT, iterate())

        return generator_wrapper

    @functools.wraps(func)
    def wrapper(
        classifier: ClassifierT, /, *args: ParamsT.args, **kwargs: ParamsT.kwargs
    ) -> ReturnT:
        with classification_context(classifier, func.__name__):
            return func(classifier, *args, **kwargs)

    return wrapper
