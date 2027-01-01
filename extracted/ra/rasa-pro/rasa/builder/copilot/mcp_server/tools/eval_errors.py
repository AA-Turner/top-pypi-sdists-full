"""Shared exceptions for the eval suite."""

from rasa.builder.runtime.errors import RuntimeAuthError
from rasa.shared.exceptions import RasaException


class EvalScenarioError(RasaException):
    """Raised when a scenario YAML is missing or incorrectly formatted."""


# The eval code raises and catches this name, and the runtime client raises
# RuntimeAuthError. One class keeps both caught by the same except clauses: a
# rejected credential stops the whole batch instead of failing every run.
RasaServerAuthError = RuntimeAuthError
