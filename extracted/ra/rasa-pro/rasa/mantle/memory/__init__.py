"""Engine memory — static schema types and the runtime memory manager.

``schema`` and ``field`` are the static, Pydantic declarations loaded from
``memory.yml``; ``manager`` is the turn-scoped runtime that performs typed,
schema-scoped reads and writes over tracker slots.
Shared helpers: ``validation_tools`` and ``correctable``.
"""
