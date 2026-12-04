"""Prepare xArm 7 observations for deployments trained on 224px letterboxed recordings."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import TYPE_CHECKING

from dreamscale_transport.images import WireImage

if TYPE_CHECKING:
    from dreamscale.robot import RobotObservation


def xarm7_observation(observation: RobotObservation, keys: Mapping[str, str]) -> RobotObservation:
    """Letterbox each camera under its deployment key and pass the rig's state through."""
    letterbox = WireImage(224, 224, "letterbox", "bilinear")
    frames = dict(observation.cameras)
    return replace(observation, cameras=tuple(
        (key, letterbox.apply(frames[f"observation.images.{role}"])) for role, key in keys.items()
    ))
