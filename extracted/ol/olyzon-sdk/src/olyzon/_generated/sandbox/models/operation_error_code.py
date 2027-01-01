from enum import StrEnum


class OperationErrorCode(StrEnum):
    AMBIGUOUS_EDIT = "ambiguous_edit"
    COMMAND_LOST = "command_lost"
    FILE_NOT_FOUND = "file_not_found"
    FILE_TOO_LARGE = "file_too_large"
    NOT_FOUND_IN_FILE = "not_found_in_file"
    NO_SPACE = "no_space"
    OUTPUT_TOO_LARGE = "output_too_large"
    OUTSIDE_RESOURCES = "outside_resources"
    READ_ONLY = "read_only"
    RESOURCE_NOT_FOUND = "resource_not_found"

    def __str__(self) -> str:
        return str(self.value)
