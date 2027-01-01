# Copyright 2014-2017 Louisiana State University
#           2017-2026 Cardiff University
#
# This file is part of GWpy.
#
# GWpy is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# GWpy is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with GWpy.  If not, see <http://www.gnu.org/licenses/>.

"""I/O utilities for reading `TimeSeries` from a `list` of file paths."""

from __future__ import annotations

import warnings
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gwpy.detector import Channel


def _dynamic_adc_scaling(
    adc_scaling: bool | None,  # noqa: FBT001
    channel: str | Channel,
    scaled: bool | None,  # noqa: FBT001
) -> bool | None:
    """Determine default for scaled based on channel name.

    If the input is a bool (not None),
    then the user has explicitly chosen whether to apply ADC scaling,
    so we return that value.

    LIGO has never implemented ADC scaling correctly,
    so for LIGO we disable it by default; the function returns
    `None` in that case to indicate to downstream consumers that
    the user didn't choose, GWpy did.

    For all other observatories, ADC scaling is enabled by default,
    so the function returns `True`.

    Parameters
    ----------
    adc_scaling : bool | None
        The scaling argument as given by the user.

    channel : str | Channel
        The name of the channel to be read.

    scaled : bool | None
        The deprecated scaling argument as given by the user.

    Returns
    -------
    adc_scaling : bool | None
        False if channel is from LIGO, otherwise True.

    Examples
    --------
    >>> _dynamic_adc_scaling(True, "H1:channel")
    True
    >>> _dynamic_adc_scaling(False, "H1:channel")
    False
    >>> _dynamic_adc_scaling(None, "H1:channel")
    None
    >>> _dynamic_adc_scaling(None, "V1:channel")
    True
    """
    if scaled is not None:
        warnings.warn(
            "The 'scaled' argument is deprecated and "
            "will be removed in a future version. "
            "Please use 'adc_scaling' instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        adc_scaling = scaled

    if adc_scaling is not None:
        return adc_scaling

    # Disable for LIGO, which has never implemented ADC scaling correctly
    if str(channel).startswith(("H0", "L0", "H1", "L1")):
        return None

    # Otherwise enabled
    return True
