"""Structured, deterministic diagnostics for pipeline authors."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AuthoringIssue:
    code: str
    message: str
    asset_key: str | None = None
    parameter: str | None = None
    source: str | None = None
    candidates: tuple[str, ...] = ()


class AuthoringError(ValueError):
    def __init__(self, issues: list[AuthoringIssue]) -> None:
        self.issues = sorted(
            issues, key=lambda issue: (issue.asset_key or "", issue.parameter or "", issue.code)
        )
        super().__init__(
            "\n".join(
                f"{issue.asset_key + ': ' if issue.asset_key else ''}{issue.message}"
                f"{f' ({issue.source})' if issue.source else ''}"
                for issue in self.issues
            )
        )


def invalid(message: str, *, parameter: str | None = None) -> AuthoringError:
    return AuthoringError([AuthoringIssue("invalid_option", message, parameter=parameter)])
