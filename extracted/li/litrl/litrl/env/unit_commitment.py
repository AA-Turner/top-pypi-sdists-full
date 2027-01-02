from __future__ import annotations

import io
import sys
from typing import TYPE_CHECKING, Any

import gymnasium as gym
import numpy as np
import numpy.typing as npt
from gymnasium.spaces import Box
from PIL import Image
from plotly.subplots import make_subplots

if TYPE_CHECKING:
    import plotly.graph_objects as go

# One entry per generator: baseload, mid-merit, peaker.
MIN_OUTPUT = np.array([150.0, 80.0, 20.0])  # MW, the least a running generator produces
MAX_OUTPUT = np.array([300.0, 200.0, 100.0])  # MW
MARGINAL_COST = np.array([20.0, 35.0, 80.0])  # $/MWh
NO_LOAD_COST = np.array([500.0, 300.0, 100.0])  # $ per hour on
STARTUP_COST = np.array([5000.0, 1500.0, 200.0])  # $
MIN_UP = np.array([6, 3, 1])  # hours a generator stays on once started
MIN_DOWN = np.array([4, 2, 1])  # hours a generator stays off once stopped
N_GENERATORS = len(MIN_OUTPUT)
# Each generator sits at its own bus. The buses share the demand, and power moves between them without limit.
DEMAND_SHARE = np.full(N_GENERATORS, 1 / N_GENERATORS)

HORIZON = 24  # hours
LOST_LOAD_COST = 1000.0  # $/MWh of demand that is not served
REWARD_SCALE = 10_000.0  # $ per unit of reward

GENERATORS = ("Baseload", "Mid-merit", "Peaker")
COST_COMPONENTS = ("Fuel", "Start-up", "Lost load")
GENERATOR_COLORS = ("#257de0", "#f47230", "#00b894")
COST_COLORS = ("#f2a600", "#ee7fac", "#008a17")
DEMAND_COLOR = "#191919"
FRAME_WIDTH = 800
FRAME_HEIGHT = 600


