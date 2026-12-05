"""install_stamp: the reader of this process's install attempt, handed from the CLI to analytics."""

from probe.foundation.install_stamp.install_stamp import get_install_source, set_install_source

__all__ = ["get_install_source", "set_install_source"]
