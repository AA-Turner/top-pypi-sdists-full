# Deep Transformer Q-Networks (DTQN)
# Esslinger, Platt, Amato (Northeastern University) - https://arxiv.org/abs/2206.01078
#
# Soft Mellowmax operator:
#   Vucetic et al. (ICLR 2027 submission) - https://arxiv.org/abs/2610.32855
#   Gan, Zhang, Tan (AAAI 2021) - https://arxiv.org/abs/2012.09456

from __future__ import annotations

import math
from contextlib import contextmanager
from copy import deepcopy
from functools import partial
from typing import Callable, NamedTuple

import torch
from torch import nn, cat, stack, Tensor
from torch.nn import Module, ModuleList
import torch.nn.functional as F
from torch.distributions import Categorical, Normal

import einx
from einops import rearrange
from torch_einops_utils import lens_to_mask, temp_eval

from x_transformers.autoregressive_wrapper import eval_decorator
from x_transformers.continuous import ContinuousTransformerWrapper
from x_transformers.multi_input import MultiInputTransformerWrapper
from x_transformers.x_transformers import (
    TransformerWrapper,
    LayerIntermediates,
    AbsolutePositionalEmbedding
)

# helpers

def exists(val):
    return val is not None

def default(val, d):
    if exists(val):
        return val
    return d() if not isinstance(d, Module) and callable(d) else d

def freeze_all_layers_(module: Module):
    for param in module.parameters():
        param.requires_grad = False

def get_obs_shape_and_device(obs: Tensor | dict[str, Tensor]) -> tuple[int, int, torch.device]:
    if isinstance(obs, dict):
        first = next(iter(obs.values()))
        return first.shape[0], first.shape[1], first.device
    return obs.shape[0], obs.shape[1], obs.device

def slice_obs(obs: Tensor | dict[str, Tensor], slc: slice) -> Tensor | dict[str, Tensor]:
    if isinstance(obs, dict):
        return {k: v[:, slc] for k, v in obs.items()}
    return obs[:, slc]

def is_unbatched_obs(
    obs: Tensor | dict[str, Tensor],
    net: Module
) -> bool:
    if isinstance(obs, dict):
        return next(iter(obs.values())).ndim == 1
    if isinstance(net, ContinuousTransformerWrapper):
        return obs.ndim == 2
    return obs.ndim == 1

def unsqueeze_obs_batch(obs: Tensor | dict[str, Tensor]) -> Tensor | dict[str, Tensor]:
    if isinstance(obs, dict):
        return {k: v.unsqueeze(0) for k, v in obs.items()}
    return obs.unsqueeze(0)

def resolve_mask(
    mask: Tensor | None,
    lens: Tensor | None,
    batch: int,
    seq_len: int,
    device: torch.device
) -> Tensor | None:
    assert not (exists(mask) and exists(lens)), 'either `mask` or `lens` can be passed in, but not both'

    if exists(lens):
        assert lens.ndim == 1 and lens.shape[0] == batch, f'expected lens of shape ({batch},), got {tuple(lens.shape)}'
        mask = lens_to_mask(lens.to(device), max_len = seq_len)

    if not exists(mask):
        return None

    assert mask.shape == (batch, seq_len), f'expected mask of shape ({batch}, {seq_len}), got {tuple(mask.shape)}'
    return mask.to(device = device, dtype = torch.bool)

# Soft Mellowmax operator (Vucetic et al., ICLR 2027 Table 1; Gan et al., AAAI 2021 Eq. 5)

def soft_mellowmax(
    q_values: Tensor,
    omega: float,
    alpha: float = 1.,
    ref_q_values: Tensor | None = None,
    dim: int = -1
) -> Tensor:
    """
    Overflow-free Soft Mellowmax operator in log space:
        sm_{omega, alpha}(Q) = (1 / omega) * log sum_a pi_ref(a) * exp(omega * Q_a)
    where pi_ref(a) = softmax(alpha * Q_ref)_a.

    Special cases:
        - alpha = 0: standard Mellowmax (Asadi & Littman, 2017)
        - omega -> inf: hard max_a Q_a
        - ref_q_values = q_values: (lse((alpha + omega) * Q) - lse(alpha * Q)) / omega
    """
    assert omega > 0., '`omega` must be strictly positive'

    orig_dtype = q_values.dtype
    q = q_values.float()
    ref_q = default(ref_q_values, q_values).float()

    log_pi_ref = F.log_softmax(alpha * ref_q, dim = dim)
    val = torch.logsumexp(log_pi_ref + omega * q, dim = dim) / omega
    return val.to(orig_dtype)

# return types

class QTransformerIntermediates(NamedTuple):
    q_values: Tensor
    chosen_q: Tensor
    td_targets: Tensor
    td_errors: Tensor

# Q-value head

class QHead(Module):
    def __init__(
        self,
        dim: int,
        num_actions: int,
        hidden_dim: int | None = None,
        dueling: bool = False,
        activation: Module | None = None
    ):
        super().__init__()
        hidden_dim = default(hidden_dim, dim)
        act_fn = lambda: deepcopy(activation) if exists(activation) else nn.ReLU()

        self.dueling = dueling

        if not dueling:
            self.net = nn.Sequential(
                nn.Linear(dim, hidden_dim),
                act_fn(),
                nn.Linear(hidden_dim, num_actions)
            )
        else:
            self.to_value = nn.Sequential(
                nn.Linear(dim, hidden_dim),
                act_fn(),
                nn.Linear(hidden_dim, 1)
            )
            self.to_advantage = nn.Sequential(
                nn.Linear(dim, hidden_dim),
                act_fn(),
                nn.Linear(hidden_dim, num_actions)
            )

    def forward(self, x: Tensor) -> Tensor:
        if not self.dueling:
            return self.net(x)

        value = self.to_value(x)
        advantage = self.to_advantage(x)
        return value + advantage - advantage.mean(dim = -1, keepdim = True)

# bundled Q-network (backbone + optional previous-action embedding + Q-head)

