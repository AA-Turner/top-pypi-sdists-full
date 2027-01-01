from __future__ import annotations

import tempfile
from abc import abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Any, SupportsFloat

import gymnasium as gym
import imageio.v3 as iio
import numpy as np

from litrl.env.typing import ActType, MultiAgentEnv, ObsType

if TYPE_CHECKING:
    import numpy.typing as npt
    from gymnasium.spaces import Space


def pad_to_even_size(frame: npt.NDArray[np.uint8]) -> npt.NDArray[np.uint8]:
    """Repeat the last row and the last column of a frame whose height or width is odd.

    The video encoder scales the whole picture when a side is odd, which blurs it.
    """
    height, width = frame.shape[:2]
    return np.pad(frame, ((0, height % 2), (0, width % 2), (0, 0)), mode="edge")


def video_stem(name_prefix: str, epoch: int) -> str:
    """Name of an epoch's video, without its extension. The epoch is zero-padded so that names sort by epoch."""
    return f"{name_prefix}-epoch-{epoch:04d}"


class Env(gym.Env[ObsType, ActType]):
    """Single-agent environment that holds the environment the game is played on.

    The last step of an episode reports the episode's return and length in `info["episode"]`.
    An episode reset with the `record` option is recorded to a video in `video_folder`.
    """

    env: gym.Env[Any, Any] | MultiAgentEnv[Any, Any, Any]

    def __init__(
        self,
        env: gym.Env[Any, Any] | MultiAgentEnv[Any, Any, Any],
        action_space: Space[ActType],
        observation_space: Space[ObsType],
    ) -> None:
        self.env = env
        self.action_space = action_space
        self.observation_space = observation_space
        self.render_mode = env.render_mode
        self.metadata = env.metadata
        self._video_dir: tempfile.TemporaryDirectory[str] | None = None
        self.recording = False
        self._video_name: str
        self._video_writer: Any
        self._episode_return = 0.0
        self._episode_length = 0

    @abstractmethod
    def _reset(self, seed: int | None, options: dict[str, Any]) -> tuple[ObsType, dict[str, Any]]:
        """Start a new episode on the held environment."""

    @abstractmethod
    def _step(self, action: ActType) -> tuple[ObsType, SupportsFloat, bool, bool, dict[str, Any]]:
        """Play `action` on the held environment."""

    @property
    def video_folder(self) -> Path:
        """Temporary directory of the recorded videos, which `close` removes."""
        if self._video_dir is None:
            # pylint: disable-next=consider-using-with  # `close` removes it
            self._video_dir = tempfile.TemporaryDirectory(prefix="litrl-videos-")
        return Path(self._video_dir.name)

    @property
    def unwrapped(self) -> Any:
        """The environment the game is played on, without anything that was put around it."""
        return self.env.unwrapped

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[ObsType, dict[str, Any]]:
        """Start a new episode, and its video with the `record` option set to True.

        The `name_prefix` and `epoch` options name the video.
        """
        super().reset(seed=seed)
        options = dict(options or {})
        name_prefix = options.pop("name_prefix", "rl_video")
        epoch = options.pop("epoch", 0)
        record = options.pop("record", False)
        if self.recording:
            self.stop_recording()
        obs, info = self._reset(seed, options)
        self._episode_return = 0.0
        self._episode_length = 0
        if record:
            self.start_recording(video_stem(name_prefix, epoch))
        return obs, info

    def step(self, action: ActType) -> tuple[ObsType, SupportsFloat, bool, bool, dict[str, Any]]:
        obs, reward, terminated, truncated, info = self._step(action)
        self._episode_return += float(reward)
        self._episode_length += 1
        if terminated or truncated:
            info["episode"] = {"r": self._episode_return, "l": self._episode_length}
        if self.recording:
            self._write_frame()
        return obs, reward, terminated, truncated, info

    def render(self) -> Any:
        return self.env.render()

    def generators(self) -> list[np.random.Generator]:
        """Return the random streams the env draws from, in a fixed order."""
        return [self.np_random, self.action_space.np_random]

    def close(self) -> None:
        if self.recording:
            self.stop_recording()
        if self._video_dir is not None:
            self._video_dir.cleanup()
        self.env.close()

    def start_recording(self, video_name: str) -> None:
        """Record the frames of the episode that just started to the video `video_name`."""
        self.recording = True
        self._video_name = video_name
        # H.264 in yuv420p plays in browsers; it needs an even width and height, hence the block size of 2.
        video = iio.imopen(self._unfinished_video(), "w", plugin="FFMPEG", legacy_mode=True)
        self._video_writer = video.legacy_get_writer(
            fps=self.metadata["render_fps"],
            codec="libx264",
            pixelformat="yuv420p",
            macro_block_size=2,
        )
        self._write_frame()

    def stop_recording(self) -> None:
        """Finish the video and give it its name."""
        self._video_writer.close()
        self._unfinished_video().rename(self.video_folder.joinpath(f"{self._video_name}.mp4"))
        self.recording = False

    def _unfinished_video(self) -> Path:
        """Path of the video while it is recorded, which the search for an epoch's videos does not match."""
        return self.video_folder.joinpath(f"{self._video_name}.unfinished.mp4")

    def _write_frame(self) -> None:
        self._video_writer.append_data(pad_to_even_size(self.render()))


class GymEnv(Env[ObsType, ActType]):
    """Play on a gymnasium environment, with whatever preprocessing it was built with (e.g. Atari's)."""

    env: gym.Env[ObsType, ActType]

    def __init__(self, env: gym.Env[ObsType, ActType]) -> None:
        super().__init__(env, env.action_space, env.observation_space)

    def _reset(self, seed: int | None, options: dict[str, Any]) -> tuple[ObsType, dict[str, Any]]:
        return self.env.reset(seed=seed, options=options)

    def _step(self, action: ActType) -> tuple[ObsType, SupportsFloat, bool, bool, dict[str, Any]]:
        return self.env.step(action)

    def generators(self) -> list[np.random.Generator]:
        return [*super().generators(), self.env.np_random]
