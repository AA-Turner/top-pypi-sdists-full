from collections.abc import Callable, Mapping, Sequence
from typing import Any
from ._profile import Profile

__all__ = ["ProfileBuilders"]

class ProfileBuilders:
    @classmethod
    def srgb(cls) -> Profile: ...
    @classmethod
    def lab(
        cls,
        white_point: Any = None,
        *,
        version: int = 4,
        degrees: int = 2,
        temperature: float | None = None,
    ) -> Profile: ...
    @classmethod
    def xyz(cls) -> Profile: ...
    @classmethod
    def rgb(
        cls,
        white_point: Any = "D65",
        primaries: Sequence[Sequence[float]] = ((0.64, 0.33), (0.3, 0.6), (0.15, 0.06)),
        gamma: Any = 2.2,
        *,
        degrees: int = 2,
        description: str | None = None,
    ) -> Profile: ...
    @classmethod
    def gray(cls, white_point: Any = "D50", gamma: Any = 2.2, *, degrees: int = 2) -> Profile: ...
    @classmethod
    def abstract(
        cls,
        brightness: float = 0.0,
        contrast: float = 1.0,
        hue: float = 0.0,
        saturation: float = 0.0,
        *,
        temp_src: int = 0,
        temp_dst: int = 0,
        lut_points: int = 17,
    ) -> Profile: ...
    @classmethod
    def ink_limiting(cls, limit: float = 300.0, color_space: str = "CMYK") -> Profile: ...
    @classmethod
    def cmyk(
        cls,
        condition: str = "Coated CMYK",
        *,
        tac: float | None = None,
        gcr: float | None = None,
        black_start: float | None = None,
        black_max: float | None = None,
        version: int = 4,
        primaries: Mapping[str, Sequence[float]] | None = None,
        tvi: Sequence[float] | None = None,
        yule_nielsen: float | None = None,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> Profile:
        """CMYK output profile of a press, with total ink limit and black generation.

        Builds a `lcms2.spaces.PrintCMYKSpace` and writes it as an output ('prtr') profile with
        A2B and B2A tables for the perceptual, relative colorimetric and saturation intents.

        Parameters
        ----------
        condition : str, optional
            Print condition the ink model and defaults come from, ``"Coated CMYK"`` or
            ``"Uncoated CMYK"`` (approximations of ISO 12647-2, not FOGRA data). Defaults to
            ``"Coated CMYK"``.
        tac : float, optional
            Total ink limit in percent. Defaults to the condition's (330 coated, 300 uncoated).
        gcr : float, optional
            Grey component replacement, 0..1; 1 prints neutrals in black only. Defaults to the
            condition's (0.5).
        black_start : float, optional
            Grey level, in percent black, where black generation starts. Defaults to the condition's.
        black_max : float, optional
            Most black ink in percent. Defaults to the condition's (95).
        version : int, optional
            ICC version, 2 or 4. Defaults to 4.
        primaries
            Measured absolute D50 Lab overriding entries of the condition: ``"paper"``, the solids
            ``"c"``, ``"m"``, ``"y"``, ``"k"`` and the overprints ``"my"`` (red), ``"cy"`` (green),
            ``"cm"`` (blue), ``"cmy"``. Defaults to None.
        tvi
            Tone value increase at 50 % for C, M, Y and K, in percent. Defaults to the condition's.
        yule_nielsen
            Yule-Nielsen factor n (1 is Murray-Davies); higher for papers that scatter more light
            under the dots. Defaults to the condition's (1.5 coated, 2 uncoated).
        n_channels
            Number of device channels. Defaults to the class attribute, and to the
            length of `device_domain` when that lists one pair per channel.
        to_xyz
            Maps ``(..., n_channels)`` device values to ``(..., 3)`` XYZ.
            Required unless a subclass overrides `to_xyz`.
        from_xyz
            Maps ``(..., 3)`` XYZ to ``(..., n_channels)`` device values.
            Required unless a subclass overrides `from_xyz`.
        name
            Display name. Defaults to the registered name.
        device_domain
            Device value range written to ICC profiles: one ``(lo, hi)`` pair
            shared by every channel, or one pair per channel. Defaults to the
            class attribute, ``(0.0, 1.0)``. Profile tables cover exactly this
            range and clamp values outside it, so a space that needs negative or
            above-1 device values must declare a wider range, for example
            ``(-0.5, 1.5)``. Each end must be finite and ``lo < hi``.
        channel_names
            One name per channel, unique ignoring case. Defaults to the class attribute, and to the
            conventional names of the ICC data colour space (``"r"``, ``"g"``, ``"b"`` for RGB;
            ``"ch1"`` to ``"chN"`` when there is none).
        **model
            Further `~lcms2.spaces.PrintCMYKSpace` settings: ``primaries`` (measured paper,
            solid and overprint Lab), ``tvi``, ``yule_nielsen``.

        Returns
        -------
        Profile
            The output profile.

        Raises
        ------
        ValueError
            For an unknown condition or settings out of range.

        See Also
        --------
        Profile.ink_limiting : An ink limiting CMYK to CMYK device link.
        lcms2.spaces.PrintCMYKSpace : The ink model and separation.

        Examples
        --------
        >>> from lcms2 import Profile
        >>> p = Profile.cmyk(tac=300, gcr=1.0)
        >>> p.device_class, bool(p.tac <= 300.5)
        (<DeviceClass.OUTPUT: 'output'>, True)
        """
    @classmethod
    def linearization(cls, curves: Sequence[Any], color_space: str = "RGB") -> Profile: ...
