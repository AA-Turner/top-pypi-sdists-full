"""Redact inline data before a sample is journaled."""

from .scrub import scrub_arguments, scrub_content

__all__ = ["scrub_arguments", "scrub_content"]
