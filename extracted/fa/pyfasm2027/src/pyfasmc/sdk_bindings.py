"""Verified compile-time FFI bindings for FASM Modern SDK include modules."""

from __future__ import annotations

from dataclasses import dataclass

from pyfasmc.types import INT, NONE, STR, PyType


@dataclass(frozen=True, slots=True)
class SdkFunctionSpec:
    """One verified SDK FFI function exposed via `from pyfasmc_sdk import ...`."""

    name: str
    params: tuple[PyType, ...]
    return_type: PyType
    asm_target: str
    sdk_module: str


# Symbols match sdk/include/{json_fast,net_https,ui_fluent}.inc exactly.
SDK_FUNCTIONS: dict[str, SdkFunctionSpec] = {
    "json_get_str": SdkFunctionSpec(
        name="json_get_str",
        params=(STR, STR, INT),
        return_type=STR,
        asm_target="_rt_sdk_json_get_str",
        sdk_module="json_fast",
    ),
    "json_get_int": SdkFunctionSpec(
        name="json_get_int",
        params=(STR, STR, INT),
        return_type=INT,
        asm_target="JsonGetInt",
        sdk_module="json_fast",
    ),
    "https_get": SdkFunctionSpec(
        name="https_get",
        params=(STR, STR, INT),
        return_type=STR,
        asm_target="_rt_sdk_https_get",
        sdk_module="net_https",
    ),
    "enable_dark_mode": SdkFunctionSpec(
        name="enable_dark_mode",
        params=(INT,),
        return_type=NONE,
        asm_target="_rt_sdk_enable_dark_mode",
        sdk_module="ui_fluent",
    ),
    "message_box": SdkFunctionSpec(
        name="message_box",
        params=(STR, STR),
        return_type=INT,
        asm_target="_rt_sdk_message_box",
        sdk_module="user32",
    ),
}

# Verified color/DWM constants from sdk/include/ui_fluent.inc.
SDK_CONSTANTS: dict[str, int] = {
    "COLOR_DEEP_DARK_BG": 0x0017110E,
    "COLOR_PANEL_SURFACE": 0x00261B16,
    "COLOR_CARD_BG": 0x002C201A,
    "COLOR_CARD_HOVER": 0x00382922,
    "COLOR_CARD_ACTIVE": 0x003F2C24,
    "COLOR_CARD_BORDER": 0x003D2E24,
    "COLOR_INPUT_BG": 0x00221611,
    "COLOR_INPUT_BORDER": 0x0048372D,
    "COLOR_SO_ORANGE": 0x002480F4,
    "COLOR_SO_ORANGE_HOVER": 0x000B67DA,
    "COLOR_SO_ORANGE_BRD": 0x003D8FFF,
    "COLOR_SUCCESS_EMERALD": 0x0081B910,
    "COLOR_SUCCESS_BG": 0x003B4E06,
    "COLOR_TEXT_PRIMARY": 0x00F8F8FC,
    "COLOR_TEXT_MUTED": 0x0094A3B8,
    "COLOR_TEXT_DIM": 0x0071645B,
    "DWMWA_USE_IMMERSIVE_DARK_MODE": 20,
}

SDK_ALL_NAMES: frozenset[str] = frozenset(SDK_FUNCTIONS) | frozenset(SDK_CONSTANTS)
