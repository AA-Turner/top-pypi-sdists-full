"""Renders the vocabularies of an uploaded chat: the text its coding agent writes, and whether it uploads at all."""

from .transcript_switch import render_transcript_switch_stdlib
from .transcripts import render_harness_text_typescript

__all__ = ["render_harness_text_typescript", "render_transcript_switch_stdlib"]
