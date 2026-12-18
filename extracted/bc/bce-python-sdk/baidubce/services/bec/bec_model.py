# Copyright (c) 2014 Baidu.com, Inc. All Rights Reserved
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may not use this file
# except in compliance with the License. You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software distributed under the
# License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the License for the specific language governing permissions
# and limitations under the License.

"""
This module provides models for BEC-SDK.
"""


class Reservation(object):
    """
    Prepaid reservation configuration.

    :param length: Reservation length.
    :param time_unit: Time unit, "month" or "year".
    """

    def __init__(self, length=1, time_unit='month'):
        self.length = length
        self.timeUnit = time_unit


class AutoRenew(object):
    """
    Auto-renew configuration.

    :param length: Auto-renew length.
    :param time_unit: Time unit, "month" or "year".
    """

    def __init__(self, length=1, time_unit='month'):
        self.length = length
        self.timeUnit = time_unit


class DeploymentInstance(object):
    """
    Deployment region configuration.

    :param region_id: Node region ID (e.g. "cn-hangzhou-cm", "cn-shenzhen-ix").
        If given, region/service_provider/city can be omitted.
    :param replicas: Number of replicas, minimum 1.
    :param network_type: Network type, "classic" or "vpc", default "vpc".
    :param vpc_id: VPC ID (optional).
    :param subnet_id: Subnet ID (optional).
    :param region: Region enum (e.g. "NORTH_CHINA"). Alternative to region_id.
    :param service_provider: Service provider enum (e.g. "CHINA_MOBILE",
        "CHINA_UNICOM", "CHINA_TELECOM", "TRIPLE_LINE"). Alternative to region_id.
    :param city: Deployment city (e.g. "BAODING1"). Alternative to region_id.
    :param sub_service_providers: Public IP service providers for a triple-line
        node, e.g. ["ct"]. Only one of sub_service_providers and
        network_config_list should be used to pin the provider.
    """

    def __init__(self, region_id=None, replicas=None,
                 network_type='vpc', vpc_id=None, subnet_id=None,
                 region=None, service_provider=None, city=None,
                 sub_service_providers=None):
        self.networkType = network_type
        if region_id is not None:
            self.regionId = region_id
        if replicas is not None:
            self.replicas = replicas
        if vpc_id is not None:
            self.vpcId = vpc_id
        if subnet_id is not None:
            self.subnetId = subnet_id
        if region is not None:
            self.region = region
        if service_provider is not None:
            self.serviceProvider = service_provider
        if city is not None:
            self.city = city
        if sub_service_providers is not None:
            self.subServiceProviders = sub_service_providers


class SystemVolumeConfig(object):
    """
    System disk configuration.

    :param volume_type: Disk type ("NVME", "SATA", "CDS_SSD", "CDS_HDD").
    :param size_in_gb: Disk size in GB.
    :param name: Disk name.
    :param pvc_name: PVC name (optional).
    """

    def __init__(self, volume_type='NVME', size_in_gb=40, name='sys',
                 pvc_name=None):
        self.volumeType = volume_type
        self.sizeInGB = size_in_gb
        self.name = name
        if pvc_name is not None:
            self.pvcName = pvc_name


class VolumeConfig(object):
    """
    Data disk configuration.

    :param volume_type: Disk type.
    :param size_in_gb: Disk size in GB.
    :param name: Disk name.
    :param pvc_name: PVC name (optional).
    :param passthrough_code: Passthrough disk code. Required together with
        volume_type "HDD_PASSTHROUGH"/"SSD_PASSTHROUGH" for exclusive disks.
    """

    def __init__(self, volume_type, size_in_gb, name, pvc_name=None,
                 passthrough_code=None):
        self.volumeType = volume_type
        self.sizeInGB = size_in_gb
        self.name = name
        if pvc_name is not None:
            self.pvcName = pvc_name
        if passthrough_code is not None:
            self.passthroughCode = passthrough_code