class UnitCommitment(gym.Env[npt.NDArray[np.float32], npt.NDArray[np.float32]]):
    """Decide each hour of a day how much each of three generators produces, to serve the demand at the lowest cost.

    The action is the output of each generator in MW: zero stops the generator, an output within its range runs it.
    A generator switches on or off only after its minimum up or down time. The reward is minus the hour's cost:
    fuel, start-ups and lost load.
    """

    metadata = {"render_modes": ["rgb_array"], "render_fps": 2}  # noqa: RUF012

    def __init__(self, render_mode: str | None = None) -> None:
        self.render_mode = render_mode
        self.action_space = Box(low=0, high=MAX_OUTPUT.astype(np.float32), dtype=np.float32)
        self.observation_space = Box(low=-1, high=1, shape=(N_GENERATORS + 2,), dtype=np.float32)

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[npt.NDArray[np.float32], dict[str, Any]]:
        super().reset(seed=seed, options=options)
        self.hour = 0
        # Hours since the generator last switched: positive while on, negative while off.
        self.hours_since_switch = -MIN_DOWN
        # One more hour than the horizon: the last observation shows the demand after the day.
        hours = np.arange(HORIZON + 1)
        daily_shape = 350 - 130 * np.cos(2 * np.pi * (hours - 4) / 24)
        total_demand = daily_shape * self.np_random.uniform(0.9, 1.15)
        self.demand = total_demand[:, np.newaxis] * DEMAND_SHARE[np.newaxis, :]  # (hours, buses), MW
        self.outputs = np.zeros((HORIZON, N_GENERATORS))
        self.costs = np.zeros((HORIZON, len(COST_COMPONENTS)))
        return self._observation(), {}

    def step(
        self,
        action: npt.NDArray[np.float32],
    ) -> tuple[npt.NDArray[np.float32], float, bool, bool, dict[str, Any]]:
        output = action.astype(np.float64)
        commitment = output > 0
        if ((output != 0) & ((output < MIN_OUTPUT) | (output > MAX_OUTPUT))).any():
            msg = f"Outputs {output} leave the output range of a running generator"
            raise ValueError(msg)
        running = self.hours_since_switch > 0
        may_switch = np.abs(self.hours_since_switch) >= np.where(running, MIN_UP, MIN_DOWN)
        if ((commitment != running) & ~may_switch).any():
            msg = f"Outputs {output} break a minimum up or down time"
            raise ValueError(msg)
        self.costs[self.hour] = (
            (commitment * (NO_LOAD_COST + MARGINAL_COST * output)).sum(),
            STARTUP_COST[commitment & ~running].sum(),
            LOST_LOAD_COST * max(self.demand[self.hour].sum() - output.sum(), 0.0),
        )
        cost = self.costs[self.hour].sum()
        self.hours_since_switch = np.where(
            commitment == running,
            self.hours_since_switch + np.sign(self.hours_since_switch),
            np.where(commitment, 1, -1),
        )
        self.outputs[self.hour] = output
        self.hour += 1
        return self._observation(), -float(cost) / REWARD_SCALE, self.hour == HORIZON, False, {"cost": float(cost)}

    def _observation(self) -> npt.NDArray[np.float32]:
        """Describe the generators, the demand and the hour.

        Per generator, how far it is into its minimum up (positive) or down (negative) time, then the demand of all
        buses together and the hour.
        """
        minimum_hours = np.where(self.hours_since_switch > 0, MIN_UP, MIN_DOWN)
        state = np.clip(self.hours_since_switch / minimum_hours, -1, 1)
        demand = self.demand[self.hour].sum() / MAX_OUTPUT.sum()
        return np.array([*state, demand, self.hour / HORIZON], dtype=np.float32)

    def figure(self) -> go.Figure:
        """Plot the played hours: the output of each generator under the demand, and the cost by component."""
        figure = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08)
        hours = np.arange(HORIZON)
        played = hours[: self.hour]

        for generator, name in enumerate(GENERATORS):
            figure.add_bar(
                x=played,
                y=self.outputs[: self.hour, generator],
                name=name,
                marker_color=GENERATOR_COLORS[generator],
                legend="legend",
                row=1,
                col=1,
            )
        figure.add_scatter(
            x=hours,
            y=self.demand[:HORIZON].sum(axis=1),
            name="Demand",
            mode="lines",
            line={"color": DEMAND_COLOR, "width": 2, "shape": "hvh"},
            legend="legend",
            row=1,
            col=1,
        )
        for component, name in enumerate(COST_COMPONENTS):
            figure.add_scatter(
                x=played,
                y=self.costs[: self.hour, component],
                name=name,
                mode="lines+markers",
                line={"color": COST_COLORS[component], "width": 2},
                legend="legend2",
                row=2,
                col=1,
            )

        figure.update_yaxes(title_text="Output (MW)", range=[0, 1.05 * MAX_OUTPUT.sum()], row=1, col=1)
        figure.update_yaxes(title_text="Cost ($)", rangemode="tozero", row=2, col=1)
        figure.update_xaxes(range=[-0.5, HORIZON - 0.5], dtick=2)
        figure.update_xaxes(title_text="Hour", row=2, col=1)
        figure.update_layout(
            barmode="stack",
            template="plotly_white",
            width=FRAME_WIDTH,
            height=FRAME_HEIGHT,
            margin={"l": 70, "r": 20, "t": 40, "b": 60},
            legend={"orientation": "h", "x": 0, "y": 1.0, "yanchor": "bottom"},
            legend2={"orientation": "h", "x": 0, "y": 0.46, "yanchor": "bottom"},
        )
        return figure

    def render(self) -> npt.NDArray[np.uint8]:
        """Draw `figure` as an image."""
        # kaleido reads the command line of the running program when it is imported.
        import kaleido

        # One browser stays open between frames: starting one for each frame takes over a second.
        kaleido.start_sync_server(silence_warnings=True)
        png = kaleido.calc_fig_sync(self.figure(), opts={"format": "png"})
        return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))

    def close(self) -> None:
        """Stop the browser that `render` started."""
        # Only a program that rendered has imported kaleido; the browser is shared by every env of the program.
        kaleido = sys.modules.get("kaleido")
        if kaleido is not None:
            kaleido.stop_sync_server(silence_warnings=True)
