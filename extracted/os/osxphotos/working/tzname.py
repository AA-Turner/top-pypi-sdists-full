""" Example showing how to use a custom function for osxphotos {function} template
    Use:  osxphotos export /path/to/export --filename "{function:/path/to/tzname.py::tzname}"

    You may place more than one template function in a single file as each is called by name using the {function:file.py::function_name} format
"""

import pathlib
from typing import List, Optional, Union

from osxphotos import PhotoInfo
from osxphotos.phototemplate import RenderOptions


def tzname(
    photo: PhotoInfo, options: RenderOptions, args: Optional[str] = None, **kwargs
) -> Union[List, str]:
    """example function for {function} template; adds suffix of # if photo has adjustments and ! if photo is a favorite

    Args:
        photo: osxphotos.PhotoInfo object
        options: osxphotos.phototemplate.RenderOptions object
        args: optional str of arguments passed to template function
        **kwargs: not currently used, placeholder to keep functions compatible with possible changes to {function}

    Returns:
        timezone name for a photo as a string or empty string if no timezone name
    """

    tzname = photo.tables().ZADDITIONALASSETATTRIBUTES.ZTIMEZONENAME
    return tzname[0] if tzname else ""
