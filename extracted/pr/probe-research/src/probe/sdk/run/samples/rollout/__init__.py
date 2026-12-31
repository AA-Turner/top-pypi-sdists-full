"""rollout: one rollout's capture (`RolloutCapture`): its messages as sent, tool runs, and the files its own code
attaches with `attach_file` / `attach_text`, exported into the adapter's own generator part. DESIGN.md "Rollout
capture"."""

from .decoded import Decode, add_reply_usage, build_decoded_turns, make_decode
from .file_links import FILES_TO_LINK_FEATURE, gate_files_to_link
from .messages import REASONING_KEYS, build_turns, to_tool_call
from .rollout import ENVIRONMENT_EVENT, RolloutCapture, attach_file, attach_text, get_current_rollout
from .uploads import UPLOAD_QUEUE_TIMEOUT_S, UPLOAD_TIMEOUT_S, Attachment, get_file_kind

__all__ = [
    "ENVIRONMENT_EVENT",
    "FILES_TO_LINK_FEATURE",
    "REASONING_KEYS",
    "UPLOAD_QUEUE_TIMEOUT_S",
    "UPLOAD_TIMEOUT_S",
    "Attachment",
    "Decode",
    "RolloutCapture",
    "add_reply_usage",
    "attach_file",
    "attach_text",
    "build_decoded_turns",
    "gate_files_to_link",
    "build_turns",
    "get_current_rollout",
    "get_file_kind",
    "make_decode",
    "to_tool_call",
]
