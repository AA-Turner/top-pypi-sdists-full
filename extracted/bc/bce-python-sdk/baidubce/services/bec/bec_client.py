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
This module provides a client class for BEC.
"""

from __future__ import unicode_literals

import copy
import json
import logging
import uuid

from baidubce import bce_base_client
from baidubce import compat
from baidubce import utils
from baidubce.auth import bce_v1_signer
from baidubce.http import bce_http_client
from baidubce.http import handler
from baidubce.http import http_content_types
from baidubce.http import http_headers
from baidubce.http import http_methods
from baidubce.utils import required

_logger = logging.getLogger(__name__)


class BecClient(bce_base_client.BceBaseClient):
    """
    Bec sdk client
    """

    prefix = b'/v1'

    prefix_v2 = b'/v2'

    def __init__(self, config=None):
        bce_base_client.BceBaseClient.__init__(self, config)

    def _merge_config(self, config=None):
        if config is None:
            return self.config
        else:
            new_config = copy.copy(self.config)
            new_config.merge_non_none_values(config)
            return new_config

    def _send_request(self, http_method, path,
                      body=None, headers=None, params=None,
                      config=None, body_parser=None, prefix=None):
        config = self._merge_config(config)
        if body_parser is None:
            body_parser = handler.parse_json
        if headers is None:
            headers = {}
        if body is not None and http_headers.CONTENT_TYPE not in headers:
            headers[http_headers.CONTENT_TYPE] = http_content_types.JSON
        if prefix is None:
            prefix = BecClient.prefix

        return bce_http_client.send_request(
            config, bce_v1_signer.sign, [handler.parse_error, body_parser],
            http_method, prefix + path, body, headers, params)

    # ======================================================================
    #  VM Service (虚机服务) APIs  —  POST/GET/PUT/DELETE /v1/vm/service
    # ======================================================================

    def create_vm_service(self, deploy_instances, image_id=None,
                          image_type=None, system_volume=None, key_config=None,
                          vm_name=None, spec=None, cpu=None, memory=None,
                          need_public_ip=False, bandwidth=0,
                          data_volume_list=None, dns_config=None,
                          need_ipv6_public_ip=False, disable_intranet=False,
                          disable_cloud_init=False, security_group_ids=None,
                          hostname=None, reservation=None,
                          auto_renew=None, template_id=None,
                          deployset_id_list=None, user_data=None, tags=None,
                          service_name=None, service_id=None,
                          network_config_list=None,
                          gpu=None, payment_method=None, direct_pay=None,
                          hostname_gen_method=None, action_type=None,
                          back_url=None, cuda_version=None,
                          cudnn_version=None, driver_version=None,
                          client_token=None, config=None):
        """
        Create a BEC VM service.

        :param deploy_instances: Deployment region list.
        :type deploy_instances: list<bec_model.DeploymentInstance>

        :param image_id: Image ID. Not needed when template_id is used.
        :param image_type: Image type ("bec" or "bcc").
            Not needed when template_id is used.
        :param system_volume: System disk configuration.
            Not needed when template_id is used.
        :type system_volume: bec_model.SystemVolumeConfig

        :param key_config: Password or key pair configuration.
        :type key_config: bec_model.KeyConfig

        :param vm_name: VM instance name.
        :param spec: Instance spec (e.g. "bec.g5.c1m4"). If specified, cpu/memory not needed.
        :param cpu: CPU count. Required if spec is not provided.
        :param memory: Memory in GB. Required if spec is not provided.
        :param need_public_ip: Whether to enable public IP.
        :param bandwidth: Public bandwidth in Mbps.
        :param data_volume_list: Data disk list.
        :type data_volume_list: list<bec_model.VolumeConfig>

        :param dns_config: DNS configuration.
        :type dns_config: bec_model.DnsConfig

        :param reservation: Prepaid reservation config.
        :type reservation: bec_model.Reservation

        :param auto_renew: Auto-renew config.
        :type auto_renew: bec_model.AutoRenew

        :param template_id: VM template ID.
        :param deployset_id_list: Deploy set ID list.
        :param user_data: User data (base64 encoded).
        :param tags: Resource tags.
        :type tags: list<bec_model.Tag>

        :param service_name: Service name.
        :param service_id: Existing service ID to add instances to (optional).
        :param network_config_list: NIC naming/ordering configuration.
        :type network_config_list: list<bec_model.NetworkConfig>

        :param gpu: GPU configuration.
        :type gpu: bec_model.GpuRequest

        :param payment_method: Payment method ("postpay" or "prepay").
        :param direct_pay: Whether to pay directly for prepaid orders.
        :param hostname_gen_method: Hostname generation method.
        :param action_type: Action type.
        :param back_url: Callback URL.
        :param cuda_version: CUDA version (GPU images).
        :param cudnn_version: cuDNN version (GPU images).
        :param driver_version: GPU driver version.

        :return:
        :rtype baidubce.bce_response.BceResponse
        """
        path = b'/vm/service'
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {
            'deployInstances': [d.__dict__ for d in deploy_instances]
        }

        if image_id is not None:
            body['imageId'] = image_id
        if image_type is not None:
            body['imageType'] = image_type
        if system_volume is not None:
            body['systemVolume'] = system_volume.__dict__
        if key_config is not None:
            body['keyConfig'] = key_config.__dict__
        if vm_name is not None:
            body['vmName'] = vm_name
        if spec is not None:
            body['spec'] = spec
        if cpu is not None:
            body['cpu'] = cpu
        if memory is not None:
            body['memory'] = memory
        if need_public_ip:
            body['needPublicIp'] = need_public_ip
        if bandwidth != 0:
            body['bandwidth'] = bandwidth
        if data_volume_list is not None:
            body['dataVolumeList'] = [v.__dict__ for v in data_volume_list]
        if dns_config is not None:
            body['dnsConfig'] = dns_config.__dict__
        if need_ipv6_public_ip:
            body['needIpv6PublicIp'] = need_ipv6_public_ip
        if disable_intranet:
            body['disableIntranet'] = disable_intranet
        if disable_cloud_init:
            body['disableCloudInit'] = disable_cloud_init
        if security_group_ids is not None:
            body['securityGroupIds'] = security_group_ids
        if hostname is not None:
            body['hostname'] = hostname
        if reservation is not None:
            body['reservation'] = reservation.__dict__
        if auto_renew is not None:
            body['autoRenew'] = auto_renew.__dict__
        if template_id is not None:
            body['templateId'] = template_id
        if deployset_id_list is not None:
            body['deploysetIdList'] = deployset_id_list
        if user_data is not None:
            body['userData'] = user_data
        if tags is not None:
            body['tags'] = [t.__dict__ for t in tags]
        if service_name is not None:
            body['serviceName'] = service_name
        if service_id is not None:
            body['serviceId'] = service_id
        if network_config_list is not None:
            body['networkConfigList'] = [n.__dict__
                                         for n in network_config_list]
        if gpu is not None:
            body['gpu'] = gpu.__dict__
        if payment_method is not None:
            body['paymentMethod'] = payment_method
        if direct_pay is not None:
            body['directPay'] = direct_pay
        if hostname_gen_method is not None:
            body['hostnameGenMethod'] = hostname_gen_method
        if action_type is not None:
            body['actionType'] = action_type
        if back_url is not None:
            body['backUrl'] = back_url
        if cuda_version is not None:
            body['cudaVersion'] = cuda_version
        if cudnn_version is not None:
            body['cudnnVersion'] = cudnn_version
        if driver_version is not None:
            body['driverVersion'] = driver_version

        return self._send_request(http_methods.POST, path, json.dumps(body),
                                  params=params, config=config)

    def list_vm_services(self, page_no=None, page_size=None,
                         keyword_type=None, keyword=None,
                         order=None, order_by=None, status=None,
                         region=None, os_name=None, service_id=None,
                         config=None):
        """
        List BEC VM services.

        :param order: Sort direction ("asc" or "desc").
        :param order_by: Field to sort by.
        :param status: Filter by service status.
        :param region: Filter by region.
        :param os_name: Filter by OS name.
        :param service_id: Filter by service ID.
        """
        path = b'/vm/service'
        params = {}
        if page_no:
            params['pageNo'] = page_no
        if page_size:
            params['pageSize'] = page_size
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        if order:
            params['order'] = order
        if order_by:
            params['orderBy'] = order_by
        if status:
            params['status'] = status
        if region:
            params['region'] = region
        if os_name:
            params['osName'] = os_name
        if service_id:
            params['serviceId'] = service_id

        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(service_id=(bytes, str))
    def get_vm_service(self, service_id, config=None):
        """
        Get BEC VM service details.

        :param service_id: The service ID.
        """
        path = b'/vm/service/%s' % compat.convert_to_bytes(service_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(service_id=(bytes, str))
    def update_vm_service(self, service_id, update_type,
                          vm_name=None, service_name=None,
                          deploy_instances=None,
                          data_volume_list=None, system_volume=None,
                          dns_config=None, spec=None, cpu=None, memory=None,
                          bandwidth=None,
                          need_ipv6_public_ip=None,
                          security_group_ids=None, key_config=None,
                          admin_pass=None,
                          need_restart=None, image_id=None, image_type=None,
                          hostname=None, vm_id=None,
                          network_config_list=None, replica_template=None,
                          client_token=None, config=None):
        """
        Update a BEC VM service.

        :param service_id: The service ID.
        :param update_type: Update type, one of:
            "password" — update password/keypair,
            "replicas" — update deploy replicas,
            "resource" — resize cpu/memory/spec/volume,
            "serviceName" — update service name,
            "securityGroup" — bind/unbind security groups.
        :param vm_name: New VM name (for "resource" type).
        :param service_name: New service name (for "serviceName" type).
        :param deploy_instances: Deployment instances list (for "replicas" type).
        :param security_group_ids: Security group IDs (for "securityGroup" type).
        :param key_config: Key config (required, for password/keypair configuration).
        :param admin_pass: New admin password (for "password" type).
        :param need_restart: Whether to restart the instances after the update.
        :param image_id: New image ID (for image replacement).
        :param image_type: Image type ("bec" or "bcc").
        :param hostname: New hostname (for "hostname" type).
        :param vm_id: Target VM instance ID when updating a single instance.
        :param network_config_list: NIC naming/ordering configuration.
        :type network_config_list: list<bec_model.NetworkConfig>

        :param replica_template: Replica template config.
        :type replica_template: bec_model.ReplicaTemplate
        """
        path = b'/vm/service/%s' % compat.convert_to_bytes(service_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {'type': update_type}

        if vm_name is not None:
            body['vmName'] = vm_name
        if service_name is not None:
            body['serviceName'] = service_name
        if deploy_instances is not None:
            body['deployInstances'] = [d.__dict__ for d in deploy_instances]
        if data_volume_list is not None:
            body['dataVolumeList'] = [v.__dict__ for v in data_volume_list]
        if system_volume is not None:
            body['systemVolume'] = system_volume.__dict__
        if dns_config is not None:
            body['dnsConfig'] = dns_config.__dict__
        if spec is not None:
            body['spec'] = spec
        if cpu is not None:
            body['cpu'] = cpu
        if memory is not None:
            body['memory'] = memory
        if bandwidth is not None:
            body['bandwidth'] = bandwidth
        if need_ipv6_public_ip is not None:
            body['needIpv6PublicIp'] = need_ipv6_public_ip
        if security_group_ids is not None:
            body['securityGroupIds'] = security_group_ids
        if key_config is not None:
            body['keyConfig'] = key_config.__dict__
        if admin_pass is not None:
            body['adminPass'] = admin_pass
        if need_restart is not None:
            body['needRestart'] = need_restart
        if image_id is not None:
            body['imageId'] = image_id
        if image_type is not None:
            body['imageType'] = image_type
        if hostname is not None:
            body['hostname'] = hostname
        if vm_id is not None:
            body['vmId'] = vm_id
        if network_config_list is not None:
            body['networkConfigList'] = [n.__dict__
                                         for n in network_config_list]
        if replica_template is not None:
            body['replicaTemplate'] = replica_template.__dict__

        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  params=params, config=config)

    @required(service_id=(bytes, str))
    def delete_vm_service(self, service_id, client_token=None, config=None):
        """
        Delete a BEC VM service.

        :param service_id: The service ID.
        """
        path = b'/vm/service/%s' % compat.convert_to_bytes(service_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        return self._send_request(http_methods.DELETE, path,
                                  params=params, config=config)

    @required(service_id=(bytes, str), action=(bytes, str))
    def vm_service_action(self, service_id, action,
                          client_token=None, config=None):
        """
        Start or stop a BEC VM service. (PUT /v1/vm/service/{serviceId}/{action})

        :param service_id: The service ID.
        :param action: The action to perform, 'start' or 'stop'.
        """
        path = b'/vm/service/%s/%s' % (compat.convert_to_bytes(service_id),
                                       compat.convert_to_bytes(action))
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        return self._send_request(http_methods.PUT, path,
                                  params=params, config=config)

    @required(service_id=(bytes, str))
    def get_vm_service_metrics(self, service_id, metrics_type,
                               service_provider=None, start=None, end=None,
                               step_in_min=None, config=None):
        """
        Get VM service monitoring metrics. (GET /v1/monitor/service/vm/{serviceId})
        """
        path = b'/monitor/service/vm/%s' % compat.convert_to_bytes(service_id)
        params = {'serviceId': service_id, 'metricsType': metrics_type}
        if service_provider:
            params['serviceProvider'] = service_provider
        if start:
            params['start'] = start
        if end:
            params['end'] = end
        if step_in_min:
            params['stepInMin'] = step_in_min

        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(service_ids=list)
    def batch_delete_vm_services(self, service_ids,
                                 client_token=None, config=None):
        """
        Batch delete BEC VM services. (POST /v1/vm/service/batch/delete)
        """
        path = b'/vm/service/batch/delete'
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = json.dumps(service_ids)

        return self._send_request(http_methods.POST, path, body,
                                  params=params, config=config)

    @required(action=(bytes, str), service_ids=list)
    def batch_operate_vm_services(self, action, service_ids,
                                  client_token=None, config=None):
        """
        Batch operate (start/stop) BEC VM services. (PUT /v1/vm/service/batch/operate)
        """
        path = b'/vm/service/batch/operate'
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {
            'action': action,
            'idList': service_ids
        }

        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  params=params, config=config)

    # ======================================================================
    #  VM Instance (虚机实例) APIs  —  /v1/vm/instance
    # ======================================================================

    @required(service_id=(bytes, str), deploy_instances=list)
    def create_vm_service_instance(self, service_id, deploy_instances,
                                   image_id=None, image_type=None,
                                   system_volume=None, key_config=None,
                                   vm_name=None, spec=None, cpu=None, memory=None,
                                   need_public_ip=False, bandwidth=0,
                                   data_volume_list=None, dns_config=None,
                                   need_ipv6_public_ip=False,
                                   disable_intranet=False,
                                   disable_cloud_init=False,
                                   security_group_ids=None, hostname=None,
                                   reservation=None, auto_renew=None,
                                   template_id=None, deployset_id_list=None,
                                   user_data=None, tags=None,
                                   service_name=None,
                                   network_config_list=None, gpu=None,
                                   payment_method=None, direct_pay=None,
                                   hostname_gen_method=None, action_type=None,
                                   back_url=None, cuda_version=None,
                                   cudnn_version=None, driver_version=None,
                                   client_token=None, config=None):
        """
        Create VM instances under an existing VM service.
        (POST /v1/vm/service/{serviceId}/instance)

        :param service_id: The parent service ID.
        :param deploy_instances: Deployment region list.
        :type deploy_instances: list<bec_model.DeploymentInstance>

        The remaining parameters have the same meaning as in
        :func:`create_vm_service`.
        """
        path = b'/vm/service/%s/instance' % compat.convert_to_bytes(service_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {
            'deployInstances': [d.__dict__ for d in deploy_instances]
        }

        if image_id is not None:
            body['imageId'] = image_id
        if image_type is not None:
            body['imageType'] = image_type
        if system_volume is not None:
            body['systemVolume'] = system_volume.__dict__
        if key_config is not None:
            body['keyConfig'] = key_config.__dict__
        if vm_name is not None:
            body['vmName'] = vm_name
        if spec is not None:
            body['spec'] = spec
        if cpu is not None:
            body['cpu'] = cpu
        if memory is not None:
            body['memory'] = memory
        if need_public_ip:
            body['needPublicIp'] = need_public_ip
        if bandwidth != 0:
            body['bandwidth'] = bandwidth
        if data_volume_list is not None:
            body['dataVolumeList'] = [v.__dict__ for v in data_volume_list]
        if dns_config is not None:
            body['dnsConfig'] = dns_config.__dict__
        if need_ipv6_public_ip:
            body['needIpv6PublicIp'] = need_ipv6_public_ip
        if disable_intranet:
            body['disableIntranet'] = disable_intranet
        if disable_cloud_init:
            body['disableCloudInit'] = disable_cloud_init
        if security_group_ids is not None:
            body['securityGroupIds'] = security_group_ids
        if hostname is not None:
            body['hostname'] = hostname
        if reservation is not None:
            body['reservation'] = reservation.__dict__
        if auto_renew is not None:
            body['autoRenew'] = auto_renew.__dict__
        if template_id is not None:
            body['templateId'] = template_id
        if deployset_id_list is not None:
            body['deploysetIdList'] = deployset_id_list
        if user_data is not None:
            body['userData'] = user_data
        if tags is not None:
            body['tags'] = [t.__dict__ for t in tags]
        if service_name is not None:
            body['serviceName'] = service_name
        if network_config_list is not None:
            body['networkConfigList'] = [n.__dict__
                                         for n in network_config_list]
        if gpu is not None:
            body['gpu'] = gpu.__dict__
        if payment_method is not None:
            body['paymentMethod'] = payment_method
        if direct_pay is not None:
            body['directPay'] = direct_pay
        if hostname_gen_method is not None:
            body['hostnameGenMethod'] = hostname_gen_method
        if action_type is not None:
            body['actionType'] = action_type
        if back_url is not None:
            body['backUrl'] = back_url
        if cuda_version is not None:
            body['cudaVersion'] = cuda_version
        if cudnn_version is not None:
            body['cudnnVersion'] = cudnn_version
        if driver_version is not None:
            body['driverVersion'] = driver_version

        return self._send_request(http_methods.POST, path, json.dumps(body),
                                  params=params, config=config)

    def list_vm_instances(self, page_no=None, page_size=None,
                          keyword_type=None, keyword=None,
                          order=None, order_by=None, status=None,
                          region=None, os_name=None, service_id=None,
                          city=None, service_provider=None,
                          region_id=None, vpc_id=None, config=None):
        """
        List BEC VM instances. (GET /v1/vm/instance)

        :param order: Sort direction ("asc" or "desc").
        :param order_by: Field to sort by.
        :param status: Filter by instance status.
        :param region: Filter by region.
        :param os_name: Filter by OS name.
        :param service_id: Filter by parent service ID.
        :param city: Filter by city.
        :param service_provider: Filter by service provider.
        :param region_id: Filter by node (region) ID.
        :param vpc_id: Filter by VPC ID.
        """
        path = b'/vm/instance'
        params = {}
        if page_no:
            params['pageNo'] = page_no
        if page_size:
            params['pageSize'] = page_size
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        if order:
            params['order'] = order
        if order_by:
            params['orderBy'] = order_by
        if status:
            params['status'] = status
        if region:
            params['region'] = region
        if os_name:
            params['osName'] = os_name
        if service_id:
            params['serviceId'] = service_id
        if city:
            params['city'] = city
        if service_provider:
            params['serviceProvider'] = service_provider
        if region_id:
            params['regionId'] = region_id
        if vpc_id:
            params['vpcId'] = vpc_id

        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(vm_id=(bytes, str))
    def get_vm_instance(self, vm_id, config=None):
        """
        Get BEC VM instance details. (GET /v1/vm/instance/{vmId})
        """
        path = b'/vm/instance/%s' % compat.convert_to_bytes(vm_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(vm_id=(bytes, str))
    def delete_vm_instance(self, vm_id, client_token=None, config=None):
        """
        Delete a BEC VM instance. (DELETE /v1/vm/instance/{vmId})
        """
        path = b'/vm/instance/%s' % compat.convert_to_bytes(vm_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        return self._send_request(http_methods.DELETE, path,
                                  params=params, config=config)

    @required(vm_id=(bytes, str), update_type=(bytes, str))
    def update_vm_instance(self, vm_id, update_type,
                           admin_pass=None, vm_name=None,
                           hostname=None, bandwidth=None,
                           spec=None, cpu=None, memory=None,
                           image_id=None, image_type=None,
                           need_restart=False, data_volume_list=None,
                           system_volume=None, key_config=None,
                           dns_config=None, need_ipv6_public_ip=None,
                           security_group_ids=None, network_config=None,
                           client_token=None, config=None):
        """
        Update a BEC VM instance. (PUT /v1/vm/instance/{vmId})

        :param vm_id: The VM instance ID.
        :param update_type: Update type, one of:
            "vmName" — change VM name,
            "hostname" — change hostname,
            "password" — change admin password,
            "resource" — resize cpu/memory/spec/volume,
            "replicas" — change replicas,
            "securityGroup" — bind/unbind security group,
            "serviceName" — change service name.
        :param admin_pass: New admin password (for "password" type).
        :param vm_name: New VM name (for "vmName" type).
        :param hostname: New hostname (for "hostname" type).
        :param bandwidth: New bandwidth in Mbps.
        :param spec: New spec (for "resource" type).
        :param cpu: New CPU count (for "resource" type).
        :param memory: New memory in GB (for "resource" type).
        :param image_id: New image ID.
        :param image_type: Image type.
        :param need_restart: Whether to restart after update.
        :param data_volume_list: Data disk list.
        :param system_volume: System disk config.
        :param key_config: Key config.
        :param dns_config: DNS configuration.
        :param security_group_ids: Security group IDs (for "securityGroup" type).
        :param network_config: Network (public/private NIC) configuration.
        :type network_config: bec_model.NetworkConfigUpdateVmInstance
        """
        path = b'/vm/instance/%s' % compat.convert_to_bytes(vm_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {'type': update_type}

        if admin_pass is not None:
            body['adminPass'] = admin_pass
        if vm_name is not None:
            body['vmName'] = vm_name
        if hostname is not None:
            body['hostname'] = hostname
        if bandwidth is not None:
            body['bandwidth'] = bandwidth
        if spec is not None:
            body['spec'] = spec
        if cpu is not None:
            body['cpu'] = cpu
        if memory is not None:
            body['memory'] = memory
        if image_id is not None:
            body['imageId'] = image_id
        if image_type is not None:
            body['imageType'] = image_type
        if need_restart:
            body['needRestart'] = need_restart
        if data_volume_list is not None:
            body['dataVolumeList'] = [v.__dict__ for v in data_volume_list]
        if system_volume is not None:
            body['systemVolume'] = system_volume.__dict__
        if key_config is not None:
            body['keyConfig'] = key_config.__dict__
        if dns_config is not None:
            body['dnsConfig'] = dns_config.__dict__
        if need_ipv6_public_ip is not None:
            body['needIpv6PublicIp'] = need_ipv6_public_ip
        if security_group_ids is not None:
            body['securityGroupIds'] = security_group_ids
        if network_config is not None:
            body['networkConfig'] = network_config.__dict__

        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  params=params, config=config)

    @required(vm_id=(bytes, str), action=(bytes, str))
    def operate_vm_deployment(self, vm_id, action,
                              client_token=None, config=None):
        """
        Start, stop or restart a BEC VM instance.
        (PUT /v1/vm/instance/{vmId}/{action})

        :param vm_id: The VM instance ID.
        :param action: The action to perform, 'start', 'stop' or 'restart'.
        """
        path = b'/vm/instance/%s/%s' % (compat.convert_to_bytes(vm_id),
                                        compat.convert_to_bytes(action))
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        return self._send_request(http_methods.PUT, path,
                                  params=params, config=config)

    @required(vm_id=(bytes, str), image_id=(bytes, str))
    def reinstall_vm_instance(self, vm_id, image_id, image_type='bec',
                              key_config=None, admin_pass=None,
                              reset_data_disk=None, user_data=None,
                              cuda_version=None, cudnn_version=None,
                              driver_version=None,
                              client_token=None, config=None):
        """
        Reinstall OS of a BEC VM instance. (PUT /v1/vm/instance/{vmId}/system/reinstall)

        :param reset_data_disk: Whether to also reset (format) the data disks.
        :param user_data: User data (base64 encoded).
        :param cuda_version: CUDA version (GPU images).
        :param cudnn_version: cuDNN version (GPU images).
        :param driver_version: GPU driver version.
        """
        # The BEC API requires keyConfig. Keep admin_pass as a compatibility
        # shortcut, but normalize it to the documented request shape instead
        # of sending the legacy top-level adminPass field.
        if key_config is not None and admin_pass is not None:
            raise ValueError('key_config and admin_pass are mutually exclusive')
        if key_config is None and admin_pass is None:
            raise ValueError('key_config or admin_pass is required')
        gpu_args = (cuda_version, cudnn_version, driver_version)
        if any(value is not None for value in gpu_args) \
                and not all(value is not None for value in gpu_args):
            raise ValueError(
                'cuda_version, cudnn_version and driver_version must be '
                'provided together')

        path = b'/vm/instance/%s/system/reinstall' % compat.convert_to_bytes(vm_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {
            'imageId': image_id,
            'imageType': image_type
        }
        if key_config is not None:
            body['keyConfig'] = key_config.__dict__
        else:
            body['keyConfig'] = {
                'type': 'password',
                'adminPass': admin_pass
            }
        if reset_data_disk is not None:
            body['resetDataDisk'] = reset_data_disk
        if user_data is not None:
            body['userData'] = user_data
        if cuda_version is not None:
            body['cudaVersion'] = cuda_version
        if cudnn_version is not None:
            body['cudnnVersion'] = cudnn_version
        if driver_version is not None:
            body['driverVersion'] = driver_version

        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  params=params, config=config)

    @required(action=(bytes, str))
    def bind_security_group(self, action, instance_ids=None,
                            security_group_id=None, instances=None,
                            client_token=None, config=None):
        """
        Bind or unbind security groups for VM instances.
        (PUT /v1/vm/instance/securityGroup/{action})

        :param action: The action to perform, 'bind' or 'unbind'.
        :param instance_ids: List of VM instance IDs, all bound to
                             security_group_id.
        :param security_group_id: Security group ID to bind/unbind.
        :param instances: Per-instance bindings, allowing a different set of
                          security groups per instance. Takes precedence over
                          instance_ids/security_group_id.
        :type instances: list<bec_model.InstancesBinding>
        """
        path = b'/vm/instance/securityGroup/%s' % compat.convert_to_bytes(action)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {
            'instances': _build_instances_binding(
                instance_ids, security_group_id, instances)
        }

        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  params=params, config=config)

    @required(region=(bytes, str), service_provider=(bytes, str), city=(bytes, str))
    def list_node_vm_instances(self, region, service_provider, city,
                               page_no=None, page_size=None,
                               keyword_type=None, keyword=None, config=None):
        """
        List VM instances by node. (GET /v1/vm/instance/regions/{r}/sps/{sp}/cities/{c})
        """
        path = (b'/vm/instance/regions/%s/sps/%s/cities/%s'
                % (compat.convert_to_bytes(region),
                   compat.convert_to_bytes(service_provider),
                   compat.convert_to_bytes(city)))
        params = {}
        if page_no:
            params['pageNo'] = page_no
        if page_size:
            params['pageSize'] = page_size
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword

        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(vm_id=(bytes, str))
    def get_vm_instance_metrics(self, vm_id, metrics_type,
                                service_provider=None, start=None, end=None,
                                step_in_min=None, config=None):
        """
        Get VM instance monitoring metrics. (GET /v1/monitor/vm/{vmId})
        """
        path = b'/monitor/vm/%s' % compat.convert_to_bytes(vm_id)
        params = {'metricsType': metrics_type}
        if service_provider:
            params['serviceProvider'] = service_provider
        if start:
            params['start'] = start
        if end:
            params['end'] = end
        if step_in_min:
            params['stepInMin'] = step_in_min

        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(vm_id=(bytes, str))
    def get_vm_instance_config(self, vm_id, config=None):
        """
        Get VM instance configuration. (GET /v1/vm/instance/{vmId}/config)
        """
        path = b'/vm/instance/%s/config' % compat.convert_to_bytes(vm_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(vm_id=(bytes, str))
    def create_vm_private_ip(self, vm_id, secondary_private_ip_address_count=None,
                             private_ips=None, client_token=None, config=None):
        """
        Create private IP for a VM instance. (POST /v1/vm/instance/{vmId}/privateIp)
        """
        path = b'/vm/instance/%s/privateIp' % compat.convert_to_bytes(vm_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {}
        if secondary_private_ip_address_count is not None:
            body['secondaryPrivateIpAddressCount'] = secondary_private_ip_address_count
        if private_ips is not None:
            body['privateIps'] = private_ips

        return self._send_request(http_methods.POST, path, json.dumps(body),
                                  params=params, config=config)

    @required(vm_id=(bytes, str), private_ips=list)
    def delete_vm_private_ip(self, vm_id, private_ips,
                             client_token=None, config=None):
        """
        Delete (release) private IPs from a VM instance.
        (PUT /v1/vm/instance/{vmId}/privateIp/release)
        """
        path = b'/vm/instance/%s/privateIp/release' % compat.convert_to_bytes(vm_id)
        params = {}
        if client_token is None:
            params['clientToken'] = generate_client_token()
        else:
            params['clientToken'] = client_token

        body = {'privateIps': private_ips}

        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  params=params, config=config)

    # ======================================================================
    #  VM Image (虚机镜像) APIs  —  /v1/vm/image
    # ======================================================================

    @required(args=object)
    def create_vm_image(self, args, config=None):
        """
        Create a VM image from a running VM. (POST /v1/vm/image)

        :param args: the create args.
        :type args: bec_model.CreateVmImageArgs
        """
        path = b'/vm/image'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(image_id_list=list)
    def delete_vm_image(self, image_id_list, config=None):
        """
        Delete VM images. (DELETE /v1/vm/image)

        :param image_id_list: list of image IDs to delete.
        """
        path = b'/vm/image'
        params = {'imageIdList': ','.join(image_id_list)}
        return self._send_request(http_methods.DELETE, path,
                                  params=params, config=config)

    @required(image_id=(bytes, str))
    def update_vm_image(self, image_id, name, config=None):
        """
        Update a VM image name. (PUT /v1/vm/image/{imageId})
        """
        path = b'/vm/image/%s' % compat.convert_to_bytes(image_id)
        body = {'name': name}
        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  config=config)

    def list_vm_image(self, page_no=None, page_size=None, order=None,
                      order_by=None, type=None, keyword_type=None,
                      keyword=None, status=None, region=None, os_name=None,
                      service_id=None, config=None):
        """
        List VM images. (GET /v1/vm/image)

        Note: paging/sort/type query keys use PascalCase on the wire
        (PageNo/PageSize/Order/OrderBy/Type) to match the BEC API.
        """
        path = b'/vm/image'
        params = {}
        if page_no:
            params['PageNo'] = page_no
        if page_size:
            params['PageSize'] = page_size
        if order:
            params['Order'] = order
        if order_by:
            params['OrderBy'] = order_by
        if type:
            params['Type'] = type
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        if status:
            params['status'] = status
        if region:
            params['region'] = region
        if os_name:
            params['osName'] = os_name
        if service_id:
            params['serviceId'] = service_id
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(args=object)
    def import_image(self, args, config=None):
        """
        Import a VM image from a BOS url. (POST /v1/vm/image/import)

        :param args: the import args.
        :type args: bec_model.ImportImageArgs
        """
        path = b'/vm/image/import'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    # ======================================================================
    #  Deploy set (部署集) APIs  —  /v1/deployset
    # ======================================================================

    @required(args=object)
    def create_deploy_set(self, args, config=None):
        """
        Create a deploy set. (POST /v1/deployset/create)

        :type args: bec_model.CreateDeploySetArgs
        """
        path = b'/deployset/create'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(args=object)
    def update_vm_instance_deploy_set(self, args, config=None):
        """
        Attach a VM instance to deploy sets. (POST /v1/deployset/updateRelation)

        :type args: bec_model.UpdateVmDeploySetArgs
        """
        path = b'/deployset/updateRelation'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(args=object)
    def delete_vm_instance_from_deploy_set(self, args, config=None):
        """
        Remove VM instances from a deploy set. (POST /v1/deployset/delRelation)

        :type args: bec_model.DeleteVmDeploySetArgs
        """
        path = b'/deployset/delRelation'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(deploy_set_id=(bytes, str), args=object)
    def update_deploy_set(self, deploy_set_id, args, config=None):
        """
        Update a deploy set. (PUT /v1/deployset/{deploySetId})

        :type args: bec_model.CreateDeploySetArgs
        """
        path = b'/deployset/%s' % compat.convert_to_bytes(deploy_set_id)
        params = {'modifyAttribute': ''}
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config)

    def get_deploy_set_list(self, page_no=None, page_size=None,
                            keyword_type=None, keyword=None, config=None):
        """
        List deploy sets. (GET /v1/deployset/list)
        """
        path = b'/deployset/list'
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(deploy_set_id=(bytes, str))
    def get_deploy_set_detail(self, deploy_set_id, config=None):
        """
        Get deploy set detail. (GET /v1/deployset/{deploySetId})
        """
        path = b'/deployset/%s' % compat.convert_to_bytes(deploy_set_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(deploy_set_id=(bytes, str))
    def delete_deploy_set(self, deploy_set_id, config=None):
        """
        Delete a deploy set. (DELETE /v1/deployset/{deploySetId})
        """
        path = b'/deployset/%s' % compat.convert_to_bytes(deploy_set_id)
        return self._send_request(http_methods.DELETE, path, config=config)

    # ======================================================================
    #  Node (节点) APIs  —  /v1/node
    # ======================================================================

    @required(get_type=(bytes, str))
    def get_bec_available_node_info(self, get_type, config=None):
        """
        Get available edge node info. (GET /v1/node/type/{getType})
        """
        path = b'/node/type/%s' % compat.convert_to_bytes(get_type)
        return self._send_request(http_methods.GET, path, config=config)

    # ======================================================================
    #  VPC (私有网络) APIs  —  /v1/vpc
    # ======================================================================

    @required(args=object)
    def create_vpc(self, args, config=None):
        """
        Create a VPC. (POST /v1/vpc)

        :type args: bec_model.CreateVpcRequest
        """
        path = b'/vpc'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(vpc_id=(bytes, str), args=object)
    def update_vpc(self, vpc_id, args, config=None):
        """
        Update a VPC. (PUT /v1/vpc/{vpcId})

        :type args: bec_model.UpdateVpcRequest
        """
        path = b'/vpc/%s' % compat.convert_to_bytes(vpc_id)
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  config=config)

    def get_vpc_list(self, page_no=None, page_size=None, keyword_type=None,
                     keyword=None, region_id=None, config=None):
        """
        List VPCs. (GET /v1/vpc/list)
        """
        path = b'/vpc/list'
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        if region_id:
            params['regionId'] = region_id
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(vpc_id=(bytes, str))
    def get_vpc_detail(self, vpc_id, config=None):
        """
        Get VPC detail. (GET /v1/vpc/{vpcId})
        """
        path = b'/vpc/%s' % compat.convert_to_bytes(vpc_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(vpc_id=(bytes, str))
    def delete_vpc(self, vpc_id, config=None):
        """
        Delete a VPC. (DELETE /v1/vpc/{vpcId})
        """
        path = b'/vpc/%s' % compat.convert_to_bytes(vpc_id)
        return self._send_request(http_methods.DELETE, path, config=config)

    # ======================================================================
    #  Subnet (子网) APIs  —  /v1/vpc/subnet
    # ======================================================================

    @required(args=object)
    def create_subnet(self, args, config=None):
        """
        Create a subnet. (POST /v1/vpc/subnet)

        :type args: bec_model.CreateSubnetRequest
        """
        path = b'/vpc/subnet'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(subnet_id=(bytes, str), args=object)
    def update_subnet(self, subnet_id, args, config=None):
        """
        Update a subnet. (PUT /v1/vpc/subnet/{subnetId})

        :type args: bec_model.UpdateSubnetRequest
        """
        path = b'/vpc/subnet/%s' % compat.convert_to_bytes(subnet_id)
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  config=config)

    def get_subnet_list(self, page_no=None, page_size=None, keyword_type=None,
                        keyword=None, vpc_id=None, config=None):
        """
        List subnets. (GET /v1/vpc/subnet/list)
        """
        path = b'/vpc/subnet/list'
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        if vpc_id:
            params['vpcId'] = vpc_id
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(subnet_id=(bytes, str))
    def get_subnet_detail(self, subnet_id, config=None):
        """
        Get subnet detail. (GET /v1/vpc/subnet/{subnetId})
        """
        path = b'/vpc/subnet/%s' % compat.convert_to_bytes(subnet_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(subnet_id=(bytes, str))
    def delete_subnet(self, subnet_id, config=None):
        """
        Delete a subnet. (DELETE /v1/vpc/subnet/{subnetId})
        """
        path = b'/vpc/subnet/%s' % compat.convert_to_bytes(subnet_id)
        return self._send_request(http_methods.DELETE, path, config=config)

    # ======================================================================
    #  Route table / rule (路由) APIs  —  /v1/route
    # ======================================================================

    @required(table_id=(bytes, str), args=object)
    def update_route_table(self, table_id, args, config=None):
        """
        Update a route table. (PUT /v1/route/update/{tableId})

        :type args: bec_model.UpdateRouteTableRequest
        """
        path = b'/route/update/%s' % compat.convert_to_bytes(table_id)
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  config=config)

    def get_route_table_list(self, page_no=None, page_size=None,
                             keyword_type=None, keyword=None, region_id=None,
                             vpc_id=None, config=None):
        """
        List route tables. (GET /v1/route/list)
        """
        path = b'/route/list'
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        if region_id:
            params['regionId'] = region_id
        if vpc_id:
            params['vpcId'] = vpc_id
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(table_id=(bytes, str))
    def get_route_table_detail(self, table_id, config=None):
        """
        Get route table detail. (GET /v1/route/detail/{tableId})
        """
        path = b'/route/detail/%s' % compat.convert_to_bytes(table_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(args=object)
    def create_route_rule(self, args, config=None):
        """
        Create a route rule. (POST /v1/route/rule)

        :type args: bec_model.CreateRouteRuleRequest
        """
        path = b'/route/rule'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(table_id=(bytes, str))
    def get_route_rule_list(self, table_id, page_no=None, page_size=None,
                            config=None):
        """
        List route rules of a table. (GET /v1/route/rule/list/{tableId})
        """
        path = b'/route/rule/list/%s' % compat.convert_to_bytes(table_id)
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(rule_id=(bytes, str))
    def delete_route_rule(self, rule_id, config=None):
        """
        Delete a route rule. (DELETE /v1/route/rule/delete/{ruleId})
        """
        path = b'/route/rule/delete/%s' % compat.convert_to_bytes(rule_id)
        return self._send_request(http_methods.DELETE, path, config=config)

    # ======================================================================
    #  Edge container service (边缘容器服务) APIs  —  /v1/service
    # ======================================================================
    # ======================================================================
    #  Load balancer (负载均衡 BLB) APIs  —  /v1/blb, /v1/monitor/lb
    # ======================================================================

    @required(args=object)
    def create_blb(self, args, config=None):
        """
        Create a BLB. (POST /v1/blb)

        :type args: bec_model.CreateBlbArgs
        """
        path = b'/blb'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str))
    def delete_blb(self, blb_id, config=None):
        """
        Delete a BLB. (DELETE /v1/blb/{blbId})
        """
        path = b'/blb/%s' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.DELETE, path, config=config)

    def get_blb_list(self, lb_type=None, order=None, order_by=None,
                     keyword=None, keyword_type=None, status=None, region=None,
                     page_no=None, page_size=None, config=None):
        """
        List BLBs. (GET /v1/blb)
        """
        path = b'/blb'
        params = {}
        if order:
            params['order'] = order
        if order_by:
            params['orderBy'] = order_by
        if keyword:
            params['keyword'] = keyword
        if keyword_type:
            params['keywordType'] = keyword_type
        if status:
            params['status'] = status
        if region:
            params['region'] = region
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        if lb_type:
            params['lbType'] = lb_type
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(blb_id=(bytes, str))
    def get_blb_detail(self, blb_id, config=None):
        """
        Get a BLB detail. (GET /v1/blb/{blbId})
        """
        path = b'/blb/%s' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(blb_id=(bytes, str), args=object)
    def update_blb(self, blb_id, args, config=None):
        """
        Update a BLB. (PUT /v1/blb/{blbId})

        :type args: bec_model.UpdateBlbArgs
        """
        path = b'/blb/%s' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str), args=object)
    def create_blb_monitor_port(self, blb_id, args, config=None):
        """
        Create a BLB monitor port. (POST /v1/blb/{blbId}/monitor)

        :type args: bec_model.BlbMonitorArgs
        """
        path = b'/blb/%s/monitor' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str), ports=list)
    def delete_blb_monitor_port(self, blb_id, ports, config=None):
        """
        Delete BLB monitor ports. (DELETE /v1/blb/{blbId}/monitor)

        :param ports: list of bec_model.BlbPort.
        """
        path = b'/blb/%s/monitor' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.DELETE, path, _dumps(ports),
                                  config=config)

    @required(blb_id=(bytes, str))
    def get_blb_monitor_port_list(self, blb_id, page_no=None, page_size=None,
                                  config=None):
        """
        List BLB monitor ports. (GET /v1/blb/{blbId}/monitor)
        """
        path = b'/blb/%s/monitor' % compat.convert_to_bytes(blb_id)
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(blb_id=(bytes, str), args=object)
    def update_blb_monitor_port(self, blb_id, args, config=None):
        """
        Update a BLB monitor port. (PUT /v1/blb/{blbId}/monitor)

        :type args: bec_model.BlbMonitorArgs
        """
        path = b'/blb/%s/monitor' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str))
    def get_blb_monitor_port_details(self, blb_id, protocol=None, port=None,
                                     config=None):
        """
        Get a BLB monitor port detail. (GET /v1/blb/{blbId}/monitor/port)
        """
        path = b'/blb/%s/monitor/port' % compat.convert_to_bytes(blb_id)
        params = {}
        if protocol:
            params['protocol'] = protocol
        if port:
            params['port'] = port
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(args=object)
    def batch_create_blb(self, args, config=None):
        """
        Batch create BLBs. (POST /v1/blb/batch/create)

        :type args: bec_model.BatchCreateBlbArgs
        """
        path = b'/blb/batch/create'
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(blb_id_list=list)
    def batch_delete_blb(self, blb_id_list, config=None):
        """
        Batch delete BLBs. (POST /v1/blb/batch/delete)

        :param blb_id_list: list of BLB IDs.
        """
        path = b'/blb/batch/delete'
        return self._send_request(http_methods.POST, path,
                                  json.dumps(blb_id_list), config=config)

    @required(blb_id=(bytes, str), args=object)
    def batch_create_blb_monitor(self, blb_id, args, config=None):
        """
        Batch create BLB monitor ports.
        (POST /v1/blb/batch/create/{blbId}/monitor)

        :type args: bec_model.BatchCreateBlbMonitorArg
        """
        path = b'/blb/batch/create/%s/monitor' % compat.convert_to_bytes(
            blb_id)
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str))
    def get_blb_backend_pod_list(self, blb_id, page_no=None, page_size=None,
                                 config=None):
        """
        List BLB backend pods. (GET /v1/blb/{blbId}/binded)
        """
        path = b'/blb/%s/binded' % compat.convert_to_bytes(blb_id)
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(blb_id=(bytes, str))
    def get_blb_backend_binding_sts_list(self, blb_id, page_no=None,
                                         page_size=None, keyword_type=None,
                                         keyword=None, config=None):
        """
        List BLB backend statefulsets. (GET /v1/blb/{blbId}/binding)
        """
        path = b'/blb/%s/binding' % compat.convert_to_bytes(blb_id)
        params = {}
        if page_size:
            params['pageSize'] = page_size
        if page_no:
            params['pageNo'] = page_no
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(blb_id=(bytes, str))
    def get_blb_binding_pod_list_with_sts(self, blb_id, sts_name=None,
                                          config=None):
        """
        List bindable pods under a statefulset. (GET /v1/blb/{blbId}/bindingpod)
        """
        path = b'/blb/%s/bindingpod' % compat.convert_to_bytes(blb_id)
        params = {}
        if sts_name:
            params['stsName'] = sts_name
        # This API returns a top-level JSON array (Go: []api.Backends), so the
        # default object-based parser cannot be used.
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config,
                                  body_parser=_parse_list_json)

    @required(blb_id=(bytes, str), args=object)
    def create_blb_binding(self, blb_id, args, config=None):
        """
        Bind backends to a BLB. (POST /v1/blb/{blbId}/binding)

        :type args: bec_model.CreateBlbBindingArgs
        """
        path = b'/blb/%s/binding' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str), args=object)
    def delete_blb_bind_pod(self, blb_id, args, config=None):
        """
        Unbind pods from a BLB. (DELETE /v1/blb/{blbId}/binded)

        :type args: bec_model.DeleteBlbBindPodArgs
        """
        path = b'/blb/%s/binded' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.DELETE, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str), args=object)
    def update_blb_bind_pod_weight(self, blb_id, args, config=None):
        """
        Update bound pod weights. (PUT /v1/blb/{blbId}/binded)

        :type args: bec_model.UpdateBindPodWeightArgs
        """
        path = b'/blb/%s/binded' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  config=config)

    @required(blb_id=(bytes, str))
    def get_blb_metrics(self, blb_id, ip_type=None, port=None,
                        service_provider=None, start=None, end=None,
                        step_in_min=None, metrics_type=None, config=None):
        """
        Get BLB metrics. (GET /v1/monitor/lb/{blbId})
        """
        path = b'/monitor/lb/%s' % compat.convert_to_bytes(blb_id)
        params = {'blbId': blb_id}
        if port:
            params['port'] = port
        if service_provider:
            params['serviceProvider'] = service_provider
        if ip_type:
            params['ipType'] = ip_type
        if start:
            params['start'] = start
        if metrics_type:
            params['metricsType'] = metrics_type
        if end:
            params['end'] = end
        if step_in_min:
            params['stepInMin'] = step_in_min
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    # ======================================================================
    #  Application load balancer (应用型负载均衡 APP BLB) APIs  —  /v2/appblb
    # ======================================================================

    @required(args=object)
    def create_app_blb(self, args, client_token=None, config=None):
        """
        Create an application BLB. (POST /v2/appblb)

        :type args: bec_model.CreateAppBlbRequest
        """
        path = b'/appblb'
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def update_app_blb(self, blb_id, args, client_token=None, config=None):
        """
        Update an application BLB. (PUT /v2/appblb/{blbId})

        :type args: bec_model.ModifyBecBlbRequest
        """
        path = b'/appblb/%s' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    def get_app_blb_list(self, marker=None, max_keys=None, config=None):
        """
        List application BLBs. (GET /v2/appblb)
        """
        path = b'/appblb'
        params = {}
        if marker:
            params['marker'] = marker
        if max_keys:
            params['maxKeys'] = max_keys
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_app_blb_details(self, blb_id, config=None):
        """
        Get an application BLB detail. (GET /v2/appblb/{blbId})
        """
        path = b'/appblb/%s' % compat.convert_to_bytes(blb_id)
        return self._send_request(http_methods.GET, path, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def delete_app_blb_instance(self, blb_id, client_token=None, config=None):
        """
        Delete an application BLB. (DELETE /v2/appblb/{blbId})
        """
        path = b'/appblb/%s' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.DELETE, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def create_tcp_listener(self, blb_id, args, client_token=None,
                            config=None):
        """
        Create an application BLB TCP listener.
        (POST /v2/appblb/{blbId}/TCPlistener)

        :type args: bec_model.CreateBecAppBlbTcpListenerRequest
        """
        path = b'/appblb/%s/TCPlistener' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), listener_port=(bytes, str), args=object)
    def update_tcp_listener(self, blb_id, listener_port, args,
                            client_token=None, config=None):
        """
        Update an application BLB TCP listener.
        (PUT /v2/appblb/{blbId}/TCPlistener)

        :type args: bec_model.UpdateBecAppBlbTcpListenerRequest
        """
        path = b'/appblb/%s/TCPlistener' % compat.convert_to_bytes(blb_id)
        params = {'listenerPort': listener_port}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_tcp_listener(self, blb_id, listener_port=None, marker=None,
                         max_keys=None, config=None):
        """
        List application BLB TCP listeners.
        (GET /v2/appblb/{blbId}/TCPlistener)
        """
        path = b'/appblb/%s/TCPlistener' % compat.convert_to_bytes(blb_id)
        params = {}
        if listener_port:
            params['listenerPort'] = listener_port
        if max_keys:
            params['maxKeys'] = max_keys
        if marker:
            params['marker'] = marker
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def create_udp_listener(self, blb_id, args, client_token=None,
                            config=None):
        """
        Create an application BLB UDP listener.
        (POST /v2/appblb/{blbId}/UDPlistener)

        :type args: bec_model.CreateBecAppBlbUdpListenerRequest
        """
        path = b'/appblb/%s/UDPlistener' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), listener_port=(bytes, str), args=object)
    def update_udp_listener(self, blb_id, listener_port, args,
                            client_token=None, config=None):
        """
        Update an application BLB UDP listener.
        (PUT /v2/appblb/{blbId}/UDPlistener)

        :type args: bec_model.UpdateBecAppBlbUdpListenerRequest
        """
        path = b'/appblb/%s/UDPlistener' % compat.convert_to_bytes(blb_id)
        params = {'listenerPort': listener_port}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_udp_listener(self, blb_id, listener_port=None, marker=None,
                         max_keys=None, config=None):
        """
        List application BLB UDP listeners.
        (GET /v2/appblb/{blbId}/UDPlistener)
        """
        path = b'/appblb/%s/UDPlistener' % compat.convert_to_bytes(blb_id)
        params = {}
        if listener_port:
            params['listenerPort'] = listener_port
        if max_keys:
            params['maxKeys'] = max_keys
        if marker:
            params['marker'] = marker
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def delete_app_blb_listener(self, blb_id, args, client_token=None,
                                config=None):
        """
        Delete application BLB listeners. (PUT /v2/appblb/{blbId}/listener)

        :type args: bec_model.DeleteBlbListenerRequest
        """
        path = b'/appblb/%s/listener' % compat.convert_to_bytes(blb_id)
        params = {'batchdelete': ''}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def create_ip_group(self, blb_id, args, client_token=None, config=None):
        """
        Create an application BLB ip group. (POST /v2/appblb/{blbId}/ipgroup)

        :type args: bec_model.CreateBlbIpGroupRequest
        """
        path = b'/appblb/%s/ipgroup' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def update_ip_group(self, blb_id, args, client_token=None, config=None):
        """
        Update an application BLB ip group. (PUT /v2/appblb/{blbId}/ipgroup)

        :type args: bec_model.UpdateBlbIpGroupRequest
        """
        path = b'/appblb/%s/ipgroup' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_ip_group(self, blb_id, name=None, exactly_match=None, marker=None,
                     max_keys=None, config=None):
        """
        List application BLB ip groups. (GET /v2/appblb/{blbId}/ipgroup)

        Note: ``exactlyMatch`` is always sent (defaults to ``false``) and the
        marker query key is spelled ``maker`` to match the BEC API.
        """
        path = b'/appblb/%s/ipgroup' % compat.convert_to_bytes(blb_id)
        params = {}
        if name:
            params['name'] = name
        params['exactlyMatch'] = 'true' if exactly_match else 'false'
        if marker:
            params['maker'] = marker
        if max_keys:
            params['maxKeys'] = max_keys
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def delete_ip_group(self, blb_id, args, client_token=None, config=None):
        """
        Delete an application BLB ip group. (PUT /v2/appblb/{blbId}/ipgroup)

        :type args: bec_model.DeleteBlbIpGroupRequest
        """
        path = b'/appblb/%s/ipgroup' % compat.convert_to_bytes(blb_id)
        params = {'delete': ''}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def create_ip_group_policy(self, blb_id, args, client_token=None,
                               config=None):
        """
        Create an application BLB ip group backend policy.
        (POST /v2/appblb/{blbId}/ipgroup/backendpolicy)

        :type args: bec_model.CreateBlbIpGroupBackendPolicyRequest
        """
        path = b'/appblb/%s/ipgroup/backendpolicy' % compat.convert_to_bytes(
            blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def update_ip_group_policy(self, blb_id, args, client_token=None,
                               config=None):
        """
        Update an application BLB ip group backend policy.
        (PUT /v2/appblb/{blbId}/ipgroup/backendpolicy)

        :type args: bec_model.UpdateBlbIpGroupBackendPolicyRequest
        """
        path = b'/appblb/%s/ipgroup/backendpolicy' % compat.convert_to_bytes(
            blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_ip_group_policy_list(self, blb_id, ip_group_id=None, marker=None,
                                 max_keys=None, config=None):
        """
        List application BLB ip group backend policies.
        (GET /v2/appblb/{blbId}/ipgroup/backendpolicy)
        """
        path = b'/appblb/%s/ipgroup/backendpolicy' % compat.convert_to_bytes(
            blb_id)
        params = {}
        if ip_group_id:
            params['ipGroupId'] = ip_group_id
        if marker:
            params['maker'] = marker
        if max_keys:
            params['maxKeys'] = max_keys
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def delete_ip_group_policy(self, blb_id, args, client_token=None,
                               config=None):
        """
        Delete application BLB ip group backend policies.
        (DELETE /v2/appblb/{blbId}/ipgroup/backendpolicy)

        :type args: bec_model.DeleteBlbIpGroupBackendPolicyRequest
        """
        path = b'/appblb/%s/ipgroup/backendpolicy' % compat.convert_to_bytes(
            blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.DELETE, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def create_ip_group_member(self, blb_id, args, client_token=None,
                               config=None):
        """
        Create application BLB ip group members.
        (POST /v2/appblb/{blbId}/ipgroup/member)

        :type args: bec_model.CreateBlbIpGroupMemberRequest
        """
        path = b'/appblb/%s/ipgroup/member' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def update_ip_group_member(self, blb_id, args, client_token=None,
                               config=None):
        """
        Update application BLB ip group members.
        (PUT /v2/appblb/{blbId}/ipgroup/member)

        :type args: bec_model.UpdateBlbIpGroupMemberRequest
        """
        path = b'/appblb/%s/ipgroup/member' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_ip_group_member_list(self, blb_id, ip_group_id=None, marker=None,
                                 max_keys=None, config=None):
        """
        List application BLB ip group members.
        (GET /v2/appblb/{blbId}/ipgroup/member)
        """
        path = b'/appblb/%s/ipgroup/member' % compat.convert_to_bytes(blb_id)
        params = {}
        if ip_group_id:
            params['ipGroupId'] = ip_group_id
        if marker:
            params['maker'] = marker
        if max_keys:
            params['maxKeys'] = max_keys
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def delete_ip_group_member(self, blb_id, args, client_token=None,
                               config=None):
        """
        Delete application BLB ip group members.
        (PUT /v2/appblb/{blbId}/ipgroup/member)

        :type args: bec_model.DeleteBlbIpGroupBackendMemberRequest
        """
        path = b'/appblb/%s/ipgroup/member' % compat.convert_to_bytes(blb_id)
        params = {'delete': ''}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def create_listener_policy(self, blb_id, args, client_token=None,
                               config=None):
        """
        Create application BLB listener policies.
        (POST /v2/appblb/{blbId}/policys)

        :type args: bec_model.CreateAppBlbPoliciesRequest
        """
        path = b'/appblb/%s/policys' % compat.convert_to_bytes(blb_id)
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.POST, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str))
    def get_listener_policy(self, blb_id, port=None, type=None, marker=None,
                            max_keys=None, config=None):
        """
        List application BLB listener policies.
        (GET /v2/appblb/{blbId}/policys)
        """
        path = b'/appblb/%s/policys' % compat.convert_to_bytes(blb_id)
        params = {}
        if type:
            params['type'] = type
        if port:
            params['port'] = port
        if marker:
            params['maker'] = marker
        if max_keys:
            params['maxKeys'] = max_keys
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config, prefix=BecClient.prefix_v2)

    @required(blb_id=(bytes, str), args=object)
    def delete_listener_policy(self, blb_id, args, client_token=None,
                               config=None):
        """
        Delete application BLB listener policies.
        (PUT /v2/appblb/{blbId}/policys)

        :type args: bec_model.DeleteAppBlbPoliciesRequest
        """
        path = b'/appblb/%s/policys' % compat.convert_to_bytes(blb_id)
        params = {'batchdelete': ''}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, path, _dumps(args),
                                  params=params, config=config,
                                  prefix=BecClient.prefix_v2)

    # ======================================================================
    #  Bare metal (裸金属) APIs  —  /v1/bm
    # ======================================================================

    def get_bm_nodes(self, config=None):
        """Get the nodes where the user's bare metal servers are located.
        (GET /v1/bm/node)

        The API returns a top-level JSON array, so a list-aware parser is used.
        """
        return self._send_request(http_methods.GET, b'/bm/node',
                                  config=config,
                                  body_parser=_parse_list_json)

    def get_bm_list(self, page_no=None, page_size=None, status=None,
                    keyword_type=None, keyword=None, config=None):
        """List bare metal servers. (GET /v1/bm)"""
        path = b'/bm'
        params = {}
        if page_no:
            params['pageNo'] = page_no
        if page_size:
            params['pageSize'] = page_size
        if status:
            params['status'] = status
        if keyword_type:
            params['keywordType'] = keyword_type
        if keyword:
            params['keyword'] = keyword
        return self._send_request(http_methods.GET, path,
                                  params=params, config=config)

    @required(bm_id=(bytes, str))
    def get_bm_detail(self, bm_id, config=None):
        """Get bare metal server detail. (GET /v1/bm/{bmId})"""
        path = b'/bm/%s' % compat.convert_to_bytes(bm_id)
        return self._send_request(http_methods.GET, path, config=config)

    @required(args=object)
    def create_bm(self, args, config=None):
        """Create a bare metal server. (POST /v1/bm)

        :type args: bec_model.CreateBmArgs
        """
        return self._send_request(http_methods.POST, b'/bm', _dumps(args),
                                  config=config)

    @required(args=object)
    def batch_operate_bm(self, args, client_token=None, config=None):
        """Operate bare metal servers: start/stop/restart/rebuild/changePass.
        (PUT /v1/bm/batch/operate)

        :type args: bec_model.BmBatchOperateArgs
        """
        params = {}
        if client_token:
            params['clientToken'] = client_token
        return self._send_request(http_methods.PUT, b'/bm/batch/operate',
                                  _dumps(args), params=params, config=config)

    @required(bm_id=(bytes, str), name=(bytes, str))
    def update_bm(self, bm_id, name, config=None):
        """Update a bare metal server name. (PUT /v1/bm/{bmId})

        :param bm_id: bare metal ID.
        :param name: new bare metal name.
        """
        path = b'/bm/%s' % compat.convert_to_bytes(bm_id)
        body = {'name': compat.convert_to_string(name)}
        return self._send_request(http_methods.PUT, path, json.dumps(body),
                                  config=config)

    def get_bm_overview(self, config=None):
        """Get the user's bare metal overview.
        (GET /v1/overview/summary/bm)
        """
        return self._send_request(http_methods.GET, b'/overview/summary/bm',
                                  config=config)

    @required(metrics_type=(bytes, str))
    def get_bm_bandwidth_metrics(self, metrics_type, start, end, region=None,
                                 city=None, service_provider=None,
                                 config=None):
        """Get node-level bare metal bandwidth metrics.
        (GET /v1/monitor/overview/bm/{metricsType})

        :param metrics_type: BANDWIDTH_RECEIVE / BANDWIDTH_TRANSMIT.
        :param start: start time, Unix seconds.
        :param end: end time, Unix seconds.

        Note: this API is served by the monitoring endpoint.
        """
        path = b'/monitor/overview/bm/%s' % compat.convert_to_bytes(
            metrics_type)
        params = {'start': start, 'end': end}
        if region:
            params['region'] = region
        if city:
            params['city'] = city
        if service_provider:
            params['serviceProvider'] = service_provider
        return self._send_request(http_methods.GET, path, params=params,
                                  config=config)

    @required(bm_ids=list)
    def batch_delete_bm(self, bm_ids, config=None):
        """Batch delete bare metal servers. (DELETE /v1/bm?bmIds=...)

        :param bm_ids: list of bare metal IDs.
        """
        params = {'bmIds': ','.join(
            compat.convert_to_string(i) for i in bm_ids)}
        return self._send_request(http_methods.DELETE, b'/bm',
                                  params=params, config=config)

    @required(bm_id=(bytes, str))
    def get_bm_vnc_url(self, bm_id, web_shell_path=None, config=None):
        """Generate a bare metal VNC URL.
        (POST /v1/token/bmVncUrl/generate)

        :param bm_id: bare metal ID.
        :param web_shell_path: optional shell path, default /bin/sh.
        """
        body = {'bmId': compat.convert_to_string(bm_id)}
        if web_shell_path:
            body['webShellPath'] = compat.convert_to_string(web_shell_path)
        return self._send_request(http_methods.POST,
                                  b'/token/bmVncUrl/generate',
                                  json.dumps(body), config=config)

    @required(instance_ids=list)
    def refund_bm(self, instance_ids, config=None):
        """Refund prepaid bare metal instances. (POST /v1/bm/delete)

        :param instance_ids: list of prepaid bare metal IDs (max 20).
        """
        body = {'instanceIds': [
            compat.convert_to_string(i) for i in instance_ids]}
        return self._send_request(http_methods.POST, b'/bm/delete',
                                  json.dumps(body), config=config)


def _parse_list_json(http_response, response):
    """Parse a JSON response whose top level may be an array.

    ``handler.parse_json`` assumes a JSON object; some BEC APIs (e.g.
    ``GET /v1/bm/node``) return a bare array. Arrays are exposed as
    ``response.result``.
    """
    body = http_response.read()
    if body:
        body = compat.convert_to_string(body)
        data = json.loads(body, object_hook=utils.dict_to_python_object)
        if isinstance(data, list):
            response.__dict__['result'] = data
        elif hasattr(data, '__dict__'):
            response.__dict__.update(data.__dict__)
        response.__dict__['raw_data'] = body
        response.__dict__['status_code'] = http_response.status
    http_response.close()
    return True


def _to_request_dict(obj):
    """
    Recursively convert a model object / list / dict into a JSON-serializable
    structure, dropping any attribute whose value is ``None``.

    This mirrors the Go SDK's ``omitempty`` behavior for unset fields: model
    classes assign every attribute unconditionally, and unset (``None``)
    attributes are removed here before the request is sent.
    """
    if obj is None:
        return None
    if isinstance(obj, (bytes, str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return dict((k, _to_request_dict(v))
                    for k, v in obj.items() if v is not None)
    if isinstance(obj, (list, tuple)):
        return [_to_request_dict(v) for v in obj]
    if hasattr(obj, '__dict__'):
        return dict((k, _to_request_dict(v))
                    for k, v in vars(obj).items() if v is not None)
    return obj


def _dumps(obj):
    """JSON-encode a model object / dict / list after dropping None values."""
    return json.dumps(_to_request_dict(obj))


def _build_metrics_params(metrics_type, service_provider, start, end,
                          step_in_min, **id_params):
    """
    Build the shared query params for the container service/deployment/pod
    monitoring APIs. ``id_params`` carries the resource id query key
    (serviceId / deploymentId / podId), which is sent in addition to the
    path segment to match the BEC API.
    """
    params = {}
    if service_provider:
        params['serviceProvider'] = service_provider
    if metrics_type:
        params['metricsType'] = metrics_type
    for key, value in id_params.items():
        if value:
            params[key] = value
    if step_in_min:
        params['stepInMin'] = step_in_min
    if start:
        params['start'] = start
    if end:
        params['end'] = end
    return params


def _build_instances_binding(instance_ids, security_group_id, instances):
    """
    Build the "instances" body field for the security group bind/unbind APIs.

    Either instances (list<bec_model.InstancesBinding>) or both instance_ids
    and security_group_id must be provided.
    :return:
    :rtype list<dict>
    """
    if instances is not None:
        return [i.__dict__ for i in instances]
    if instance_ids is None or security_group_id is None:
        raise ValueError('either instances or both instance_ids and '
                         'security_group_id must be specified')
    return [{'instanceId': iid, 'securityGroupIds': [security_group_id]}
            for iid in instance_ids]


def generate_client_token_by_uuid():
    """
    The default method to generate the random string for client_token
    if the optional parameter client_token is not specified by the user.
    :return:
    :rtype string
    """
    return str(uuid.uuid4())


generate_client_token = generate_client_token_by_uuid
