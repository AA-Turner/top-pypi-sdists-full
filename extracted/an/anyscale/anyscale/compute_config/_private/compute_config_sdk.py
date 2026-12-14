from copy import deepcopy
import sys
from typing import Any, Dict, List, Optional, Tuple, Union

from anyscale._private.sdk.base_sdk import BaseSDK
from anyscale.client.openapi_client.models import (
    CloudDeploymentComputeConfig,
    ComputeNodeType,
    ComputeTemplateConfig,
    DecoratedComputeTemplate,
    DecoratedComputeTemplateConfig,
    FreePodShapePreview,
    HeadNodeOption,
    PhysicalResources,
    Resources,
    WorkerNodeType,
)
from anyscale.cluster_compute import parse_cluster_compute_name_version
from anyscale.compute_config.models import (
    CloudDeployment,
    ComputeConfig,
    ComputeConfigListResult,
    ComputeConfigType,
    ComputeConfigVersion,
    HeadNodeConfig,
    HeadNodeOptionConfig,
    INSTANCE_FAMILY_LABEL,
    MarketType,
    MultiResourceComputeConfig,
    PhysicalResources as UserPhysicalResources,
    stored_config_context,
    WorkerNodeGroupConfig,
)
from anyscale.sdk.anyscale_client.models import ClusterComputeConfig


# Used to explicitly make the head node unschedulable.
# We can't leave resources empty because the backend will fill in CPU and GPU
# to match the instance type hardware.
UNSCHEDULABLE_RESOURCES = Resources(cpu=0, gpu=0)
# UNSCHEDULABLE_RESOURCES after _convert_api_model_to_resource_dict; used as a
# fingerprint on the load path to recognize the SDK-injected default and
# collapse it back to None.
_UNSCHEDULABLE_RESOURCES_AS_DICT = {"CPU": 0, "GPU": 0}

# Label key for accelerator type (used by Ray for GPU/TPU scheduling)
RAY_ACCELERATOR_TYPE_LABEL = "ray.io/accelerator-type"

# Labels that affect VM instance selection in free pod shapes.
# Labels not in this set are ignored for VM instance resolution and will generate a warning.
VM_SCHEDULING_RELEVANT_LABELS = {
    RAY_ACCELERATOR_TYPE_LABEL,
    INSTANCE_FAMILY_LABEL,
}


def _validate_free_pod_labels_on_vm_stack(
    node_config: Union[HeadNodeConfig, WorkerNodeGroupConfig],
    compute_stack: str,
    node_name: str,
    logger: Optional[Any] = None,
) -> None:
    """Warn if labels that won't affect VM instance selection are specified.

    On VM stacks, only certain labels (like ray.io/accelerator-type) are used
    for instance type selection. Other labels are silently ignored by the backend,
    which can lead to confusion when users expect certain instance characteristics.

    Args:
        node_config: The head or worker node configuration to validate.
        compute_stack: The compute stack type ("VM" or "KUBERNETES").
        node_name: Name of the node group for warning messages.
        logger: Optional logger to output warnings. If None, uses print().
    """
    if compute_stack != "VM":
        return

    # Check required_labels (used for free pod shape resolution)
    labels_to_check = {}
    if node_config.required_labels:
        labels_to_check.update(node_config.required_labels)

    if not labels_to_check:
        return

    # Find labels that won't affect instance selection
    unused_labels = [key for key in labels_to_check if key not in VM_SCHEDULING_RELEVANT_LABELS]

    if unused_labels:
        warning_msg = (
            f"[Warning] Node group '{node_name}': The following labels in 'required_labels' "
            f"will not affect VM instance selection and will be ignored: {unused_labels}. "
            f"For VM stacks, only these labels are used for instance selection: "
            f"{list(VM_SCHEDULING_RELEVANT_LABELS)}."
        )
        if logger:
            logger.warning(warning_msg)
        else:
            print(warning_msg, file=sys.stderr)


def _validate_no_tpu_on_vm_stack(
    node_config: Union[HeadNodeConfig, WorkerNodeGroupConfig],
    compute_stack: str,
    node_name: str,
) -> None:
    """Raise error if TPU resources are specified on a VM stack.

    TPU free pod shapes are only supported on Kubernetes (GKE) stacks.
    For VM stacks, users must use GPU or specify explicit instance types.

    Args:
        node_config: The head or worker node configuration to validate.
        compute_stack: The compute stack type ("VM" or "KUBERNETES").
        node_name: Name of the node group for error messages.

    Raises:
        ValueError: If TPU resources are specified on a VM stack.
    """
    if compute_stack != "VM":
        return

    pr = node_config.required_resources
    if pr is None:
        return

    # Check for TPU count or hosts in required_resources
    has_tpu = (pr.TPU is not None and pr.TPU > 0) or (
        pr.tpu_hosts is not None and pr.tpu_hosts > 0
    )

    # Check for TPU accelerator type in accelerator field or labels
    accel = pr.accelerator or ""
    if not accel:
        if node_config.required_labels:
            accel = node_config.required_labels.get(RAY_ACCELERATOR_TYPE_LABEL, "")
        if not accel and node_config.labels:
            accel = node_config.labels.get(RAY_ACCELERATOR_TYPE_LABEL, "")

    has_tpu_accel = accel.upper().startswith("TPU") if accel else False

    if has_tpu or has_tpu_accel:
        raise ValueError(
            f"Node group '{node_name}': TPUs are currently not supported on VMs. "
            f"For TPU workloads, please use a Kubernetes (GKE) cloud deployment, or switch to GPU resources."
        )


