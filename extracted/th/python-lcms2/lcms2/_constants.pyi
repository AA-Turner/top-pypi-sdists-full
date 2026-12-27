from enum import Enum, IntEnum, IntFlag

__all__ = ["ColorSpaceSignature", "DeviceClass", "Flag", "Intent"]

class Intent(IntEnum):
    PERCEPTUAL = 0
    RELATIVE_COLORIMETRIC = 1
    SATURATION = 2
    ABSOLUTE_COLORIMETRIC = 3
    PRESERVE_K_ONLY_PERCEPTUAL = 10
    PRESERVE_K_ONLY_RELATIVE_COLORIMETRIC = 11
    PRESERVE_K_ONLY_SATURATION = 12
    PRESERVE_K_PLANE_PERCEPTUAL = 13
    PRESERVE_K_PLANE_RELATIVE_COLORIMETRIC = 14
    PRESERVE_K_PLANE_SATURATION = 15

    @classmethod
    def parse(cls, value: Intent | int | str) -> Intent: ...

class Flag(IntFlag):
    NONE = 0
    CLUT_POST_LINEARIZATION = 1
    FORCE_CLUT = 2
    NOWHITEONWHITEFIXUP = 4
    EIGHTBITS_DEVICELINK = 8
    CLUT_PRE_LINEARIZATION = 16
    GUESSDEVICECLASS = 32
    NOCACHE = 64
    KEEP_SEQUENCE = 128
    NOOPTIMIZE = 256
    NULLTRANSFORM = 512
    HIGHRESPRECALC = 1024
    LOWRESPRECALC = 2048
    GAMUTCHECK = 4096
    BLACKPOINTCOMPENSATION = 8192
    SOFTPROOFING = 16384
    NONEGATIVES = 32768
    NODEFAULTRESOURCEDEF = 16777216
    COPY_ALPHA = 67108864

    @staticmethod
    def grid_points(n: int) -> Flag: ...
    @classmethod
    def parse(cls, value: Flag | int | str | None) -> Flag: ...

class DeviceClass(str, Enum):
    INPUT = "input"
    DISPLAY = "display"
    OUTPUT = "output"
    LINK = "link"
    ABSTRACT = "abstract"
    COLOR_SPACE = "colorspace"
    NAMED_COLOR = "named color"

    def __str__(self) -> str: ...
    @property
    def signature(self) -> str: ...
    @classmethod
    def from_signature(cls, sig: str) -> DeviceClass | str: ...

class ColorSpaceSignature(str, Enum):
    XYZ = "XYZ"
    LAB = "Lab"
    LUV = "Luv"
    YCBCR = "YCbr"
    YXY = "Yxy"
    RGB = "RGB"
    GRAY = "GRAY"
    HSV = "HSV"
    HLS = "HLS"
    CMYK = "CMYK"
    CMY = "CMY"
    MCH5 = "5CLR"
    MCH6 = "6CLR"
    MCH7 = "7CLR"
    MCH8 = "8CLR"

    def __str__(self) -> str: ...
    @classmethod
    def from_signature(cls, sig: str) -> ColorSpaceSignature | str: ...

DEFAULT_COPYRIGHT: str
NO_CACHE_ENV: str
CACHE_DIR_ENV: str
DEFAULT_ICC_VERSION: int
DEFAULT_RENDERING_INTENT: int
INK_PERCENT: float
MAX_CHANNELS: int
XYZ_U1F15_SCALE: float
DEFAULT_A2B_GRID: int
DEFAULT_B2A_GRID: int
U16_MAX: int
CIE_DELTA: float
CIE_EPSILON: float
CIE_SLOPE: float
CIE_INV_SLOPE: float
CIE_OFFSET: float