class QNetwork(Module):
    def __init__(
        self,
        net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper,
        *,
        num_actions: int,
        q_head: Module,
        cond_on_prev_action: bool = False
    ):
        super().__init__()
        self.net = net
        self.num_actions = num_actions
        self.no_action_id = num_actions
        self.cond_on_prev_action = cond_on_prev_action

        if cond_on_prev_action:
            emb_dim = getattr(net, 'emb_dim', net.attn_layers.dim)
            self.prev_action_embed = nn.Embedding(num_actions + 1, emb_dim)
            nn.init.zeros_(self.prev_action_embed.weight[self.no_action_id])
        else:
            self.prev_action_embed = None

        self.to_q_values = q_head

    def forward(
        self,
        obs: Tensor | dict[str, Tensor],
        prev_actions: Tensor | None = None,
        mask: Tensor | None = None,
        cache: LayerIntermediates | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        batch, seq_len, device = get_obs_shape_and_device(obs)

        if self.cond_on_prev_action:
            if not exists(prev_actions):
                assert seq_len == 1, '`prev_actions` must be provided when `cond_on_prev_action = True` and sequence length > 1'
                prev_actions = torch.full((batch, seq_len), self.no_action_id, device = device, dtype = torch.long)
            else:
                assert prev_actions.shape == (batch, seq_len), f'expected prev_actions of shape ({batch}, {seq_len}), got {tuple(prev_actions.shape)}'
                prev_actions = prev_actions.long()
                prev_actions = torch.where(prev_actions < 0, self.no_action_id, prev_actions)

            action_embeds = self.prev_action_embed(prev_actions)
            existing_sum_embeds = kwargs.pop('sum_embeds', None)
            kwargs['sum_embeds'] = action_embeds + existing_sum_embeds if exists(existing_sum_embeds) else action_embeds

        out = self.net(
            obs,
            mask = mask,
            cache = cache,
            return_embeddings = True,
            return_intermediates = return_intermediates,
            **kwargs
        )

        if return_intermediates:
            embeds, intermediates = out
            return self.to_q_values(embeds), intermediates

        return self.to_q_values(out)

# main wrapper class

class QTransformerWrapper(Module):
    """
    Deep Transformer Q-Network (DTQN) wrapper for causal x-transformers models,
    with optional Soft Mellowmax value backup for treating Q-value overestimation bias.

    Wraps a causal `ContinuousTransformerWrapper`, `TransformerWrapper`, or
    `MultiInputTransformerWrapper` (built with `Decoder`), adds a Q-value projection
    head and frozen target network, and trains with Q-learning / Double DQN /
    Soft Mellowmax over all intermediate timesteps in the observation history.

    References:
        - DTQN: Esslinger, Platt, Amato (2022) - https://arxiv.org/abs/2206.01078
        - Soft Mellowmax: Vucetic et al. (ICLR 2027) - https://arxiv.org/abs/2610.32855
          & Gan, Zhang, Tan (AAAI 2021) - https://arxiv.org/abs/2012.09456
    """

    def __init__(
        self,
        net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper,
        *,
        num_actions: int,
        discount_factor: float = 0.99,
        double_q: bool = True,
        dueling: bool = False,
        cond_on_prev_action: bool = False,
        intermediate_q_steps: int | None = None,
        soft_mellowmax_omega: float | None = None,
        soft_mellowmax_alpha: float = 1.,
        q_head: Module | None = None,
        q_head_hidden_dim: int | None = None,
        q_head_activation: Module | None = None,
        huber_loss_beta: float | None = None,
        loss_fn: Callable[[Tensor, Tensor], Tensor] | None = None,
        equal_loss_weight_batch: bool = False,
        target_tau: float = 1.,
        max_seq_len: int | None = None
    ):
        super().__init__()
        assert hasattr(net, 'attn_layers') and net.attn_layers.causal, 'QTransformerWrapper requires a causal transformer decoder (use `Decoder`)'
        assert num_actions >= 2, '`num_actions` must be at least 2'
        assert 0. <= discount_factor <= 1., '`discount_factor` must be in [0, 1]'
        assert 0. < target_tau <= 1., '`target_tau` must be in (0, 1]'
        assert not exists(intermediate_q_steps) or intermediate_q_steps >= 1, '`intermediate_q_steps` must be >= 1'
        assert not exists(soft_mellowmax_omega) or soft_mellowmax_omega > 0., '`soft_mellowmax_omega` must be > 0'
        assert not (exists(huber_loss_beta) and exists(loss_fn)), 'either `huber_loss_beta` or `loss_fn` can be passed in, but not both'
        assert not (exists(q_head) and (dueling or exists(q_head_hidden_dim) or exists(q_head_activation))), \
            'do not pass `dueling`, `q_head_hidden_dim`, or `q_head_activation` alongside a custom `q_head`'

        dim = net.attn_layers.dim

        self.num_actions = num_actions
        self.no_action_id = num_actions
        self.discount_factor = discount_factor
        self.double_q = double_q
        self.cond_on_prev_action = cond_on_prev_action
        self.intermediate_q_steps = intermediate_q_steps
        self.soft_mellowmax_omega = soft_mellowmax_omega
        self.soft_mellowmax_alpha = soft_mellowmax_alpha
        self.equal_loss_weight_batch = equal_loss_weight_batch
        self.target_tau = target_tau
        self.max_seq_len = default(max_seq_len, getattr(net, 'max_seq_len', None))

        if not exists(q_head):
            q_head = QHead(
                dim = dim,
                num_actions = num_actions,
                hidden_dim = q_head_hidden_dim,
                dueling = dueling,
                activation = q_head_activation
            )

        self.online_net = QNetwork(
            net,
            num_actions = num_actions,
            q_head = q_head,
            cond_on_prev_action = cond_on_prev_action
        )

        self.target_net = deepcopy(self.online_net)
        freeze_all_layers_(self.target_net)
        self.target_net.eval()

        # loss function (default: unreduced MSE as in DTQN Eq. 2 / Algorithm 1)

        if exists(loss_fn):
            self.loss_fn = loss_fn
        elif exists(huber_loss_beta):
            self.loss_fn = partial(F.smooth_l1_loss, beta = huber_loss_beta, reduction = 'none')
        else:
            self.loss_fn = partial(F.mse_loss, reduction = 'none')

    @property
    def net(self):
        return self.online_net.net

    def online_parameters(self):
        return self.online_net.parameters()

    def train(self, mode: bool = True):
        super().train(mode)
        self.target_net.eval()
        return self

    @torch.no_grad()
    def update_target_network(self, tau: float | None = None):
        tau = default(tau, self.target_tau)
        assert 0. < tau <= 1., '`tau` must be in (0, 1]'

        for target_param, online_param in zip(self.target_net.parameters(), self.online_net.parameters()):
            if tau == 1.:
                target_param.data.copy_(online_param.data)
            else:
                target_param.data.lerp_(online_param.data, tau)

        for target_buf, online_buf in zip(self.target_net.buffers(), self.online_net.buffers()):
            target_buf.data.copy_(online_buf.data)

    def q_values(
        self,
        obs: Tensor | dict[str, Tensor],
        prev_actions: Tensor | None = None,
        *,
        mask: Tensor | None = None,
        cache: LayerIntermediates | None = None,
        use_target: bool = False,
        return_intermediates: bool = False,
        **kwargs
    ):
        q_net = self.target_net if use_target else self.online_net
        return q_net(
            obs,
            prev_actions = prev_actions,
            mask = mask,
            cache = cache,
            return_intermediates = return_intermediates,
            **kwargs
        )

    @torch.no_grad()
    @eval_decorator
    def select_action(
        self,
        obs: Tensor | dict[str, Tensor],
        prev_actions: Tensor | None = None,
        *,
        epsilon: float = 0.,
        temperature: float = 0.,
        mask: Tensor | None = None,
        cache: LayerIntermediates | None = None,
        return_q_values: bool = False,
        return_intermediates: bool = False,
        **kwargs
    ):
        assert 0. <= epsilon <= 1., '`epsilon` must be in [0, 1]'
        assert temperature >= 0., '`temperature` must be >= 0'

        no_batch = is_unbatched_obs(obs, self.net)

        if no_batch:
            obs = unsqueeze_obs_batch(obs)

            if exists(prev_actions):
                prev_actions = prev_actions.unsqueeze(0)

            if exists(mask):
                mask = mask.unsqueeze(0)

        batch, seq_len, device = get_obs_shape_and_device(obs)

        # truncate history to max_seq_len when not decoding with a kv cache

        if not exists(cache) and exists(self.max_seq_len) and seq_len > self.max_seq_len:
            slc = slice(-self.max_seq_len, None)
            obs = slice_obs(obs, slc)

            if exists(prev_actions):
                prev_actions = prev_actions[:, slc]

            if exists(mask):
                mask = mask[:, slc]

            seq_len = self.max_seq_len

        out = self.online_net(
            obs,
            prev_actions = prev_actions,
            mask = mask,
            cache = cache,
            return_intermediates = return_intermediates,
            **kwargs
        )

        if return_intermediates:
            q_vals, intermediates = out
        else:
            q_vals, intermediates = out, None

        # select Q-values from the last valid timestep

        if exists(mask):
            mask = mask.to(device = device, dtype = torch.bool)
            seq_idx = torch.arange(seq_len, device = device)
            last_indices = torch.where(mask, seq_idx, -1).amax(dim = -1).clamp(min = 0)
            last_q = einx.get_at('b [t] a, b -> b a', q_vals, last_indices)
        else:
            last_q = q_vals[:, -1]

        # greedy or Boltzmann action selection + epsilon-greedy exploration

        if temperature > 0.:
            actions = Categorical(logits = last_q / temperature).sample()
        else:
            actions = last_q.argmax(dim = -1)

        if epsilon > 0.:
            random_actions = torch.randint(0, self.num_actions, (batch,), device = device)
            explore_mask = torch.rand((batch,), device = device) < epsilon
            actions = torch.where(explore_mask, random_actions, actions)

        if no_batch:
            actions = actions.squeeze(0)
            last_q = last_q.squeeze(0)

        if return_q_values and return_intermediates:
            return actions, last_q, intermediates
        if return_q_values:
            return actions, last_q
        if return_intermediates:
            return actions, intermediates

        return actions

    def _prepare_prev_actions(
        self,
        actions_safe: Tensor,
        mask: Tensor | None,
        first_prev_action: Tensor | None,
        batch: int,
        device: torch.device
    ) -> tuple[Tensor, Tensor, Tensor]:
        if exists(first_prev_action):
            assert first_prev_action.shape == (batch,), f'expected first_prev_action of shape ({batch},), got {tuple(first_prev_action.shape)}'
            first_prev = first_prev_action.to(device = device, dtype = torch.long)
            first_prev = torch.where(first_prev < 0, self.no_action_id, first_prev)
        else:
            first_prev = torch.full((batch,), self.no_action_id, device = device, dtype = torch.long)

        first_prev = rearrange(first_prev, 'b -> b 1')

        clean_actions = actions_safe
        if exists(mask):
            clean_actions = torch.where(mask, clean_actions, self.no_action_id)

        prev_full = cat((first_prev, clean_actions), dim = 1)
        prev_curr = prev_full[:, :-1]
        prev_next = clean_actions
        return prev_full, prev_curr, prev_next

    def _compute_next_q_values(
        self,
        target_next_q: Tensor,
        online_next_q: Tensor | None = None
    ) -> Tensor:
        if exists(self.soft_mellowmax_omega):
            return soft_mellowmax(
                target_next_q,
                omega = self.soft_mellowmax_omega,
                alpha = self.soft_mellowmax_alpha,
                ref_q_values = online_next_q if self.double_q else None,
                dim = -1
            )

        if self.double_q:
            assert exists(online_next_q)
            next_actions = online_next_q.argmax(dim = -1)
            return einx.get_at('b t [a], b t -> b t', target_next_q, next_actions)

        return target_next_q.amax(dim = -1)

    def forward(
        self,
        obs: Tensor | dict[str, Tensor],
        actions: Tensor,
        rewards: Tensor,
        dones: Tensor,
        next_obs: Tensor | dict[str, Tensor] | None = None,
        *,
        mask: Tensor | None = None,
        lens: Tensor | None = None,
        first_prev_action: Tensor | None = None,
        weights: Tensor | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        batch, obs_len, device = get_obs_shape_and_device(obs)

        assert actions.ndim == 2 and rewards.ndim == 2 and dones.ndim == 2, 'actions, rewards, and dones must have shape (batch, seq_len)'
        seq_len = actions.shape[1]
        assert actions.shape == rewards.shape == dones.shape == (batch, seq_len), 'actions, rewards, and dones must all have shape (batch, seq_len)'

        if exists(next_obs):
            next_batch, next_obs_len, _ = get_obs_shape_and_device(next_obs)
            assert obs_len == seq_len and next_batch == batch and next_obs_len == seq_len, \
                f'when `next_obs` is provided, `obs` and `next_obs` must match transitions shape ({batch}, {seq_len})'
        else:
            assert obs_len == seq_len + 1, \
                f'when `next_obs` is omitted, `obs` must have length seq_len + 1 ({seq_len + 1}), got {obs_len}'

        # resolve padding mask

        mask = resolve_mask(mask, lens, batch, seq_len, device)

        # sanitize actions for gather and optional action conditioning

        actions = actions.long()
        actions_safe = actions.clamp(min = 0)
        rewards = rewards.float()
        not_done = 1. - dones.to(rewards.dtype)

        prev_full = prev_curr = prev_next = None
        if self.cond_on_prev_action:
            prev_full, prev_curr, prev_next = self._prepare_prev_actions(
                actions_safe, mask, first_prev_action, batch, device
            )

        # compute online Q-values and next-step Bellman bootstrap values
        # relative / rotary / sinusoidal / no pos emb can run a single (T + 1) pass directly;
        # learned absolute pos emb uses DTQN Algorithm 1's two-pass sliding window so position T
        # is never evaluated untrained on the bootstrap target

        has_learned_abs_pos_emb = isinstance(getattr(self.net, 'pos_emb', None), AbsolutePositionalEmbedding)
        use_single_pass = not exists(next_obs) and not has_learned_abs_pos_emb

        if use_single_pass:
            obs_mask = F.pad(mask, (1, 0), value = True) if exists(mask) else None

            q_all = self.online_net(
                obs,
                prev_actions = prev_full,
                mask = obs_mask,
                **kwargs
            )
            q_preds = q_all[:, :-1]

            with torch.no_grad():
                self.target_net.eval()
                target_q_all = self.target_net(
                    obs,
                    prev_actions = prev_full,
                    mask = obs_mask,
                    **kwargs
                )
                target_next_q = target_q_all[:, 1:]
                online_next_q = q_all[:, 1:].detach() if self.double_q else None
                next_q_values = self._compute_next_q_values(target_next_q, online_next_q)
        else:
            if exists(next_obs):
                curr_obs = obs
            else:
                curr_obs = slice_obs(obs, slice(None, -1))
                next_obs = slice_obs(obs, slice(1, None))

            q_preds = self.online_net(
                curr_obs,
                prev_actions = prev_curr,
                mask = mask,
                **kwargs
            )

            with torch.no_grad():
                self.target_net.eval()
                target_next_q = self.target_net(
                    next_obs,
                    prev_actions = prev_next,
                    mask = mask,
                    **kwargs
                )

                online_next_q = None
                if self.double_q:
                    with temp_eval(self.online_net):
                        online_next_q = self.online_net(
                            next_obs,
                            prev_actions = prev_next,
                            mask = mask,
                            **kwargs
                        )

                next_q_values = self._compute_next_q_values(target_next_q, online_next_q)

        # gather Q-values for taken actions and compute Bellman targets

        chosen_q = einx.get_at('b t [a], b t -> b t', q_preds, actions_safe)
        td_targets = (rewards + self.discount_factor * not_done * next_q_values).detach()

        # optionally slice to trailing `intermediate_q_steps` timesteps

        loss_mask = mask

        if exists(self.intermediate_q_steps):
            slc = slice(-self.intermediate_q_steps, None)
            chosen_q = chosen_q[:, slc]
            td_targets = td_targets[:, slc]

            if exists(loss_mask):
                loss_mask = loss_mask[:, slc]

            if exists(weights) and weights.ndim == 2:
                weights = weights[:, slc]

        # compute element-wise TD loss

        losses = self.loss_fn(chosen_q, td_targets)
        assert losses.shape == chosen_q.shape, f'loss_fn must return unreduced tensor of shape {tuple(chosen_q.shape)}, got {tuple(losses.shape)}'

        if exists(weights):
            weights = weights.to(device = device, dtype = losses.dtype)
            if weights.ndim == 1:
                assert weights.shape == (batch,)
                weights = rearrange(weights, 'b -> b 1')
            else:
                assert weights.shape == losses.shape
            losses = losses * weights

        if exists(loss_mask):
            losses = losses.masked_fill(~loss_mask, 0.)

            if self.equal_loss_weight_batch:
                row_counts = loss_mask.sum(dim = -1)
                valid_rows = row_counts > 0
                per_row_mean = losses.sum(dim = -1) / row_counts.clamp(min = 1.)
                loss = per_row_mean.masked_fill(~valid_rows, 0.).sum() / valid_rows.sum().clamp(min = 1.)
            else:
                loss = losses.sum() / loss_mask.sum().clamp(min = 1.)
        else:
            loss = losses.mean()

        if not return_intermediates:
            return loss

        td_errors = (td_targets - chosen_q).detach()
        if exists(loss_mask):
            td_errors = td_errors.masked_fill(~loss_mask, 0.)

        intermediates = QTransformerIntermediates(
            q_values = q_preds,
            chosen_q = chosen_q,
            td_targets = td_targets,
            td_errors = td_errors
        )
        return loss, intermediates


DTQNWrapper = QTransformerWrapper

# ============================================================================
# Continuous-Action Soft MellowMax Actor-Critic (SMM-AC) Transformer Wrapper
# Vucetic et al. (ICLR 2027 submission) - https://arxiv.org/abs/2610.32855
# ============================================================================

LOG_STD_MIN = -5.0
LOG_STD_MAX = 2.0

@contextmanager
def frozen_params(module: Module):
    prev = [p.requires_grad for p in module.parameters()]
    for p in module.parameters():
        p.requires_grad_(False)
    try:
        yield
    finally:
        for p, req in zip(module.parameters(), prev):
            p.requires_grad_(req)

def squashed_gaussian_log_prob(
    dist: Normal,
    pre_tanh_u: Tensor,
    action_scale: Tensor | None = None
) -> Tensor:
    # numerically stable log|det d(tanh(u))/du| = sum_j 2 * (log 2 - u_j - softplus(-2 u_j))
    log_det = 2. * (math.log(2.) - pre_tanh_u - F.softplus(-2. * pre_tanh_u))
    if exists(action_scale):
        log_det = log_det + action_scale.log()
    return (dist.log_prob(pre_tanh_u) - log_det).sum(dim = -1)

class SMMACCriticIntermediates(NamedTuple):
    q_values: Tensor
    td_targets: Tensor
    td_errors: Tensor
    kl_sample: Tensor

class SMMACPolicyIntermediates(NamedTuple):
    actor_loss: Tensor
    ref_loss: Tensor
    actor_q: Tensor
    kl_sample: Tensor
    ref_entropy: Tensor

class ContinuousQHead(Module):
    def __init__(
        self,
        dim: int,
        action_dim: int,
        hidden_dim: int | None = None,
        layernorm: bool = True,
        activation: Module | None = None
    ):
        super().__init__()
        hidden_dim = default(hidden_dim, dim)
        act = lambda: deepcopy(activation) if exists(activation) else nn.SiLU()

        layers: list[Module] = [nn.Linear(dim + action_dim, hidden_dim)]
        if layernorm:
            layers.append(nn.LayerNorm(hidden_dim))
        layers.append(act())
        layers.append(nn.Linear(hidden_dim, hidden_dim))
        if layernorm:
            layers.append(nn.LayerNorm(hidden_dim))
        layers.append(act())
        layers.append(nn.Linear(hidden_dim, 1))
        self.net = nn.Sequential(*layers)

    def forward(self, embeds: Tensor, actions: Tensor) -> Tensor:
        x = cat((embeds, actions), dim = -1)
        return self.net(x).squeeze(-1)

class SquashedGaussianHead(Module):
    def __init__(
        self,
        dim: int,
        action_dim: int,
        hidden_dim: int | None = None,
        log_std_min: float = LOG_STD_MIN,
        log_std_max: float = LOG_STD_MAX,
        activation: Module | None = None
    ):
        super().__init__()
        hidden_dim = default(hidden_dim, dim)
        act = deepcopy(activation) if exists(activation) else nn.SiLU()

        self.log_std_min = log_std_min
        self.log_std_max = log_std_max

        self.trunk = nn.Sequential(
            nn.Linear(dim, hidden_dim),
            act
        )
        self.to_mean = nn.Linear(hidden_dim, action_dim)
        self.to_log_std = nn.Linear(hidden_dim, action_dim)

    def forward(self, embeds: Tensor) -> tuple[Tensor, Tensor]:
        h = self.trunk(embeds)
        mean = self.to_mean(h)
        raw_log_std = self.to_log_std(h).tanh()
        log_std = self.log_std_min + 0.5 * (self.log_std_max - self.log_std_min) * (raw_log_std + 1.)
        return mean, log_std

class ContinuousBackbone(Module):
    def __init__(
        self,
        net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper,
        *,
        action_dim: int,
        cond_on_prev_action: bool = False
    ):
        super().__init__()
        self.net = net
        self.action_dim = action_dim
        self.cond_on_prev_action = cond_on_prev_action

        if cond_on_prev_action:
            emb_dim = getattr(net, 'emb_dim', net.attn_layers.dim)
            # no bias so zero previous action at step 0 adds exact zero embedding
            self.prev_action_proj = nn.Linear(action_dim, emb_dim, bias = False)
        else:
            self.prev_action_proj = None

    def encode(
        self,
        obs: Tensor | dict[str, Tensor],
        prev_actions: Tensor | None = None,
        mask: Tensor | None = None,
        cache: LayerIntermediates | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        batch, seq_len, device = get_obs_shape_and_device(obs)

        if self.cond_on_prev_action:
            if not exists(prev_actions):
                assert seq_len == 1, '`prev_actions` must be provided when `cond_on_prev_action = True` and sequence length > 1'
                prev_actions = torch.zeros((batch, seq_len, self.action_dim), device = device, dtype = torch.float32)
            else:
                assert prev_actions.shape == (batch, seq_len, self.action_dim), \
                    f'expected prev_actions of shape ({batch}, {seq_len}, {self.action_dim}), got {tuple(prev_actions.shape)}'
                prev_actions = prev_actions.float()

            action_embeds = self.prev_action_proj(prev_actions)
            existing_sum_embeds = kwargs.pop('sum_embeds', None)
            kwargs['sum_embeds'] = action_embeds + existing_sum_embeds if exists(existing_sum_embeds) else action_embeds

        return self.net(
            obs,
            mask = mask,
            cache = cache,
            return_embeddings = True,
            return_intermediates = return_intermediates,
            **kwargs
        )

class ContinuousCriticNetwork(ContinuousBackbone):
    def __init__(
        self,
        net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper,
        *,
        action_dim: int,
        num_q_heads: int = 2,
        q_head_hidden_dim: int | None = None,
        q_head_layernorm: bool = True,
        q_head_activation: Module | None = None,
        cond_on_prev_action: bool = False
    ):
        super().__init__(net, action_dim = action_dim, cond_on_prev_action = cond_on_prev_action)
        dim = net.attn_layers.dim
        self.q_heads = ModuleList([
            ContinuousQHead(
                dim = dim,
                action_dim = action_dim,
                hidden_dim = q_head_hidden_dim,
                layernorm = q_head_layernorm,
                activation = q_head_activation
            )
            for _ in range(num_q_heads)
        ])

    def q_from_embed(self, embeds: Tensor, actions: Tensor) -> Tensor:
        return stack([head(embeds, actions) for head in self.q_heads], dim = 0) # (num_q_heads, b, t)

class ContinuousPolicyNetwork(ContinuousBackbone):
    def __init__(
        self,
        net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper,
        *,
        action_dim: int,
        head_hidden_dim: int | None = None,
        head_activation: Module | None = None,
        cond_on_prev_action: bool = False
    ):
        super().__init__(net, action_dim = action_dim, cond_on_prev_action = cond_on_prev_action)
        dim = net.attn_layers.dim
        self.head = SquashedGaussianHead(
            dim = dim,
            action_dim = action_dim,
            hidden_dim = head_hidden_dim,
            activation = head_activation
        )

    def forward(
        self,
        obs: Tensor | dict[str, Tensor],
        prev_actions: Tensor | None = None,
        mask: Tensor | None = None,
        cache: LayerIntermediates | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        out = self.encode(
            obs,
            prev_actions = prev_actions,
            mask = mask,
            cache = cache,
            return_intermediates = return_intermediates,
            **kwargs
        )
        if return_intermediates:
            embeds, intermediates = out
            return self.head(embeds), intermediates
        return self.head(out)

class ContinuousQTransformerWrapper(Module):
    """
    Continuous-action Soft MellowMax Actor-Critic (SMM-AC) wrapper for causal x-transformers.

    Extends DTQN's causal sequence modeling and intermediate-timestep updates to continuous
    action spaces using Vucetic et al. (ICLR 2027, https://arxiv.org/abs/2610.32855):
      - Twin Q-heads critic Q_theta(h_t, a_t) with frozen Polyak target critic Q_{theta'}
      - Squashed-Gaussian actor pi_act(a_t | h_t) regularized via KL toward pi_ref
      - Slowly-updated squashed-Gaussian reference policy pi_ref(a_t | h_t) tracking softmax(alpha * Q)
      - Exact pre-tanh Jacobian cancellation in log(pi_act(a | h) / pi_ref(a | h))
    """

    def __init__(
        self,
        critic_net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper,
        *,
        action_dim: int,
        actor_net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper | None = None,
        ref_net: ContinuousTransformerWrapper | TransformerWrapper | MultiInputTransformerWrapper | None = None,
        action_low: float | Tensor = -1.,
        action_high: float | Tensor = 1.,
        discount_factor: float = 0.99,
        soft_mellowmax_omega: float = 10.,
        soft_mellowmax_alpha: float = 1.,
        num_q_heads: int = 2,
        cond_on_prev_action: bool = False,
        intermediate_q_steps: int | None = None,
        q_head_hidden_dim: int | None = None,
        q_head_layernorm: bool = True,
        q_head_activation: Module | None = None,
        policy_hidden_dim: int | None = None,
        policy_activation: Module | None = None,
        huber_loss_beta: float | None = None,
        loss_fn: Callable[[Tensor, Tensor], Tensor] | None = None,
        equal_loss_weight_batch: bool = False,
        target_tau: float = 0.005,
        max_seq_len: int | None = None
    ):
        super().__init__()
        assert hasattr(critic_net, 'attn_layers') and critic_net.attn_layers.causal, \
            'ContinuousQTransformerWrapper requires causal transformer decoder(s) (use `Decoder`)'
        assert action_dim >= 1, '`action_dim` must be >= 1'
        assert 0. <= discount_factor <= 1., '`discount_factor` must be in [0, 1]'
        assert soft_mellowmax_omega > 0., '`soft_mellowmax_omega` must be > 0'
        assert soft_mellowmax_alpha > 0., '`soft_mellowmax_alpha` must be > 0'
        assert num_q_heads >= 1, '`num_q_heads` must be >= 1'
        assert 0. < target_tau <= 1., '`target_tau` must be in (0, 1]'
        assert not exists(intermediate_q_steps) or intermediate_q_steps >= 1
        assert not (exists(huber_loss_beta) and exists(loss_fn))

        actor_net = default(actor_net, lambda: deepcopy(critic_net))
        assert hasattr(actor_net, 'attn_layers') and actor_net.attn_layers.causal

        self.action_dim = action_dim
        self.discount_factor = discount_factor
        self.omega = soft_mellowmax_omega
        self.alpha = soft_mellowmax_alpha
        self.num_q_heads = num_q_heads
        self.cond_on_prev_action = cond_on_prev_action
        self.intermediate_q_steps = intermediate_q_steps
        self.equal_loss_weight_batch = equal_loss_weight_batch
        self.target_tau = target_tau
        self.max_seq_len = default(max_seq_len, getattr(critic_net, 'max_seq_len', None))

        # action scaling buffers mapping (-1, 1) -> (action_low, action_high)

        low = torch.as_tensor(action_low, dtype = torch.float32).broadcast_to(action_dim).clone()
        high = torch.as_tensor(action_high, dtype = torch.float32).broadcast_to(action_dim).clone()
        assert (high > low).all(), '`action_high` must be strictly greater than `action_low`'

        self.register_buffer('action_scale', (high - low) * 0.5)
        self.register_buffer('action_bias', (high + low) * 0.5)

        # critic + frozen Polyak target critic

        self.critic = ContinuousCriticNetwork(
            critic_net,
            action_dim = action_dim,
            num_q_heads = num_q_heads,
            q_head_hidden_dim = q_head_hidden_dim,
            q_head_layernorm = q_head_layernorm,
            q_head_activation = q_head_activation,
            cond_on_prev_action = cond_on_prev_action
        )

        self.target_critic = deepcopy(self.critic)
        freeze_all_layers_(self.target_critic)
        self.target_critic.eval()

        # actor and slowly-updated reference policy (initialized identically so initial KL == 0)

        self.actor = ContinuousPolicyNetwork(
            actor_net,
            action_dim = action_dim,
            head_hidden_dim = policy_hidden_dim,
            head_activation = policy_activation,
            cond_on_prev_action = cond_on_prev_action
        )

        if exists(ref_net):
            assert hasattr(ref_net, 'attn_layers') and ref_net.attn_layers.causal
            self.ref_policy = ContinuousPolicyNetwork(
                ref_net,
                action_dim = action_dim,
                head_hidden_dim = policy_hidden_dim,
                head_activation = policy_activation,
                cond_on_prev_action = cond_on_prev_action
            )
        else:
            self.ref_policy = deepcopy(self.actor)

        # critic loss function

        if exists(loss_fn):
            self.loss_fn = loss_fn
        elif exists(huber_loss_beta):
            self.loss_fn = partial(F.smooth_l1_loss, beta = huber_loss_beta, reduction = 'none')
        else:
            self.loss_fn = partial(F.mse_loss, reduction = 'none')

    @property
    def net(self):
        return self.actor.net

    def critic_parameters(self):
        return self.critic.parameters()

    def actor_parameters(self):
        return self.actor.parameters()

    def ref_parameters(self):
        return self.ref_policy.parameters()

    def train(self, mode: bool = True):
        super().train(mode)
        self.target_critic.eval()
        return self

    def _scale_action(self, tanh_u: Tensor) -> Tensor:
        return tanh_u * self.action_scale + self.action_bias

    @torch.no_grad()
    def update_target_network(self, tau: float | None = None):
        tau = default(tau, self.target_tau)
        assert 0. < tau <= 1., '`tau` must be in (0, 1]'

        for target_param, online_param in zip(self.target_critic.parameters(), self.critic.parameters()):
            if tau == 1.:
                target_param.data.copy_(online_param.data)
            else:
                target_param.data.lerp_(online_param.data, tau)

        for target_buf, online_buf in zip(self.target_critic.buffers(), self.critic.buffers()):
            target_buf.data.copy_(online_buf.data)

    def _reduce_masked_loss(self, losses: Tensor, loss_mask: Tensor | None) -> Tensor:
        if not exists(loss_mask):
            return losses.mean()

        losses = losses.masked_fill(~loss_mask, 0.)
        if self.equal_loss_weight_batch:
            row_counts = loss_mask.sum(dim = -1)
            valid_rows = row_counts > 0
            per_row_mean = losses.sum(dim = -1) / row_counts.clamp(min = 1.)
            return per_row_mean.masked_fill(~valid_rows, 0.).sum() / valid_rows.sum().clamp(min = 1.)
        return losses.sum() / loss_mask.sum().clamp(min = 1.)

    def _prepare_prev_actions(
        self,
        actions: Tensor,
        mask: Tensor | None,
        first_prev_action: Tensor | None,
        batch: int,
        device: torch.device
    ) -> tuple[Tensor, Tensor, Tensor]:
        if exists(first_prev_action):
            assert first_prev_action.shape == (batch, self.action_dim)
            first_prev = first_prev_action.to(device = device, dtype = torch.float32)
        else:
            first_prev = torch.zeros((batch, self.action_dim), device = device, dtype = torch.float32)

        first_prev = rearrange(first_prev, 'b a -> b 1 a')
        clean_actions = actions.float()
        if exists(mask):
            clean_actions = clean_actions.masked_fill(~mask.unsqueeze(-1), 0.)

        prev_full = cat((first_prev, clean_actions), dim = 1)
        return prev_full, prev_full[:, :-1], clean_actions

    @torch.no_grad()
    @eval_decorator
    def select_action(
        self,
        obs: Tensor | dict[str, Tensor],
        prev_actions: Tensor | None = None,
        *,
        deterministic: bool = False,
        mask: Tensor | None = None,
        cache: LayerIntermediates | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        no_batch = is_unbatched_obs(obs, self.actor.net)

        if no_batch:
            obs = unsqueeze_obs_batch(obs)
            if exists(prev_actions):
                prev_actions = prev_actions.unsqueeze(0)
            if exists(mask):
                mask = mask.unsqueeze(0)

        batch, seq_len, device = get_obs_shape_and_device(obs)

        if not exists(cache) and exists(self.max_seq_len) and seq_len > self.max_seq_len:
            slc = slice(-self.max_seq_len, None)
            obs = slice_obs(obs, slc)
            if exists(prev_actions):
                prev_actions = prev_actions[:, slc]
            if exists(mask):
                mask = mask[:, slc]
            seq_len = self.max_seq_len

        out = self.actor(
            obs,
            prev_actions = prev_actions,
            mask = mask,
            cache = cache,
            return_intermediates = return_intermediates,
            **kwargs
        )

        if return_intermediates:
            (mean, log_std), intermediates = out
        else:
            (mean, log_std), intermediates = out, None

        if exists(mask):
            mask = mask.to(device = device, dtype = torch.bool)
            seq_idx = torch.arange(seq_len, device = device)
            last_indices = torch.where(mask, seq_idx, -1).amax(dim = -1).clamp(min = 0)
            mean = einx.get_at('b [t] a, b -> b a', mean, last_indices)
            log_std = einx.get_at('b [t] a, b -> b a', log_std, last_indices)
        else:
            mean = mean[:, -1]
            log_std = log_std[:, -1]

        if deterministic:
            u = mean
        else:
            u = Normal(mean, log_std.exp()).sample()

        actions = self._scale_action(u.tanh())

        if no_batch:
            actions = actions.squeeze(0)

        if return_intermediates:
            return actions, intermediates

        return actions

    def critic_loss(
        self,
        obs: Tensor | dict[str, Tensor],
        actions: Tensor,
        rewards: Tensor,
        dones: Tensor,
        next_obs: Tensor | dict[str, Tensor] | None = None,
        *,
        mask: Tensor | None = None,
        lens: Tensor | None = None,
        first_prev_action: Tensor | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        batch, obs_len, device = get_obs_shape_and_device(obs)

        assert actions.ndim == 3 and actions.shape[-1] == self.action_dim, \
            f'expected actions of shape ({batch}, seq_len, {self.action_dim}), got {tuple(actions.shape)}'
        seq_len = actions.shape[1]
        assert rewards.shape == dones.shape == (batch, seq_len)

        if exists(next_obs):
            next_batch, next_obs_len, _ = get_obs_shape_and_device(next_obs)
            assert obs_len == seq_len and next_batch == batch and next_obs_len == seq_len
        else:
            assert obs_len == seq_len + 1

        mask = resolve_mask(mask, lens, batch, seq_len, device)
        actions = actions.float()
        rewards = rewards.float()
        not_done = 1. - dones.to(rewards.dtype)

        prev_full = prev_curr = prev_next = None
        if self.cond_on_prev_action:
            prev_full, prev_curr, prev_next = self._prepare_prev_actions(
                actions, mask, first_prev_action, batch, device
            )

        has_learned_abs_pos_emb = any(
            isinstance(getattr(n, 'pos_emb', None), AbsolutePositionalEmbedding)
            for n in (self.critic.net, self.actor.net, self.ref_policy.net)
        )
        use_single_pass = not exists(next_obs) and not has_learned_abs_pos_emb

        if use_single_pass:
            obs_mask = F.pad(mask, (1, 0), value = True) if exists(mask) else None
            h_curr = self.critic.encode(obs, prev_actions = prev_full, mask = obs_mask, **kwargs)[:, :-1]
            q_preds = self.critic.q_from_embed(h_curr, actions) # (num_q_heads, b, t)

            with torch.no_grad():
                self.target_critic.eval()
                h_next_target = self.target_critic.encode(obs, prev_actions = prev_full, mask = obs_mask, **kwargs)[:, 1:]
                with temp_eval(self.actor), temp_eval(self.ref_policy):
                    act_mean, act_log_std = self.actor(obs, prev_actions = prev_full, mask = obs_mask, **kwargs)
                    ref_mean, ref_log_std = self.ref_policy(obs, prev_actions = prev_full, mask = obs_mask, **kwargs)
                act_mean, act_log_std = act_mean[:, 1:], act_log_std[:, 1:]
                ref_mean, ref_log_std = ref_mean[:, 1:], ref_log_std[:, 1:]
        else:
            if exists(next_obs):
                curr_obs = obs
            else:
                curr_obs = slice_obs(obs, slice(None, -1))
                next_obs = slice_obs(obs, slice(1, None))

            h_curr = self.critic.encode(curr_obs, prev_actions = prev_curr, mask = mask, **kwargs)
            q_preds = self.critic.q_from_embed(h_curr, actions)

            with torch.no_grad():
                self.target_critic.eval()
                h_next_target = self.target_critic.encode(next_obs, prev_actions = prev_next, mask = mask, **kwargs)
                with temp_eval(self.actor), temp_eval(self.ref_policy):
                    act_mean, act_log_std = self.actor(next_obs, prev_actions = prev_next, mask = mask, **kwargs)
                    ref_mean, ref_log_std = self.ref_policy(next_obs, prev_actions = prev_next, mask = mask, **kwargs)

        # SMM-AC Bellman target (Vucetic et al., ICLR 2027 Eq. 8-9)
        # Note: tanh Jacobian terms cancel identically in log(pi_act(a') / pi_ref(a'))

        with torch.no_grad():
            act_dist = Normal(act_mean, act_log_std.exp())
            ref_dist = Normal(ref_mean, ref_log_std.exp())
            next_u = act_dist.sample()
            next_actions = self._scale_action(next_u.tanh())

            kl_sample = (act_dist.log_prob(next_u) - ref_dist.log_prob(next_u)).sum(dim = -1)
            next_q_min = self.target_critic.q_from_embed(h_next_target, next_actions).amin(dim = 0)
            v_smm_next = next_q_min - kl_sample / self.omega
            td_targets = rewards + self.discount_factor * not_done * v_smm_next

        loss_mask = mask
        if exists(self.intermediate_q_steps):
            slc = slice(-self.intermediate_q_steps, None)
            q_preds = q_preds[:, :, slc]
            td_targets = td_targets[:, slc]
            kl_sample = kl_sample[:, slc]
            if exists(loss_mask):
                loss_mask = loss_mask[:, slc]

        losses_ens = self.loss_fn(q_preds, td_targets.unsqueeze(0).expand_as(q_preds))
        losses = losses_ens.mean(dim = 0)
        loss = self._reduce_masked_loss(losses, loss_mask)

        if not return_intermediates:
            return loss

        q_min = q_preds.amin(dim = 0)
        td_errors = (td_targets - q_min).detach()
        if exists(loss_mask):
            td_errors = td_errors.masked_fill(~loss_mask, 0.)

        return loss, SMMACCriticIntermediates(
            q_values = q_min,
            td_targets = td_targets,
            td_errors = td_errors,
            kl_sample = kl_sample.detach()
        )

    def actor_and_ref_loss(
        self,
        obs: Tensor | dict[str, Tensor],
        actions: Tensor | None = None,
        *,
        mask: Tensor | None = None,
        lens: Tensor | None = None,
        first_prev_action: Tensor | None = None,
        return_intermediates: bool = False,
        **kwargs
    ):
        """
        Computes SMM-AC actor loss (Eq. 11) and reference policy loss (Eq. 12) over
        all intermediate timesteps in a single shared-critic-embedding pass.
        """
        batch, obs_len, device = get_obs_shape_and_device(obs)

        if exists(actions):
            seq_len = actions.shape[1]
            if obs_len == seq_len + 1:
                obs = slice_obs(obs, slice(None, -1))
                obs_len = seq_len
            assert obs_len == seq_len and actions.shape == (batch, seq_len, self.action_dim)
        else:
            seq_len = obs_len

        mask = resolve_mask(mask, lens, batch, seq_len, device)

        prev_curr = None
        if self.cond_on_prev_action:
            assert exists(actions), '`actions` must be provided when `cond_on_prev_action = True`'
            _, prev_curr, _ = self._prepare_prev_actions(actions, mask, first_prev_action, batch, device)

        # encode critic history once (detached: actor/ref gradients flow only through sampled actions)

        with torch.no_grad():
            with temp_eval(self.critic):
                h_critic = self.critic.encode(obs, prev_actions = prev_curr, mask = mask, **kwargs)

        act_mean, act_log_std = self.actor(obs, prev_actions = prev_curr, mask = mask, **kwargs)
        ref_mean, ref_log_std = self.ref_policy(obs, prev_actions = prev_curr, mask = mask, **kwargs)

        act_dist = Normal(act_mean, act_log_std.exp())
        ref_dist = Normal(ref_mean, ref_log_std.exp())

        # reparameterized actions for actor (Eq. 11) and reference policy (Eq. 12)

        u_act = act_dist.rsample()
        a_act = self._scale_action(u_act.tanh())

        u_ref = ref_dist.rsample()
        a_ref = self._scale_action(u_ref.tanh())

        # actor KL against detached reference distribution (Jacobian cancels identically)

        ref_dist_detached = Normal(ref_mean.detach(), ref_log_std.detach().exp())
        kl_sample = (act_dist.log_prob(u_act) - ref_dist_detached.log_prob(u_act)).sum(dim = -1)

        # reference policy log-prob with exact squashed-Gaussian Jacobian

        ref_log_prob = squashed_gaussian_log_prob(ref_dist, u_ref, action_scale = self.action_scale)

        with frozen_params(self.critic):
            q_act = self.critic.q_from_embed(h_critic, a_act).amin(dim = 0)
            q_ref = self.critic.q_from_embed(h_critic, a_ref).amin(dim = 0)

        # Eq. 11 scaled by 1/omega (identical minimizer, omega-invariant Q gradient scale)
        actor_losses = kl_sample / self.omega - q_act
        # Eq. 12 scaled by 1/alpha
        ref_losses = ref_log_prob / self.alpha - q_ref

        loss_mask = mask
        if exists(self.intermediate_q_steps):
            slc = slice(-self.intermediate_q_steps, None)
            actor_losses = actor_losses[:, slc]
            ref_losses = ref_losses[:, slc]
            q_act = q_act[:, slc]
            kl_sample = kl_sample[:, slc]
            ref_log_prob = ref_log_prob[:, slc]
            if exists(loss_mask):
                loss_mask = loss_mask[:, slc]

        actor_loss = self._reduce_masked_loss(actor_losses, loss_mask)
        ref_loss = self._reduce_masked_loss(ref_losses, loss_mask)

        if not return_intermediates:
            return actor_loss, ref_loss

        return actor_loss, ref_loss, SMMACPolicyIntermediates(
            actor_loss = actor_loss.detach(),
            ref_loss = ref_loss.detach(),
            actor_q = q_act.detach(),
            kl_sample = kl_sample.detach(),
            ref_entropy = (-ref_log_prob).detach()
        )

    def forward(
        self,
        obs: Tensor | dict[str, Tensor],
        actions: Tensor,
        rewards: Tensor,
        dones: Tensor,
        next_obs: Tensor | dict[str, Tensor] | None = None,
        **kwargs
    ):
        return self.critic_loss(obs, actions, rewards, dones, next_obs = next_obs, **kwargs)


SMMACWrapper = ContinuousQTransformerWrapper