# Checked only when sending a config, so reading back one saved through the console or API still works.
def _refuse_settings_a_warm_pool_decides(
    config: Union[HeadNodeConfig, WorkerNodeGroupConfig],
) -> None:
    if config.warm_pool is None:
        return
    if config.required_resources is not None:
        raise ValueError(
            f"A node that names warm pool '{config.warm_pool}' gets its shape from the pool's "
            "instance type, so it can't also set 'required_resources'."
        )
    if isinstance(config, WorkerNodeGroupConfig) and config.market_type != MarketType.ON_DEMAND:
        raise ValueError(
            f"A worker group that names warm pool '{config.warm_pool}' gets its market from the "
            f"pool, so it can't set market_type {MarketType(config.market_type).value}."
        )


_CROSS_ZONE_FLAG = "allow-cross-zone-autoscaling"


def _resolve_cross_zone_scaling(
    flags: Dict[str, Any],
    enable_cross_zone_scaling: Optional[bool],
    cloud_resource: Optional[str],
) -> bool:
    """The typed field wins when set; otherwise the merged flags decide, and unset means false."""
    if enable_cross_zone_scaling is not None:
        return enable_cross_zone_scaling

    value = flags.get(_CROSS_ZONE_FLAG, False)
    if isinstance(value, bool):
        return value

    # Coercing would be wrong (bool("false") is True), and the value is not echoed.
    received = "null" if value is None else type(value).__name__
    where = f" for cloud resource '{cloud_resource}'" if cloud_resource else ""
    raise TypeError(
        f"'{_CROSS_ZONE_FLAG}' in 'flags' must be a boolean (true or false), got {received}"
        f"{where}. Set it to true or false, or set enable_cross_zone_scaling."
    )


def _pop_cross_zone_scaling(flags: Dict[str, Any]) -> Any:
    # A null stored by another API client reads as false, as the cluster manager treats it.
    value = flags.pop(_CROSS_ZONE_FLAG, None)
    return False if value is None else value


def _format_free_pod_shape_previews(previews: List[FreePodShapePreview]) -> List[str]:
    """The lines that print the instance types each free pod shape group matched at save, one
    block per group and cloud resource: the group, then each matching type in cost order with its
    model, CPUs, memory in GiB, and on-demand price, then the excluded types with their reasons,
    then the warnings. No lines for no previews."""
    lines: List[str] = []
    for preview in previews:
        lines.append(
            f"{preview.instance_group_name} (cloud resource {preview.cloud_resource_id}): "
            "cost order"
        )
        for matched in preview.matching_instance_types or []:
            # on_demand_price is in hundredths of a cent per hour, and 0 when the index holds no
            # price.
            price = (
                f"${matched.on_demand_price / 10000:.2f}/h"
                if matched.on_demand_price
                else "price unknown"
            )
            lines.append(
                f"  {matched.instance_type}  {matched.accelerator or '-'}  {matched.cpus} CPU  "
                f"{matched.memory_mib / 1024:g} GiB  {price}"
            )
        for excluded in preview.excluded_instance_types or []:
            lines.append(f"  excluded: {excluded.instance_type} ({excluded.reason})")
        for warning in preview.warnings or []:
            lines.append(f"  warning: {warning}")
    return lines