class KeyConfig(object):
    """
    Key/password configuration for VM login.

    :param type: Auth type, "password" or "bccKeyPair".
    :param admin_pass: Password (8-32 chars, letters+numbers+symbols required).
    :param bcc_key_pair_id_list: List of BCC key pair IDs.
    """

    def __init__(self, type='password', admin_pass=None, bcc_key_pair_id_list=None):
        self.type = type
        if admin_pass is not None:
            self.adminPass = admin_pass
        if bcc_key_pair_id_list is not None:
            self.bccKeyPairIdList = bcc_key_pair_id_list


class DnsConfig(object):
    """
    DNS configuration.

    :param dns_type: DNS type, "DEFAULT" or "CUSTOMIZE".
    :param dns_address: DNS address (comma-separated if multiple).
    """

    def __init__(self, dns_type='DEFAULT', dns_address=None):
        self.dnsType = dns_type
        if dns_address is not None:
            self.dnsAddress = dns_address


class Tag(object):
    """
    Resource tag.

    :param tag_key: Tag key.
    :param tag_value: Tag value.
    """

    def __init__(self, tag_key, tag_value=None):
        self.tagKey = tag_key
        if tag_value is not None:
            self.tagValue = tag_value


class IpAddress(object):
    """
    IP address configuration of a network interface.

    :param ip: IP address.
    :param gw: Gateway.
    :param cidr: CIDR.
    :param mask: Netmask.
    """

    def __init__(self, ip=None, gw=None, cidr=None, mask=None):
        if ip is not None:
            self.ip = ip
        if gw is not None:
            self.gw = gw
        if cidr is not None:
            self.cidr = cidr
        if mask is not None:
            self.mask = mask


class Networks(object):
    """
    Single network interface configuration.

    :param net_type: Network type, "INTERNAL_IP" for private network,
        "PUBLIC_IP" for public network, or "TRIPLE_CM"/"TRIPLE_CU"/"TRIPLE_CT"
        to pin the public IP to a specific carrier on a triple-line node.
    :param net_name: Network interface name.
    :param nic_index: Network interface index, defines the NIC order.
    :param eni_id: ENI ID.
    :param mac: MAC address.
    :param ipv4: IPv4 configuration.
    :type ipv4: IpAddress

    :param ipv6: IPv6 configuration.
    :type ipv6: IpAddress

    :param reserve_ips: Reserved IP list.
    """

    def __init__(self, net_type=None, net_name=None, nic_index=None,
                 eni_id=None, mac=None, ipv4=None, ipv6=None,
                 reserve_ips=None):
        if net_type is not None:
            self.netType = net_type
        if net_name is not None:
            self.netName = net_name
        if nic_index is not None:
            self.nicIndex = nic_index
        if eni_id is not None:
            self.eniId = eni_id
        if mac is not None:
            self.mac = mac
        if ipv4 is not None:
            self.ipv4 = ipv4.__dict__
        if ipv6 is not None:
            self.ipv6 = ipv6.__dict__
        if reserve_ips is not None:
            self.reserveIps = reserve_ips


class NetworkConfig(object):
    """
    Network interface naming and ordering configuration.

    :param node_type: Node type, "SINGLE" for a single-line node or
        "TRIPLE" for a triple-line node.
    :param networks_list: Network interface list.
    :type networks_list: list<Networks>
    """

    def __init__(self, node_type=None, networks_list=None):
        if node_type is not None:
            self.nodeType = node_type
        if networks_list is not None:
            self.networksList = [n.__dict__ for n in networks_list]


class NetworkConfigUpdateVmInstance(object):
    """
    Network interface configuration used when updating a VM instance.

    :param need_private_network: Whether the private network is needed.
    :param need_public_network: Whether the public network is needed.
    :param private_network_name: Private network interface name.
    :param public_network_name: Public network interface name.
    :param public_network_china_mobile_name: China Mobile public interface name.
    :param public_network_china_unicom_name: China Unicom public interface name.
    :param public_network_china_telecom_name: China Telecom public interface name.
    """

    def __init__(self, need_private_network=True, need_public_network=False,
                 private_network_name=None, public_network_name=None,
                 public_network_china_mobile_name=None,
                 public_network_china_unicom_name=None,
                 public_network_china_telecom_name=None):
        self.needPrivateNetwork = need_private_network
        self.needPublicNetwork = need_public_network
        if private_network_name is not None:
            self.privateNetworkName = private_network_name
        if public_network_name is not None:
            self.publicNetworkName = public_network_name
        if public_network_china_mobile_name is not None:
            self.publicNetworkChinaMobileName = public_network_china_mobile_name
        if public_network_china_unicom_name is not None:
            self.publicNetworkChinaUnicomName = public_network_china_unicom_name
        if public_network_china_telecom_name is not None:
            self.publicNetworkChinaTelecomName = public_network_china_telecom_name


