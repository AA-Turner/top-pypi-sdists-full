"""Ids of the bundled builtin skills.

Kept free of imports from the rest of ``rasa.mantle`` so low-level modules (for
example :mod:`rasa.mantle.skills.engine_managed`) can use them without a cycle.
"""

BUILTIN_BUTTON_SKIPPED = "builtin_button_skipped"
BUILTIN_COMPLETED = "builtin_completed"
BUILTIN_CONTINUE_INTERRUPTED = "builtin_continue_interrupted"
BUILTIN_CUSTOMER_SATISFACTION = "builtin_customer_satisfaction"
BUILTIN_INTERNAL_ERROR = "builtin_internal_error"
BUILTIN_SESSION_START = "builtin_session_start"
BUILTIN_SILENCE_TIMEOUT = "builtin_silence_timeout"
BUILTIN_UNSUPPORTED_REQUEST_HANDLER = "builtin_unsupported_request_handler"
