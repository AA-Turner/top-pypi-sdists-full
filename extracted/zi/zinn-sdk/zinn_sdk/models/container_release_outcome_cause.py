from enum import StrEnum


class ContainerReleaseOutcomeCause(StrEnum):
    BINDS_LOCALHOST = "binds_localhost"
    DB_REFUSED = "db_refused"
    HEALTH_CHECK_FAILING = "health_check_failing"
    MISSING_ENV = "missing_env"
    MODULE_MISSING = "module_missing"
    NEEDS_ROOT = "needs_root"
    PERMISSION_DENIED = "permission_denied"
    PORT_IN_USE = "port_in_use"
    SLOW_START = "slow_start"
    VALUE_0 = ""
    WRONG_PORT = "wrong_port"

    def __str__(self) -> str:
        return str(self.value)