class GpuRequest(object):
    """
    GPU configuration.

    :param type: GPU type.
    :param num: GPU count.
    """

    def __init__(self, type=None, num=None):
        if type is not None:
            self.type = type
        if num is not None:
            self.num = num


class ReplicaTemplate(object):
    """
    Template used when scaling out a VM service.

    :param type: Template type.
    :param template_id: VM template ID.
    """

    def __init__(self, type=None, template_id=None):
        if type is not None:
            self.type = type
        if template_id is not None:
            self.templateId = template_id


class InstancesBinding(object):
    """
    Security group binding of a single VM instance.

    :param instance_id: VM instance ID.
    :param security_group_ids: Security group ID list.
    """

    def __init__(self, instance_id, security_group_ids):
        self.instanceId = instance_id
        self.securityGroupIds = security_group_ids


# ======================================================================
#  Edge container service (边缘容器) models
#
#  New models below are consumed by the recursively-serialized client
#  methods, which drop attributes whose value is ``None`` before sending
#  the request. Attributes therefore use the camelCase JSON field names
#  expected on the wire and are assigned unconditionally.
# ======================================================================
# __BEC_MODEL_APPEND__


# ======================================================================
#  Edge VM image (虚机镜像) models
# ======================================================================


class ImageInfo(object):
    """A single image entry when creating a VM image."""

    def __init__(self, image_name=None, pvc_id=None, image_process_type=None):
        self.imageName = image_name
        self.pvcId = pvc_id
        self.imageProcessType = image_process_type


class CreateVmImageArgs(object):
    """Arguments for creating a VM image from a running VM.

    :param images: list of ImageInfo.
    """

    def __init__(self, vm_id=None, name=None, images=None):
        self.vmId = vm_id
        self.name = name
        self.images = images


class UpdateVmImageArgs(object):
    """Arguments for updating a VM image."""

    def __init__(self, name=None):
        self.name = name


class ImportImageArgs(object):
    """Arguments for importing a VM image from a BOS url."""

    def __init__(self, os_type=None, os_arch=None, os_name=None,
                 os_version=None, bos_url=None, name=None,
                 image_process_type=None):
        self.osType = os_type
        self.osArch = os_arch
        self.osName = os_name
        self.osVersion = os_version
        self.bosUrl = bos_url
        self.name = name
        self.imageProcessType = image_process_type


# ======================================================================
#  Deploy set (部署集) models
# ======================================================================


class CreateDeploySetArgs(object):
    """Arguments for creating / updating a deploy set."""

    def __init__(self, name=None, desc=None):
        self.name = name
        self.desc = desc


class UpdateVmDeploySetArgs(object):
    """Arguments for attaching a VM instance to deploy sets."""

    def __init__(self, instance_id=None, deployset_id_list=None):
        self.instanceId = instance_id
        self.deploysetIdList = deployset_id_list


class DeleteVmDeploySetArgs(object):
    """Arguments for removing VM instances from a deploy set."""

    def __init__(self, deployset_id=None, instance_id_list=None):
        self.deploysetId = deployset_id
        self.instanceIdList = instance_id_list


# ======================================================================
#  Edge network: VPC / Subnet / Route (边缘网络) models
# ======================================================================


class CreateVpcRequest(object):
    """Arguments for creating a VPC.

    :param tags: list of Tag.
    """

    def __init__(self, name=None, description=None, region_id=None, cidr=None,
                 tags=None):
        self.name = name
        self.description = description
        self.regionId = region_id
        self.cidr = cidr
        self.tags = tags


