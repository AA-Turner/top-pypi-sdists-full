"""What a drain keeps from a server's answer in the journal, for the training process to warn from."""

from __future__ import annotations

from .answer_records import load_records, to_answer, update_records

__all__ = ["load_records", "to_answer", "update_records"]
