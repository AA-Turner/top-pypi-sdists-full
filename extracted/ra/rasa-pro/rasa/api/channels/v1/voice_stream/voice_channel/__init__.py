"""Base voice channel that the built-in voice stream channels extend.

Import from the public modules:

- ``input_channel``: ``VoiceInputChannel``, the input channel that runs a call.
- ``output_channel``: ``VoiceOutputChannel``, which streams agent audio to it.
- ``types``: actions, playback markers and ``VoiceMediaMode``, used when
  subclassing either channel.

Modules with a leading underscore are internal.
"""
