"""Naming conventions for studio-owned ("internal") evaluation metadata.

Studio-owned data (SDK attribution, workflow context, optimization info, retry
bookkeeping) is never written into the user-facing ``metadata`` dict. It lives in
dedicated ``*_info`` fields that mirror each other across levels:

- ``run_info``    -> studio-owned data about an evaluation run
- ``record_info`` -> studio-owned data about a single output record

Inside those fields, keys are grouped into the stable *categories* defined below so
that the shape stays consistent and self-documenting. Every injection site must use
these constants rather than re-typing the raw strings.
"""

# --- Categories (top-level keys inside run_info / record_info) ---------------
SDK = "sdk"
WORKFLOW = "workflow"
OPTIMIZATION = "optimization"
RETRY = "retry"
GIT = "git"
HOST_INFO = "host_info"
# The field names a run kept on the machine that ran it (``Redaction.run_info()``), never their values.
REDACTION = "redaction"

# --- `sdk` category keys -----------------------------------------------------
SDK_NAME = "name"
SDK_VERSION = "version"
SDK_BASE_VERSION = "base_version"
SDK_ENTRYPOINT = "entrypoint"
SDK_RUNTIME_VERSION = "runtime_version"
SDK_OS = "os"
SDK_UPLOAD_BATCH_SIZE = "upload_batch_size"
SDK_MAX_CONCURRENCY = "max_concurrency"

# --- `workflow` category keys ------------------------------------------------
WORKFLOW_EXECUTION_ID = "execution_id"
WORKFLOW_RUN_ID = "run_id"
WORKFLOW_NAME = "name"

# --- `optimization` category keys --------------------------------------------
OPTIMIZATION_ALGORITHM = "algorithm"
OPTIMIZATION_REASONING = "reasoning"

# --- `git` category keys (the code version a run ran) -------------------------
GIT_COMMIT = "commit"
GIT_BRANCH = "branch"
GIT_TAG = "tag"
GIT_DIRTY = "dirty"
GIT_CHANGED_FILES = "changed_files"
GIT_REMOTE_URL = "remote_url"
GIT_COMMIT_MESSAGE = "commit_message"
GIT_COMMIT_TIME = "commit_time"
GIT_AUTHOR_NAME = "author_name"
GIT_AUTHOR_EMAIL = "author_email"
GIT_SOURCE = "source"  # "repository" (read with git) or "ci" (CI environment variables only)
# `diff`, `diff_truncated` and `diff_omitted_files` are the keys of ``_diff.PreparedDiff.metadata``.

# --- `host_info` category keys (where a run ran) --------------------------
HOST_INFO_HOSTNAME = "hostname"
HOST_INFO_USER = "user"
HOST_INFO_COMMAND = "command"

# --- `retry` category keys ---------------------------------------------------
RETRY_PATCHES = "patches"
