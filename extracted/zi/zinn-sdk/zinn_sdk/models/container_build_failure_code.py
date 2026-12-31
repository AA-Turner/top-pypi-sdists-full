from enum import StrEnum


class ContainerBuildFailureCode(StrEnum):
    BASE_IMAGE = "base_image"
    BRANCH_NEEDED = "branch_needed"
    BRANCH_NOT_FOUND = "branch_not_found"
    BUILD_DISK = "build_disk"
    BUILD_MEMORY = "build_memory"
    CODE_ERROR = "code_error"
    FOLDER_MISSING = "folder_missing"
    LOCKFILE = "lockfile"
    MISSING_LIBRARY = "missing_library"
    MODULE_MISSING = "module_missing"
    NETWORK = "network"
    NOT_IN_CONTEXT = "not_in_context"
    NO_DOCKERFILE = "no_dockerfile"
    OUR_SIDE = "our_side"
    PACKAGE_CONFLICT = "package_conflict"
    PACKAGE_MISSING = "package_missing"
    REPLACED = "replaced"
    REPO_EMPTY = "repo_empty"
    REPO_PRIVATE = "repo_private"
    SCRIPT_MISSING = "script_missing"
    SECRETS_FOUND = "secrets_found"
    STEP_FAILED = "step_failed"
    SYNTAX_FRONTEND = "syntax_frontend"
    TIMED_OUT = "timed_out"
    UNKNOWN_STACK = "unknown_stack"
    UNPAID = "unpaid"
    UPLOAD_UNUSABLE = "upload_unusable"
    VALUE_0 = ""
    WEB_PAGE = "web_page"

    def __str__(self) -> str:
        return str(self.value)