class UpdateVpcRequest(object):
    """Arguments for updating a VPC."""

    def __init__(self, name=None, description=None):
        self.name = name
        self.description = description


class CreateSubnetRequest(object):
    """Arguments for creating a subnet.

    :param tags: list of Tag.
    """

    def __init__(self, name=None, vpc_id=None, description=None, cidr=None,
                 tags=None):
        self.name = name
        self.vpcId = vpc_id
        self.description = description
        self.cidr = cidr
        self.tags = tags


class UpdateSubnetRequest(object):
    """Arguments for updating a subnet."""

    def __init__(self, name=None, description=None):
        self.name = name
        self.description = description


class UpdateRouteTableRequest(object):
    """Arguments for updating a route table."""

    def __init__(self, table_id=None, table_name=None):
        self.tableId = table_id
        self.tableName = table_name


class CreateRouteRuleRequest(object):
    """Arguments for creating a route rule."""

    def __init__(self, table_id=None, ip_version=None, source_address=None,
                 destination_address=None, nexthop=None, route_type=None,
                 description=None):
        self.tableId = table_id
        self.ipVersion = ip_version
        self.sourceAddress = source_address
        self.destinationAddress = destination_address
        self.nexthop = nexthop
        self.routeType = route_type
        self.description = description


# ======================================================================
#  Load balancer (负载均衡 BLB) models
# ======================================================================


class Listeners(object):
    """BLB listener configuration."""

    def __init__(self, protocol=None, port=None, backend_port=None,
                 keepalive_timeout=None, scheduler=None, enable_cip_ttm=None,
                 enable_vip_ttm=None, health_check_interval=None,
                 health_check_retry=None, health_check_timeout=None,
                 udp_health_check_string=None, health_check_type=None):
        self.protocol = protocol
        self.port = port
        self.backendPort = backend_port
        self.keepaliveTimeout = keepalive_timeout
        self.scheduler = scheduler
        self.enableCipTTM = enable_cip_ttm
        self.enableVipTTM = enable_vip_ttm
        self.healthCheckInterval = health_check_interval
        self.healthCheckRetry = health_check_retry
        self.healthCheckTimeout = health_check_timeout
        self.udpHealthCheckString = udp_health_check_string
        self.healthCheckType = health_check_type


class CreateBlbArgs(object):
    """Arguments for creating a BLB.

    :param tags: list of Tag.
    :param listeners: list of Listeners.
    """

    def __init__(self, lb_type=None, payment_method=None, region=None,
                 city=None, service_provider=None, region_id=None,
                 sub_service_providers=None, network_type=None, vpc_id=None,
                 subnet_id=None, blb_name=None, need_public_ip=None,
                 bandwidth_in_mbps_limit=None, tags=None, listeners=None):
        self.lbType = lb_type
        self.paymentMethod = payment_method
        self.region = region
        self.city = city
        self.serviceProvider = service_provider
        self.regionId = region_id
        self.subServiceProviders = sub_service_providers
        self.networkType = network_type
        self.vpcId = vpc_id
        self.subnetId = subnet_id
        self.blbName = blb_name
        self.needPublicIp = need_public_ip
        self.bandwidthInMbpsLimit = bandwidth_in_mbps_limit
        self.tags = tags
        self.listeners = listeners


class BatchCreateBlbArgs(object):
    """Arguments for batch creating BLBs.

    :param deploy_instances: list of DeploymentInstance.
    :param tags: list of Tag.
    :param listeners: list of Listeners.
    """

    def __init__(self, lb_type=None, payment_method=None,
                 region_selection=None, deploy_instances=None, blb_name=None,
                 need_public_ip=None, bandwidth_in_mbps_limit=None, tags=None,
                 listeners=None):
        self.lbType = lb_type
        self.paymentMethod = payment_method
        self.regionSelection = region_selection
        self.deployInstances = deploy_instances
        self.blbName = blb_name
        self.needPublicIp = need_public_ip
        self.bandwidthInMbpsLimit = bandwidth_in_mbps_limit
        self.tags = tags
        self.listeners = listeners


