from . import (
    _lcms2 as _lcms2,
    cgats as cgats,
    colorimetry as colorimetry,
    colormap as colormap,
    icc as icc,
    spaces as spaces,
)
from ._cache import clear_cache as clear_cache
from ._cms_settings import (
    set_adaptation_state as set_adaptation_state,
    supported_intents as supported_intents,
)
from ._constants import (
    ColorSpaceSignature as ColorSpaceSignature,
    DeviceClass as DeviceClass,
    Flag as Flag,
    Intent as Intent,
)
from ._convert import convert as convert
from ._curves import CurveSegment as CurveSegment, ToneCurve as ToneCurve
from ._data import RGB_SPACES as RGB_SPACES, WHITE_POINTS as WHITE_POINTS
from ._errors import (
    CMSError as CMSError,
    ICCParseError as ICCParseError,
    ICCWriteError as ICCWriteError,
    ICCWriteWarning as ICCWriteWarning,
    UnknownNameError as UnknownNameError,
)
from ._formats import FORMATS as FORMATS
from ._gamut import Gamut as Gamut
from ._parallel import get_threads as get_threads, set_threads as set_threads
from ._parse import parse_color as parse_color, parse_colors as parse_colors, to_hex as to_hex
from ._profile import Profile as Profile
from ._transform import Transform as Transform
from .cgats import CGATS as CGATS
from .colorimetry import CIECAM02 as CIECAM02, delta_e as delta_e
from .colormap import Colormap as Colormap
from .spaces import ColorSpace as ColorSpace

__all__ = [
    "CGATS",
    "CIECAM02",
    "ColorSpace",
    "Colormap",
    "CurveSegment",
    "Gamut",
    "ToneCurve",
    "cgats",
    "colorimetry",
    "colormap",
    "delta_e",
    "icc",
    "parse_color",
    "parse_colors",
    "spaces",
    "to_hex",
    "CMSError",
    "ICCParseError",
    "ICCWriteError",
    "ICCWriteWarning",
    "UnknownNameError",
    "ColorSpaceSignature",
    "DeviceClass",
    "FORMATS",
    "Flag",
    "Intent",
    "Profile",
    "RGB_SPACES",
    "Transform",
    "WHITE_POINTS",
    "convert",
    "supported_intents",
    "get_version",
    "set_adaptation_state",
    "set_threads",
    "get_threads",
    "clear_cache",
]

__version__: str
__author__: str

def get_version() -> str: ...
