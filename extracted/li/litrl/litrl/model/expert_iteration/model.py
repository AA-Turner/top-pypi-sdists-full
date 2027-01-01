from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Optional, cast

import numpy as np
import numpy.typing as npt
import torch
from gymnasium.spaces import Box, Discrete
from huggingface_hub import hf_hub_download
from torch.distributions import Categorical
from torchrl.data.replay_buffers.replay_buffers import TensorDictReplayBuffer

from litrl.algo.mcts.mcts_config import MCTSConfig
from litrl.algo.mcts.selection import PuctSelection, Selection, UcbSelection
from litrl.common.buffer_loader import BufferLoader
from litrl.common.dummy_loader import DummyLoader
from litrl.common.replay_storage import FilledMemmapStorage
from litrl.env.make import make_env, make_opponent
from litrl.env.static_opponent import StaticOpponentEnv
from litrl.env.typing import SingleAgentEnv
from litrl.model.base_module import LitRLModule
from litrl.model.expert_iteration.actor import Actor
from litrl.model.expert_iteration.agents import ActorPrior, ExpertIterationEvaluator
from litrl.model.expert_iteration.critic import Critic
from litrl.model.expert_iteration.experience import Experience
from litrl.model.expert_iteration.gen_dataset import DATASET_REPO_TYPE, gen_dataset
from litrl.model.expert_iteration.self_play import self_play
from litrl.model.phase_timer import Phase
from litrl.schema.callback import Metric
from litrl.schema.model import ExpertIterationConfigSchema, SelectionRule

if TYPE_CHECKING:
    from lightning.pytorch.utilities.types import OptimizerLRScheduler
    from tensordict import TensorDictBase
    from torch.utils.data import DataLoader

    from litrl.common.agent import Agent
    from litrl.env.env import Env
    from litrl.schema.env import EnvSchema

ObsType = npt.NDArray[np.float64]
Mask = Optional[npt.NDArray[np.int8]]
ProcessedObsType = torch.Tensor
ActionType = np.int64
InfoType = Dict[str, Any]
EnvType = SingleAgentEnv[Any, Any]


