"""Static Docker isolation for environments that never need network access."""

import json

import yaml
from harbor.models.task.config import NetworkMode, NetworkPolicy, TaskOS

from cosmosforge.core.environment.networking.offline_model import HOST


class StaticNetworkIsolation:
    def __init__(self, *, network_policy=None, phase_network_policies=(),
                 offline_model_socket=None, **kwargs):
        self._offline_model_socket = (
            offline_model_socket if "__verifier__" not in kwargs.get("session_id", "") else None
        )
        network_policy = self._relay_network_policy(network_policy)
        phase_network_policies = tuple(self._relay_network_policy(p) for p in phase_network_policies)
        self._static_no_network = (
            network_policy is not None
            and network_policy.network_mode == NetworkMode.NO_NETWORK
            and kwargs['task_env_config'].os != TaskOS.WINDOWS
            and all(p.network_mode == NetworkMode.NO_NETWORK for p in phase_network_policies)
        )
        if self._offline_model_socket and not self._static_no_network:
            raise ValueError("The offline model relay requires static Docker network isolation")
        super().__init__(network_policy=network_policy,
                         phase_network_policies=phase_network_policies, **kwargs)

    def _relay_network_policy(self, policy):
        # Harbor adds the inference URL's host to the allowlist. The managed
        # relay shares main's loopback, so it needs no Docker network.
        if (self._offline_model_socket and policy is not None
                and policy.network_mode == NetworkMode.ALLOWLIST
                and policy.allowed_hosts == [HOST]):
            return NetworkPolicy(network_mode=NetworkMode.NO_NETWORK)
        return policy

    def validate_network_policy_support(self, network_policy=None):
        super().validate_network_policy_support(self._relay_network_policy(network_policy))

    async def set_network_policy(self, network_policy):
        await super().set_network_policy(self._relay_network_policy(network_policy))

    def _requires_egress_control(self, **kwargs):
        return not self._static_no_network and super()._requires_egress_control(**kwargs)

    @property
    def capabilities(self):
        capabilities = super().capabilities
        if self._static_no_network:
            return capabilities.model_copy(update={'disable_internet': True, 'stream': False})
        return capabilities

    @property
    def _docker_compose_paths(self):
        paths = super()._docker_compose_paths
        if not self._static_no_network:
            return paths
        services = {'main'}
        for path in self._user_compose_paths():
            services.update((yaml.safe_load(path.read_text()) or {}).get('services', {}))
        task = (yaml.safe_load(self._environment_docker_compose_path.read_text()) or {}
                if self._environment_docker_compose_path.exists() else {})
        # Explicit task-local internal bridges support lab sidecars without
        # granting internet access. Never retain external or globally named nets.
        internal = {name: config for name, config in task.get('networks', {}).items()
                    if isinstance(config, dict) and config.get('internal') is True
                    and not config.get('external') and not config.get('name')
                    and config.get('driver', 'bridge') == 'bridge'}
        attachments = {}
        for service, config in task.get('services', {}).items():
            networks = (config or {}).get('networks', {})
            attachments[service] = {name: networks[name] if isinstance(networks, dict) else None
                                    for name in networks if name in internal}
        # Append last: task overlays and the attempt bridge must not re-enable
        # networking. Reset lists/maps that conflict with network_mode: none.
        overlay = self.trial_paths.trial_dir / 'cf-no-network.yaml'
        overlay.parent.mkdir(parents=True, exist_ok=True)
        overlay.write_text('services:\n' + ''.join(
            f'  {json.dumps(service)}:\n'
            + ('    network_mode: !reset null\n'
               f'    networks: !override {json.dumps(attachments[service])}\n'
               if attachments.get(service) else
               '    network_mode: none\n    networks: !reset []\n') +
            '    ports: !reset []\n'
            '    extra_hosts: !reset []\n'
            '    dns: !reset []\n'
            '    dns_search: !reset []\n'
            for service in sorted(services)) +
            ('networks:\n' + ''.join(
                f'  {json.dumps(name)}: !override {json.dumps(config)}\n'
                for name, config in internal.items()) if internal else ''))
        if not self._offline_model_socket:
            return [*paths, overlay]
        from cosmosforge.core.environment.networking.offline_model import write_overlay
        model_overlay = write_overlay(overlay.with_name("cf-offline-model.yaml"),
                                      self._offline_model_socket, self._user_compose_paths())
        return [*paths, overlay, model_overlay]

    async def _apply_network_policy(self, network_policy):
        if self._static_no_network:
            if network_policy.network_mode != NetworkMode.NO_NETWORK:
                raise ValueError('A statically isolated Docker environment cannot enable networking')
            return
        await super()._apply_network_policy(network_policy)
