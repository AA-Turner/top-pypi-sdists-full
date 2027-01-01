from pydantic import ValidationError


class CliError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class InvalidInstanceIdError(CliError):
    def __init__(self, value: str, error: ValidationError) -> None:
        self.value = value
        super().__init__(_format_instance_id_error(error))


def _format_instance_id_error(error: ValidationError) -> str:
    details = "; ".join(str(item["msg"]) for item in error.errors())
    if not details:
        return "invalid instance id"
    return f"invalid instance id: {details}"
