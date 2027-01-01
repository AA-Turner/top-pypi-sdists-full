"""Action Platform exceptions."""

import re
import subprocess


class ActionPlatformError(Exception):
    """Base exception."""


class OutOfProcesses(ActionPlatformError):
    """The machine had no process or thread left for git, after every retry; the same call works once some end."""

    def __init__(self, command: str, reason: str) -> None:
        super().__init__(
            f"git {command} could not run: the platform is out of processes ({reason}). "
            "try again in a few minutes"
        )


class GitTimeout(ActionPlatformError, subprocess.CalledProcessError):
    """A git command that talks to a remote ran past its time limit; a failed command to whatever rolls one back."""

    def __init__(self, command: str, seconds: float) -> None:
        message = (
            f"git {command} took longer than {int(seconds)}s: "
            "check the remote host and try again"
        )
        subprocess.CalledProcessError.__init__(self, 124, ["git", command], "", message)

    def __str__(self) -> str:
        return self.stderr


class ConfigError(ActionPlatformError):
    """Invalid or missing configuration."""


class ProviderMissing(ConfigError):
    """A deploy target names a kind no installed provider deploys."""

    def __init__(self, kind: str, installed: list[str]) -> None:
        self.kind = kind
        self.installed = installed
        super().__init__(
            f"no provider installed for deploy target {kind!r} "
            f"(installed: {', '.join(installed) or 'none'})"
        )

    @property
    def plugin(self) -> str:
        """The slug a plugin offering this kind is named by."""
        return re.sub(r"[^A-Za-z0-9]+", "-", self.kind).strip("-").lower()

    @property
    def fix(self) -> str:
        return (
            f"no plugin deploys {self.kind} on this platform; "
            f"self-hosted: action-platform plugin install {self.plugin}"
        )


class TargetOptionMissing(ConfigError):
    """A deploy target lacks an option its provider cannot work without."""

    def __init__(self, kind: str, option: str, example: str, what: str) -> None:
        self.kind = kind
        self.option = option
        self.example = example
        super().__init__(f"the {kind} target has no {option}: {what}")

    @property
    def fix(self) -> str:
        return f'set {self.option} = "{self.example}" on the {self.kind} target in Settings › Deploy, or with apps_configure'


class TargetOptionQuoted(ConfigError):
    """A deploy target holds as text an option its provider reads as a table."""

    def __init__(self, target: str, options: list[str]) -> None:
        self.target = target
        self.options = options
        super().__init__(
            f"the {target} target cannot be read: {', '.join(options)} is text where a table belongs"
        )

    @property
    def fix(self) -> str:
        return (
            f"write {', '.join(self.options)} of the {self.target} target as a table in the "
            f'configuration, without quotes around the braces: {self.options[0]} = {{ KEY = "value" }}'
        )


class CIServerMissing(ConfigError):
    """A deploy target is run by a CI server the configuration has no connection to."""

    def __init__(self, target: str, run_by: str) -> None:
        self.target = target
        self.run_by = run_by
        super().__init__(
            f"{target} is run by {run_by}, but no {run_by} server is connected to the app"
        )

    @property
    def fix(self) -> str:
        return (
            f"connect a {self.run_by} server to the app on the platform; a run on "
            "this machine without a platform app in context has no CI server: pass "
            "the app (--app) or run it in the app's checkout"
        )


class ProviderError(ActionPlatformError):
    """Provider operation failed."""


class ReleaseError(ActionPlatformError):
    """Release pipeline failed."""


class DeployError(ActionPlatformError):
    """Deploy pipeline failed."""


class NotRunHere(DeployError):
    """Every target the deploy matched is deployed by someone else: refused before anything ran."""


class TemplateError(ActionPlatformError):
    """Template lookup or generation failed."""


class BranchProtected(ProviderError):
    """The host refused a commit on a branch its rules protect."""
