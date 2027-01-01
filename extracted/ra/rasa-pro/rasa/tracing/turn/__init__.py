"""Public API for channel-neutral turn observability.

Import this package under a single alias so call sites read as tracing calls:

    from rasa.tracing import turn as turn_tracing

    turn_tracing.record_turn_bot_message()

Every function is safe to call regardless of configuration: metric writes
are no-ops until instruments are registered, and the recording helpers are
no-ops outside an active turn.

Package layout:

- ``semconv``          — the ``rasa.turn.*`` metric names and attribute keys.
- ``attribute_values`` — the dimension vocabularies (attribute-value enums).
- ``instruments``      — declarative instrument specs, Views, and registration.
- ``record``           — the ``record_*_metric`` functions the turn lifecycle
  calls.
- ``context``          — the turn observability state, its ContextVar
  bindings, and the channel resolver hook.
"""

from rasa.tracing.turn import semconv
from rasa.tracing.turn.attribute_values import (
    TurnOutcome,
    TurnOutputModality,
    TurnTriggerType,
)
from rasa.tracing.turn.context import (
    SilenceAction,
    TurnInputAnchor,
    TurnObservabilityContext,
    bind_turn_input_anchor,
    bind_turn_observability_context,
    get_current_turn_input_anchor,
    get_current_turn_observability_context,
    record_turn_bot_message,
    record_turn_error,
    record_turn_first_llm_token,
    record_turn_interrupted,
    record_turn_interrupted_by,
    record_turn_silence_decision,
    set_active_turn_resolver,
)
from rasa.tracing.turn.instruments import (
    TURN_INSTRUMENT_SPECS,
    register_turn_metric_instruments,
    turn_metric_views,
)
from rasa.tracing.turn.record import (
    record_turn_duration_metric,
    record_turn_time_to_first_output_metric,
)

__all__ = [
    "TURN_INSTRUMENT_SPECS",
    "SilenceAction",
    "TurnInputAnchor",
    "TurnObservabilityContext",
    "TurnOutcome",
    "TurnOutputModality",
    "TurnTriggerType",
    "bind_turn_input_anchor",
    "bind_turn_observability_context",
    "get_current_turn_input_anchor",
    "get_current_turn_observability_context",
    "record_turn_bot_message",
    "record_turn_duration_metric",
    "record_turn_error",
    "record_turn_first_llm_token",
    "record_turn_interrupted",
    "record_turn_interrupted_by",
    "record_turn_silence_decision",
    "record_turn_time_to_first_output_metric",
    "register_turn_metric_instruments",
    "semconv",
    "set_active_turn_resolver",
    "turn_metric_views",
]
