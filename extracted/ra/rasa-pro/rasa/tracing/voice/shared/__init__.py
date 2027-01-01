"""State and vocabulary shared by voice spans and voice metrics.

- :mod:`~rasa.tracing.voice.shared.semconv` — the voice names, re-exported
  from :mod:`rasa.tracing.shared.semconv`, where all names live.
- :mod:`~rasa.tracing.voice.shared.context` — per-call and per-turn
  observability state (audio totals, first-output timestamps) accumulated
  independently of which signals are enabled.
"""