class UpdateBlbArgs(object):
    """Arguments for updating a BLB."""

    def __init__(self, blb_name=None, bandwidth_in_mbps_limit=None, type=None):
        self.blbName = blb_name
        self.bandwidthInMbpsLimit = bandwidth_in_mbps_limit
        self.type = type


class BlbPort(object):
    """A (protocol, port) pair used by BLB monitor APIs."""

    def __init__(self, protocol=None, port=None):
        self.protocol = protocol
        self.port = port


class HealthCheck(object):
    """BLB monitor health check configuration."""

    def __init__(self, timeout_in_seconds=None, interval_in_seconds=None,
                 unhealthy_threshold=None, healthy_threshold=None,
                 health_check_string=None, health_check_type=None):
        self.timeoutInSeconds = timeout_in_seconds
        self.intervalInSeconds = interval_in_seconds
        self.unhealthyThreshold = unhealthy_threshold
        self.healthyThreshold = healthy_threshold
        self.healthCheckString = health_check_string
        self.healthCheckType = health_check_type


class BlbMonitorArgs(object):
    """Arguments for creating / updating a BLB monitor port.

    :param frontend_port: a BlbPort.
    :param health_check: a HealthCheck.
    """

    def __init__(self, frontend_port=None, backend_port=None, lb_mode=None,
                 keepalive_timeout=None, health_check=None, enable_cip_ttm=None,
                 enable_vip_ttm=None):
        self.frontendPort = frontend_port
        self.backendPort = backend_port
        self.lbMode = lb_mode
        self.keepaliveTimeout = keepalive_timeout
        self.healthCheck = health_check
        self.enableCipTTM = enable_cip_ttm
        self.enableVipTTM = enable_vip_ttm


class PortGroup(object):
    """A (port, backendPort) pair used when batch creating BLB monitors."""

    def __init__(self, port=None, backend_port=None):
        self.port = port
        self.backendPort = backend_port


class BatchCreateBlbMonitorArg(object):
    """Arguments for batch creating BLB monitor ports.

    :param port_groups: list of PortGroup.
    :param health_check: a HealthCheck.
    """

    def __init__(self, protocol=None, port_groups=None, lb_mode=None,
                 keepalive_timeout=None, health_check=None, enable_cip_ttm=None,
                 enable_vip_ttm=None):
        self.protocol = protocol
        self.portGroups = port_groups
        self.lbMode = lb_mode
        self.keepaliveTimeout = keepalive_timeout
        self.healthCheck = health_check
        self.enableCipTTM = enable_cip_ttm
        self.enableVipTTM = enable_vip_ttm


class Backends(object):
    """A BLB backend pod weight entry."""

    def __init__(self, name=None, ip=None, weight=None):
        self.name = name
        self.ip = ip
        self.weight = weight


class BlbBindingForm(object):
    """A BLB backend binding form.

    :param pod_weight: list of Backends.
    """

    def __init__(self, deployment_id=None, default_weight=None,
                 pod_weight=None):
        self.deploymentId = deployment_id
        self.defaultWeight = default_weight
        self.podWeight = pod_weight


class CreateBlbBindingArgs(object):
    """Arguments for binding backends to a BLB.

    :param binding_forms: list of BlbBindingForm.
    """

    def __init__(self, binding_forms=None):
        self.bindingForms = binding_forms


class DeleteBlbBindPodArgs(object):
    """Arguments for unbinding pods from a BLB.

    :param pod_weight_list: list of Backends.
    """

    def __init__(self, pod_weight_list=None, deployment_ids=None):
        self.podWeightList = pod_weight_list
        self.deploymentIds = deployment_ids


class UpdateBindPodWeightArgs(object):
    """Arguments for updating bound pod weights.

    :param pod_weight_list: list of Backends.
    """

    def __init__(self, pod_weight_list=None, deployment_ids=None):
        self.podWeightList = pod_weight_list
        self.deploymentIds = deployment_ids


# ======================================================================
#  Application load balancer (应用型负载均衡 APP BLB) models
# ======================================================================


