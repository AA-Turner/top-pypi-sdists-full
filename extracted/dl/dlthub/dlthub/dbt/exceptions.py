from dlt.common.configuration.exceptions import ConfigurationValueError

from dlthub.common.exceptions import DltPlusException


class DbtJobException(DltPlusException):
    pass


class DbtJobConfigurationError(DbtJobException, ConfigurationValueError):
    """`dlthub.dbt.run` was called with arguments or configuration it cannot run with."""


class DbtRunReportFailed(DbtJobException):
    """dbt built the models, and the run could not be reported."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(
            "dbt finished without an error and built the models, but the run could not be"
            f" reported to dltHub: {reason}"
        )


class DbtRunResultsMissing(DbtJobException):
    """dbt finished without an error and without writing its run results."""

    def __init__(self, target_dir: str) -> None:
        self.target_dir = target_dir
        super().__init__(
            f"dbt produced no run results in `{target_dir}`: the run cannot be reported."
        )
