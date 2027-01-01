"""LLM-related exceptions."""

from mistralai.search.toolkit.errors import SearchToolkitException


class LLMException(SearchToolkitException):
    """
    Raised when an LLM operation fails.

    This exception wraps underlying provider and response validation errors that
    occur during chat completion or structured parsing.
    """

    pass