class CreateAppBlbRequest(object):
    """Arguments for creating an application BLB."""

    def __init__(self, desc=None, name=None, region_id=None,
                 sub_service_providers=None, need_public_ip=None,
                 subnet_id=None, vpc_id=None):
        self.desc = desc
        self.name = name
        self.regionId = region_id
        self.subServiceProviders = sub_service_providers
        self.needPublicIp = need_public_ip
        self.subnetId = subnet_id
        self.vpcId = vpc_id


class ModifyBecBlbRequest(object):
    """Arguments for updating an application BLB."""

    def __init__(self, desc=None, name=None):
        self.desc = desc
        self.name = name


class MarkerRequest(object):
    """Marker-based pagination request for application BLB list APIs."""

    def __init__(self, marker=None, max_keys=None):
        self.marker = marker
        self.maxKeys = max_keys


class CreateBecAppBlbTcpListenerRequest(object):
    """Arguments for creating an application BLB TCP listener."""

    def __init__(self, listener_port=None, scheduler=None,
                 tcp_session_timeout=None):
        self.listenerPort = listener_port
        self.scheduler = scheduler
        self.tcpSessionTimeout = tcp_session_timeout


class CreateBecAppBlbUdpListenerRequest(object):
    """Arguments for creating an application BLB UDP listener."""

    def __init__(self, listener_port=None, scheduler=None,
                 udp_session_timeout=None):
        self.listenerPort = listener_port
        self.scheduler = scheduler
        self.udpSessionTimeout = udp_session_timeout


class UpdateBecAppBlbTcpListenerRequest(object):
    """Arguments for updating an application BLB TCP listener."""

    def __init__(self, scheduler=None, tcp_session_timeout=None):
        self.scheduler = scheduler
        self.tcpSessionTimeout = tcp_session_timeout


class UpdateBecAppBlbUdpListenerRequest(object):
    """Arguments for updating an application BLB UDP listener."""

    def __init__(self, scheduler=None, udp_session_timeout=None):
        self.scheduler = scheduler
        self.udpSessionTimeout = udp_session_timeout


class GetBecAppBlbListenerRequest(object):
    """Query arguments for listing application BLB listeners."""

    def __init__(self, listener_port=None, marker=None, max_keys=None):
        self.listenerPort = listener_port
        self.marker = marker
        self.maxKeys = max_keys


class PortTypeList(object):
    """A (port, type) pair used when deleting application BLB listeners."""

    def __init__(self, port=None, type=None):
        self.port = port
        self.type = type


class DeleteBlbListenerRequest(object):
    """Arguments for deleting application BLB listeners.

    :param port_type_list: list of PortTypeList.
    """

    def __init__(self, port_type_list=None):
        self.portTypeList = port_type_list


class BlbIpGroupMember(object):
    """An application BLB ip group member."""

    def __init__(self, ip=None, port=None, weight=None):
        self.ip = ip
        self.port = port
        self.weight = weight


class CreateBlbIpGroupRequest(object):
    """Arguments for creating an application BLB ip group.

    :param member_list: list of BlbIpGroupMember.
    """

    def __init__(self, desc=None, name=None, member_list=None):
        self.desc = desc
        self.name = name
        self.memberList = member_list


class UpdateBlbIpGroupRequest(object):
    """Arguments for updating an application BLB ip group."""

    def __init__(self, desc=None, name=None, ip_group_id=None):
        self.desc = desc
        self.name = name
        self.ipGroupId = ip_group_id


class GetBlbIpGroupListRequest(object):
    """Query arguments for listing application BLB ip groups."""

    def __init__(self, exactly_match=None, name=None, marker=None,
                 max_keys=None):
        self.exactlyMatch = exactly_match
        self.name = name
        self.marker = marker
        self.maxKeys = max_keys


class DeleteBlbIpGroupRequest(object):
    """Arguments for deleting an application BLB ip group."""

    def __init__(self, ip_group_id=None):
        self.ipGroupId = ip_group_id


