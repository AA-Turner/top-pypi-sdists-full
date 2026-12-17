"""Harness Core binding and Step Protocol namespace.

- `HarnessSession`: create, advance, inspect, checkpoint, and restore Core.
- `checkpoint_requires_newer_reader`: the `checkpoint_version` of a saved checkpoint that a newer
  build saved, in a version `HarnessSession.restore` does not read; `None` for any other.
- `saved_versions_of_bytes`, `saved_versions_in`: the versions of a saved Runtime State, read in
  bounded memory in any field order: a status (0 neither newer, 1 `state_version` newer, 2 the
  checkpoint newer, 3 a document it cannot decide on) and a version.
- `hook_tool_catalog`: derive hook-visible tools from a resolved Core config.
- `direct_tool_key`: the tool a top-level model call reaches, by its model-facing name.
- `process_tools_timeout_advice`, `process_tools_shell_guidance`: what the model is told
  about long-running work where the process tools are available.
- `validate_permission_pattern`: check one permission rule pattern with Core's glob syntax and,
  for an argument pattern, that it uses one JSON separator spelling.
- `unmatched_permission_tool_patterns`: find the `tools` patterns of a permission policy that
  name a namespace of a tool catalog but match none of its tools.
- `permission_tool_pattern_namespace`: the namespace that a `tools` pattern names, as
  `unmatched_permission_tool_patterns` reads it, or `None` when the pattern names no one namespace.
- `provided_tool_permission_decision`: the decision of a permission policy for one call of a
  provided tool, as Core reaches it in a Turn, for a call a Runtime runs outside the Turns.
- `skipped_tool_result`, `hook_failure_tool_result`: the results Core gives a tool call that a
  `pre_tool_call` Hook skipped, with the Hook's reason, and one whose Hook failed, with its error.
  Both take and give the protocol JSON, for a call a Runtime runs outside the Turns.
- `post_tool_call_result_inconsistency`: the warning code and sentence Core reports when the
  `post_tool_call` Hooks left a result whose content no longer holds its structured content, or
  `None`, for a call a Runtime runs outside the Turns, which has no Turn to warn on.
- `provided_tool_hook_arguments_rejection`: the error code and the sentence for arguments a
  `pre_tool_call` hook left that do not fit a provided tool's declared input schema, or `None`
  when they fit, as Core states them in a Turn, for a call a Runtime runs outside the Turns.
- `normalize_image`: hold image bytes to the limits Core keeps for an inline image in history
  (`MAX_IMAGE_SIDE_PX`, 1540 px, on the longest side and `MAX_IMAGE_BASE64_BYTES`, 5 MiB, once
  base64-encoded): the bytes and their media type, shrunk when over a limit, or `None` when they
  cannot be brought within the limits or their PNG, JPEG, GIF or WebP header is corrupt or cut off.
- `protocol`: typed models for Core inputs, actions, observations, and state.
"""

from . import protocol
from ._native import (
    HarnessSession,
    checkpoint_requires_newer_reader,
    direct_tool_key,
    hook_failure_tool_result,
    hook_tool_catalog,
    normalize_image,
    permission_tool_pattern_namespace,
    post_tool_call_result_inconsistency,
    process_tools_shell_guidance,
    process_tools_timeout_advice,
    provided_tool_hook_arguments_rejection,
    provided_tool_permission_decision,
    saved_versions_in,
    saved_versions_of_bytes,
    skipped_tool_result,
    unmatched_permission_tool_patterns,
    validate_permission_pattern,
)

__all__ = [
    "HarnessSession",
    "checkpoint_requires_newer_reader",
    "direct_tool_key",
    "hook_failure_tool_result",
    "hook_tool_catalog",
    "normalize_image",
    "permission_tool_pattern_namespace",
    "post_tool_call_result_inconsistency",
    "process_tools_shell_guidance",
    "process_tools_timeout_advice",
    "protocol",
    "provided_tool_hook_arguments_rejection",
    "provided_tool_permission_decision",
    "saved_versions_in",
    "saved_versions_of_bytes",
    "skipped_tool_result",
    "unmatched_permission_tool_patterns",
    "validate_permission_pattern",
]