class PrivateComputeConfigSDK(BaseSDK):
    def _convert_resource_dict_to_api_model(
        self, resource_dict: Optional[Dict[str, float]]
    ) -> Optional[Resources]:
        if resource_dict is None:
            return None

        resource_dict = deepcopy(resource_dict)
        return Resources(
            cpu=resource_dict.pop("CPU", None),
            gpu=resource_dict.pop("GPU", None),
            memory=resource_dict.pop("memory", None),
            object_store_memory=resource_dict.pop("object_store_memory", None),
            # System reservations are typed API fields, not node resources: they resolve
            # into `ray start --system-reserved-cpu/-memory` in the Admin Zone. They must be
            # popped here for the same reason `memory` is -- anything left in the dict lands
            # in custom_resources, where the reservation is silently ignored and Ray instead
            # registers a same-named node resource.
            system_reserved_cpu_millicpu=resource_dict.pop("system_reserved_cpu_millicpu", None),
            system_reserved_memory_bytes=resource_dict.pop("system_reserved_memory_bytes", None),
            custom_resources=resource_dict or None,
        )

    def _validate_free_pod_on_vm_stack(self, cloud_id: str, compute_config: ComputeConfig) -> None:
        """Validate free pod shape configurations on VM stacks.

        This performs early validation before making backend API calls:
        - TPU free pod shapes are only supported on Kubernetes (GKE) cloud deployments.
        - Labels not relevant for VM instance selection generate warnings.

        Args:
            cloud_id: The cloud ID to look up the cloud resource.
            compute_config: The compute config to validate.

        Raises:
            ValueError: If TPU resources are specified on a VM stack.
        """
        # Only validate if cloud_resource is specified (free pod shapes require this)
        if not compute_config.cloud_resource:
            return

        # Look up the cloud resource to get its compute stack type
        cloud_resource = self._client.get_cloud_resource_by_name(
            cloud_id=cloud_id, cloud_resource_name=compute_config.cloud_resource
        )
        if not cloud_resource or not cloud_resource.compute_stack:
            return

        compute_stack = str(cloud_resource.compute_stack).upper()

        # Validate head node
        if compute_config.head_node:
            _validate_no_tpu_on_vm_stack(compute_config.head_node, compute_stack, "head_node")
            _validate_free_pod_labels_on_vm_stack(
                compute_config.head_node, compute_stack, "head_node", self.logger
            )
        for option in compute_config.head_node_options or []:
            assert isinstance(option, HeadNodeOptionConfig)
            node_name = f"head_node_options[{option.name}]"
            _validate_no_tpu_on_vm_stack(option, compute_stack, node_name)
            _validate_free_pod_labels_on_vm_stack(option, compute_stack, node_name, self.logger)

        # Validate worker nodes
        if compute_config.worker_nodes:
            for worker in compute_config.worker_nodes:
                node_name = worker.name or worker.instance_type or "worker"
                _validate_no_tpu_on_vm_stack(worker, compute_stack, node_name)
                _validate_free_pod_labels_on_vm_stack(
                    worker, compute_stack, node_name, self.logger
                )

    def _convert_head_node_config_to_api_model(
        self,
        config: Union[None, Dict, HeadNodeConfig],
        *,
        cloud_id: str,
        cloud_resource_name: Optional[str] = None,
        schedulable_by_default: bool,
    ) -> ComputeNodeType:
        if config is None:
            cloud_resource_id = None
            if cloud_resource_name:
                cloud_resource = self._client.get_cloud_resource_by_name(
                    cloud_id=cloud_id, cloud_resource_name=cloud_resource_name
                )
                if cloud_resource:
                    cloud_resource_id = cloud_resource.cloud_resource_id

            # If no head node config is provided, use the cloud/cloud resource default.
            default: ClusterComputeConfig = self._client.get_default_compute_config(
                cloud_id=cloud_id,
                cloud_resource_id=cloud_resource_id,
            ).config

            api_model = ComputeNodeType(
                name="head-node",
                instance_type=default.head_node_type.instance_type,
                # Let the backend populate the physical resources
                # (regardless of what the default compute config says).
                resources=None if schedulable_by_default else UNSCHEDULABLE_RESOURCES,
                flags=default.flags,
            )
        else:
            # Make mypy happy.
            assert isinstance(config, HeadNodeConfig)
            _refuse_settings_a_warm_pool_decides(config)

            flags: Dict[str, Any] = deepcopy(config.flags) if config.flags else {}
            if config.cloud_deployment:
                assert isinstance(config.cloud_deployment, CloudDeployment)
                flags["cloud_deployment"] = config.cloud_deployment.to_dict()

            # Convert required_resources to API model (OpenAPI PhysicalResources object)
            # Only pass non-None values to avoid sending null fields to backend
            required_resources_api = None
            if config.required_resources is not None:
                pr_dict = config.required_resources.to_dict(for_api=True)
                # Copy only the fields that are present in the dict
                # To add support for new fields, just add them to this list
                pr_kwargs = {
                    field: pr_dict[field]
                    for field in [
                        "cpu",
                        "gpu",
                        "memory",
                        "accelerator",
                        "tpu",
                        "cpu_architecture",
                        "max_cpu",
                        "max_memory",
                    ]
                    if field in pr_dict
                }
                # Handle tpu_hosts which maps to anyscale_tpu_hosts in the API
                if "tpu_hosts" in pr_dict:
                    pr_kwargs["anyscale_tpu_hosts"] = pr_dict["tpu_hosts"]
                required_resources_api = PhysicalResources(**pr_kwargs)

            api_model = ComputeNodeType(
                name="head-node",
                instance_type=config.instance_type,
                resources=self._convert_resource_dict_to_api_model(config.resources)
                if config.resources is not None or schedulable_by_default
                else UNSCHEDULABLE_RESOURCES,
                required_resources=required_resources_api,
                labels=config.labels,
                required_labels=config.required_labels,
                flags=flags or None,
                advanced_configurations_json=config.advanced_instance_config or None,
                warm_pool=config.warm_pool,
            )

        return api_model

    def _convert_head_node_options_to_api_model(
        self,
        head_node_options: List[HeadNodeOptionConfig],
        *,
        cloud_id: str,
        cloud_resource_name: Optional[str] = None,
        schedulable_by_default: bool,
    ) -> ComputeNodeType:
        # Each option converts like a head of its own: the first is the head, and all of them are its options.
        converted = [
            self._convert_head_node_config_to_api_model(
                option,
                cloud_id=cloud_id,
                cloud_resource_name=cloud_resource_name,
                schedulable_by_default=schedulable_by_default,
            )
            for option in head_node_options
        ]
        api_model = converted[0]
        # Each option names its own warm pool, and a head with options names none.
        api_model.warm_pool = None
        api_model.head_options = [
            HeadNodeOption(
                name=option.name,
                # A free pod shape option sends its resources alone, where a head sends "custom" too.
                instance_type=None if node.required_resources is not None else node.instance_type,
                required_resources=node.required_resources,
                advanced_configurations_json=node.advanced_configurations_json,
                warm_pool=option.warm_pool,
            )
            for option, node in zip(head_node_options, converted)
        ]
        return api_model

    def _convert_worker_node_group_configs_to_api_models(
        self,
        configs: Optional[List[Union[Dict, WorkerNodeGroupConfig]]],
    ) -> Optional[List[WorkerNodeType]]:
        if configs is None:
            return None

        api_models = []
        for config in configs:
            # Make mypy happy.
            assert isinstance(config, WorkerNodeGroupConfig)
            _refuse_settings_a_warm_pool_decides(config)

            flags: Dict[str, Any] = deepcopy(config.flags) if config.flags else {}
            if config.cloud_deployment:
                assert isinstance(config.cloud_deployment, CloudDeployment)
                flags["cloud_deployment"] = config.cloud_deployment.to_dict()

            # Convert required_resources to API model (OpenAPI PhysicalResources object)
            # Only pass non-None values to avoid sending null fields to backend
            required_resources_api = None
            if config.required_resources is not None:
                pr_dict = config.required_resources.to_dict(for_api=True)
                # Copy only the fields that are present in the dict
                # To add support for new fields, just add them to this list
                pr_kwargs = {
                    field: pr_dict[field]
                    for field in [
                        "cpu",
                        "gpu",
                        "memory",
                        "accelerator",
                        "tpu",
                        "cpu_architecture",
                        "max_cpu",
                        "max_memory",
                    ]
                    if field in pr_dict
                }
                # Handle tpu_hosts which maps to anyscale_tpu_hosts in the API
                if "tpu_hosts" in pr_dict:
                    pr_kwargs["anyscale_tpu_hosts"] = pr_dict["tpu_hosts"]
                required_resources_api = PhysicalResources(**pr_kwargs)

            api_model = WorkerNodeType(
                name=config.name,
                instance_type=config.instance_type,
                resources=self._convert_resource_dict_to_api_model(config.resources),
                required_resources=required_resources_api,
                labels=config.labels,
                required_labels=config.required_labels,
                min_workers=config.min_nodes,
                max_workers=config.max_nodes,
                use_spot=config.market_type in {MarketType.SPOT, MarketType.PREFER_SPOT},
                fallback_to_ondemand=config.market_type == MarketType.PREFER_SPOT,
                flags=flags or None,
                advanced_configurations_json=config.advanced_instance_config or None,
                warm_pool=config.warm_pool,
            )
            api_models.append(api_model)

        return api_models

    def _convert_single_deployment_compute_config_to_api_model(
        self,
        cloud_id: str,
        compute_config: ComputeConfig,
        base_flags: Optional[Dict[str, Any]] = None,
    ) -> CloudDeploymentComputeConfig:
        # We should only make the head node schedulable when it's the *only* node in the cluster.
        # `worker_nodes=None` uses the default serverless config, so this only happens if `worker_nodes`
        # is explicitly set to an empty list.

        # Merge the MultiResourceComputeConfig flags (which apply to all cloud resources) with the individual compute config flags.
        # The individual compute config flags will override the base flags, and a set
        # enable_cross_zone_scaling overrides both.
        flags = deepcopy(base_flags) if base_flags else {}
        flags.update(compute_config.flags or {})
        flags[_CROSS_ZONE_FLAG] = _resolve_cross_zone_scaling(
            flags, compute_config.enable_cross_zone_scaling, compute_config.cloud_resource
        )

        if compute_config.min_resources:
            flags["min_resources"] = compute_config.min_resources
        if compute_config.max_resources:
            flags["max_resources"] = compute_config.max_resources

        schedulable_by_default = (
            not compute_config.worker_nodes and not compute_config.auto_select_worker_config
        )
        if compute_config.head_node_options:
            assert all(
                isinstance(option, HeadNodeOptionConfig)
                for option in compute_config.head_node_options
            )
            head_node_type = self._convert_head_node_options_to_api_model(
                compute_config.head_node_options,  # type: ignore[arg-type]
                cloud_id=cloud_id,
                cloud_resource_name=compute_config.cloud_resource,
                schedulable_by_default=schedulable_by_default,
            )
        else:
            head_node_type = self._convert_head_node_config_to_api_model(
                compute_config.head_node,
                cloud_id=cloud_id,
                cloud_resource_name=compute_config.cloud_resource,
                schedulable_by_default=schedulable_by_default,
            )

        return CloudDeploymentComputeConfig(
            cloud_deployment=compute_config.cloud_resource,
            allowed_azs=compute_config.zones,
            head_node_type=head_node_type,
            worker_node_types=self._convert_worker_node_group_configs_to_api_models(
                compute_config.worker_nodes,
            ),
            auto_select_worker_config=compute_config.auto_select_worker_config,
            flags=flags,
            advanced_configurations_json=compute_config.advanced_instance_config or None,
        )

    def create_compute_config(
        self, compute_config: ComputeConfigType, *, name: Optional[str] = None
    ) -> Tuple[str, str]:
        """Register the provided compute config and return its internal ID."""

        if name is not None:
            _, version = parse_cluster_compute_name_version(name)
            if version is not None:
                raise ValueError(
                    "A version tag cannot be provided when creating a compute config. "
                    "The latest version tag will be generated and returned."
                )

        if isinstance(compute_config, MultiResourceComputeConfig):
            return self.create_multi_deployment_compute_config(compute_config, name=name)
        else:
            assert isinstance(compute_config, ComputeConfig)
            return self.create_single_deployment_compute_config(compute_config, name=name)

    def create_single_deployment_compute_config(
        self,
        compute_config: ComputeConfig,
        *,
        name: Optional[str] = None,
    ) -> Tuple[str, str]:
        """Register the provided single-deployment compute config and return its internal ID."""

        # Returns the default cloud if user-provided cloud is not specified (`None`).
        cloud_id = self.client.get_cloud_id(cloud_name=compute_config.cloud)  # type: ignore

        # Validate free pod shapes on VM stacks (early validation before API call)
        self._validate_free_pod_on_vm_stack(cloud_id, compute_config)

        deployment_config = self._convert_single_deployment_compute_config_to_api_model(
            cloud_id, compute_config
        )

        compute_config_api_model = ComputeTemplateConfig(
            cloud_id=cloud_id,
            deployment_configs=[deployment_config],
            # For compatibility, continue setting the top-level fields.
            allowed_azs=deployment_config.allowed_azs,
            head_node_type=deployment_config.head_node_type,
            worker_node_types=deployment_config.worker_node_types,
            auto_select_worker_config=deployment_config.auto_select_worker_config,
            flags=deployment_config.flags,
            advanced_configurations_json=deployment_config.advanced_configurations_json or None,
        )

        full_name, compute_config_id, previews = self.client.create_compute_config_with_previews(
            compute_config_api_model, name=name
        )
        self.logger.info(f"Created compute config: '{full_name}'")
        for line in _format_free_pod_shape_previews(previews):
            self.logger.info(line)
        ui_url = self.client.get_compute_config_ui_url(compute_config_id, cloud_id=cloud_id)
        self.logger.info(f"View the compute config in the UI: '{ui_url}'")
        return full_name, compute_config_id

    def create_multi_deployment_compute_config(
        self,
        compute_config: MultiResourceComputeConfig,
        *,
        name: Optional[str] = None,
    ) -> Tuple[str, str]:
        """Register the provided multi-deployment compute config and return its internal ID."""
        # Returns the default cloud if user-provided cloud is not specified (`None`).
        cloud_id = self.client.get_cloud_id(cloud_name=compute_config.cloud)  # type: ignore

        # Validate free pod shapes on VM stacks for each config (early validation)
        assert compute_config.configs
        for config in compute_config.configs:
            assert isinstance(config, ComputeConfig)
            self._validate_free_pod_on_vm_stack(cloud_id, config)

        # Convert each compute config to the CloudDeploymentComputeConfig API model.
        deployment_configs = []
        for config in compute_config.configs:
            assert isinstance(config, ComputeConfig)
            deployment_configs.append(
                self._convert_single_deployment_compute_config_to_api_model(
                    cloud_id, config, compute_config.flags
                )
            )
        default_config = deployment_configs[0]

        compute_config_api_model = ComputeTemplateConfig(
            cloud_id=cloud_id,
            deployment_configs=deployment_configs,
            # For compatibility, use the first deployment config to set the top-level fields.
            allowed_azs=default_config.allowed_azs,
            head_node_type=default_config.head_node_type,
            worker_node_types=default_config.worker_node_types,
            auto_select_worker_config=default_config.auto_select_worker_config,
            flags=default_config.flags,
            advanced_configurations_json=default_config.advanced_configurations_json or None,
        )
        full_name, compute_config_id, previews = self.client.create_compute_config_with_previews(
            compute_config_api_model, name=name
        )
        self.logger.info(f"Created compute config: '{full_name}'")
        for line in _format_free_pod_shape_previews(previews):
            self.logger.info(line)

        ui_url = self.client.get_compute_config_ui_url(compute_config_id, cloud_id=cloud_id)
        self.logger.info(f"View the compute config in the UI: '{ui_url}'")

        return full_name, compute_config_id

    def _convert_api_model_to_advanced_instance_config(
        self,
        api_model: Union[
            DecoratedComputeTemplateConfig, ComputeNodeType, WorkerNodeType, HeadNodeOption
        ],
    ) -> Optional[Dict]:
        if api_model.advanced_configurations_json:
            return api_model.advanced_configurations_json

        # Only one of aws_advanced_configurations_json or gcp_advanced_configurations_json will be set.
        if api_model.aws_advanced_configurations_json:
            return api_model.aws_advanced_configurations_json
        if api_model.gcp_advanced_configurations_json:
            return api_model.gcp_advanced_configurations_json

        return None

    def _convert_api_model_to_resource_dict(
        self, resources: Optional[Resources]
    ) -> Optional[Dict[str, float]]:
        # Flatten the resource dict returned by the API and strip `None` values.
        if resources is None:
            return None

        return {
            k: v
            for k, v in {
                "CPU": resources.cpu,
                "GPU": resources.gpu,
                "memory": resources.memory,
                "object_store_memory": resources.object_store_memory,
                "system_reserved_cpu_millicpu": resources.system_reserved_cpu_millicpu,
                "system_reserved_memory_bytes": resources.system_reserved_memory_bytes,
                **(resources.custom_resources or {}),
            }.items()
            if v is not None
        }

    def _convert_api_model_to_head_node_config(self, api_model: ComputeNodeType) -> HeadNodeConfig:
        flags: Dict[str, Any] = deepcopy(api_model.flags) or {}

        cloud_deployment_dict = flags.pop("cloud_deployment", None)
        cloud_deployment = (
            CloudDeployment.from_dict(cloud_deployment_dict) if cloud_deployment_dict else None
        )

        # Convert required_resources from API model to user-facing model
        required_resources = None
        if api_model.required_resources is not None:
            required_resources = UserPhysicalResources.from_dict(
                api_model.required_resources.to_dict()
            )

        resources = self._convert_api_model_to_resource_dict(api_model.resources)
        # Collapse the SDK-injected UNSCHEDULABLE_RESOURCES default back to None
        # so dumps don't show zeros the user never wrote. Any other zero-resource
        # shape is preserved so explicit unschedulable-with-pinning configs
        # round-trip losslessly.
        if resources == _UNSCHEDULABLE_RESOURCES_AS_DICT:
            resources = None

        return HeadNodeConfig(
            instance_type=api_model.instance_type,
            resources=resources,
            required_resources=required_resources,
            labels=api_model.labels,
            required_labels=api_model.required_labels,
            advanced_instance_config=self._convert_api_model_to_advanced_instance_config(
                api_model,
            ),
            flags=flags or None,
            cloud_deployment=cloud_deployment,
            warm_pool=api_model.warm_pool,
        )

    def _convert_api_model_to_head_node_options(
        self, api_model: ComputeNodeType
    ) -> Optional[List[HeadNodeOptionConfig]]:
        if not api_model.head_options:
            return None
        head = self._convert_api_model_to_head_node_config(api_model)
        return [
            HeadNodeOptionConfig(
                name=option.name,
                instance_type=option.instance_type,
                resources=head.resources,
                required_resources=UserPhysicalResources.from_dict(
                    option.required_resources.to_dict()
                )
                if option.required_resources is not None
                else None,
                labels=head.labels,
                required_labels=head.required_labels,
                advanced_instance_config=self._convert_api_model_to_advanced_instance_config(
                    option
                ),
                flags=head.flags,
                cloud_deployment=head.cloud_deployment,
                warm_pool=option.warm_pool,
            )
            for option in api_model.head_options
        ]

    def _convert_api_models_to_worker_node_group_configs(
        self, api_models: List[WorkerNodeType]
    ) -> List[WorkerNodeGroupConfig]:
        # TODO(edoakes): support advanced_instance_config.
        configs = []
        for api_model in api_models:
            if api_model.use_spot and api_model.fallback_to_ondemand:
                market_type = MarketType.PREFER_SPOT
            elif api_model.use_spot:
                market_type = MarketType.SPOT
            else:
                market_type = MarketType.ON_DEMAND

            min_nodes = api_model.min_workers
            if min_nodes is None:
                min_nodes = 0

            max_nodes = api_model.max_workers
            if max_nodes is None:
                # TODO(edoakes): this defaulting to 10 seems like really strange
                # behavior here but I'm copying what the UI does. In Shomil's new
                # API let's not make these optional.
                max_nodes = 10

            flags: Dict[str, Any] = deepcopy(api_model.flags) or {}

            cloud_deployment_dict = flags.pop("cloud_deployment", None)
            cloud_deployment = (
                CloudDeployment.from_dict(cloud_deployment_dict) if cloud_deployment_dict else None
            )

            # Convert required_resources from API model to user-facing model
            required_resources = None
            if api_model.required_resources is not None:
                required_resources = UserPhysicalResources.from_dict(
                    api_model.required_resources.to_dict()
                )

            configs.append(
                WorkerNodeGroupConfig(
                    name=api_model.name,
                    instance_type=api_model.instance_type,
                    resources=self._convert_api_model_to_resource_dict(api_model.resources),
                    required_resources=required_resources,
                    labels=api_model.labels,
                    required_labels=api_model.required_labels,
                    advanced_instance_config=self._convert_api_model_to_advanced_instance_config(
                        api_model,
                    ),
                    min_nodes=min_nodes,
                    max_nodes=max_nodes,
                    market_type=market_type,
                    flags=flags or None,
                    cloud_deployment=cloud_deployment,
                    warm_pool=api_model.warm_pool,
                )
            )

        return configs

    def _convert_cloud_deployment_compute_config_api_model_to_single_resource_compute_config(
        self,
        cloud_name: str,
        api_model: CloudDeploymentComputeConfig,
    ) -> ComputeConfig:
        worker_nodes = None
        if not api_model.auto_select_worker_config:
            if api_model.worker_node_types is not None:
                # Convert worker node types when they are present.
                worker_nodes = self._convert_api_models_to_worker_node_group_configs(
                    api_model.worker_node_types
                )
            else:
                # An explicit head-node-only cluster (no worker nodes configured).
                worker_nodes = []

        zones = None
        # NOTE(edoakes): the API returns '["any"]' if no AZs are passed in on the creation path.
        if api_model.allowed_azs not in [["any"], []]:
            zones = api_model.allowed_azs

        flags: Dict[str, Any] = deepcopy(api_model.flags) or {}
        enable_cross_zone_scaling = _pop_cross_zone_scaling(flags)
        min_resources = flags.pop("min_resources", None)
        max_resources = flags.pop("max_resources", None)
        if max_resources is None:
            max_resources = {}
            max_cpus = flags.pop("max-cpus", None)
            if max_cpus:
                max_resources["CPU"] = max_cpus
            max_gpus = flags.pop("max-gpus", None)
            if max_gpus:
                max_resources["GPU"] = max_gpus

        head_node_options = self._convert_api_model_to_head_node_options(api_model.head_node_type)
        return ComputeConfig(
            cloud=cloud_name,
            cloud_resource=api_model.cloud_deployment,
            zones=zones,
            advanced_instance_config=api_model.advanced_configurations_json or None,
            enable_cross_zone_scaling=enable_cross_zone_scaling,
            head_node=None
            if head_node_options
            else self._convert_api_model_to_head_node_config(api_model.head_node_type),
            head_node_options=head_node_options,
            worker_nodes=worker_nodes,
            min_resources=min_resources,
            max_resources=max_resources or None,
            flags=flags,
            auto_select_worker_config=api_model.auto_select_worker_config or False,
        )

    # The API serves stored configs that the backend accepts under its stored rules.
    @stored_config_context()
    def _convert_api_model_to_compute_config_version(
        self,
        api_model: DecoratedComputeTemplate,  # noqa: ARG002
    ) -> ComputeConfigVersion:
        api_model_config: DecoratedComputeTemplateConfig = api_model.config
        cloud = self.client.get_cloud(cloud_id=api_model_config.cloud_id)
        if cloud is None:
            raise RuntimeError(
                f"Cloud with ID '{api_model_config.cloud_id}' not found. "
                "This should never happen; please reach out to Anyscale support."
            )

        configs = None
        if api_model_config.deployment_configs:
            configs = [
                self._convert_cloud_deployment_compute_config_api_model_to_single_resource_compute_config(
                    cloud.name, config
                )
                for config in api_model_config.deployment_configs
            ]
            if len(configs) == 1:
                # If there's only one deployment config, return it directly.
                return ComputeConfigVersion(
                    name=f"{api_model.name}:{api_model.version}",
                    id=api_model.id,
                    config=configs[0],
                )
            return ComputeConfigVersion(
                name=f"{api_model.name}:{api_model.version}",
                id=api_model.id,
                config=MultiResourceComputeConfig(cloud=cloud.name, configs=configs),
            )

        # If there are no deployment configs, this is a compute config for a single cloud deployment - parse the top-level fields.

        worker_nodes = None
        if not api_model_config.auto_select_worker_config:
            if api_model_config.worker_node_types is not None:
                # Convert worker node types when they are present.
                worker_nodes = self._convert_api_models_to_worker_node_group_configs(
                    api_model_config.worker_node_types
                )
            else:
                # An explicit head-node-only cluster (no worker nodes configured).
                worker_nodes = []

        zones = None
        # NOTE(edoakes): the API returns '["any"]' if no AZs are passed in on the creation path.
        if api_model_config.allowed_azs not in [["any"], []]:
            zones = api_model_config.allowed_azs

        flags: Dict[str, Any] = deepcopy(api_model_config.flags) or {}
        enable_cross_zone_scaling = _pop_cross_zone_scaling(flags)
        min_resources = flags.pop("min_resources", None)
        max_resources = flags.pop("max_resources", None)
        if max_resources is None:
            max_resources = {}
            max_cpus = flags.pop("max-cpus", None)
            if max_cpus:
                max_resources["CPU"] = max_cpus
            max_gpus = flags.pop("max-gpus", None)
            if max_gpus:
                max_resources["GPU"] = max_gpus

        head_node_options = self._convert_api_model_to_head_node_options(
            api_model_config.head_node_type
        )
        return ComputeConfigVersion(
            name=f"{api_model.name}:{api_model.version}",
            id=api_model.id,
            config=ComputeConfig(
                cloud=cloud.name,
                zones=zones,
                advanced_instance_config=self._convert_api_model_to_advanced_instance_config(
                    api_model_config
                ),
                enable_cross_zone_scaling=enable_cross_zone_scaling,
                head_node=None
                if head_node_options
                else self._convert_api_model_to_head_node_config(api_model_config.head_node_type),
                head_node_options=head_node_options,
                worker_nodes=worker_nodes,  # type: ignore
                min_resources=min_resources,
                max_resources=max_resources or None,
                auto_select_worker_config=api_model_config.auto_select_worker_config,
                flags=flags,
            ),
        )

    def _resolve_id(
        self,
        *,
        id: Optional[str] = None,  # noqa: A002
        name: Optional[str] = None,
        cloud: Optional[str] = None,
        include_archived: bool = False,
    ) -> str:
        if id is not None:
            compute_config_id = id
        elif name is not None:
            compute_config_id = self.client.get_compute_config_id(
                compute_config_name=name, cloud=cloud, include_archived=include_archived
            )
            if compute_config_id is None:
                raise RuntimeError(f"Compute config '{name}' not found.")
        else:
            raise ValueError("Either name or ID must be provided.")

        return compute_config_id

    def get_compute_config(
        self,
        *,
        name: Optional[str] = None,
        id: Optional[str] = None,  # noqa: A002
        cloud: Optional[str] = None,
        include_archived: bool = False,
    ) -> ComputeConfigVersion:
        """Get the compute config for the provided name.

        The name can contain an optional version, e.g., '<name>:<version>'.
        If no version is provided, the latest one will be returned.
        """
        compute_config_id = self._resolve_id(
            id=id, name=name, cloud=cloud, include_archived=include_archived
        )
        compute_config = self.client.get_compute_config(compute_config_id)
        if compute_config is None:
            raise RuntimeError(f"Compute config with ID '{compute_config_id}' not found.'")
        return self._convert_api_model_to_compute_config_version(compute_config)

    def archive_compute_config(
        self,
        *,
        name: Optional[str] = None,
        id: Optional[str] = None,  # noqa: A002
        cloud: Optional[str] = None,
    ):
        compute_config_id = self._resolve_id(id=id, name=name, cloud=cloud)
        self.client.archive_compute_config(compute_config_id=compute_config_id)
        self.logger.info("Compute config is successfully archived.")

    def unarchive_compute_config(
        self,
        *,
        name: Optional[str] = None,
        id: Optional[str] = None,  # noqa: A002
        cloud: Optional[str] = None,
    ):
        compute_config_id = self._resolve_id(id=id, name=name, cloud=cloud, include_archived=True)
        self.client.unarchive_compute_config(compute_config_id=compute_config_id)
        self.logger.info("Compute config is successfully unarchived.")

    def get_default_compute_config(
        self,
        *,
        cloud: Optional[str] = None,
        cloud_resource: Optional[str] = None,
    ) -> ComputeConfigVersion:
        """Get the default compute config for the specified cloud.

        Args:
            cloud: Name of the cloud. If not provided, uses the default cloud.
            cloud_resource: Name of the cloud resource. If not provided, uses the
                default cloud resource for the cloud.

        Returns:
            ComputeConfigVersion containing the default compute config.
        """
        # Resolve cloud name to cloud ID
        cloud_id = self.client.get_cloud_id(cloud_name=cloud)  # type: ignore

        # Resolve cloud resource name to cloud resource ID if provided
        cloud_resource_id = None
        if cloud_resource:
            cloud_resource_obj = self.client.get_cloud_resource_by_name(
                cloud_id=cloud_id, cloud_resource_name=cloud_resource
            )
            if cloud_resource_obj:
                cloud_resource_id = cloud_resource_obj.cloud_resource_id

        # Get the default compute config from the client
        default_config = self.client.get_default_compute_config(
            cloud_id=cloud_id, cloud_resource_id=cloud_resource_id
        )

        # Convert to SDK model
        return self._convert_api_model_to_compute_config_version(default_config)

    def list_compute_configs(  # noqa: PLR0913
        self,
        *,
        name: Optional[str] = None,
        id: Optional[str] = None,  # noqa: A002
        cloud_id: Optional[str] = None,
        cloud_name: Optional[str] = None,
        sort_by: str = "last_modified_at",
        sort_order: str = "asc",
        max_items: int = 20,
        next_token: Optional[str] = None,
        include_shared: bool = False,
    ):
        """List compute configs with filtering, sorting, and pagination.

        Args:
            name: Filter by compute config name
            id: Filter by specific compute config ID
            cloud_id: Filter by cloud ID
            cloud_name: Filter by cloud name (will be resolved to cloud_id)
            sort_by: Field to sort by (name, created_at, last_modified_at)
            sort_order: Sort order (asc or desc)
            max_items: Maximum number of items to return per page
            next_token: Pagination token for fetching next page
            include_shared: Include configs shared with the user

        Returns:
            ComputeConfigListResult with:
            - results: List of compute config objects
            - next_token: Pagination token for next page (None if no more results)
            - count: Number of results returned
        """

        # If fetching by ID, return single result
        if id:
            compute_config = self.client.get_compute_config(id)
            if compute_config is None:
                raise RuntimeError(f"Compute config with ID '{id}' not found.")
            return ComputeConfigListResult(results=[compute_config], next_token=None, count=1)

        # Resolve cloud_name to cloud_id if provided
        resolved_cloud_id = cloud_id
        if cloud_name:
            # Directly use the client's get_cloud_id method
            resolved_cloud_id = self.client.get_cloud_id(cloud_name=cloud_name)  # type: ignore

        # Build query for search endpoint
        query: Dict[str, Any] = {"paging": {"count": max_items}}

        # Add name filter if specified
        if name:
            query["name"] = {"equals": name}

        # Add creator_id filter if not including shared configs
        if not include_shared and not name:
            # Use self.client instead of creating new BaseController
            user_info = self.client.get_user_info()  # type: ignore
            query["creator_id"] = user_info["id"] if isinstance(user_info, dict) else user_info.id  # type: ignore

        # Add cloud filter if specified
        if resolved_cloud_id:
            query["cloud_id"] = resolved_cloud_id

        # Add pagination token if provided
        if next_token:
            query["paging"]["paging_token"] = next_token

        # Add server-side sorting
        sort_field_map = {
            "name": "NAME",
            "created_at": "CREATED_AT",
            "last_modified_at": "LAST_MODIFIED_AT",
        }
        query["sort_by_clauses"] = [
            {
                "sort_field": sort_field_map.get(sort_by, "LAST_MODIFIED_AT"),
                "sort_order": sort_order.upper(),
            }
        ]

        # Make API call
        response = self.client.search_cluster_computes(query)  # type: ignore

        # Return structured result
        pagination_token = response.metadata.next_paging_token if response.metadata else None
        return ComputeConfigListResult(
            results=response.results,
            next_token=pagination_token,
            count=len(response.results),
        )