class CreateBlbIpGroupBackendPolicyRequest(object):
    """Arguments for creating an application BLB ip group backend policy."""

    def __init__(self, health_check=None, health_check_host=None,
                 health_check_normal_status=None, health_check_url_path=None,
                 health_check_down_retry=None,
                 health_check_interval_in_second=None, health_check_port=None,
                 health_check_timeout_in_second=None,
                 health_check_up_retry=None, ip_group_id=None, type=None,
                 udp_health_check_string=None):
        self.healthCheck = health_check
        self.healthCheckHost = health_check_host
        self.healthCheckNormalStatus = health_check_normal_status
        self.healthCheckUrlPath = health_check_url_path
        self.healthCheckDownRetry = health_check_down_retry
        self.healthCheckIntervalInSecond = health_check_interval_in_second
        self.healthCheckPort = health_check_port
        self.healthCheckTimeoutInSecond = health_check_timeout_in_second
        self.healthCheckUpRetry = health_check_up_retry
        self.ipGroupId = ip_group_id
        self.type = type
        self.udpHealthCheckString = udp_health_check_string


class UpdateBlbIpGroupBackendPolicyRequest(object):
    """Arguments for updating an application BLB ip group backend policy."""

    def __init__(self, health_check_host=None,
                 health_check_normal_status=None, health_check_url_path=None,
                 health_check_down_retry=None,
                 health_check_interval_in_second=None, health_check_port=None,
                 health_check_timeout_in_second=None,
                 health_check_up_retry=None, ip_group_id=None, id=None,
                 udp_health_check_string=None):
        self.healthCheckHost = health_check_host
        self.healthCheckNormalStatus = health_check_normal_status
        self.healthCheckUrlPath = health_check_url_path
        self.healthCheckDownRetry = health_check_down_retry
        self.healthCheckIntervalInSecond = health_check_interval_in_second
        self.healthCheckPort = health_check_port
        self.healthCheckTimeoutInSecond = health_check_timeout_in_second
        self.healthCheckUpRetry = health_check_up_retry
        self.ipGroupId = ip_group_id
        self.id = id
        self.udpHealthCheckString = udp_health_check_string


class GetBlbIpGroupPolicyListRequest(object):
    """Query arguments for listing application BLB ip group policies."""

    def __init__(self, ip_group_id=None, marker=None, max_keys=None):
        self.ipGroupId = ip_group_id
        self.marker = marker
        self.maxKeys = max_keys


class DeleteBlbIpGroupBackendPolicyRequest(object):
    """Arguments for deleting application BLB ip group backend policies."""

    def __init__(self, ip_group_id=None, backend_policy_id_list=None):
        self.ipGroupId = ip_group_id
        self.backendPolicyIdList = backend_policy_id_list


class CreateBlbIpGroupMemberRequest(object):
    """Arguments for creating application BLB ip group members.

    :param member_list: list of BlbIpGroupMember.
    """

    def __init__(self, ip_group_id=None, member_list=None):
        self.ipGroupId = ip_group_id
        self.memberList = member_list


class UpdateBlbIpGroupMember(object):
    """A single application BLB ip group member update entry."""

    def __init__(self, member_id=None, port=None, weight=None):
        self.memberId = member_id
        self.port = port
        self.weight = weight


class UpdateBlbIpGroupMemberRequest(object):
    """Arguments for updating application BLB ip group members.

    :param member_list: list of UpdateBlbIpGroupMember.
    """

    def __init__(self, ip_group_id=None, member_list=None):
        self.ipGroupId = ip_group_id
        self.memberList = member_list


class GetBlbIpGroupMemberListRequest(object):
    """Query arguments for listing application BLB ip group members."""

    def __init__(self, ip_group_id=None, marker=None, max_keys=None):
        self.ipGroupId = ip_group_id
        self.marker = marker
        self.maxKeys = max_keys


class DeleteBlbIpGroupBackendMemberRequest(object):
    """Arguments for deleting application BLB ip group members."""

    def __init__(self, ip_group_id=None, member_id_list=None):
        self.ipGroupId = ip_group_id
        self.memberIdList = member_id_list


class AppPolicyVo(object):
    """An application BLB listener policy entry."""

    def __init__(self, app_ip_group_id=None, desc=None, priority=None):
        self.appIpGroupId = app_ip_group_id
        self.desc = desc
        self.priority = priority


