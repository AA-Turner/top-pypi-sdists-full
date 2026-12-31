"""Switch off the weights download in a known library's model builder.

A builder takes its weights by keyword (``resnet18(pretrained=True)``) or by
position (``resnet18(True)``). A position means a download only for a function
known to take one there, so any other call is left as the peer wrote it.
"""

from __future__ import annotations

import ast
import re

from tracebloc.convert.owncode.source_tree import SourceModule

#: Keyword arguments that download a known backbone's weights, and the value
#: that switches the download off, per library.
DOWNLOAD_SWITCHES = {
    "timm.": {"pretrained": "False"},
    "torchvision.models.": {
        "pretrained": "False",
        "pretrained_backbone": "False",
        "weights": "None",
        "weights_backbone": "None",
    },
}

#: torchvision functions that build a model and take ``weights`` (``pretrained``
#: before 0.13) first. A name not matched here is never edited by position.
_BUILDER = re.compile(
    r"alexnet|convnext_|deeplabv3_|densenet\d|efficientnet_|fasterrcnn_|fcn_|fcos_"
    r"|googlenet|inception_v3|keypointrcnn_resnet|lraspp_|maskrcnn_resnet|maxvit_|mc3_"
    r"|mnasnet\d|mobilenet_v\d|mvit_|r2plus1d_|r3d_|raft_|regnet_|resnet\d|resnext\d"
    r"|retinanet_|s3d|shufflenet_v2|squeezenet\d|ssd|swin|vgg\d|vit_|wide_resnet"
)

#: Builders that take the backbone's weights too, and where.
_BACKBONE_FOURTH = re.compile(r"fasterrcnn_|fcos_|lraspp_|maskrcnn_|retinanet_|ssd")
_BACKBONE_FIFTH = re.compile(r"deeplabv3_|fcn_|keypointrcnn_")

#: Functions that take the model's name first and its weights second.
_NAME_FIRST = ("resnet_fpn_backbone", "mobilenet_backbone")

#: One argument switched off: line, start and end column, the new value, the note.
SwitchEdit = tuple[int, int, int | None, str, str]


def positional_switches(name: str) -> dict[int, tuple[str, str]]:
    """The positions at which the function ``name`` takes weights to download,
    each with the argument's keyword and the value that switches it off."""
    function = name.rpartition(".")[2]
    if name.startswith("timm."):
        return {1: ("pretrained", "False")} if function == "create_model" else {}
    if not name.startswith("torchvision.models."):
        return {}
    if function in _NAME_FIRST:
        return {1: ("weights", "None")}
    if not _BUILDER.match(function):
        return {}
    found = {0: ("weights", "None")}
    if _BACKBONE_FOURTH.match(function):
        found[3] = ("weights_backbone", "None")
    elif _BACKBONE_FIFTH.match(function):
        found[4] = ("weights_backbone", "None")
    return found


def switch_edits(module: SourceModule, call: ast.Call, name: str) -> list[SwitchEdit]:
    """The edits that stop ``call``, a call to ``name``, from downloading weights."""
    given: list[tuple[str, ast.expr, str]] = []
    for library, switches in DOWNLOAD_SWITCHES.items():
        if name.startswith(library):
            given += [(k.arg, k.value, switches[k.arg]) for k in call.keywords if k.arg in switches]
    positions = positional_switches(name)
    for position, value in enumerate(call.args):
        if isinstance(value, ast.Starred):
            break  # what follows ``*args`` has no known position
        if position in positions:
            keyword, off = positions[position]
            given.append((keyword, value, off))
    edits: list[SwitchEdit] = []
    for keyword, value, off in given:
        current = ast.get_source_segment(module.text, value) or ""
        if value.lineno != value.end_lineno or current in ("None", "False"):
            continue
        text = f"{module.relative}:{value.lineno} {keyword}={current} -> {off}"
        edits.append((value.lineno, value.col_offset, value.end_col_offset, off, text))
    return edits
