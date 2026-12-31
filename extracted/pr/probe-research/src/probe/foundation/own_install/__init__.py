"""Probe's own install, the one it keeps and updates itself, told from every other copy. Import from here."""

from probe.foundation.own_install.own_install import find_install_folder, is_own_folder, is_own_install

__all__ = ["find_install_folder", "is_own_folder", "is_own_install"]
