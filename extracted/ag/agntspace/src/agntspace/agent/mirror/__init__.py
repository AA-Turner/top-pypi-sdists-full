"""Unified conversation mirror — deliver the owner's agent conversation
across every surface (web chat + messaging integrations).

Phase 1 (2026-07-06): the ``channel-<name>-<chat_id>`` thread is already
a shared conversation the web UI can open and type in. This package
provides the owner-scope gate + surface parsing so the web-chat handler
can deliver a web-composed turn OUT to the originating channel (the
direction that was entirely missing). Cross-thread copy/fan-out
machinery (distinct web-main-chat <-> channel threads) lands in Phase 3.
"""