class ExpertIteration(LitRLModule[ExpertIterationConfigSchema[EnvType]]):
    """Train an actor and a critic (the apprentices) on the games of a tree search they guide (the expert).

    Expert Iteration (Anthony et al., 2017), inspired by AlphaGo.
    """

    hub_version = 3

    def __init__(
        self,
        cfg: ExpertIterationConfigSchema[EnvType],
        env_cfg: EnvSchema,
    ) -> None:
        self.save_hyperparameters()
        super().__init__()
        self.automatic_optimization = False
        self.cfg = cfg
        self.env_cfg = env_cfg
        torch.manual_seed(self.cfg.seed)
        # Each opponent and the dataset's two agents draw from their own stream: seed + 1, seed + 2, ...
        val_opponent_generators = [
            np.random.default_rng(self.cfg.seed + 5 + index) for index in range(len(self.cfg.val_opponents))
        ]
        self.opponent_generators = [np.random.default_rng(self.cfg.seed + 2), *val_opponent_generators]
        self.self_play_generator = np.random.default_rng(self.cfg.seed + 1)
        self.val_env = make_env(env_cfg, val=True, opponent_np_random=self.opponent_generators[0])

        self.actor_criterion = torch.nn.CrossEntropyLoss()
        self.critic_criterion = torch.nn.MSELoss()
        self.opponents: dict[str, Agent[Any, int]] = {
            opponent.name: make_opponent(opponent, np_random)
            for opponent, np_random in zip(self.cfg.val_opponents, val_opponent_generators, strict=True)
        }
        action_space = self.val_env.action_space
        obs_space = self.val_env.observation_space
        if not isinstance(action_space, Discrete):
            raise TypeError(action_space, "env action_space is not Discrete")
        if not isinstance(obs_space, Box):
            msg = f"{obs_space} env observation space is not a Box"
            raise TypeError(
                msg,
            )
        n_actions = int(action_space.n)
        obs_shape = obs_space.shape
        obs_size = 1
        for s in obs_shape:
            obs_size *= s
        self.actor = Actor(obs_size, self.cfg.hidden_size, n_actions, self.cfg.n_hidden_layers)
        self.critic = Critic(obs_size, self.cfg.hidden_size, self.cfg.n_hidden_layers)
        self.buffer = TensorDictReplayBuffer(
            storage=FilledMemmapStorage(max_size=self.cfg.buffer.max_size),
            batch_size=self.cfg.buffer.batch_size,
        )

    def _generators(self) -> list[np.random.Generator]:
        val_env = cast("Env[Any, Any]", self.val_env)
        return [*val_env.generators(), *self.opponent_generators, self.self_play_generator]

    def teardown(self, stage: str) -> None:
        self.val_env.close()
        super().teardown(stage)

    def configure_optimizers(self) -> OptimizerLRScheduler:
        return (
            torch.optim.Adam(self.actor.parameters(), lr=self.cfg.lr),
            torch.optim.Adam(self.critic.parameters(), lr=self.cfg.lr),
        )

    def on_train_epoch_start(self) -> None:
        """Add the games the critic's search plays against itself to the training data."""
        if self.cfg.self_play_games > 0:
            with self.phase_timer.phase(Phase.SELF_PLAY, self.device):
                experience = self_play(
                    self._self_play_mcts_config(),
                    games=self.cfg.self_play_games,
                    np_random=self.self_play_generator,
                )
                self.buffer.extend(experience.to_tensordict())
            # The number of moves a search spreads its simulations over: 1 when all go to one move, k when k share them.
            effective_moves = Categorical(probs=experience.visits).entropy().exp().mean()
            self.log("self_play_effective_moves", effective_moves, batch_size=1)
            self.log("self_play_game_length", len(experience) / self.cfg.self_play_games, batch_size=1)

    def _self_play_mcts_config(self) -> MCTSConfig:
        """Return the search settings of the self-play games, with copies of the networks as they are now.

        The search runs on the CPU: it evaluates one position at a time, which is slower on a GPU.
        `Module.cpu()` moves the module it is called on, so the search gets copies and training keeps its device.
        """
        selection: Selection
        match self.cfg.self_play_selection:
            case SelectionRule.UCB:
                selection = UcbSelection(exploration_coef=self.cfg.self_play_exploration)
            case SelectionRule.PUCT:
                selection = PuctSelection(
                    ActorPrior(copy.deepcopy(self.actor).cpu(), temperature=self.cfg.self_play_prior_temperature),
                    exploration_coef=self.cfg.self_play_exploration,
                )
        return MCTSConfig(
            simulations=self.cfg.self_play_simulations,
            evaluation_strategy=ExpertIterationEvaluator(copy.deepcopy(self.critic).cpu()),
            selection=selection,
        )

    def training_step(self, tensordict: TensorDictBase, _: int) -> None:
        # The buffer stores plain tensordicts: torchrl can neither sample nor checkpoint tensorclass storage.
        batch = Experience.from_tensordict(tensordict.exclude("index"))
        actor_optimizer, critic_optimizer = cast(List[torch.optim.Optimizer], self.optimizers())
        predicted_distribution = self.actor(batch.obs.squeeze(1).float())
        target_distribution = batch.visits.squeeze(1)
        actor_loss: torch.Tensor = self.actor_criterion(
            predicted_distribution,
            target_distribution,
        )
        self.log("actor_loss", value=actor_loss, prog_bar=True)
        self.log("actor_effective_moves", Categorical(logits=predicted_distribution.detach()).entropy().exp().mean())
        actor_optimizer.zero_grad()
        self.manual_backward(actor_loss)
        actor_optimizer.step()

        predicted_winrate = self.critic(batch.obs.squeeze(1).float())
        critic_loss: torch.Tensor = self.critic_criterion(
            predicted_winrate,
            batch.root_value.float(),
        )
        self.log("critic_loss", value=critic_loss, prog_bar=True)
        critic_optimizer.zero_grad()
        self.manual_backward(critic_loss)
        critic_optimizer.step()

    def train_dataloader(self) -> BufferLoader:
        # A resumed run already holds the dataset of its checkpoint.
        if len(self.buffer) == 0:
            if self.cfg.dataset is None:
                experience = gen_dataset(
                    buffer_size=self.cfg.warm_start_steps,
                    simulations=self.cfg.dataset_simulations,
                    exploration_coef=self.cfg.dataset_exploration,
                    seed=self.cfg.seed + 3,
                )
            else:
                experience = self._published_experience(self.cfg.dataset)
            self.buffer.extend(experience.to_tensordict())
        return BufferLoader(self.buffer)

    @staticmethod
    def _published_experience(dataset: str) -> Experience:
        """Fetch an MCTS dataset from the Hugging Face dataset repository."""
        path = hf_hub_download(repo_id=os.environ["HF_DATASET_REPO"], repo_type=DATASET_REPO_TYPE, filename=dataset)
        with Path(path).open("rb") as f:
            # The dataset is a pickled tensorclass from our own HF dataset repo, not a plain state dict.
            experience: Experience = torch.load(f, weights_only=False)  # nosec B614
        return experience

    def val_dataloader(self) -> DataLoader[Generator[None, None, None]]:
        """Return a dummy dataset that will be ignored."""
        return DummyLoader()

    def _play_validation_game(self, agent: torch.nn.Module) -> float:
        """Play the agent from the start of a game of the validation env and return the game's reward."""
        terminated, truncated = False, False
        while not (terminated or truncated):
            # Agents read the two-player env, where the player to move is known.
            action = agent.get_action(self.val_env.unwrapped)  # type: ignore[operator]
            _, _, terminated, truncated, info = self.val_env.step(action)
        return float(info["episode"]["r"])

    def _log_validation_losses(self) -> None:
        """Log the losses on self-play games that are never trained on.

        Next to `actor_loss` and `critic_loss` of the training batches, they tell memorising the buffer from learning
        the game: the training losses fall in both cases, these only in the second.
        """
        experience = self_play(
            self._self_play_mcts_config(),
            games=self.cfg.val_self_play_games,
            np_random=self.self_play_generator,
        ).to(self.device)
        obs = experience.obs.squeeze(1).float()
        actor_loss = self.actor_criterion(self.actor(obs), experience.visits.squeeze(1))
        critic_loss = self.critic_criterion(self.critic(obs), experience.root_value.float())
        self.log("val_actor_loss", actor_loss, batch_size=1)
        self.log("val_critic_loss", critic_loss, batch_size=1)

    @torch.no_grad()
    def validation_step(self, batch: Any) -> None:
        """Play the opponents that are due this epoch, and log the mean rewards when that is all of them."""
        del batch
        if self.cfg.val_self_play_games > 0:
            self._log_validation_losses()
        rewards: dict[str, list[float]] = {"actor": [], "critic": []}
        val_env = cast(StaticOpponentEnv[Any, Any], self.val_env)
        epoch_opponents = [cfg for cfg in self.cfg.val_opponents if (self.current_epoch + 1) % cfg.every_n_epochs == 0]
        for opponent_cfg in epoch_opponents:
            opponent_name = opponent_cfg.name
            val_env.opponent = self.opponents[opponent_name]
            # eval actor
            agents = {"actor": self.actor, "critic": self.critic}
            for agent_name, agent in agents.items():
                pairing_reward = 0.0
                seat_rewards: dict[str, list[float]] = {"player_0": [], "player_1": []}
                for game in range(self.cfg.val_episodes):
                    self.val_env.reset(
                        seed=self.cfg.seed if game == 0 else None,  # once per pairing: the same games every epoch
                        options={
                            "agent_starts": game % 2 == 0,  # the seats take turns, so each gets half the games
                            "name_prefix": f"{agent_name}_{opponent_name}",
                            "epoch": self.current_epoch,
                            "record": game == 0,  # one video per pairing
                        },
                    )
                    seat = val_env.agent_seat
                    reward = self._play_validation_game(agent)
                    pairing_reward += reward / self.cfg.val_episodes
                    seat_rewards[seat].append(reward)
                self.log(
                    f"{agent_name}_reward_{opponent_name}",
                    torch.tensor(pairing_reward),
                    prog_bar=False,
                    batch_size=1,
                )
                for seat, seat_games in seat_rewards.items():
                    if seat_games:  # a single game per pairing leaves the second seat without one
                        seat_reward = torch.tensor(np.mean(seat_games))
                        self.log(f"{agent_name}_reward_{opponent_name}_{seat}", seat_reward, batch_size=1)
                rewards[agent_name].append(pairing_reward)
        if len(epoch_opponents) < len(self.cfg.val_opponents):
            return  # a mean over some of the opponents does not compare with the mean over all
        for agent_name, pairing_rewards in rewards.items():
            self.log(
                f"{agent_name}_reward",
                torch.tensor(np.mean(pairing_rewards)),
                prog_bar=True,
                batch_size=1,
            )
        self.log(
            Metric.VAL_REWARD.value,
            torch.tensor(np.mean(list(rewards.values()))),
            prog_bar=False,
            batch_size=1,
        )
