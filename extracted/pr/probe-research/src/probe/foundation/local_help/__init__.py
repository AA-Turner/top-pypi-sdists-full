"""local_help: `probe <cmd> --help` printed with no Probe service, by a child that writes nothing (D15). Stdlib only."""

from probe.foundation.local_help.local_help import HELP_ONLY_ENV, NOT_HELP_EXIT, can_be_help, run_local_help

__all__ = ["HELP_ONLY_ENV", "NOT_HELP_EXIT", "can_be_help", "run_local_help"]
