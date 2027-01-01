class ConfigError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class MissingEnvironmentVariableError(ConfigError):
    def __init__(self, name: str, hint: str | None = None) -> None:
        self.name = name
        self.hint = hint
        if hint is None:
            super().__init__(f"missing environment variable {name}")
        else:
            super().__init__(f"missing environment variable {name}: {hint}")


class InvalidPlaceholderError(ConfigError):
    def __init__(self, value: str, reason: str) -> None:
        self.value = value
        self.reason = reason
        super().__init__(f"invalid placeholder in {value!r}: {reason}")