class CreateAppBlbPoliciesRequest(object):
    """Arguments for creating application BLB listener policies.

    :param app_policy_vos: list of AppPolicyVo.
    """

    def __init__(self, listener_port=None, type=None, app_policy_vos=None):
        self.listenerPort = listener_port
        self.type = type
        self.appPolicyVos = app_policy_vos


class GetBlbListenerPolicyRequest(object):
    """Query arguments for listing application BLB listener policies."""

    def __init__(self, port=None, type=None, marker=None, max_keys=None):
        self.port = port
        self.type = type
        self.marker = marker
        self.maxKeys = max_keys


class DeleteAppBlbPoliciesRequest(object):
    """Arguments for deleting application BLB listener policies."""

    def __init__(self, type=None, port=None, policy_id_list=None):
        self.type = type
        self.port = port
        self.policyIdList = policy_id_list


class BmDisk(object):
    """Bare metal disk configuration.

    :param name: Disk name.
    :param size_in_gb: Disk size in GB.
    :param volume_type: Disk type (NVME_SSD / SATA_SSD / SATA_HDD).
    """

    def __init__(self, name=None, size_in_gb=None, volume_type=None):
        self.name = name
        self.sizeInGb = size_in_gb
        self.volumeType = volume_type


class BmNetworks(object):
    """Bare metal network interface entry.

    :param type: NIC type, the BEC docs use ``Ether``.
    :param net_name: NIC name, e.g. ``xgbe0``.
    """

    def __init__(self, type=None, net_name=None):
        self.type = type
        self.netName = net_name


class BmNetworkConfig(object):
    """Bare metal network configuration.

    :param need_public_ip: Whether a public IPv4 is required.
    :param need_ipv6_public_ip: Whether a public IPv6 is required.
    :param networks_list: list of BmNetworks.
    """

    def __init__(self, need_public_ip=None, need_ipv6_public_ip=None,
                 networks_list=None):
        self.needPublicIp = need_public_ip
        self.needIpv6PublicIp = need_ipv6_public_ip
        self.networksList = ([n.__dict__ for n in networks_list]
                             if networks_list is not None else None)


class CreateBmArgs(object):
    """Arguments for creating a bare metal server.

    :param deploy_instances: list of DeploymentInstance (required).
    :param system_disk: BmDisk (required).
    :param key_config: KeyConfig (required).
    """

    def __init__(self, spec=None, name=None, host_name=None,
                 deploy_instances=None, image_id=None, image_type=None,
                 payment_method=None, network_config=None, direct_pay=None,
                 reservation=None, auto_renew=None, system_disk=None,
                 root_disk_size_in_gb=None, key_config=None,
                 cuda_version=None, driver_version=None, cudnn_version=None):
        self.spec = spec
        self.name = name
        self.hostName = host_name
        self.deployInstances = deploy_instances
        self.imageId = image_id
        self.imageType = image_type
        self.paymentMethod = payment_method
        self.networkConfig = (network_config.__dict__
                              if hasattr(network_config, '__dict__')
                              else network_config)
        self.directPay = direct_pay
        self.reservation = (reservation.__dict__
                            if reservation is not None else None)
        self.autoRenew = (auto_renew.__dict__
                          if auto_renew is not None else None)
        self.systemDisk = (system_disk.__dict__
                           if system_disk is not None else None)
        self.rootDiskSizeInGb = root_disk_size_in_gb
        self.keyConfig = key_config.__dict__ if key_config is not None else None
        self.cudaVersion = cuda_version
        self.driverVersion = driver_version
        self.cudnnVersion = cudnn_version


class BmBatchOperateArgs(object):
    """Arguments for batch operating bare metal servers.

    :param action: stop / start / restart / rebuild / changePass.
    :param id_list: bare metal ID list.
    :param key_config: KeyConfig (for rebuild / changePass).
    """

    def __init__(self, action=None, id_list=None, key_config=None):
        self.action = action
        self.idList = id_list
        self.keyConfig = key_config.__dict__ if key_config is not None else None
