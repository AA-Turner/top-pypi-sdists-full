r'''
# `aws_odb_autonomous_database`

Refer to the Terraform Registry for docs: [`aws_odb_autonomous_database`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database).
'''
from __future__ import annotations

from pkgutil import extend_path
__path__ = extend_path(__path__, __name__)

import abc
import builtins
import datetime
import enum
import typing

import jsii
import publication
import typing_extensions

from jsii._type_checking import cached_type_hints, check_type


from .._jsii import *

class _LazyImport:
    def __init__(self, module_name: str) -> None:
        self._module_name = module_name
        self._module: typing.Any = None
    def __getattr__(self, name: str) -> typing.Any:
        if self._module is None:
            import importlib
            self._module = importlib.import_module(self._module_name)
        return getattr(self._module, name)

if typing.TYPE_CHECKING:

    import cdktn as _cdktn_78ede62e
    import constructs as _constructs_77d1e7e8
else:

    _cdktn_78ede62e = _LazyImport("cdktn")
    _constructs_77d1e7e8 = _LazyImport("constructs")


class OdbAutonomousDatabase(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabase",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database aws_odb_autonomous_database}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        admin_password: typing.Optional[builtins.str] = None,
        admin_password_source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseAdminPasswordSource", typing.Dict[builtins.str, typing.Any]]]]] = None,
        admin_password_wo: typing.Optional[builtins.str] = None,
        admin_password_wo_version: typing.Optional[jsii.Number] = None,
        allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
        autonomous_maintenance_schedule_type: typing.Optional[builtins.str] = None,
        auto_refresh_frequency_in_seconds: typing.Optional[jsii.Number] = None,
        auto_refresh_point_lag_in_seconds: typing.Optional[jsii.Number] = None,
        backup_retention_period_in_days: typing.Optional[jsii.Number] = None,
        byol_compute_count_limit: typing.Optional[jsii.Number] = None,
        character_set: typing.Optional[builtins.str] = None,
        compute_count: typing.Optional[jsii.Number] = None,
        cpu_core_count: typing.Optional[jsii.Number] = None,
        customer_contacts_to_send_to_oci: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseCustomerContactsToSendToOci", typing.Dict[builtins.str, typing.Any]]]]] = None,
        database_edition: typing.Optional[builtins.str] = None,
        data_storage_size_in_gbs: typing.Optional[jsii.Number] = None,
        data_storage_size_in_tbs: typing.Optional[jsii.Number] = None,
        db_name: typing.Optional[builtins.str] = None,
        db_tools_details: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseDbToolsDetails", typing.Dict[builtins.str, typing.Any]]]]] = None,
        db_version: typing.Optional[builtins.str] = None,
        db_workload: typing.Optional[builtins.str] = None,
        display_name: typing.Optional[builtins.str] = None,
        encryption_key_provider: typing.Optional[builtins.str] = None,
        is_auto_scaling_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_auto_scaling_for_storage_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_backup_retention_locked: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_local_data_guard_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_mtls_connection_required: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_refreshable_clone: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
        license_model: typing.Optional[builtins.str] = None,
        local_adg_auto_failover_max_data_loss_limit: typing.Optional[jsii.Number] = None,
        long_term_backup_schedule: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseLongTermBackupSchedule", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ncharacter_set: typing.Optional[builtins.str] = None,
        odb_network_id: typing.Optional[builtins.str] = None,
        open_mode: typing.Optional[builtins.str] = None,
        permission_level: typing.Optional[builtins.str] = None,
        private_endpoint_ip: typing.Optional[builtins.str] = None,
        private_endpoint_label: typing.Optional[builtins.str] = None,
        refreshable_mode: typing.Optional[builtins.str] = None,
        region: typing.Optional[builtins.str] = None,
        resource_pool_leader_id: typing.Optional[builtins.str] = None,
        resource_pool_summary: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseResourcePoolSummary", typing.Dict[builtins.str, typing.Any]]]]] = None,
        scheduled_operations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseScheduledOperations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        source: typing.Optional[builtins.str] = None,
        source_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        standby_allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
        standby_allowlisted_ips_source: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        time_of_auto_refresh_start: typing.Optional[builtins.str] = None,
        timeouts: typing.Optional[typing.Union["OdbAutonomousDatabaseTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        transportable_tablespace: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseTransportableTablespace", typing.Dict[builtins.str, typing.Any]]]]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database aws_odb_autonomous_database} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param admin_password: Password for the ADMIN user. This value is stored in Terraform state. Use admin_password_wo with Terraform 1.11 or later to avoid storing the password in state. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password OdbAutonomousDatabase#admin_password}
        :param admin_password_source: admin_password_source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_source OdbAutonomousDatabase#admin_password_source}
        :param admin_password_wo: Password for the ADMIN user. This write-only value is never stored in Terraform state. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_wo OdbAutonomousDatabase#admin_password_wo}
        :param admin_password_wo_version: Arbitrary version used to trigger an ADMIN password update. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_wo_version OdbAutonomousDatabase#admin_password_wo_version}
        :param allowlisted_ips: IP addresses allowed to access the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#allowlisted_ips OdbAutonomousDatabase#allowlisted_ips}
        :param autonomous_maintenance_schedule_type: Maintenance schedule type for the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#autonomous_maintenance_schedule_type OdbAutonomousDatabase#autonomous_maintenance_schedule_type}
        :param auto_refresh_frequency_in_seconds: Frequency at which a refreshable clone is automatically refreshed, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_frequency_in_seconds OdbAutonomousDatabase#auto_refresh_frequency_in_seconds}
        :param auto_refresh_point_lag_in_seconds: Time lag between a refreshable clone and its source, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_point_lag_in_seconds OdbAutonomousDatabase#auto_refresh_point_lag_in_seconds}
        :param backup_retention_period_in_days: Retention period for automatic backups, in days. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#backup_retention_period_in_days OdbAutonomousDatabase#backup_retention_period_in_days}
        :param byol_compute_count_limit: Maximum compute capacity under the bring-your-own-license model. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#byol_compute_count_limit OdbAutonomousDatabase#byol_compute_count_limit}
        :param character_set: Character set of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#character_set OdbAutonomousDatabase#character_set}
        :param compute_count: Compute capacity in ECPUs or OCPUs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#compute_count OdbAutonomousDatabase#compute_count}
        :param cpu_core_count: Number of CPU cores allocated to the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cpu_core_count OdbAutonomousDatabase#cpu_core_count}
        :param customer_contacts_to_send_to_oci: customer_contacts_to_send_to_oci block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#customer_contacts_to_send_to_oci OdbAutonomousDatabase#customer_contacts_to_send_to_oci}
        :param database_edition: Oracle Database edition. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#database_edition OdbAutonomousDatabase#database_edition}
        :param data_storage_size_in_gbs: Data volume size in GB. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#data_storage_size_in_gbs OdbAutonomousDatabase#data_storage_size_in_gbs}
        :param data_storage_size_in_tbs: Data volume size in TB. Configured values must be whole numbers; computed values may be fractional when storage is configured in GB. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#data_storage_size_in_tbs OdbAutonomousDatabase#data_storage_size_in_tbs}
        :param db_name: Name of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_name OdbAutonomousDatabase#db_name}
        :param db_tools_details: db_tools_details block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_tools_details OdbAutonomousDatabase#db_tools_details}
        :param db_version: Oracle Database software version. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_version OdbAutonomousDatabase#db_version}
        :param db_workload: Intended database workload. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_workload OdbAutonomousDatabase#db_workload}
        :param display_name: User-friendly name for the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#display_name OdbAutonomousDatabase#display_name}
        :param encryption_key_provider: Encryption key provider. Configurable values are ORACLE_MANAGED and AWS_KMS. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#encryption_key_provider OdbAutonomousDatabase#encryption_key_provider}
        :param is_auto_scaling_enabled: Whether automatic compute scaling is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_auto_scaling_enabled OdbAutonomousDatabase#is_auto_scaling_enabled}
        :param is_auto_scaling_for_storage_enabled: Whether automatic storage scaling is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_auto_scaling_for_storage_enabled OdbAutonomousDatabase#is_auto_scaling_for_storage_enabled}
        :param is_backup_retention_locked: Whether the backup retention period is locked. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_backup_retention_locked OdbAutonomousDatabase#is_backup_retention_locked}
        :param is_local_data_guard_enabled: Whether local Oracle Data Guard is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_local_data_guard_enabled OdbAutonomousDatabase#is_local_data_guard_enabled}
        :param is_mtls_connection_required: Whether mutual TLS authentication is required. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_mtls_connection_required OdbAutonomousDatabase#is_mtls_connection_required}
        :param is_refreshable_clone: Whether the Autonomous Database is a refreshable clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_refreshable_clone OdbAutonomousDatabase#is_refreshable_clone}
        :param kms_key_id: ARN of the AWS KMS key used to encrypt the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#kms_key_id OdbAutonomousDatabase#kms_key_id}
        :param license_model: Oracle license model. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#license_model OdbAutonomousDatabase#license_model}
        :param local_adg_auto_failover_max_data_loss_limit: Maximum data-loss limit for automatic local Data Guard failover, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#local_adg_auto_failover_max_data_loss_limit OdbAutonomousDatabase#local_adg_auto_failover_max_data_loss_limit}
        :param long_term_backup_schedule: long_term_backup_schedule block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#long_term_backup_schedule OdbAutonomousDatabase#long_term_backup_schedule}
        :param ncharacter_set: National character set of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#ncharacter_set OdbAutonomousDatabase#ncharacter_set}
        :param odb_network_id: ID of the associated ODB network. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#odb_network_id OdbAutonomousDatabase#odb_network_id}
        :param open_mode: Open mode of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#open_mode OdbAutonomousDatabase#open_mode}
        :param permission_level: Permission level of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#permission_level OdbAutonomousDatabase#permission_level}
        :param private_endpoint_ip: Private endpoint IP address. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#private_endpoint_ip OdbAutonomousDatabase#private_endpoint_ip}
        :param private_endpoint_label: Private endpoint label. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#private_endpoint_label OdbAutonomousDatabase#private_endpoint_label}
        :param refreshable_mode: Refresh mode of a refreshable clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#refreshable_mode OdbAutonomousDatabase#refreshable_mode}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#region OdbAutonomousDatabase#region}
        :param resource_pool_leader_id: ID of the resource-pool leader Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#resource_pool_leader_id OdbAutonomousDatabase#resource_pool_leader_id}
        :param resource_pool_summary: resource_pool_summary block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#resource_pool_summary OdbAutonomousDatabase#resource_pool_summary}
        :param scheduled_operations: scheduled_operations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_operations OdbAutonomousDatabase#scheduled_operations}
        :param source: Source from which to create the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source OdbAutonomousDatabase#source}
        :param source_configuration: source_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_configuration OdbAutonomousDatabase#source_configuration}
        :param standby_allowlisted_ips: IP addresses allowed to access the standby Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#standby_allowlisted_ips OdbAutonomousDatabase#standby_allowlisted_ips}
        :param standby_allowlisted_ips_source: Source of the standby allowlisted IP addresses. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#standby_allowlisted_ips_source OdbAutonomousDatabase#standby_allowlisted_ips_source}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#tags OdbAutonomousDatabase#tags}.
        :param time_of_auto_refresh_start: Date and time when automatic refresh begins. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_auto_refresh_start OdbAutonomousDatabase#time_of_auto_refresh_start}
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#timeouts OdbAutonomousDatabase#timeouts}
        :param transportable_tablespace: transportable_tablespace block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#transportable_tablespace OdbAutonomousDatabase#transportable_tablespace}
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c5b068c866696af890b200d0077559767e4847fc49227b461e5e5cb050f106d2)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = OdbAutonomousDatabaseConfig(
            admin_password=admin_password,
            admin_password_source=admin_password_source,
            admin_password_wo=admin_password_wo,
            admin_password_wo_version=admin_password_wo_version,
            allowlisted_ips=allowlisted_ips,
            autonomous_maintenance_schedule_type=autonomous_maintenance_schedule_type,
            auto_refresh_frequency_in_seconds=auto_refresh_frequency_in_seconds,
            auto_refresh_point_lag_in_seconds=auto_refresh_point_lag_in_seconds,
            backup_retention_period_in_days=backup_retention_period_in_days,
            byol_compute_count_limit=byol_compute_count_limit,
            character_set=character_set,
            compute_count=compute_count,
            cpu_core_count=cpu_core_count,
            customer_contacts_to_send_to_oci=customer_contacts_to_send_to_oci,
            database_edition=database_edition,
            data_storage_size_in_gbs=data_storage_size_in_gbs,
            data_storage_size_in_tbs=data_storage_size_in_tbs,
            db_name=db_name,
            db_tools_details=db_tools_details,
            db_version=db_version,
            db_workload=db_workload,
            display_name=display_name,
            encryption_key_provider=encryption_key_provider,
            is_auto_scaling_enabled=is_auto_scaling_enabled,
            is_auto_scaling_for_storage_enabled=is_auto_scaling_for_storage_enabled,
            is_backup_retention_locked=is_backup_retention_locked,
            is_local_data_guard_enabled=is_local_data_guard_enabled,
            is_mtls_connection_required=is_mtls_connection_required,
            is_refreshable_clone=is_refreshable_clone,
            kms_key_id=kms_key_id,
            license_model=license_model,
            local_adg_auto_failover_max_data_loss_limit=local_adg_auto_failover_max_data_loss_limit,
            long_term_backup_schedule=long_term_backup_schedule,
            ncharacter_set=ncharacter_set,
            odb_network_id=odb_network_id,
            open_mode=open_mode,
            permission_level=permission_level,
            private_endpoint_ip=private_endpoint_ip,
            private_endpoint_label=private_endpoint_label,
            refreshable_mode=refreshable_mode,
            region=region,
            resource_pool_leader_id=resource_pool_leader_id,
            resource_pool_summary=resource_pool_summary,
            scheduled_operations=scheduled_operations,
            source=source,
            source_configuration=source_configuration,
            standby_allowlisted_ips=standby_allowlisted_ips,
            standby_allowlisted_ips_source=standby_allowlisted_ips_source,
            tags=tags,
            time_of_auto_refresh_start=time_of_auto_refresh_start,
            timeouts=timeouts,
            transportable_tablespace=transportable_tablespace,
            connection=connection,
            count=count,
            depends_on=depends_on,
            for_each=for_each,
            lifecycle=lifecycle,
            provider=provider,
            provisioners=provisioners,
        )

        jsii.create(self.__class__, self, [scope, id, config])

    @jsii.member(jsii_name="generateConfigForImport")
    @builtins.classmethod
    def generate_config_for_import(
        cls,
        scope: "_constructs_77d1e7e8.Construct",
        import_to_id: builtins.str,
        import_from_id: builtins.str,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
    ) -> "_cdktn_78ede62e.ImportableResource":
        '''Generates CDKTN code for importing a OdbAutonomousDatabase resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the OdbAutonomousDatabase to import.
        :param import_from_id: The id of the existing OdbAutonomousDatabase that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the OdbAutonomousDatabase to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ea3a59ef4bf7c5b27d07620268753655333eb2035f7a665ef1baf9336a375f39)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putAdminPasswordSource")
    def put_admin_password_source(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseAdminPasswordSource", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3c50b2b5bdd1815ebfbb3ac88055a168592e1d4e20024244b08beacf52bcc2be)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAdminPasswordSource", [value]))

    @jsii.member(jsii_name="putCustomerContactsToSendToOci")
    def put_customer_contacts_to_send_to_oci(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseCustomerContactsToSendToOci", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a76dbd8d7b503ca4783ee184c1373fcdce4d9204289889312090691b1f97651)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCustomerContactsToSendToOci", [value]))

    @jsii.member(jsii_name="putDbToolsDetails")
    def put_db_tools_details(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseDbToolsDetails", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bb08521d7046cd81dfb909786842a619d09b1dc0269377907abfc85ba97c4f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDbToolsDetails", [value]))

    @jsii.member(jsii_name="putLongTermBackupSchedule")
    def put_long_term_backup_schedule(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseLongTermBackupSchedule", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3c03e6951d7ad87a8cce3fb7483c39a45edb103579d1b28311886b30c204df69)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLongTermBackupSchedule", [value]))

    @jsii.member(jsii_name="putResourcePoolSummary")
    def put_resource_pool_summary(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseResourcePoolSummary", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cf257e9b504ee258c9e152fcd4862fbf5d47a22eaccd56e3685991a538bf3819)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putResourcePoolSummary", [value]))

    @jsii.member(jsii_name="putScheduledOperations")
    def put_scheduled_operations(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseScheduledOperations", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b85b61e95df7765c06273a8d72c7b81cd6f50c9a13a5ec502fcfd1df16ef7962)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putScheduledOperations", [value]))

    @jsii.member(jsii_name="putSourceConfiguration")
    def put_source_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__01c77984028c3a676109d5b6ef7c7f9495eefec97b60fea2fcd8d0d7b8ddc4c6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSourceConfiguration", [value]))

    @jsii.member(jsii_name="putTimeouts")
    def put_timeouts(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#create OdbAutonomousDatabase#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#delete OdbAutonomousDatabase#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#update OdbAutonomousDatabase#update}
        '''
        value = OdbAutonomousDatabaseTimeouts(
            create=create, delete=delete, update=update
        )

        return typing.cast(None, jsii.invoke(self, "putTimeouts", [value]))

    @jsii.member(jsii_name="putTransportableTablespace")
    def put_transportable_tablespace(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseTransportableTablespace", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5a6d371be242e9e1c9068efdee2fc1b9f49c7cc2ede08d4b37710446699f2df2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTransportableTablespace", [value]))

    @jsii.member(jsii_name="resetAdminPassword")
    def reset_admin_password(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAdminPassword", []))

    @jsii.member(jsii_name="resetAdminPasswordSource")
    def reset_admin_password_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAdminPasswordSource", []))

    @jsii.member(jsii_name="resetAdminPasswordWo")
    def reset_admin_password_wo(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAdminPasswordWo", []))

    @jsii.member(jsii_name="resetAdminPasswordWoVersion")
    def reset_admin_password_wo_version(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAdminPasswordWoVersion", []))

    @jsii.member(jsii_name="resetAllowlistedIps")
    def reset_allowlisted_ips(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAllowlistedIps", []))

    @jsii.member(jsii_name="resetAutonomousMaintenanceScheduleType")
    def reset_autonomous_maintenance_schedule_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutonomousMaintenanceScheduleType", []))

    @jsii.member(jsii_name="resetAutoRefreshFrequencyInSeconds")
    def reset_auto_refresh_frequency_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutoRefreshFrequencyInSeconds", []))

    @jsii.member(jsii_name="resetAutoRefreshPointLagInSeconds")
    def reset_auto_refresh_point_lag_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutoRefreshPointLagInSeconds", []))

    @jsii.member(jsii_name="resetBackupRetentionPeriodInDays")
    def reset_backup_retention_period_in_days(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBackupRetentionPeriodInDays", []))

    @jsii.member(jsii_name="resetByolComputeCountLimit")
    def reset_byol_compute_count_limit(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetByolComputeCountLimit", []))

    @jsii.member(jsii_name="resetCharacterSet")
    def reset_character_set(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCharacterSet", []))

    @jsii.member(jsii_name="resetComputeCount")
    def reset_compute_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetComputeCount", []))

    @jsii.member(jsii_name="resetCpuCoreCount")
    def reset_cpu_core_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCpuCoreCount", []))

    @jsii.member(jsii_name="resetCustomerContactsToSendToOci")
    def reset_customer_contacts_to_send_to_oci(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCustomerContactsToSendToOci", []))

    @jsii.member(jsii_name="resetDatabaseEdition")
    def reset_database_edition(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDatabaseEdition", []))

    @jsii.member(jsii_name="resetDataStorageSizeInGbs")
    def reset_data_storage_size_in_gbs(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataStorageSizeInGbs", []))

    @jsii.member(jsii_name="resetDataStorageSizeInTbs")
    def reset_data_storage_size_in_tbs(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataStorageSizeInTbs", []))

    @jsii.member(jsii_name="resetDbName")
    def reset_db_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDbName", []))

    @jsii.member(jsii_name="resetDbToolsDetails")
    def reset_db_tools_details(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDbToolsDetails", []))

    @jsii.member(jsii_name="resetDbVersion")
    def reset_db_version(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDbVersion", []))

    @jsii.member(jsii_name="resetDbWorkload")
    def reset_db_workload(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDbWorkload", []))

    @jsii.member(jsii_name="resetDisplayName")
    def reset_display_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDisplayName", []))

    @jsii.member(jsii_name="resetEncryptionKeyProvider")
    def reset_encryption_key_provider(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEncryptionKeyProvider", []))

    @jsii.member(jsii_name="resetIsAutoScalingEnabled")
    def reset_is_auto_scaling_enabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsAutoScalingEnabled", []))

    @jsii.member(jsii_name="resetIsAutoScalingForStorageEnabled")
    def reset_is_auto_scaling_for_storage_enabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsAutoScalingForStorageEnabled", []))

    @jsii.member(jsii_name="resetIsBackupRetentionLocked")
    def reset_is_backup_retention_locked(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsBackupRetentionLocked", []))

    @jsii.member(jsii_name="resetIsLocalDataGuardEnabled")
    def reset_is_local_data_guard_enabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsLocalDataGuardEnabled", []))

    @jsii.member(jsii_name="resetIsMtlsConnectionRequired")
    def reset_is_mtls_connection_required(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsMtlsConnectionRequired", []))

    @jsii.member(jsii_name="resetIsRefreshableClone")
    def reset_is_refreshable_clone(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsRefreshableClone", []))

    @jsii.member(jsii_name="resetKmsKeyId")
    def reset_kms_key_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsKeyId", []))

    @jsii.member(jsii_name="resetLicenseModel")
    def reset_license_model(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLicenseModel", []))

    @jsii.member(jsii_name="resetLocalAdgAutoFailoverMaxDataLossLimit")
    def reset_local_adg_auto_failover_max_data_loss_limit(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLocalAdgAutoFailoverMaxDataLossLimit", []))

    @jsii.member(jsii_name="resetLongTermBackupSchedule")
    def reset_long_term_backup_schedule(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLongTermBackupSchedule", []))

    @jsii.member(jsii_name="resetNcharacterSet")
    def reset_ncharacter_set(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNcharacterSet", []))

    @jsii.member(jsii_name="resetOdbNetworkId")
    def reset_odb_network_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOdbNetworkId", []))

    @jsii.member(jsii_name="resetOpenMode")
    def reset_open_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOpenMode", []))

    @jsii.member(jsii_name="resetPermissionLevel")
    def reset_permission_level(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPermissionLevel", []))

    @jsii.member(jsii_name="resetPrivateEndpointIp")
    def reset_private_endpoint_ip(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPrivateEndpointIp", []))

    @jsii.member(jsii_name="resetPrivateEndpointLabel")
    def reset_private_endpoint_label(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPrivateEndpointLabel", []))

    @jsii.member(jsii_name="resetRefreshableMode")
    def reset_refreshable_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRefreshableMode", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetResourcePoolLeaderId")
    def reset_resource_pool_leader_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResourcePoolLeaderId", []))

    @jsii.member(jsii_name="resetResourcePoolSummary")
    def reset_resource_pool_summary(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResourcePoolSummary", []))

    @jsii.member(jsii_name="resetScheduledOperations")
    def reset_scheduled_operations(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetScheduledOperations", []))

    @jsii.member(jsii_name="resetSource")
    def reset_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSource", []))

    @jsii.member(jsii_name="resetSourceConfiguration")
    def reset_source_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSourceConfiguration", []))

    @jsii.member(jsii_name="resetStandbyAllowlistedIps")
    def reset_standby_allowlisted_ips(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStandbyAllowlistedIps", []))

    @jsii.member(jsii_name="resetStandbyAllowlistedIpsSource")
    def reset_standby_allowlisted_ips_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStandbyAllowlistedIpsSource", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTimeOfAutoRefreshStart")
    def reset_time_of_auto_refresh_start(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeOfAutoRefreshStart", []))

    @jsii.member(jsii_name="resetTimeouts")
    def reset_timeouts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeouts", []))

    @jsii.member(jsii_name="resetTransportableTablespace")
    def reset_transportable_tablespace(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTransportableTablespace", []))

    @jsii.member(jsii_name="synthesizeAttributes")
    def _synthesize_attributes(self) -> typing.Mapping[builtins.str, typing.Any]:
        return typing.cast(typing.Mapping[builtins.str, typing.Any], jsii.invoke(self, "synthesizeAttributes", []))

    @jsii.member(jsii_name="synthesizeHclAttributes")
    def _synthesize_hcl_attributes(self) -> typing.Mapping[builtins.str, typing.Any]:
        return typing.cast(typing.Mapping[builtins.str, typing.Any], jsii.invoke(self, "synthesizeHclAttributes", []))

    @jsii.python.classproperty
    @jsii.member(jsii_name="tfResourceType")
    @builtins.classmethod
    def TF_RESOURCE_TYPE(cls) -> builtins.str:
        return typing.cast(builtins.str, jsii.sget(cls, "tfResourceType"))

    @builtins.property
    @jsii.member(jsii_name="actualUsedDataStorageSizeInTbs")
    def actual_used_data_storage_size_in_tbs(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "actualUsedDataStorageSizeInTbs"))

    @builtins.property
    @jsii.member(jsii_name="adminPasswordSource")
    def admin_password_source(self) -> "OdbAutonomousDatabaseAdminPasswordSourceList":
        return typing.cast("OdbAutonomousDatabaseAdminPasswordSourceList", jsii.get(self, "adminPasswordSource"))

    @builtins.property
    @jsii.member(jsii_name="allocatedStorageSizeInTbs")
    def allocated_storage_size_in_tbs(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "allocatedStorageSizeInTbs"))

    @builtins.property
    @jsii.member(jsii_name="arn")
    def arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "arn"))

    @builtins.property
    @jsii.member(jsii_name="availabilityZone")
    def availability_zone(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "availabilityZone"))

    @builtins.property
    @jsii.member(jsii_name="availabilityZoneId")
    def availability_zone_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "availabilityZoneId"))

    @builtins.property
    @jsii.member(jsii_name="availableUpgradeVersions")
    def available_upgrade_versions(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "availableUpgradeVersions"))

    @builtins.property
    @jsii.member(jsii_name="computeModel")
    def compute_model(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "computeModel"))

    @builtins.property
    @jsii.member(jsii_name="createdAt")
    def created_at(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createdAt"))

    @builtins.property
    @jsii.member(jsii_name="customerContactsToSendToOci")
    def customer_contacts_to_send_to_oci(
        self,
    ) -> "OdbAutonomousDatabaseCustomerContactsToSendToOciList":
        return typing.cast("OdbAutonomousDatabaseCustomerContactsToSendToOciList", jsii.get(self, "customerContactsToSendToOci"))

    @builtins.property
    @jsii.member(jsii_name="databaseType")
    def database_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "databaseType"))

    @builtins.property
    @jsii.member(jsii_name="dbToolsDetails")
    def db_tools_details(self) -> "OdbAutonomousDatabaseDbToolsDetailsList":
        return typing.cast("OdbAutonomousDatabaseDbToolsDetailsList", jsii.get(self, "dbToolsDetails"))

    @builtins.property
    @jsii.member(jsii_name="id")
    def id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "id"))

    @builtins.property
    @jsii.member(jsii_name="longTermBackupSchedule")
    def long_term_backup_schedule(
        self,
    ) -> "OdbAutonomousDatabaseLongTermBackupScheduleList":
        return typing.cast("OdbAutonomousDatabaseLongTermBackupScheduleList", jsii.get(self, "longTermBackupSchedule"))

    @builtins.property
    @jsii.member(jsii_name="ocid")
    def ocid(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ocid"))

    @builtins.property
    @jsii.member(jsii_name="ociResourceAnchorName")
    def oci_resource_anchor_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ociResourceAnchorName"))

    @builtins.property
    @jsii.member(jsii_name="ociUrl")
    def oci_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ociUrl"))

    @builtins.property
    @jsii.member(jsii_name="odbNetworkArn")
    def odb_network_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "odbNetworkArn"))

    @builtins.property
    @jsii.member(jsii_name="percentProgress")
    def percent_progress(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "percentProgress"))

    @builtins.property
    @jsii.member(jsii_name="privateEndpoint")
    def private_endpoint(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "privateEndpoint"))

    @builtins.property
    @jsii.member(jsii_name="resourcePoolSummary")
    def resource_pool_summary(self) -> "OdbAutonomousDatabaseResourcePoolSummaryList":
        return typing.cast("OdbAutonomousDatabaseResourcePoolSummaryList", jsii.get(self, "resourcePoolSummary"))

    @builtins.property
    @jsii.member(jsii_name="scheduledOperations")
    def scheduled_operations(self) -> "OdbAutonomousDatabaseScheduledOperationsList":
        return typing.cast("OdbAutonomousDatabaseScheduledOperationsList", jsii.get(self, "scheduledOperations"))

    @builtins.property
    @jsii.member(jsii_name="serviceConsoleUrl")
    def service_console_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "serviceConsoleUrl"))

    @builtins.property
    @jsii.member(jsii_name="sourceConfiguration")
    def source_configuration(self) -> "OdbAutonomousDatabaseSourceConfigurationList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationList", jsii.get(self, "sourceConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="sourceId")
    def source_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceId"))

    @builtins.property
    @jsii.member(jsii_name="sqlWebDeveloperUrl")
    def sql_web_developer_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sqlWebDeveloperUrl"))

    @builtins.property
    @jsii.member(jsii_name="status")
    def status(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "status"))

    @builtins.property
    @jsii.member(jsii_name="statusReason")
    def status_reason(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "statusReason"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="timeouts")
    def timeouts(self) -> "OdbAutonomousDatabaseTimeoutsOutputReference":
        return typing.cast("OdbAutonomousDatabaseTimeoutsOutputReference", jsii.get(self, "timeouts"))

    @builtins.property
    @jsii.member(jsii_name="transportableTablespace")
    def transportable_tablespace(
        self,
    ) -> "OdbAutonomousDatabaseTransportableTablespaceList":
        return typing.cast("OdbAutonomousDatabaseTransportableTablespaceList", jsii.get(self, "transportableTablespace"))

    @builtins.property
    @jsii.member(jsii_name="adminPasswordInput")
    def admin_password_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "adminPasswordInput"))

    @builtins.property
    @jsii.member(jsii_name="adminPasswordSourceInput")
    def admin_password_source_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]], jsii.get(self, "adminPasswordSourceInput"))

    @builtins.property
    @jsii.member(jsii_name="adminPasswordWoInput")
    def admin_password_wo_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "adminPasswordWoInput"))

    @builtins.property
    @jsii.member(jsii_name="adminPasswordWoVersionInput")
    def admin_password_wo_version_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "adminPasswordWoVersionInput"))

    @builtins.property
    @jsii.member(jsii_name="allowlistedIpsInput")
    def allowlisted_ips_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "allowlistedIpsInput"))

    @builtins.property
    @jsii.member(jsii_name="autonomousMaintenanceScheduleTypeInput")
    def autonomous_maintenance_schedule_type_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "autonomousMaintenanceScheduleTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="autoRefreshFrequencyInSecondsInput")
    def auto_refresh_frequency_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "autoRefreshFrequencyInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="autoRefreshPointLagInSecondsInput")
    def auto_refresh_point_lag_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "autoRefreshPointLagInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="backupRetentionPeriodInDaysInput")
    def backup_retention_period_in_days_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "backupRetentionPeriodInDaysInput"))

    @builtins.property
    @jsii.member(jsii_name="byolComputeCountLimitInput")
    def byol_compute_count_limit_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "byolComputeCountLimitInput"))

    @builtins.property
    @jsii.member(jsii_name="characterSetInput")
    def character_set_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "characterSetInput"))

    @builtins.property
    @jsii.member(jsii_name="computeCountInput")
    def compute_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "computeCountInput"))

    @builtins.property
    @jsii.member(jsii_name="cpuCoreCountInput")
    def cpu_core_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "cpuCoreCountInput"))

    @builtins.property
    @jsii.member(jsii_name="customerContactsToSendToOciInput")
    def customer_contacts_to_send_to_oci_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]], jsii.get(self, "customerContactsToSendToOciInput"))

    @builtins.property
    @jsii.member(jsii_name="databaseEditionInput")
    def database_edition_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "databaseEditionInput"))

    @builtins.property
    @jsii.member(jsii_name="dataStorageSizeInGbsInput")
    def data_storage_size_in_gbs_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "dataStorageSizeInGbsInput"))

    @builtins.property
    @jsii.member(jsii_name="dataStorageSizeInTbsInput")
    def data_storage_size_in_tbs_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "dataStorageSizeInTbsInput"))

    @builtins.property
    @jsii.member(jsii_name="dbNameInput")
    def db_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "dbNameInput"))

    @builtins.property
    @jsii.member(jsii_name="dbToolsDetailsInput")
    def db_tools_details_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]], jsii.get(self, "dbToolsDetailsInput"))

    @builtins.property
    @jsii.member(jsii_name="dbVersionInput")
    def db_version_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "dbVersionInput"))

    @builtins.property
    @jsii.member(jsii_name="dbWorkloadInput")
    def db_workload_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "dbWorkloadInput"))

    @builtins.property
    @jsii.member(jsii_name="displayNameInput")
    def display_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "displayNameInput"))

    @builtins.property
    @jsii.member(jsii_name="encryptionKeyProviderInput")
    def encryption_key_provider_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "encryptionKeyProviderInput"))

    @builtins.property
    @jsii.member(jsii_name="isAutoScalingEnabledInput")
    def is_auto_scaling_enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isAutoScalingEnabledInput"))

    @builtins.property
    @jsii.member(jsii_name="isAutoScalingForStorageEnabledInput")
    def is_auto_scaling_for_storage_enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isAutoScalingForStorageEnabledInput"))

    @builtins.property
    @jsii.member(jsii_name="isBackupRetentionLockedInput")
    def is_backup_retention_locked_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isBackupRetentionLockedInput"))

    @builtins.property
    @jsii.member(jsii_name="isLocalDataGuardEnabledInput")
    def is_local_data_guard_enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isLocalDataGuardEnabledInput"))

    @builtins.property
    @jsii.member(jsii_name="isMtlsConnectionRequiredInput")
    def is_mtls_connection_required_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isMtlsConnectionRequiredInput"))

    @builtins.property
    @jsii.member(jsii_name="isRefreshableCloneInput")
    def is_refreshable_clone_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isRefreshableCloneInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyIdInput")
    def kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="licenseModelInput")
    def license_model_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "licenseModelInput"))

    @builtins.property
    @jsii.member(jsii_name="localAdgAutoFailoverMaxDataLossLimitInput")
    def local_adg_auto_failover_max_data_loss_limit_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "localAdgAutoFailoverMaxDataLossLimitInput"))

    @builtins.property
    @jsii.member(jsii_name="longTermBackupScheduleInput")
    def long_term_backup_schedule_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]], jsii.get(self, "longTermBackupScheduleInput"))

    @builtins.property
    @jsii.member(jsii_name="ncharacterSetInput")
    def ncharacter_set_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ncharacterSetInput"))

    @builtins.property
    @jsii.member(jsii_name="odbNetworkIdInput")
    def odb_network_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "odbNetworkIdInput"))

    @builtins.property
    @jsii.member(jsii_name="openModeInput")
    def open_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "openModeInput"))

    @builtins.property
    @jsii.member(jsii_name="permissionLevelInput")
    def permission_level_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "permissionLevelInput"))

    @builtins.property
    @jsii.member(jsii_name="privateEndpointIpInput")
    def private_endpoint_ip_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "privateEndpointIpInput"))

    @builtins.property
    @jsii.member(jsii_name="privateEndpointLabelInput")
    def private_endpoint_label_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "privateEndpointLabelInput"))

    @builtins.property
    @jsii.member(jsii_name="refreshableModeInput")
    def refreshable_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "refreshableModeInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="resourcePoolLeaderIdInput")
    def resource_pool_leader_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "resourcePoolLeaderIdInput"))

    @builtins.property
    @jsii.member(jsii_name="resourcePoolSummaryInput")
    def resource_pool_summary_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]], jsii.get(self, "resourcePoolSummaryInput"))

    @builtins.property
    @jsii.member(jsii_name="scheduledOperationsInput")
    def scheduled_operations_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]], jsii.get(self, "scheduledOperationsInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceConfigurationInput")
    def source_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]], jsii.get(self, "sourceConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceInput")
    def source_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceInput"))

    @builtins.property
    @jsii.member(jsii_name="standbyAllowlistedIpsInput")
    def standby_allowlisted_ips_input(
        self,
    ) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "standbyAllowlistedIpsInput"))

    @builtins.property
    @jsii.member(jsii_name="standbyAllowlistedIpsSourceInput")
    def standby_allowlisted_ips_source_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "standbyAllowlistedIpsSourceInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="timeOfAutoRefreshStartInput")
    def time_of_auto_refresh_start_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "timeOfAutoRefreshStartInput"))

    @builtins.property
    @jsii.member(jsii_name="timeoutsInput")
    def timeouts_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTimeouts"]], jsii.get(self, "timeoutsInput"))

    @builtins.property
    @jsii.member(jsii_name="transportableTablespaceInput")
    def transportable_tablespace_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]], jsii.get(self, "transportableTablespaceInput"))

    @builtins.property
    @jsii.member(jsii_name="adminPassword")
    def admin_password(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "adminPassword"))

    @admin_password.setter
    def admin_password(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__118de2fc990bb26f345cfb145ac26cfb9e76440f98c02b519e79bc96a995a377)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "adminPassword", value)

    @builtins.property
    @jsii.member(jsii_name="adminPasswordWo")
    def admin_password_wo(self) -> builtins.str:
        '''
        :deprecated: Write-only: the provider never returns this value; reading it always yields null by protocol contract. The getter remains for compatibility and will be removed in a future prebuilt-provider major.

        :stability: deprecated
        '''
        return typing.cast(builtins.str, jsii.get(self, "adminPasswordWo"))

    @admin_password_wo.setter
    def admin_password_wo(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e650608274016f2d730767f786a1cff7ee645dd2fd0795c2957e83122011f12c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "adminPasswordWo", value)

    @builtins.property
    @jsii.member(jsii_name="adminPasswordWoVersion")
    def admin_password_wo_version(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "adminPasswordWoVersion"))

    @admin_password_wo_version.setter
    def admin_password_wo_version(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b0653024add7f1e3637bf8b3c33a2f2b616aedb20d2115d6929984d6958f7db9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "adminPasswordWoVersion", value)

    @builtins.property
    @jsii.member(jsii_name="allowlistedIps")
    def allowlisted_ips(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "allowlistedIps"))

    @allowlisted_ips.setter
    def allowlisted_ips(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56df5403649a99df6b36ce831eb3d42bca14f094394f3d4d3e269f1ffda9ccb8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "allowlistedIps", value)

    @builtins.property
    @jsii.member(jsii_name="autonomousMaintenanceScheduleType")
    def autonomous_maintenance_schedule_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "autonomousMaintenanceScheduleType"))

    @autonomous_maintenance_schedule_type.setter
    def autonomous_maintenance_schedule_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f17c67e1a41703649cc160d728085364c5ebc328d058d50a3ed648ba6928948)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "autonomousMaintenanceScheduleType", value)

    @builtins.property
    @jsii.member(jsii_name="autoRefreshFrequencyInSeconds")
    def auto_refresh_frequency_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "autoRefreshFrequencyInSeconds"))

    @auto_refresh_frequency_in_seconds.setter
    def auto_refresh_frequency_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__699da4143d3ed54c962fa4591f7babd3aabd2c882682df97c5f4ca4c05dcf7e6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "autoRefreshFrequencyInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="autoRefreshPointLagInSeconds")
    def auto_refresh_point_lag_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "autoRefreshPointLagInSeconds"))

    @auto_refresh_point_lag_in_seconds.setter
    def auto_refresh_point_lag_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79b2bb9feaa95c71153ceb6daf4ff21bdad5a3f4392ade41466532562a5b9fdd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "autoRefreshPointLagInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="backupRetentionPeriodInDays")
    def backup_retention_period_in_days(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "backupRetentionPeriodInDays"))

    @backup_retention_period_in_days.setter
    def backup_retention_period_in_days(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7e7bda2135607837d221ccc4277173ab765df950aae9367f17ec9e8e01d85ef5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "backupRetentionPeriodInDays", value)

    @builtins.property
    @jsii.member(jsii_name="byolComputeCountLimit")
    def byol_compute_count_limit(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "byolComputeCountLimit"))

    @byol_compute_count_limit.setter
    def byol_compute_count_limit(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f686cd152c3ec894fca399f42c6e08013462e8d7c3bbb655faca82a2298c3bd1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "byolComputeCountLimit", value)

    @builtins.property
    @jsii.member(jsii_name="characterSet")
    def character_set(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "characterSet"))

    @character_set.setter
    def character_set(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c23684b7f01c6365cedc950057d26c3ccf7f94c599184364d162de6abc7ea31c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "characterSet", value)

    @builtins.property
    @jsii.member(jsii_name="computeCount")
    def compute_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "computeCount"))

    @compute_count.setter
    def compute_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__879ee8504f45c07e5004e8b921708a9982e385ac4f068a3cbc29f0c8fa788991)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "computeCount", value)

    @builtins.property
    @jsii.member(jsii_name="cpuCoreCount")
    def cpu_core_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "cpuCoreCount"))

    @cpu_core_count.setter
    def cpu_core_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__71dc4f3eb3313cbe38d8972d167e160944b6c5ee09d8ec61314cc91a3da281e2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cpuCoreCount", value)

    @builtins.property
    @jsii.member(jsii_name="databaseEdition")
    def database_edition(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "databaseEdition"))

    @database_edition.setter
    def database_edition(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c9963bc5612bb4a4af2d3477480dc7d60bf1c9ef9b9c0bc036c18cc3816fdc4f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "databaseEdition", value)

    @builtins.property
    @jsii.member(jsii_name="dataStorageSizeInGbs")
    def data_storage_size_in_gbs(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "dataStorageSizeInGbs"))

    @data_storage_size_in_gbs.setter
    def data_storage_size_in_gbs(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3e278adc45469c2a44d369316c93da5fdf350707237193299043834c9765797d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dataStorageSizeInGbs", value)

    @builtins.property
    @jsii.member(jsii_name="dataStorageSizeInTbs")
    def data_storage_size_in_tbs(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "dataStorageSizeInTbs"))

    @data_storage_size_in_tbs.setter
    def data_storage_size_in_tbs(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79c8812d76961ebdeda201d96d10fa9af6ce220528cbb43e6c42c70f336c0274)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dataStorageSizeInTbs", value)

    @builtins.property
    @jsii.member(jsii_name="dbName")
    def db_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "dbName"))

    @db_name.setter
    def db_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c6b87016c0f957f480bd7f267728d0101c6ca09dc1b067e50f431b4b243a227c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dbName", value)

    @builtins.property
    @jsii.member(jsii_name="dbVersion")
    def db_version(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "dbVersion"))

    @db_version.setter
    def db_version(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d0f3346c99be0c5fa9ed7e1beb186d2134a71110756d84ac093983ee5aeaecfa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dbVersion", value)

    @builtins.property
    @jsii.member(jsii_name="dbWorkload")
    def db_workload(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "dbWorkload"))

    @db_workload.setter
    def db_workload(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d488c13d38c56764c7e71a79b9a1e966e95ee729282379a586406a49fc3412fe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dbWorkload", value)

    @builtins.property
    @jsii.member(jsii_name="displayName")
    def display_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "displayName"))

    @display_name.setter
    def display_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80f50d3d9d2173901f91b880a7d3c515532c712c9263558f2d9dc2c1253774d0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "displayName", value)

    @builtins.property
    @jsii.member(jsii_name="encryptionKeyProvider")
    def encryption_key_provider(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "encryptionKeyProvider"))

    @encryption_key_provider.setter
    def encryption_key_provider(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7cd8fde0cbe76b1ea6c0a9b28c05a7f6a41e8f089043b92b14a6ef27f189891)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "encryptionKeyProvider", value)

    @builtins.property
    @jsii.member(jsii_name="isAutoScalingEnabled")
    def is_auto_scaling_enabled(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isAutoScalingEnabled"))

    @is_auto_scaling_enabled.setter
    def is_auto_scaling_enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3aef1490d1a8b2f1702b1d13a24131666bcb907ffc7e20593e9050afc95ef433)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isAutoScalingEnabled", value)

    @builtins.property
    @jsii.member(jsii_name="isAutoScalingForStorageEnabled")
    def is_auto_scaling_for_storage_enabled(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isAutoScalingForStorageEnabled"))

    @is_auto_scaling_for_storage_enabled.setter
    def is_auto_scaling_for_storage_enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b68fc524ef4bdb4a9643300a767689cf161cfa6e217719924374df1c8f25c79)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isAutoScalingForStorageEnabled", value)

    @builtins.property
    @jsii.member(jsii_name="isBackupRetentionLocked")
    def is_backup_retention_locked(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isBackupRetentionLocked"))

    @is_backup_retention_locked.setter
    def is_backup_retention_locked(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__759878834f2bfa4c3303d80666a6f305fe5fc0a652c9344f957afd4b0f17c087)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isBackupRetentionLocked", value)

    @builtins.property
    @jsii.member(jsii_name="isLocalDataGuardEnabled")
    def is_local_data_guard_enabled(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isLocalDataGuardEnabled"))

    @is_local_data_guard_enabled.setter
    def is_local_data_guard_enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bd68100885f4eeb6a92df2aceb23dd0619f0881ef6a6c49e9647fb797bcb59c8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isLocalDataGuardEnabled", value)

    @builtins.property
    @jsii.member(jsii_name="isMtlsConnectionRequired")
    def is_mtls_connection_required(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isMtlsConnectionRequired"))

    @is_mtls_connection_required.setter
    def is_mtls_connection_required(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fda54a18540a180760437947a4e45474801c37b437083dab6ddc9d50cbfbff46)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isMtlsConnectionRequired", value)

    @builtins.property
    @jsii.member(jsii_name="isRefreshableClone")
    def is_refreshable_clone(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isRefreshableClone"))

    @is_refreshable_clone.setter
    def is_refreshable_clone(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b29d0712a9d834a211e27a200237e6d4416981ba7527db6fe1697686aef2f84)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isRefreshableClone", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyId")
    def kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyId"))

    @kms_key_id.setter
    def kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f6c6cf607db90a1df98d357302af286bb3bf423d5ebf656c0788029588d32c93)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="licenseModel")
    def license_model(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "licenseModel"))

    @license_model.setter
    def license_model(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__57b3f4ed89fff6f808d82e9c6f23dd18f7102392b9ad34e86b94f1e390820135)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "licenseModel", value)

    @builtins.property
    @jsii.member(jsii_name="localAdgAutoFailoverMaxDataLossLimit")
    def local_adg_auto_failover_max_data_loss_limit(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "localAdgAutoFailoverMaxDataLossLimit"))

    @local_adg_auto_failover_max_data_loss_limit.setter
    def local_adg_auto_failover_max_data_loss_limit(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bc6b5d70fe93d0aba7205e338ed9196b14dcc6f399c090a538ef38c8a2d52907)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "localAdgAutoFailoverMaxDataLossLimit", value)

    @builtins.property
    @jsii.member(jsii_name="ncharacterSet")
    def ncharacter_set(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ncharacterSet"))

    @ncharacter_set.setter
    def ncharacter_set(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9695ea30eecadb3a1cb89186ed14dbd38c28335351ada5a71713ab8a41997eab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ncharacterSet", value)

    @builtins.property
    @jsii.member(jsii_name="odbNetworkId")
    def odb_network_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "odbNetworkId"))

    @odb_network_id.setter
    def odb_network_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ecfa9066b68d4d63d15cf18961926d00242992e49884a029a41d93fd24fc5d8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "odbNetworkId", value)

    @builtins.property
    @jsii.member(jsii_name="openMode")
    def open_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "openMode"))

    @open_mode.setter
    def open_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4e6b884c34dfb57ef1730a4cde48919c5280e3104a92f33ffbede38f2c49685d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "openMode", value)

    @builtins.property
    @jsii.member(jsii_name="permissionLevel")
    def permission_level(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "permissionLevel"))

    @permission_level.setter
    def permission_level(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b0e02c69823065473e632f6b6ff8f9c01d5cb4750d012898ff4bfcd6fe6b8e6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "permissionLevel", value)

    @builtins.property
    @jsii.member(jsii_name="privateEndpointIp")
    def private_endpoint_ip(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "privateEndpointIp"))

    @private_endpoint_ip.setter
    def private_endpoint_ip(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a5f43960d210706e5ea15ab85cd7c21e01710233b3e9cf80f3add7f700f3bc9e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "privateEndpointIp", value)

    @builtins.property
    @jsii.member(jsii_name="privateEndpointLabel")
    def private_endpoint_label(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "privateEndpointLabel"))

    @private_endpoint_label.setter
    def private_endpoint_label(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93f0e0c88d33114e9af4be696fdde163d4ac1a5770fc1cde3c5d7a0ba3c7f7dc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "privateEndpointLabel", value)

    @builtins.property
    @jsii.member(jsii_name="refreshableMode")
    def refreshable_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "refreshableMode"))

    @refreshable_mode.setter
    def refreshable_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f2ce40379694bbb0331f441eb7f28daa3247d043e73450e8153e8b937a9b2d1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "refreshableMode", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f10bde911e1303dca9b6b7a4c974563e8755bdf170d5755567adc55fc0d909f2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="resourcePoolLeaderId")
    def resource_pool_leader_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resourcePoolLeaderId"))

    @resource_pool_leader_id.setter
    def resource_pool_leader_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__76cbab0534cc69baab4fc9bc9cfef17422194ecac36470039da559a790b590aa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resourcePoolLeaderId", value)

    @builtins.property
    @jsii.member(jsii_name="source")
    def source(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "source"))

    @source.setter
    def source(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8afb5a90c9650a7fec5d9049d8bde23a968bb534711e59351c30d752298a9215)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "source", value)

    @builtins.property
    @jsii.member(jsii_name="standbyAllowlistedIps")
    def standby_allowlisted_ips(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "standbyAllowlistedIps"))

    @standby_allowlisted_ips.setter
    def standby_allowlisted_ips(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d2dc23eab98da4b0bce45710309e225824eb73c6ae82002811d6f9503744fe95)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "standbyAllowlistedIps", value)

    @builtins.property
    @jsii.member(jsii_name="standbyAllowlistedIpsSource")
    def standby_allowlisted_ips_source(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "standbyAllowlistedIpsSource"))

    @standby_allowlisted_ips_source.setter
    def standby_allowlisted_ips_source(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fb0dcd41e377b52219919568555250a0ca9ac7a60a4bf43362619479a65a0648)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "standbyAllowlistedIpsSource", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__054679084909f3c81882a82ac0b89a1ec4e4bc8dec11e02f8c8d23000ddd3627)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)

    @builtins.property
    @jsii.member(jsii_name="timeOfAutoRefreshStart")
    def time_of_auto_refresh_start(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "timeOfAutoRefreshStart"))

    @time_of_auto_refresh_start.setter
    def time_of_auto_refresh_start(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__76cc011d743733babeb1aa80f364fe0d49392822a8c8a30f1e164d9e58b15884)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "timeOfAutoRefreshStart", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseAdminPasswordSource",
    jsii_struct_bases=[],
    name_mapping={"customer_managed_aws_secret": "customerManagedAwsSecret"},
)
class OdbAutonomousDatabaseAdminPasswordSource:
    def __init__(
        self,
        *,
        customer_managed_aws_secret: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param customer_managed_aws_secret: customer_managed_aws_secret block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#customer_managed_aws_secret OdbAutonomousDatabase#customer_managed_aws_secret}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__69104cc59c996c2df80a5fd436310c12b67fc1d7cafbe03476fbb5860cf90756)
            check_type(argname="argument customer_managed_aws_secret", value=customer_managed_aws_secret, expected_type=type_hints["customer_managed_aws_secret"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if customer_managed_aws_secret is not None:
            self._values["customer_managed_aws_secret"] = customer_managed_aws_secret

    @builtins.property
    def customer_managed_aws_secret(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]]:
        '''customer_managed_aws_secret block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#customer_managed_aws_secret OdbAutonomousDatabase#customer_managed_aws_secret}
        '''
        result = self._values.get("customer_managed_aws_secret")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseAdminPasswordSource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret",
    jsii_struct_bases=[],
    name_mapping={
        "external_id_type": "externalIdType",
        "iam_role_arn": "iamRoleArn",
        "secret_arn": "secretArn",
    },
)
class OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret:
    def __init__(
        self,
        *,
        external_id_type: builtins.str,
        iam_role_arn: builtins.str,
        secret_arn: builtins.str,
    ) -> None:
        '''
        :param external_id_type: Type of OCI identifier supplied as the external ID when OCI assumes the IAM role. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#external_id_type OdbAutonomousDatabase#external_id_type}
        :param iam_role_arn: ARN of the customer-managed IAM role OCI assumes to retrieve the secret. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#iam_role_arn OdbAutonomousDatabase#iam_role_arn}
        :param secret_arn: ARN of the AWS Secrets Manager secret that contains the ADMIN password. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#secret_arn OdbAutonomousDatabase#secret_arn}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a6361601dfbc8b8a047ad5bf93a7506f97dbeedc7c0cdd7cca236800babe8aed)
            check_type(argname="argument external_id_type", value=external_id_type, expected_type=type_hints["external_id_type"])
            check_type(argname="argument iam_role_arn", value=iam_role_arn, expected_type=type_hints["iam_role_arn"])
            check_type(argname="argument secret_arn", value=secret_arn, expected_type=type_hints["secret_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "external_id_type": external_id_type,
            "iam_role_arn": iam_role_arn,
            "secret_arn": secret_arn,
        }

    @builtins.property
    def external_id_type(self) -> builtins.str:
        '''Type of OCI identifier supplied as the external ID when OCI assumes the IAM role.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#external_id_type OdbAutonomousDatabase#external_id_type}
        '''
        result = self._values.get("external_id_type")
        assert result is not None, "Required property 'external_id_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def iam_role_arn(self) -> builtins.str:
        '''ARN of the customer-managed IAM role OCI assumes to retrieve the secret.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#iam_role_arn OdbAutonomousDatabase#iam_role_arn}
        '''
        result = self._values.get("iam_role_arn")
        assert result is not None, "Required property 'iam_role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def secret_arn(self) -> builtins.str:
        '''ARN of the AWS Secrets Manager secret that contains the ADMIN password.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#secret_arn OdbAutonomousDatabase#secret_arn}
        '''
        result = self._values.get("secret_arn")
        assert result is not None, "Required property 'secret_arn' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f85e769038a87305e91d981701b1e43508aafdab6ce07505ad9cf054f7dcb03)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5911310c484aadcbde9ba7e7a45182b375538ab0e375bbbc634135b78d078171)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__396e7cb24f818d51eabe6f93a95b43f9f60a7dcab376b52bd37cae0487ac0ffb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b2c21a3cbb64fa97d12f4f0e850b095add305b0832dec79ba9a71d4763dffeb6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="externalIdTypeInput")
    def external_id_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "externalIdTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="iamRoleArnInput")
    def iam_role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "iamRoleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="secretArnInput")
    def secret_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "secretArnInput"))

    @builtins.property
    @jsii.member(jsii_name="externalIdType")
    def external_id_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "externalIdType"))

    @external_id_type.setter
    def external_id_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__433931744f23b67e205c325bcaa36ae966a8cbd6da48ba7798eeab55ecf698d2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "externalIdType", value)

    @builtins.property
    @jsii.member(jsii_name="iamRoleArn")
    def iam_role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "iamRoleArn"))

    @iam_role_arn.setter
    def iam_role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e3ae13eaebf7e98f62cd5cb7ca149ff440ae4470ced5bad5bd029e85e0cceb9b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "iamRoleArn", value)

    @builtins.property
    @jsii.member(jsii_name="secretArn")
    def secret_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "secretArn"))

    @secret_arn.setter
    def secret_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b1bc77c956bf9de51c30f1e7964f8318b68474fabb77290cd5de3bf1abcec89)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "secretArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__05543e197c667f07798b852f386c5feb746f4f371c23be4d131054f84123bd94)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseAdminPasswordSourceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseAdminPasswordSourceList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a58af496fe897085e028bf0a783b063a9e878372cb4681d48d40fafb6a7a72e1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseAdminPasswordSourceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80cc0eebf41e1d79807155f00ccd8b9a199c39ad2c960bb60ce4c01cb7322652)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseAdminPasswordSourceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d525fb5456cb46d576763b05cff53a224a53b170bcff37a0b871b314eaf7aa23)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseAdminPasswordSourceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseAdminPasswordSourceOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1e4a665e136ec71561a8dbc4bb3e4962a1bc6cb01460b639d953881d67f4df1b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCustomerManagedAwsSecret")
    def put_customer_managed_aws_secret(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6abe0472b410a7c2cf6acd660f692fa706533f5f3be659791fa6bbd0b5298e02)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCustomerManagedAwsSecret", [value]))

    @jsii.member(jsii_name="resetCustomerManagedAwsSecret")
    def reset_customer_managed_aws_secret(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCustomerManagedAwsSecret", []))

    @builtins.property
    @jsii.member(jsii_name="customerManagedAwsSecret")
    def customer_managed_aws_secret(
        self,
    ) -> "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretList":
        return typing.cast("OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretList", jsii.get(self, "customerManagedAwsSecret"))

    @builtins.property
    @jsii.member(jsii_name="customerManagedAwsSecretInput")
    def customer_managed_aws_secret_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret"]]], jsii.get(self, "customerManagedAwsSecretInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseAdminPasswordSource"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseAdminPasswordSource"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseAdminPasswordSource"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9e80dd69dca6620842de1777746455be027b834d0482baa3dbffd2140d32238d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "admin_password": "adminPassword",
        "admin_password_source": "adminPasswordSource",
        "admin_password_wo": "adminPasswordWo",
        "admin_password_wo_version": "adminPasswordWoVersion",
        "allowlisted_ips": "allowlistedIps",
        "autonomous_maintenance_schedule_type": "autonomousMaintenanceScheduleType",
        "auto_refresh_frequency_in_seconds": "autoRefreshFrequencyInSeconds",
        "auto_refresh_point_lag_in_seconds": "autoRefreshPointLagInSeconds",
        "backup_retention_period_in_days": "backupRetentionPeriodInDays",
        "byol_compute_count_limit": "byolComputeCountLimit",
        "character_set": "characterSet",
        "compute_count": "computeCount",
        "cpu_core_count": "cpuCoreCount",
        "customer_contacts_to_send_to_oci": "customerContactsToSendToOci",
        "database_edition": "databaseEdition",
        "data_storage_size_in_gbs": "dataStorageSizeInGbs",
        "data_storage_size_in_tbs": "dataStorageSizeInTbs",
        "db_name": "dbName",
        "db_tools_details": "dbToolsDetails",
        "db_version": "dbVersion",
        "db_workload": "dbWorkload",
        "display_name": "displayName",
        "encryption_key_provider": "encryptionKeyProvider",
        "is_auto_scaling_enabled": "isAutoScalingEnabled",
        "is_auto_scaling_for_storage_enabled": "isAutoScalingForStorageEnabled",
        "is_backup_retention_locked": "isBackupRetentionLocked",
        "is_local_data_guard_enabled": "isLocalDataGuardEnabled",
        "is_mtls_connection_required": "isMtlsConnectionRequired",
        "is_refreshable_clone": "isRefreshableClone",
        "kms_key_id": "kmsKeyId",
        "license_model": "licenseModel",
        "local_adg_auto_failover_max_data_loss_limit": "localAdgAutoFailoverMaxDataLossLimit",
        "long_term_backup_schedule": "longTermBackupSchedule",
        "ncharacter_set": "ncharacterSet",
        "odb_network_id": "odbNetworkId",
        "open_mode": "openMode",
        "permission_level": "permissionLevel",
        "private_endpoint_ip": "privateEndpointIp",
        "private_endpoint_label": "privateEndpointLabel",
        "refreshable_mode": "refreshableMode",
        "region": "region",
        "resource_pool_leader_id": "resourcePoolLeaderId",
        "resource_pool_summary": "resourcePoolSummary",
        "scheduled_operations": "scheduledOperations",
        "source": "source",
        "source_configuration": "sourceConfiguration",
        "standby_allowlisted_ips": "standbyAllowlistedIps",
        "standby_allowlisted_ips_source": "standbyAllowlistedIpsSource",
        "tags": "tags",
        "time_of_auto_refresh_start": "timeOfAutoRefreshStart",
        "timeouts": "timeouts",
        "transportable_tablespace": "transportableTablespace",
    },
)
class OdbAutonomousDatabaseConfig(_cdktn_78ede62e.TerraformMetaArguments):
    def __init__(
        self,
        *,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
        admin_password: typing.Optional[builtins.str] = None,
        admin_password_source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseAdminPasswordSource", typing.Dict[builtins.str, typing.Any]]]]] = None,
        admin_password_wo: typing.Optional[builtins.str] = None,
        admin_password_wo_version: typing.Optional[jsii.Number] = None,
        allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
        autonomous_maintenance_schedule_type: typing.Optional[builtins.str] = None,
        auto_refresh_frequency_in_seconds: typing.Optional[jsii.Number] = None,
        auto_refresh_point_lag_in_seconds: typing.Optional[jsii.Number] = None,
        backup_retention_period_in_days: typing.Optional[jsii.Number] = None,
        byol_compute_count_limit: typing.Optional[jsii.Number] = None,
        character_set: typing.Optional[builtins.str] = None,
        compute_count: typing.Optional[jsii.Number] = None,
        cpu_core_count: typing.Optional[jsii.Number] = None,
        customer_contacts_to_send_to_oci: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseCustomerContactsToSendToOci", typing.Dict[builtins.str, typing.Any]]]]] = None,
        database_edition: typing.Optional[builtins.str] = None,
        data_storage_size_in_gbs: typing.Optional[jsii.Number] = None,
        data_storage_size_in_tbs: typing.Optional[jsii.Number] = None,
        db_name: typing.Optional[builtins.str] = None,
        db_tools_details: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseDbToolsDetails", typing.Dict[builtins.str, typing.Any]]]]] = None,
        db_version: typing.Optional[builtins.str] = None,
        db_workload: typing.Optional[builtins.str] = None,
        display_name: typing.Optional[builtins.str] = None,
        encryption_key_provider: typing.Optional[builtins.str] = None,
        is_auto_scaling_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_auto_scaling_for_storage_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_backup_retention_locked: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_local_data_guard_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_mtls_connection_required: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        is_refreshable_clone: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
        license_model: typing.Optional[builtins.str] = None,
        local_adg_auto_failover_max_data_loss_limit: typing.Optional[jsii.Number] = None,
        long_term_backup_schedule: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseLongTermBackupSchedule", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ncharacter_set: typing.Optional[builtins.str] = None,
        odb_network_id: typing.Optional[builtins.str] = None,
        open_mode: typing.Optional[builtins.str] = None,
        permission_level: typing.Optional[builtins.str] = None,
        private_endpoint_ip: typing.Optional[builtins.str] = None,
        private_endpoint_label: typing.Optional[builtins.str] = None,
        refreshable_mode: typing.Optional[builtins.str] = None,
        region: typing.Optional[builtins.str] = None,
        resource_pool_leader_id: typing.Optional[builtins.str] = None,
        resource_pool_summary: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseResourcePoolSummary", typing.Dict[builtins.str, typing.Any]]]]] = None,
        scheduled_operations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseScheduledOperations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        source: typing.Optional[builtins.str] = None,
        source_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        standby_allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
        standby_allowlisted_ips_source: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        time_of_auto_refresh_start: typing.Optional[builtins.str] = None,
        timeouts: typing.Optional[typing.Union["OdbAutonomousDatabaseTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        transportable_tablespace: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseTransportableTablespace", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param admin_password: Password for the ADMIN user. This value is stored in Terraform state. Use admin_password_wo with Terraform 1.11 or later to avoid storing the password in state. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password OdbAutonomousDatabase#admin_password}
        :param admin_password_source: admin_password_source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_source OdbAutonomousDatabase#admin_password_source}
        :param admin_password_wo: Password for the ADMIN user. This write-only value is never stored in Terraform state. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_wo OdbAutonomousDatabase#admin_password_wo}
        :param admin_password_wo_version: Arbitrary version used to trigger an ADMIN password update. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_wo_version OdbAutonomousDatabase#admin_password_wo_version}
        :param allowlisted_ips: IP addresses allowed to access the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#allowlisted_ips OdbAutonomousDatabase#allowlisted_ips}
        :param autonomous_maintenance_schedule_type: Maintenance schedule type for the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#autonomous_maintenance_schedule_type OdbAutonomousDatabase#autonomous_maintenance_schedule_type}
        :param auto_refresh_frequency_in_seconds: Frequency at which a refreshable clone is automatically refreshed, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_frequency_in_seconds OdbAutonomousDatabase#auto_refresh_frequency_in_seconds}
        :param auto_refresh_point_lag_in_seconds: Time lag between a refreshable clone and its source, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_point_lag_in_seconds OdbAutonomousDatabase#auto_refresh_point_lag_in_seconds}
        :param backup_retention_period_in_days: Retention period for automatic backups, in days. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#backup_retention_period_in_days OdbAutonomousDatabase#backup_retention_period_in_days}
        :param byol_compute_count_limit: Maximum compute capacity under the bring-your-own-license model. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#byol_compute_count_limit OdbAutonomousDatabase#byol_compute_count_limit}
        :param character_set: Character set of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#character_set OdbAutonomousDatabase#character_set}
        :param compute_count: Compute capacity in ECPUs or OCPUs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#compute_count OdbAutonomousDatabase#compute_count}
        :param cpu_core_count: Number of CPU cores allocated to the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cpu_core_count OdbAutonomousDatabase#cpu_core_count}
        :param customer_contacts_to_send_to_oci: customer_contacts_to_send_to_oci block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#customer_contacts_to_send_to_oci OdbAutonomousDatabase#customer_contacts_to_send_to_oci}
        :param database_edition: Oracle Database edition. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#database_edition OdbAutonomousDatabase#database_edition}
        :param data_storage_size_in_gbs: Data volume size in GB. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#data_storage_size_in_gbs OdbAutonomousDatabase#data_storage_size_in_gbs}
        :param data_storage_size_in_tbs: Data volume size in TB. Configured values must be whole numbers; computed values may be fractional when storage is configured in GB. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#data_storage_size_in_tbs OdbAutonomousDatabase#data_storage_size_in_tbs}
        :param db_name: Name of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_name OdbAutonomousDatabase#db_name}
        :param db_tools_details: db_tools_details block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_tools_details OdbAutonomousDatabase#db_tools_details}
        :param db_version: Oracle Database software version. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_version OdbAutonomousDatabase#db_version}
        :param db_workload: Intended database workload. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_workload OdbAutonomousDatabase#db_workload}
        :param display_name: User-friendly name for the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#display_name OdbAutonomousDatabase#display_name}
        :param encryption_key_provider: Encryption key provider. Configurable values are ORACLE_MANAGED and AWS_KMS. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#encryption_key_provider OdbAutonomousDatabase#encryption_key_provider}
        :param is_auto_scaling_enabled: Whether automatic compute scaling is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_auto_scaling_enabled OdbAutonomousDatabase#is_auto_scaling_enabled}
        :param is_auto_scaling_for_storage_enabled: Whether automatic storage scaling is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_auto_scaling_for_storage_enabled OdbAutonomousDatabase#is_auto_scaling_for_storage_enabled}
        :param is_backup_retention_locked: Whether the backup retention period is locked. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_backup_retention_locked OdbAutonomousDatabase#is_backup_retention_locked}
        :param is_local_data_guard_enabled: Whether local Oracle Data Guard is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_local_data_guard_enabled OdbAutonomousDatabase#is_local_data_guard_enabled}
        :param is_mtls_connection_required: Whether mutual TLS authentication is required. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_mtls_connection_required OdbAutonomousDatabase#is_mtls_connection_required}
        :param is_refreshable_clone: Whether the Autonomous Database is a refreshable clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_refreshable_clone OdbAutonomousDatabase#is_refreshable_clone}
        :param kms_key_id: ARN of the AWS KMS key used to encrypt the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#kms_key_id OdbAutonomousDatabase#kms_key_id}
        :param license_model: Oracle license model. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#license_model OdbAutonomousDatabase#license_model}
        :param local_adg_auto_failover_max_data_loss_limit: Maximum data-loss limit for automatic local Data Guard failover, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#local_adg_auto_failover_max_data_loss_limit OdbAutonomousDatabase#local_adg_auto_failover_max_data_loss_limit}
        :param long_term_backup_schedule: long_term_backup_schedule block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#long_term_backup_schedule OdbAutonomousDatabase#long_term_backup_schedule}
        :param ncharacter_set: National character set of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#ncharacter_set OdbAutonomousDatabase#ncharacter_set}
        :param odb_network_id: ID of the associated ODB network. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#odb_network_id OdbAutonomousDatabase#odb_network_id}
        :param open_mode: Open mode of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#open_mode OdbAutonomousDatabase#open_mode}
        :param permission_level: Permission level of the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#permission_level OdbAutonomousDatabase#permission_level}
        :param private_endpoint_ip: Private endpoint IP address. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#private_endpoint_ip OdbAutonomousDatabase#private_endpoint_ip}
        :param private_endpoint_label: Private endpoint label. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#private_endpoint_label OdbAutonomousDatabase#private_endpoint_label}
        :param refreshable_mode: Refresh mode of a refreshable clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#refreshable_mode OdbAutonomousDatabase#refreshable_mode}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#region OdbAutonomousDatabase#region}
        :param resource_pool_leader_id: ID of the resource-pool leader Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#resource_pool_leader_id OdbAutonomousDatabase#resource_pool_leader_id}
        :param resource_pool_summary: resource_pool_summary block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#resource_pool_summary OdbAutonomousDatabase#resource_pool_summary}
        :param scheduled_operations: scheduled_operations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_operations OdbAutonomousDatabase#scheduled_operations}
        :param source: Source from which to create the Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source OdbAutonomousDatabase#source}
        :param source_configuration: source_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_configuration OdbAutonomousDatabase#source_configuration}
        :param standby_allowlisted_ips: IP addresses allowed to access the standby Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#standby_allowlisted_ips OdbAutonomousDatabase#standby_allowlisted_ips}
        :param standby_allowlisted_ips_source: Source of the standby allowlisted IP addresses. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#standby_allowlisted_ips_source OdbAutonomousDatabase#standby_allowlisted_ips_source}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#tags OdbAutonomousDatabase#tags}.
        :param time_of_auto_refresh_start: Date and time when automatic refresh begins. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_auto_refresh_start OdbAutonomousDatabase#time_of_auto_refresh_start}
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#timeouts OdbAutonomousDatabase#timeouts}
        :param transportable_tablespace: transportable_tablespace block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#transportable_tablespace OdbAutonomousDatabase#transportable_tablespace}
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(timeouts, dict):
            timeouts = OdbAutonomousDatabaseTimeouts(**timeouts)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11202a86779c2f41a937a37a93b7c7ee64ab9626f04edc1082cee924cb9bdb69)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument admin_password", value=admin_password, expected_type=type_hints["admin_password"])
            check_type(argname="argument admin_password_source", value=admin_password_source, expected_type=type_hints["admin_password_source"])
            check_type(argname="argument admin_password_wo", value=admin_password_wo, expected_type=type_hints["admin_password_wo"])
            check_type(argname="argument admin_password_wo_version", value=admin_password_wo_version, expected_type=type_hints["admin_password_wo_version"])
            check_type(argname="argument allowlisted_ips", value=allowlisted_ips, expected_type=type_hints["allowlisted_ips"])
            check_type(argname="argument autonomous_maintenance_schedule_type", value=autonomous_maintenance_schedule_type, expected_type=type_hints["autonomous_maintenance_schedule_type"])
            check_type(argname="argument auto_refresh_frequency_in_seconds", value=auto_refresh_frequency_in_seconds, expected_type=type_hints["auto_refresh_frequency_in_seconds"])
            check_type(argname="argument auto_refresh_point_lag_in_seconds", value=auto_refresh_point_lag_in_seconds, expected_type=type_hints["auto_refresh_point_lag_in_seconds"])
            check_type(argname="argument backup_retention_period_in_days", value=backup_retention_period_in_days, expected_type=type_hints["backup_retention_period_in_days"])
            check_type(argname="argument byol_compute_count_limit", value=byol_compute_count_limit, expected_type=type_hints["byol_compute_count_limit"])
            check_type(argname="argument character_set", value=character_set, expected_type=type_hints["character_set"])
            check_type(argname="argument compute_count", value=compute_count, expected_type=type_hints["compute_count"])
            check_type(argname="argument cpu_core_count", value=cpu_core_count, expected_type=type_hints["cpu_core_count"])
            check_type(argname="argument customer_contacts_to_send_to_oci", value=customer_contacts_to_send_to_oci, expected_type=type_hints["customer_contacts_to_send_to_oci"])
            check_type(argname="argument database_edition", value=database_edition, expected_type=type_hints["database_edition"])
            check_type(argname="argument data_storage_size_in_gbs", value=data_storage_size_in_gbs, expected_type=type_hints["data_storage_size_in_gbs"])
            check_type(argname="argument data_storage_size_in_tbs", value=data_storage_size_in_tbs, expected_type=type_hints["data_storage_size_in_tbs"])
            check_type(argname="argument db_name", value=db_name, expected_type=type_hints["db_name"])
            check_type(argname="argument db_tools_details", value=db_tools_details, expected_type=type_hints["db_tools_details"])
            check_type(argname="argument db_version", value=db_version, expected_type=type_hints["db_version"])
            check_type(argname="argument db_workload", value=db_workload, expected_type=type_hints["db_workload"])
            check_type(argname="argument display_name", value=display_name, expected_type=type_hints["display_name"])
            check_type(argname="argument encryption_key_provider", value=encryption_key_provider, expected_type=type_hints["encryption_key_provider"])
            check_type(argname="argument is_auto_scaling_enabled", value=is_auto_scaling_enabled, expected_type=type_hints["is_auto_scaling_enabled"])
            check_type(argname="argument is_auto_scaling_for_storage_enabled", value=is_auto_scaling_for_storage_enabled, expected_type=type_hints["is_auto_scaling_for_storage_enabled"])
            check_type(argname="argument is_backup_retention_locked", value=is_backup_retention_locked, expected_type=type_hints["is_backup_retention_locked"])
            check_type(argname="argument is_local_data_guard_enabled", value=is_local_data_guard_enabled, expected_type=type_hints["is_local_data_guard_enabled"])
            check_type(argname="argument is_mtls_connection_required", value=is_mtls_connection_required, expected_type=type_hints["is_mtls_connection_required"])
            check_type(argname="argument is_refreshable_clone", value=is_refreshable_clone, expected_type=type_hints["is_refreshable_clone"])
            check_type(argname="argument kms_key_id", value=kms_key_id, expected_type=type_hints["kms_key_id"])
            check_type(argname="argument license_model", value=license_model, expected_type=type_hints["license_model"])
            check_type(argname="argument local_adg_auto_failover_max_data_loss_limit", value=local_adg_auto_failover_max_data_loss_limit, expected_type=type_hints["local_adg_auto_failover_max_data_loss_limit"])
            check_type(argname="argument long_term_backup_schedule", value=long_term_backup_schedule, expected_type=type_hints["long_term_backup_schedule"])
            check_type(argname="argument ncharacter_set", value=ncharacter_set, expected_type=type_hints["ncharacter_set"])
            check_type(argname="argument odb_network_id", value=odb_network_id, expected_type=type_hints["odb_network_id"])
            check_type(argname="argument open_mode", value=open_mode, expected_type=type_hints["open_mode"])
            check_type(argname="argument permission_level", value=permission_level, expected_type=type_hints["permission_level"])
            check_type(argname="argument private_endpoint_ip", value=private_endpoint_ip, expected_type=type_hints["private_endpoint_ip"])
            check_type(argname="argument private_endpoint_label", value=private_endpoint_label, expected_type=type_hints["private_endpoint_label"])
            check_type(argname="argument refreshable_mode", value=refreshable_mode, expected_type=type_hints["refreshable_mode"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument resource_pool_leader_id", value=resource_pool_leader_id, expected_type=type_hints["resource_pool_leader_id"])
            check_type(argname="argument resource_pool_summary", value=resource_pool_summary, expected_type=type_hints["resource_pool_summary"])
            check_type(argname="argument scheduled_operations", value=scheduled_operations, expected_type=type_hints["scheduled_operations"])
            check_type(argname="argument source", value=source, expected_type=type_hints["source"])
            check_type(argname="argument source_configuration", value=source_configuration, expected_type=type_hints["source_configuration"])
            check_type(argname="argument standby_allowlisted_ips", value=standby_allowlisted_ips, expected_type=type_hints["standby_allowlisted_ips"])
            check_type(argname="argument standby_allowlisted_ips_source", value=standby_allowlisted_ips_source, expected_type=type_hints["standby_allowlisted_ips_source"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument time_of_auto_refresh_start", value=time_of_auto_refresh_start, expected_type=type_hints["time_of_auto_refresh_start"])
            check_type(argname="argument timeouts", value=timeouts, expected_type=type_hints["timeouts"])
            check_type(argname="argument transportable_tablespace", value=transportable_tablespace, expected_type=type_hints["transportable_tablespace"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if connection is not None:
            self._values["connection"] = connection
        if count is not None:
            self._values["count"] = count
        if depends_on is not None:
            self._values["depends_on"] = depends_on
        if for_each is not None:
            self._values["for_each"] = for_each
        if lifecycle is not None:
            self._values["lifecycle"] = lifecycle
        if provider is not None:
            self._values["provider"] = provider
        if provisioners is not None:
            self._values["provisioners"] = provisioners
        if admin_password is not None:
            self._values["admin_password"] = admin_password
        if admin_password_source is not None:
            self._values["admin_password_source"] = admin_password_source
        if admin_password_wo is not None:
            self._values["admin_password_wo"] = admin_password_wo
        if admin_password_wo_version is not None:
            self._values["admin_password_wo_version"] = admin_password_wo_version
        if allowlisted_ips is not None:
            self._values["allowlisted_ips"] = allowlisted_ips
        if autonomous_maintenance_schedule_type is not None:
            self._values["autonomous_maintenance_schedule_type"] = autonomous_maintenance_schedule_type
        if auto_refresh_frequency_in_seconds is not None:
            self._values["auto_refresh_frequency_in_seconds"] = auto_refresh_frequency_in_seconds
        if auto_refresh_point_lag_in_seconds is not None:
            self._values["auto_refresh_point_lag_in_seconds"] = auto_refresh_point_lag_in_seconds
        if backup_retention_period_in_days is not None:
            self._values["backup_retention_period_in_days"] = backup_retention_period_in_days
        if byol_compute_count_limit is not None:
            self._values["byol_compute_count_limit"] = byol_compute_count_limit
        if character_set is not None:
            self._values["character_set"] = character_set
        if compute_count is not None:
            self._values["compute_count"] = compute_count
        if cpu_core_count is not None:
            self._values["cpu_core_count"] = cpu_core_count
        if customer_contacts_to_send_to_oci is not None:
            self._values["customer_contacts_to_send_to_oci"] = customer_contacts_to_send_to_oci
        if database_edition is not None:
            self._values["database_edition"] = database_edition
        if data_storage_size_in_gbs is not None:
            self._values["data_storage_size_in_gbs"] = data_storage_size_in_gbs
        if data_storage_size_in_tbs is not None:
            self._values["data_storage_size_in_tbs"] = data_storage_size_in_tbs
        if db_name is not None:
            self._values["db_name"] = db_name
        if db_tools_details is not None:
            self._values["db_tools_details"] = db_tools_details
        if db_version is not None:
            self._values["db_version"] = db_version
        if db_workload is not None:
            self._values["db_workload"] = db_workload
        if display_name is not None:
            self._values["display_name"] = display_name
        if encryption_key_provider is not None:
            self._values["encryption_key_provider"] = encryption_key_provider
        if is_auto_scaling_enabled is not None:
            self._values["is_auto_scaling_enabled"] = is_auto_scaling_enabled
        if is_auto_scaling_for_storage_enabled is not None:
            self._values["is_auto_scaling_for_storage_enabled"] = is_auto_scaling_for_storage_enabled
        if is_backup_retention_locked is not None:
            self._values["is_backup_retention_locked"] = is_backup_retention_locked
        if is_local_data_guard_enabled is not None:
            self._values["is_local_data_guard_enabled"] = is_local_data_guard_enabled
        if is_mtls_connection_required is not None:
            self._values["is_mtls_connection_required"] = is_mtls_connection_required
        if is_refreshable_clone is not None:
            self._values["is_refreshable_clone"] = is_refreshable_clone
        if kms_key_id is not None:
            self._values["kms_key_id"] = kms_key_id
        if license_model is not None:
            self._values["license_model"] = license_model
        if local_adg_auto_failover_max_data_loss_limit is not None:
            self._values["local_adg_auto_failover_max_data_loss_limit"] = local_adg_auto_failover_max_data_loss_limit
        if long_term_backup_schedule is not None:
            self._values["long_term_backup_schedule"] = long_term_backup_schedule
        if ncharacter_set is not None:
            self._values["ncharacter_set"] = ncharacter_set
        if odb_network_id is not None:
            self._values["odb_network_id"] = odb_network_id
        if open_mode is not None:
            self._values["open_mode"] = open_mode
        if permission_level is not None:
            self._values["permission_level"] = permission_level
        if private_endpoint_ip is not None:
            self._values["private_endpoint_ip"] = private_endpoint_ip
        if private_endpoint_label is not None:
            self._values["private_endpoint_label"] = private_endpoint_label
        if refreshable_mode is not None:
            self._values["refreshable_mode"] = refreshable_mode
        if region is not None:
            self._values["region"] = region
        if resource_pool_leader_id is not None:
            self._values["resource_pool_leader_id"] = resource_pool_leader_id
        if resource_pool_summary is not None:
            self._values["resource_pool_summary"] = resource_pool_summary
        if scheduled_operations is not None:
            self._values["scheduled_operations"] = scheduled_operations
        if source is not None:
            self._values["source"] = source
        if source_configuration is not None:
            self._values["source_configuration"] = source_configuration
        if standby_allowlisted_ips is not None:
            self._values["standby_allowlisted_ips"] = standby_allowlisted_ips
        if standby_allowlisted_ips_source is not None:
            self._values["standby_allowlisted_ips_source"] = standby_allowlisted_ips_source
        if tags is not None:
            self._values["tags"] = tags
        if time_of_auto_refresh_start is not None:
            self._values["time_of_auto_refresh_start"] = time_of_auto_refresh_start
        if timeouts is not None:
            self._values["timeouts"] = timeouts
        if transportable_tablespace is not None:
            self._values["transportable_tablespace"] = transportable_tablespace

    @builtins.property
    def connection(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", "_cdktn_78ede62e.WinrmProvisionerConnection"]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("connection")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", "_cdktn_78ede62e.WinrmProvisionerConnection"]], result)

    @builtins.property
    def count(
        self,
    ) -> typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("count")
        return typing.cast(typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]], result)

    @builtins.property
    def depends_on(
        self,
    ) -> typing.Optional[typing.List["_cdktn_78ede62e.ITerraformDependable"]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("depends_on")
        return typing.cast(typing.Optional[typing.List["_cdktn_78ede62e.ITerraformDependable"]], result)

    @builtins.property
    def for_each(self) -> typing.Optional["_cdktn_78ede62e.ITerraformIterator"]:
        '''
        :stability: experimental
        '''
        result = self._values.get("for_each")
        return typing.cast(typing.Optional["_cdktn_78ede62e.ITerraformIterator"], result)

    @builtins.property
    def lifecycle(
        self,
    ) -> typing.Optional["_cdktn_78ede62e.TerraformResourceLifecycle"]:
        '''
        :stability: experimental
        '''
        result = self._values.get("lifecycle")
        return typing.cast(typing.Optional["_cdktn_78ede62e.TerraformResourceLifecycle"], result)

    @builtins.property
    def provider(self) -> typing.Optional["_cdktn_78ede62e.TerraformProvider"]:
        '''
        :stability: experimental
        '''
        result = self._values.get("provider")
        return typing.cast(typing.Optional["_cdktn_78ede62e.TerraformProvider"], result)

    @builtins.property
    def provisioners(
        self,
    ) -> typing.Optional[typing.List[typing.Union["_cdktn_78ede62e.FileProvisioner", "_cdktn_78ede62e.LocalExecProvisioner", "_cdktn_78ede62e.RemoteExecProvisioner"]]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("provisioners")
        return typing.cast(typing.Optional[typing.List[typing.Union["_cdktn_78ede62e.FileProvisioner", "_cdktn_78ede62e.LocalExecProvisioner", "_cdktn_78ede62e.RemoteExecProvisioner"]]], result)

    @builtins.property
    def admin_password(self) -> typing.Optional[builtins.str]:
        '''Password for the ADMIN user.

        This value is stored in Terraform state. Use admin_password_wo with Terraform 1.11 or later to avoid storing the password in state.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password OdbAutonomousDatabase#admin_password}
        '''
        result = self._values.get("admin_password")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def admin_password_source(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]]:
        '''admin_password_source block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_source OdbAutonomousDatabase#admin_password_source}
        '''
        result = self._values.get("admin_password_source")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseAdminPasswordSource"]]], result)

    @builtins.property
    def admin_password_wo(self) -> typing.Optional[builtins.str]:
        '''Password for the ADMIN user. This write-only value is never stored in Terraform state.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_wo OdbAutonomousDatabase#admin_password_wo}
        '''
        result = self._values.get("admin_password_wo")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def admin_password_wo_version(self) -> typing.Optional[jsii.Number]:
        '''Arbitrary version used to trigger an ADMIN password update.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#admin_password_wo_version OdbAutonomousDatabase#admin_password_wo_version}
        '''
        result = self._values.get("admin_password_wo_version")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def allowlisted_ips(self) -> typing.Optional[typing.List[builtins.str]]:
        '''IP addresses allowed to access the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#allowlisted_ips OdbAutonomousDatabase#allowlisted_ips}
        '''
        result = self._values.get("allowlisted_ips")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def autonomous_maintenance_schedule_type(self) -> typing.Optional[builtins.str]:
        '''Maintenance schedule type for the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#autonomous_maintenance_schedule_type OdbAutonomousDatabase#autonomous_maintenance_schedule_type}
        '''
        result = self._values.get("autonomous_maintenance_schedule_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def auto_refresh_frequency_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Frequency at which a refreshable clone is automatically refreshed, in seconds.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_frequency_in_seconds OdbAutonomousDatabase#auto_refresh_frequency_in_seconds}
        '''
        result = self._values.get("auto_refresh_frequency_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def auto_refresh_point_lag_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Time lag between a refreshable clone and its source, in seconds.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_point_lag_in_seconds OdbAutonomousDatabase#auto_refresh_point_lag_in_seconds}
        '''
        result = self._values.get("auto_refresh_point_lag_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def backup_retention_period_in_days(self) -> typing.Optional[jsii.Number]:
        '''Retention period for automatic backups, in days.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#backup_retention_period_in_days OdbAutonomousDatabase#backup_retention_period_in_days}
        '''
        result = self._values.get("backup_retention_period_in_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def byol_compute_count_limit(self) -> typing.Optional[jsii.Number]:
        '''Maximum compute capacity under the bring-your-own-license model.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#byol_compute_count_limit OdbAutonomousDatabase#byol_compute_count_limit}
        '''
        result = self._values.get("byol_compute_count_limit")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def character_set(self) -> typing.Optional[builtins.str]:
        '''Character set of the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#character_set OdbAutonomousDatabase#character_set}
        '''
        result = self._values.get("character_set")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def compute_count(self) -> typing.Optional[jsii.Number]:
        '''Compute capacity in ECPUs or OCPUs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#compute_count OdbAutonomousDatabase#compute_count}
        '''
        result = self._values.get("compute_count")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def cpu_core_count(self) -> typing.Optional[jsii.Number]:
        '''Number of CPU cores allocated to the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cpu_core_count OdbAutonomousDatabase#cpu_core_count}
        '''
        result = self._values.get("cpu_core_count")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def customer_contacts_to_send_to_oci(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]]:
        '''customer_contacts_to_send_to_oci block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#customer_contacts_to_send_to_oci OdbAutonomousDatabase#customer_contacts_to_send_to_oci}
        '''
        result = self._values.get("customer_contacts_to_send_to_oci")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]], result)

    @builtins.property
    def database_edition(self) -> typing.Optional[builtins.str]:
        '''Oracle Database edition.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#database_edition OdbAutonomousDatabase#database_edition}
        '''
        result = self._values.get("database_edition")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def data_storage_size_in_gbs(self) -> typing.Optional[jsii.Number]:
        '''Data volume size in GB.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#data_storage_size_in_gbs OdbAutonomousDatabase#data_storage_size_in_gbs}
        '''
        result = self._values.get("data_storage_size_in_gbs")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def data_storage_size_in_tbs(self) -> typing.Optional[jsii.Number]:
        '''Data volume size in TB.

        Configured values must be whole numbers; computed values may be fractional when storage is configured in GB.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#data_storage_size_in_tbs OdbAutonomousDatabase#data_storage_size_in_tbs}
        '''
        result = self._values.get("data_storage_size_in_tbs")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def db_name(self) -> typing.Optional[builtins.str]:
        '''Name of the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_name OdbAutonomousDatabase#db_name}
        '''
        result = self._values.get("db_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def db_tools_details(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]]:
        '''db_tools_details block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_tools_details OdbAutonomousDatabase#db_tools_details}
        '''
        result = self._values.get("db_tools_details")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]], result)

    @builtins.property
    def db_version(self) -> typing.Optional[builtins.str]:
        '''Oracle Database software version.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_version OdbAutonomousDatabase#db_version}
        '''
        result = self._values.get("db_version")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def db_workload(self) -> typing.Optional[builtins.str]:
        '''Intended database workload.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#db_workload OdbAutonomousDatabase#db_workload}
        '''
        result = self._values.get("db_workload")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def display_name(self) -> typing.Optional[builtins.str]:
        '''User-friendly name for the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#display_name OdbAutonomousDatabase#display_name}
        '''
        result = self._values.get("display_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def encryption_key_provider(self) -> typing.Optional[builtins.str]:
        '''Encryption key provider. Configurable values are ORACLE_MANAGED and AWS_KMS.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#encryption_key_provider OdbAutonomousDatabase#encryption_key_provider}
        '''
        result = self._values.get("encryption_key_provider")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def is_auto_scaling_enabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether automatic compute scaling is enabled.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_auto_scaling_enabled OdbAutonomousDatabase#is_auto_scaling_enabled}
        '''
        result = self._values.get("is_auto_scaling_enabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def is_auto_scaling_for_storage_enabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether automatic storage scaling is enabled.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_auto_scaling_for_storage_enabled OdbAutonomousDatabase#is_auto_scaling_for_storage_enabled}
        '''
        result = self._values.get("is_auto_scaling_for_storage_enabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def is_backup_retention_locked(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether the backup retention period is locked.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_backup_retention_locked OdbAutonomousDatabase#is_backup_retention_locked}
        '''
        result = self._values.get("is_backup_retention_locked")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def is_local_data_guard_enabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether local Oracle Data Guard is enabled.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_local_data_guard_enabled OdbAutonomousDatabase#is_local_data_guard_enabled}
        '''
        result = self._values.get("is_local_data_guard_enabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def is_mtls_connection_required(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether mutual TLS authentication is required.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_mtls_connection_required OdbAutonomousDatabase#is_mtls_connection_required}
        '''
        result = self._values.get("is_mtls_connection_required")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def is_refreshable_clone(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether the Autonomous Database is a refreshable clone.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_refreshable_clone OdbAutonomousDatabase#is_refreshable_clone}
        '''
        result = self._values.get("is_refreshable_clone")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def kms_key_id(self) -> typing.Optional[builtins.str]:
        '''ARN of the AWS KMS key used to encrypt the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#kms_key_id OdbAutonomousDatabase#kms_key_id}
        '''
        result = self._values.get("kms_key_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license_model(self) -> typing.Optional[builtins.str]:
        '''Oracle license model.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#license_model OdbAutonomousDatabase#license_model}
        '''
        result = self._values.get("license_model")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def local_adg_auto_failover_max_data_loss_limit(
        self,
    ) -> typing.Optional[jsii.Number]:
        '''Maximum data-loss limit for automatic local Data Guard failover, in seconds.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#local_adg_auto_failover_max_data_loss_limit OdbAutonomousDatabase#local_adg_auto_failover_max_data_loss_limit}
        '''
        result = self._values.get("local_adg_auto_failover_max_data_loss_limit")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def long_term_backup_schedule(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]]:
        '''long_term_backup_schedule block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#long_term_backup_schedule OdbAutonomousDatabase#long_term_backup_schedule}
        '''
        result = self._values.get("long_term_backup_schedule")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]], result)

    @builtins.property
    def ncharacter_set(self) -> typing.Optional[builtins.str]:
        '''National character set of the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#ncharacter_set OdbAutonomousDatabase#ncharacter_set}
        '''
        result = self._values.get("ncharacter_set")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def odb_network_id(self) -> typing.Optional[builtins.str]:
        '''ID of the associated ODB network.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#odb_network_id OdbAutonomousDatabase#odb_network_id}
        '''
        result = self._values.get("odb_network_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def open_mode(self) -> typing.Optional[builtins.str]:
        '''Open mode of the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#open_mode OdbAutonomousDatabase#open_mode}
        '''
        result = self._values.get("open_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def permission_level(self) -> typing.Optional[builtins.str]:
        '''Permission level of the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#permission_level OdbAutonomousDatabase#permission_level}
        '''
        result = self._values.get("permission_level")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def private_endpoint_ip(self) -> typing.Optional[builtins.str]:
        '''Private endpoint IP address.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#private_endpoint_ip OdbAutonomousDatabase#private_endpoint_ip}
        '''
        result = self._values.get("private_endpoint_ip")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def private_endpoint_label(self) -> typing.Optional[builtins.str]:
        '''Private endpoint label.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#private_endpoint_label OdbAutonomousDatabase#private_endpoint_label}
        '''
        result = self._values.get("private_endpoint_label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def refreshable_mode(self) -> typing.Optional[builtins.str]:
        '''Refresh mode of a refreshable clone.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#refreshable_mode OdbAutonomousDatabase#refreshable_mode}
        '''
        result = self._values.get("refreshable_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#region OdbAutonomousDatabase#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def resource_pool_leader_id(self) -> typing.Optional[builtins.str]:
        '''ID of the resource-pool leader Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#resource_pool_leader_id OdbAutonomousDatabase#resource_pool_leader_id}
        '''
        result = self._values.get("resource_pool_leader_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def resource_pool_summary(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]]:
        '''resource_pool_summary block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#resource_pool_summary OdbAutonomousDatabase#resource_pool_summary}
        '''
        result = self._values.get("resource_pool_summary")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]], result)

    @builtins.property
    def scheduled_operations(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]]:
        '''scheduled_operations block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_operations OdbAutonomousDatabase#scheduled_operations}
        '''
        result = self._values.get("scheduled_operations")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]], result)

    @builtins.property
    def source(self) -> typing.Optional[builtins.str]:
        '''Source from which to create the Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source OdbAutonomousDatabase#source}
        '''
        result = self._values.get("source")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def source_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]]:
        '''source_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_configuration OdbAutonomousDatabase#source_configuration}
        '''
        result = self._values.get("source_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]], result)

    @builtins.property
    def standby_allowlisted_ips(self) -> typing.Optional[typing.List[builtins.str]]:
        '''IP addresses allowed to access the standby Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#standby_allowlisted_ips OdbAutonomousDatabase#standby_allowlisted_ips}
        '''
        result = self._values.get("standby_allowlisted_ips")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def standby_allowlisted_ips_source(self) -> typing.Optional[builtins.str]:
        '''Source of the standby allowlisted IP addresses.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#standby_allowlisted_ips_source OdbAutonomousDatabase#standby_allowlisted_ips_source}
        '''
        result = self._values.get("standby_allowlisted_ips_source")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#tags OdbAutonomousDatabase#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def time_of_auto_refresh_start(self) -> typing.Optional[builtins.str]:
        '''Date and time when automatic refresh begins.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_auto_refresh_start OdbAutonomousDatabase#time_of_auto_refresh_start}
        '''
        result = self._values.get("time_of_auto_refresh_start")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def timeouts(self) -> typing.Optional["OdbAutonomousDatabaseTimeouts"]:
        '''timeouts block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#timeouts OdbAutonomousDatabase#timeouts}
        '''
        result = self._values.get("timeouts")
        return typing.cast(typing.Optional["OdbAutonomousDatabaseTimeouts"], result)

    @builtins.property
    def transportable_tablespace(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]]:
        '''transportable_tablespace block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#transportable_tablespace OdbAutonomousDatabase#transportable_tablespace}
        '''
        result = self._values.get("transportable_tablespace")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseCustomerContactsToSendToOci",
    jsii_struct_bases=[],
    name_mapping={"email": "email"},
)
class OdbAutonomousDatabaseCustomerContactsToSendToOci:
    def __init__(self, *, email: builtins.str) -> None:
        '''
        :param email: Email address of the customer contact. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#email OdbAutonomousDatabase#email}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11293edda6a810b71db297c0c6214e3fe3f750adc21bc6a6d27d5a193f694f16)
            check_type(argname="argument email", value=email, expected_type=type_hints["email"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "email": email,
        }

    @builtins.property
    def email(self) -> builtins.str:
        '''Email address of the customer contact.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#email OdbAutonomousDatabase#email}
        '''
        result = self._values.get("email")
        assert result is not None, "Required property 'email' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseCustomerContactsToSendToOci(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseCustomerContactsToSendToOciList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseCustomerContactsToSendToOciList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ab912d531df3703d4ca3abb1bac3a10c9deb4b6f6cf28591ace5a95036b9d095)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseCustomerContactsToSendToOciOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4e9057a0ba1975ce7caf70a965ee96de34fa9f11d3c7aec62de906da0fd7896a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseCustomerContactsToSendToOciOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseCustomerContactsToSendToOci"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e090b9dd3dca2f3513ac89e6922b0f78fd5d7f58871dd1d0bf28318526aebbb3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseCustomerContactsToSendToOciOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseCustomerContactsToSendToOciOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00387255d5bbb53ff0eca5a7967dfdfbf567dfc85bf3b70a566611015e7e2548)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="emailInput")
    def email_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "emailInput"))

    @builtins.property
    @jsii.member(jsii_name="email")
    def email(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "email"))

    @email.setter
    def email(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__418a4d210350e5baba43251eef3d9a8aef9a19f1dd04e147a061cc191c07a0a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "email", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseCustomerContactsToSendToOci"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseCustomerContactsToSendToOci"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseCustomerContactsToSendToOci"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__457539646137bb8047cff0a8265fabd75d49beb8c288c046a26d4817df423b5f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseDbToolsDetails",
    jsii_struct_bases=[],
    name_mapping={
        "compute_count": "computeCount",
        "is_enabled": "isEnabled",
        "max_idle_time_in_minutes": "maxIdleTimeInMinutes",
        "name": "name",
    },
)
class OdbAutonomousDatabaseDbToolsDetails:
    def __init__(
        self,
        *,
        compute_count: typing.Optional[jsii.Number] = None,
        is_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        max_idle_time_in_minutes: typing.Optional[jsii.Number] = None,
        name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param compute_count: Compute capacity allocated to the database tool. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#compute_count OdbAutonomousDatabase#compute_count}
        :param is_enabled: Whether the database tool is enabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_enabled OdbAutonomousDatabase#is_enabled}
        :param max_idle_time_in_minutes: Maximum idle time before the database tool is shut down, in minutes. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#max_idle_time_in_minutes OdbAutonomousDatabase#max_idle_time_in_minutes}
        :param name: Name of the database tool. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#name OdbAutonomousDatabase#name}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0463b8bd3b9fef8d03734aad982c83742fa5164936816835e42ba48add4eba36)
            check_type(argname="argument compute_count", value=compute_count, expected_type=type_hints["compute_count"])
            check_type(argname="argument is_enabled", value=is_enabled, expected_type=type_hints["is_enabled"])
            check_type(argname="argument max_idle_time_in_minutes", value=max_idle_time_in_minutes, expected_type=type_hints["max_idle_time_in_minutes"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if compute_count is not None:
            self._values["compute_count"] = compute_count
        if is_enabled is not None:
            self._values["is_enabled"] = is_enabled
        if max_idle_time_in_minutes is not None:
            self._values["max_idle_time_in_minutes"] = max_idle_time_in_minutes
        if name is not None:
            self._values["name"] = name

    @builtins.property
    def compute_count(self) -> typing.Optional[jsii.Number]:
        '''Compute capacity allocated to the database tool.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#compute_count OdbAutonomousDatabase#compute_count}
        '''
        result = self._values.get("compute_count")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def is_enabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether the database tool is enabled.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_enabled OdbAutonomousDatabase#is_enabled}
        '''
        result = self._values.get("is_enabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def max_idle_time_in_minutes(self) -> typing.Optional[jsii.Number]:
        '''Maximum idle time before the database tool is shut down, in minutes.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#max_idle_time_in_minutes OdbAutonomousDatabase#max_idle_time_in_minutes}
        '''
        result = self._values.get("max_idle_time_in_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''Name of the database tool.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#name OdbAutonomousDatabase#name}
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseDbToolsDetails(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseDbToolsDetailsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseDbToolsDetailsList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4958cdc1686ab3750e0d37f1a5827e5af7d0184ae3b35a6852ace56c7bac9136)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseDbToolsDetailsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ae935b1acfc9adb5628d9d05fe8a91c85dfcf3cd3abf50d73c627d54230f43e)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseDbToolsDetailsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseDbToolsDetails"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41ecbf71e087363d51a0f7c7f926e56219d75a9d01d82c28acc4c197bcaf4c06)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseDbToolsDetailsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseDbToolsDetailsOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__86dcab58dc2c18f451b47bf4cd8af7f3a92b23405a31c0743c35e76b381c02f9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetComputeCount")
    def reset_compute_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetComputeCount", []))

    @jsii.member(jsii_name="resetIsEnabled")
    def reset_is_enabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsEnabled", []))

    @jsii.member(jsii_name="resetMaxIdleTimeInMinutes")
    def reset_max_idle_time_in_minutes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxIdleTimeInMinutes", []))

    @jsii.member(jsii_name="resetName")
    def reset_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetName", []))

    @builtins.property
    @jsii.member(jsii_name="computeCountInput")
    def compute_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "computeCountInput"))

    @builtins.property
    @jsii.member(jsii_name="isEnabledInput")
    def is_enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isEnabledInput"))

    @builtins.property
    @jsii.member(jsii_name="maxIdleTimeInMinutesInput")
    def max_idle_time_in_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxIdleTimeInMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="computeCount")
    def compute_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "computeCount"))

    @compute_count.setter
    def compute_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d9e934610d14d5dfde7d6da0ef0bd6fcfb94132f075751bd7c10933b0c7a7a95)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "computeCount", value)

    @builtins.property
    @jsii.member(jsii_name="isEnabled")
    def is_enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isEnabled"))

    @is_enabled.setter
    def is_enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e9bc1b0703dc47f2f567874fc1bc955955e7fc05e89e1d5806de69a3e364636e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isEnabled", value)

    @builtins.property
    @jsii.member(jsii_name="maxIdleTimeInMinutes")
    def max_idle_time_in_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxIdleTimeInMinutes"))

    @max_idle_time_in_minutes.setter
    def max_idle_time_in_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e97c28585a5620778c97bb19850d0f15f3508ed52d6403bd02334252c316d87a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxIdleTimeInMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ce44aa7aad0e322a36bdf24fb6f2c223a862063f79799759a9ea0bb13ba16dd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseDbToolsDetails"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseDbToolsDetails"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseDbToolsDetails"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef437bb8d12538b7bd033e852c32f4182e66b584c9f0353a3a622b896caac4cd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseLongTermBackupSchedule",
    jsii_struct_bases=[],
    name_mapping={
        "is_disabled": "isDisabled",
        "repeat_cadence": "repeatCadence",
        "retention_period_in_days": "retentionPeriodInDays",
        "time_of_backup": "timeOfBackup",
    },
)
class OdbAutonomousDatabaseLongTermBackupSchedule:
    def __init__(
        self,
        *,
        is_disabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        repeat_cadence: typing.Optional[builtins.str] = None,
        retention_period_in_days: typing.Optional[jsii.Number] = None,
        time_of_backup: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param is_disabled: Whether the long-term backup schedule is disabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_disabled OdbAutonomousDatabase#is_disabled}
        :param repeat_cadence: Cadence at which long-term backups are taken. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#repeat_cadence OdbAutonomousDatabase#repeat_cadence}
        :param retention_period_in_days: Retention period for long-term backups, in days. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#retention_period_in_days OdbAutonomousDatabase#retention_period_in_days}
        :param time_of_backup: Date and time at which the long-term backup is taken. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_backup OdbAutonomousDatabase#time_of_backup}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__72df316368482a21e03227eb9218b3aa7a860632fb1bc046243fcf2c296ddc87)
            check_type(argname="argument is_disabled", value=is_disabled, expected_type=type_hints["is_disabled"])
            check_type(argname="argument repeat_cadence", value=repeat_cadence, expected_type=type_hints["repeat_cadence"])
            check_type(argname="argument retention_period_in_days", value=retention_period_in_days, expected_type=type_hints["retention_period_in_days"])
            check_type(argname="argument time_of_backup", value=time_of_backup, expected_type=type_hints["time_of_backup"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if is_disabled is not None:
            self._values["is_disabled"] = is_disabled
        if repeat_cadence is not None:
            self._values["repeat_cadence"] = repeat_cadence
        if retention_period_in_days is not None:
            self._values["retention_period_in_days"] = retention_period_in_days
        if time_of_backup is not None:
            self._values["time_of_backup"] = time_of_backup

    @builtins.property
    def is_disabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether the long-term backup schedule is disabled.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_disabled OdbAutonomousDatabase#is_disabled}
        '''
        result = self._values.get("is_disabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def repeat_cadence(self) -> typing.Optional[builtins.str]:
        '''Cadence at which long-term backups are taken.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#repeat_cadence OdbAutonomousDatabase#repeat_cadence}
        '''
        result = self._values.get("repeat_cadence")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def retention_period_in_days(self) -> typing.Optional[jsii.Number]:
        '''Retention period for long-term backups, in days.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#retention_period_in_days OdbAutonomousDatabase#retention_period_in_days}
        '''
        result = self._values.get("retention_period_in_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def time_of_backup(self) -> typing.Optional[builtins.str]:
        '''Date and time at which the long-term backup is taken.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_backup OdbAutonomousDatabase#time_of_backup}
        '''
        result = self._values.get("time_of_backup")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseLongTermBackupSchedule(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseLongTermBackupScheduleList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseLongTermBackupScheduleList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4bd9370025211817b9a146de9fae9c5b1808a0e104de0547063d960bef5c916e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseLongTermBackupScheduleOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b16075062f106f55ebda2d8714b1968d5dd951681b477763deb8468a98c32d54)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseLongTermBackupScheduleOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseLongTermBackupSchedule"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__528819581acaa201ac5232e7cb70fe06e255ae2e2950d13186de64742f9c9f37)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseLongTermBackupScheduleOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseLongTermBackupScheduleOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a00104301854537e5cc49c6b099873e4de3a0672f44f33455a47933622bdce6e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIsDisabled")
    def reset_is_disabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsDisabled", []))

    @jsii.member(jsii_name="resetRepeatCadence")
    def reset_repeat_cadence(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRepeatCadence", []))

    @jsii.member(jsii_name="resetRetentionPeriodInDays")
    def reset_retention_period_in_days(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRetentionPeriodInDays", []))

    @jsii.member(jsii_name="resetTimeOfBackup")
    def reset_time_of_backup(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeOfBackup", []))

    @builtins.property
    @jsii.member(jsii_name="isDisabledInput")
    def is_disabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isDisabledInput"))

    @builtins.property
    @jsii.member(jsii_name="repeatCadenceInput")
    def repeat_cadence_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "repeatCadenceInput"))

    @builtins.property
    @jsii.member(jsii_name="retentionPeriodInDaysInput")
    def retention_period_in_days_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "retentionPeriodInDaysInput"))

    @builtins.property
    @jsii.member(jsii_name="timeOfBackupInput")
    def time_of_backup_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "timeOfBackupInput"))

    @builtins.property
    @jsii.member(jsii_name="isDisabled")
    def is_disabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isDisabled"))

    @is_disabled.setter
    def is_disabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5acb3dbf00704591d0cbcefd607c73ea5e9e89a06c8d1c1d31d98e25033fb3cc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isDisabled", value)

    @builtins.property
    @jsii.member(jsii_name="repeatCadence")
    def repeat_cadence(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "repeatCadence"))

    @repeat_cadence.setter
    def repeat_cadence(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4a23362721dc4232e92fe0380794cf5f0bb070945941b31393626cad2be98f65)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "repeatCadence", value)

    @builtins.property
    @jsii.member(jsii_name="retentionPeriodInDays")
    def retention_period_in_days(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "retentionPeriodInDays"))

    @retention_period_in_days.setter
    def retention_period_in_days(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bd52b558dcf1041838cc87f625dc56c6c5b1d60164538a190e13b7a3ca4f62e5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "retentionPeriodInDays", value)

    @builtins.property
    @jsii.member(jsii_name="timeOfBackup")
    def time_of_backup(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "timeOfBackup"))

    @time_of_backup.setter
    def time_of_backup(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b9f214f84d5600714af5571e656bf4bf9761fad441faf3ef8bef33ea5d7ab4c8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "timeOfBackup", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseLongTermBackupSchedule"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseLongTermBackupSchedule"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseLongTermBackupSchedule"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__96982a114b905620f4a9377ea8ac533cb8cf876ddc43b62ae7b0bb9c736f8c82)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseResourcePoolSummary",
    jsii_struct_bases=[],
    name_mapping={
        "is_disabled": "isDisabled",
        "pool_size": "poolSize",
        "pool_storage_size_in_tbs": "poolStorageSizeInTbs",
    },
)
class OdbAutonomousDatabaseResourcePoolSummary:
    def __init__(
        self,
        *,
        is_disabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        pool_size: typing.Optional[jsii.Number] = None,
        pool_storage_size_in_tbs: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param is_disabled: Whether the resource pool is disabled. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_disabled OdbAutonomousDatabase#is_disabled}
        :param pool_size: Number of Autonomous Databases the resource pool can contain. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#pool_size OdbAutonomousDatabase#pool_size}
        :param pool_storage_size_in_tbs: Total storage size of the resource pool, in TB. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#pool_storage_size_in_tbs OdbAutonomousDatabase#pool_storage_size_in_tbs}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__49a6934be058cf6193b7bd7e47de81dc1ae30a16d59f676ee4ca57a7744b3727)
            check_type(argname="argument is_disabled", value=is_disabled, expected_type=type_hints["is_disabled"])
            check_type(argname="argument pool_size", value=pool_size, expected_type=type_hints["pool_size"])
            check_type(argname="argument pool_storage_size_in_tbs", value=pool_storage_size_in_tbs, expected_type=type_hints["pool_storage_size_in_tbs"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if is_disabled is not None:
            self._values["is_disabled"] = is_disabled
        if pool_size is not None:
            self._values["pool_size"] = pool_size
        if pool_storage_size_in_tbs is not None:
            self._values["pool_storage_size_in_tbs"] = pool_storage_size_in_tbs

    @builtins.property
    def is_disabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether the resource pool is disabled.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_disabled OdbAutonomousDatabase#is_disabled}
        '''
        result = self._values.get("is_disabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def pool_size(self) -> typing.Optional[jsii.Number]:
        '''Number of Autonomous Databases the resource pool can contain.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#pool_size OdbAutonomousDatabase#pool_size}
        '''
        result = self._values.get("pool_size")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def pool_storage_size_in_tbs(self) -> typing.Optional[jsii.Number]:
        '''Total storage size of the resource pool, in TB.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#pool_storage_size_in_tbs OdbAutonomousDatabase#pool_storage_size_in_tbs}
        '''
        result = self._values.get("pool_storage_size_in_tbs")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseResourcePoolSummary(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseResourcePoolSummaryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseResourcePoolSummaryList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f924b562786e54f8e4634383cd6f95a34b3a70d682c5f8cf3d70d7db12493f4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseResourcePoolSummaryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30d3deae17055e43dd81edeab81d20a655d4c18436aadeb0122208bd053431f2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseResourcePoolSummaryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseResourcePoolSummary"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aea498bf27cc20612a0bb60b0d3eb857aa616fbf52db8863bf8b0424001060a2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseResourcePoolSummaryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseResourcePoolSummaryOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0fae2aad1a83ae9e10ad7292372a06b3a8dea1966c9dbad6b1627c2ac0b5f4e1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIsDisabled")
    def reset_is_disabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsDisabled", []))

    @jsii.member(jsii_name="resetPoolSize")
    def reset_pool_size(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPoolSize", []))

    @jsii.member(jsii_name="resetPoolStorageSizeInTbs")
    def reset_pool_storage_size_in_tbs(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPoolStorageSizeInTbs", []))

    @builtins.property
    @jsii.member(jsii_name="availableComputeCapacity")
    def available_compute_capacity(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "availableComputeCapacity"))

    @builtins.property
    @jsii.member(jsii_name="availableStorageCapacityInTbs")
    def available_storage_capacity_in_tbs(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "availableStorageCapacityInTbs"))

    @builtins.property
    @jsii.member(jsii_name="totalComputeCapacity")
    def total_compute_capacity(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "totalComputeCapacity"))

    @builtins.property
    @jsii.member(jsii_name="isDisabledInput")
    def is_disabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isDisabledInput"))

    @builtins.property
    @jsii.member(jsii_name="poolSizeInput")
    def pool_size_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "poolSizeInput"))

    @builtins.property
    @jsii.member(jsii_name="poolStorageSizeInTbsInput")
    def pool_storage_size_in_tbs_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "poolStorageSizeInTbsInput"))

    @builtins.property
    @jsii.member(jsii_name="isDisabled")
    def is_disabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isDisabled"))

    @is_disabled.setter
    def is_disabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ac6b8346f861a777df3fec9150519f21afc4a6d817624d59f097d5fcbaec85a1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isDisabled", value)

    @builtins.property
    @jsii.member(jsii_name="poolSize")
    def pool_size(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "poolSize"))

    @pool_size.setter
    def pool_size(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe0e510e9ad84efe2aff387b517d054e171ee84c3e8b52f878e1c93b56b77132)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "poolSize", value)

    @builtins.property
    @jsii.member(jsii_name="poolStorageSizeInTbs")
    def pool_storage_size_in_tbs(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "poolStorageSizeInTbs"))

    @pool_storage_size_in_tbs.setter
    def pool_storage_size_in_tbs(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d224e2e4415c52466c322a301ab265559a2cb9c7a923586b44c003e17c988fe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "poolStorageSizeInTbs", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseResourcePoolSummary"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseResourcePoolSummary"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseResourcePoolSummary"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c9f05ee1336ae336f77d2af26ca584fcfe40615a39b18802687100ff1073f7b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseScheduledOperations",
    jsii_struct_bases=[],
    name_mapping={
        "day_of_week": "dayOfWeek",
        "scheduled_start_time": "scheduledStartTime",
        "scheduled_stop_time": "scheduledStopTime",
    },
)
class OdbAutonomousDatabaseScheduledOperations:
    def __init__(
        self,
        *,
        day_of_week: builtins.str,
        scheduled_start_time: typing.Optional[builtins.str] = None,
        scheduled_stop_time: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param day_of_week: Day of the week. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#day_of_week OdbAutonomousDatabase#day_of_week}
        :param scheduled_start_time: Scheduled start time in UTC. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_start_time OdbAutonomousDatabase#scheduled_start_time}
        :param scheduled_stop_time: Scheduled stop time in UTC. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_stop_time OdbAutonomousDatabase#scheduled_stop_time}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8fe0617488e9670a2ef465d44282733b07700a8ee59fe9f1d5c504e36e33ff1b)
            check_type(argname="argument day_of_week", value=day_of_week, expected_type=type_hints["day_of_week"])
            check_type(argname="argument scheduled_start_time", value=scheduled_start_time, expected_type=type_hints["scheduled_start_time"])
            check_type(argname="argument scheduled_stop_time", value=scheduled_stop_time, expected_type=type_hints["scheduled_stop_time"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "day_of_week": day_of_week,
        }
        if scheduled_start_time is not None:
            self._values["scheduled_start_time"] = scheduled_start_time
        if scheduled_stop_time is not None:
            self._values["scheduled_stop_time"] = scheduled_stop_time

    @builtins.property
    def day_of_week(self) -> builtins.str:
        '''Day of the week.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#day_of_week OdbAutonomousDatabase#day_of_week}
        '''
        result = self._values.get("day_of_week")
        assert result is not None, "Required property 'day_of_week' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def scheduled_start_time(self) -> typing.Optional[builtins.str]:
        '''Scheduled start time in UTC.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_start_time OdbAutonomousDatabase#scheduled_start_time}
        '''
        result = self._values.get("scheduled_start_time")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def scheduled_stop_time(self) -> typing.Optional[builtins.str]:
        '''Scheduled stop time in UTC.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#scheduled_stop_time OdbAutonomousDatabase#scheduled_stop_time}
        '''
        result = self._values.get("scheduled_stop_time")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseScheduledOperations(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseScheduledOperationsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseScheduledOperationsList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1fd97b6027feb93c1d74ddcba6fc0ccf9af1de6f2a0f58e3edda1ab32f2bd0d3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseScheduledOperationsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ec96a968567293250e89d9b46d73a36312f65c238d17bcf25c5855c7239307c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseScheduledOperationsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseScheduledOperations"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1dd95c69be2822f0a2d83178bbb74bde9de5be369f9e1a90d1228a1d639a1360)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseScheduledOperationsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseScheduledOperationsOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__274f8f62511872ac88fcfdfc984d9ee6e19cb5e364a33cbe760eaa91def4144d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetScheduledStartTime")
    def reset_scheduled_start_time(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetScheduledStartTime", []))

    @jsii.member(jsii_name="resetScheduledStopTime")
    def reset_scheduled_stop_time(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetScheduledStopTime", []))

    @builtins.property
    @jsii.member(jsii_name="dayOfWeekInput")
    def day_of_week_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "dayOfWeekInput"))

    @builtins.property
    @jsii.member(jsii_name="scheduledStartTimeInput")
    def scheduled_start_time_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "scheduledStartTimeInput"))

    @builtins.property
    @jsii.member(jsii_name="scheduledStopTimeInput")
    def scheduled_stop_time_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "scheduledStopTimeInput"))

    @builtins.property
    @jsii.member(jsii_name="dayOfWeek")
    def day_of_week(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "dayOfWeek"))

    @day_of_week.setter
    def day_of_week(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__42b8f0ae465ba59fe65fdb3e9ef7c1901eb8dcf5d7090189ce0604f5b82f756d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dayOfWeek", value)

    @builtins.property
    @jsii.member(jsii_name="scheduledStartTime")
    def scheduled_start_time(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "scheduledStartTime"))

    @scheduled_start_time.setter
    def scheduled_start_time(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a8224f52e63a3ea74d016d0e4460ec863692405e7716d72dff27ab0da4a2d14)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "scheduledStartTime", value)

    @builtins.property
    @jsii.member(jsii_name="scheduledStopTime")
    def scheduled_stop_time(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "scheduledStopTime"))

    @scheduled_stop_time.setter
    def scheduled_stop_time(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fc93f487932546bcf482499a565449d9929d8848cb492b432e6b3ba667a54b1c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "scheduledStopTime", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseScheduledOperations"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseScheduledOperations"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseScheduledOperations"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f6a6d8c0bbfb90bffdaf06692b71f3c0fe21f76b0df277ba7136fc5db85f33ce)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "clone_to_refreshable": "cloneToRefreshable",
        "cross_region_data_guard": "crossRegionDataGuard",
        "cross_region_disaster_recovery": "crossRegionDisasterRecovery",
        "database_clone": "databaseClone",
        "point_in_time_restore": "pointInTimeRestore",
        "restore_from_backup": "restoreFromBackup",
    },
)
class OdbAutonomousDatabaseSourceConfiguration:
    def __init__(
        self,
        *,
        clone_to_refreshable: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable", typing.Dict[builtins.str, typing.Any]]]]] = None,
        cross_region_data_guard: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard", typing.Dict[builtins.str, typing.Any]]]]] = None,
        cross_region_disaster_recovery: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery", typing.Dict[builtins.str, typing.Any]]]]] = None,
        database_clone: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationDatabaseClone", typing.Dict[builtins.str, typing.Any]]]]] = None,
        point_in_time_restore: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore", typing.Dict[builtins.str, typing.Any]]]]] = None,
        restore_from_backup: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param clone_to_refreshable: clone_to_refreshable block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_to_refreshable OdbAutonomousDatabase#clone_to_refreshable}
        :param cross_region_data_guard: cross_region_data_guard block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cross_region_data_guard OdbAutonomousDatabase#cross_region_data_guard}
        :param cross_region_disaster_recovery: cross_region_disaster_recovery block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cross_region_disaster_recovery OdbAutonomousDatabase#cross_region_disaster_recovery}
        :param database_clone: database_clone block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#database_clone OdbAutonomousDatabase#database_clone}
        :param point_in_time_restore: point_in_time_restore block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#point_in_time_restore OdbAutonomousDatabase#point_in_time_restore}
        :param restore_from_backup: restore_from_backup block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#restore_from_backup OdbAutonomousDatabase#restore_from_backup}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5ba9d18618bb24fca4a69f04a56edcfe8b53f2b3a10adeb9bfd0c65349b04191)
            check_type(argname="argument clone_to_refreshable", value=clone_to_refreshable, expected_type=type_hints["clone_to_refreshable"])
            check_type(argname="argument cross_region_data_guard", value=cross_region_data_guard, expected_type=type_hints["cross_region_data_guard"])
            check_type(argname="argument cross_region_disaster_recovery", value=cross_region_disaster_recovery, expected_type=type_hints["cross_region_disaster_recovery"])
            check_type(argname="argument database_clone", value=database_clone, expected_type=type_hints["database_clone"])
            check_type(argname="argument point_in_time_restore", value=point_in_time_restore, expected_type=type_hints["point_in_time_restore"])
            check_type(argname="argument restore_from_backup", value=restore_from_backup, expected_type=type_hints["restore_from_backup"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if clone_to_refreshable is not None:
            self._values["clone_to_refreshable"] = clone_to_refreshable
        if cross_region_data_guard is not None:
            self._values["cross_region_data_guard"] = cross_region_data_guard
        if cross_region_disaster_recovery is not None:
            self._values["cross_region_disaster_recovery"] = cross_region_disaster_recovery
        if database_clone is not None:
            self._values["database_clone"] = database_clone
        if point_in_time_restore is not None:
            self._values["point_in_time_restore"] = point_in_time_restore
        if restore_from_backup is not None:
            self._values["restore_from_backup"] = restore_from_backup

    @builtins.property
    def clone_to_refreshable(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]]:
        '''clone_to_refreshable block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_to_refreshable OdbAutonomousDatabase#clone_to_refreshable}
        '''
        result = self._values.get("clone_to_refreshable")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]], result)

    @builtins.property
    def cross_region_data_guard(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]]:
        '''cross_region_data_guard block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cross_region_data_guard OdbAutonomousDatabase#cross_region_data_guard}
        '''
        result = self._values.get("cross_region_data_guard")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]], result)

    @builtins.property
    def cross_region_disaster_recovery(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]]:
        '''cross_region_disaster_recovery block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#cross_region_disaster_recovery OdbAutonomousDatabase#cross_region_disaster_recovery}
        '''
        result = self._values.get("cross_region_disaster_recovery")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]], result)

    @builtins.property
    def database_clone(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]]:
        '''database_clone block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#database_clone OdbAutonomousDatabase#database_clone}
        '''
        result = self._values.get("database_clone")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]], result)

    @builtins.property
    def point_in_time_restore(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]]:
        '''point_in_time_restore block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#point_in_time_restore OdbAutonomousDatabase#point_in_time_restore}
        '''
        result = self._values.get("point_in_time_restore")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]], result)

    @builtins.property
    def restore_from_backup(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]]:
        '''restore_from_backup block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#restore_from_backup OdbAutonomousDatabase#restore_from_backup}
        '''
        result = self._values.get("restore_from_backup")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable",
    jsii_struct_bases=[],
    name_mapping={
        "source_autonomous_database_id": "sourceAutonomousDatabaseId",
        "auto_refresh_frequency_in_seconds": "autoRefreshFrequencyInSeconds",
        "auto_refresh_point_lag_in_seconds": "autoRefreshPointLagInSeconds",
        "clone_type": "cloneType",
        "open_mode": "openMode",
        "refreshable_mode": "refreshableMode",
        "time_of_auto_refresh_start": "timeOfAutoRefreshStart",
    },
)
class OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable:
    def __init__(
        self,
        *,
        source_autonomous_database_id: builtins.str,
        auto_refresh_frequency_in_seconds: typing.Optional[jsii.Number] = None,
        auto_refresh_point_lag_in_seconds: typing.Optional[jsii.Number] = None,
        clone_type: typing.Optional[builtins.str] = None,
        open_mode: typing.Optional[builtins.str] = None,
        refreshable_mode: typing.Optional[builtins.str] = None,
        time_of_auto_refresh_start: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param source_autonomous_database_id: ID of the source Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_id OdbAutonomousDatabase#source_autonomous_database_id}
        :param auto_refresh_frequency_in_seconds: Frequency at which the refreshable clone is automatically refreshed, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_frequency_in_seconds OdbAutonomousDatabase#auto_refresh_frequency_in_seconds}
        :param auto_refresh_point_lag_in_seconds: Time lag between the refreshable clone and its source, in seconds. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_point_lag_in_seconds OdbAutonomousDatabase#auto_refresh_point_lag_in_seconds}
        :param clone_type: Type of clone to create. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        :param open_mode: Open mode of the refreshable clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#open_mode OdbAutonomousDatabase#open_mode}
        :param refreshable_mode: Refresh mode of the clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#refreshable_mode OdbAutonomousDatabase#refreshable_mode}
        :param time_of_auto_refresh_start: Date and time when automatic refresh starts. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_auto_refresh_start OdbAutonomousDatabase#time_of_auto_refresh_start}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce1339fc2d1082a548d380c98fa00a20f0af111e02dd6ded41b44bae27e42a7a)
            check_type(argname="argument source_autonomous_database_id", value=source_autonomous_database_id, expected_type=type_hints["source_autonomous_database_id"])
            check_type(argname="argument auto_refresh_frequency_in_seconds", value=auto_refresh_frequency_in_seconds, expected_type=type_hints["auto_refresh_frequency_in_seconds"])
            check_type(argname="argument auto_refresh_point_lag_in_seconds", value=auto_refresh_point_lag_in_seconds, expected_type=type_hints["auto_refresh_point_lag_in_seconds"])
            check_type(argname="argument clone_type", value=clone_type, expected_type=type_hints["clone_type"])
            check_type(argname="argument open_mode", value=open_mode, expected_type=type_hints["open_mode"])
            check_type(argname="argument refreshable_mode", value=refreshable_mode, expected_type=type_hints["refreshable_mode"])
            check_type(argname="argument time_of_auto_refresh_start", value=time_of_auto_refresh_start, expected_type=type_hints["time_of_auto_refresh_start"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "source_autonomous_database_id": source_autonomous_database_id,
        }
        if auto_refresh_frequency_in_seconds is not None:
            self._values["auto_refresh_frequency_in_seconds"] = auto_refresh_frequency_in_seconds
        if auto_refresh_point_lag_in_seconds is not None:
            self._values["auto_refresh_point_lag_in_seconds"] = auto_refresh_point_lag_in_seconds
        if clone_type is not None:
            self._values["clone_type"] = clone_type
        if open_mode is not None:
            self._values["open_mode"] = open_mode
        if refreshable_mode is not None:
            self._values["refreshable_mode"] = refreshable_mode
        if time_of_auto_refresh_start is not None:
            self._values["time_of_auto_refresh_start"] = time_of_auto_refresh_start

    @builtins.property
    def source_autonomous_database_id(self) -> builtins.str:
        '''ID of the source Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_id OdbAutonomousDatabase#source_autonomous_database_id}
        '''
        result = self._values.get("source_autonomous_database_id")
        assert result is not None, "Required property 'source_autonomous_database_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def auto_refresh_frequency_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Frequency at which the refreshable clone is automatically refreshed, in seconds.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_frequency_in_seconds OdbAutonomousDatabase#auto_refresh_frequency_in_seconds}
        '''
        result = self._values.get("auto_refresh_frequency_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def auto_refresh_point_lag_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Time lag between the refreshable clone and its source, in seconds.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#auto_refresh_point_lag_in_seconds OdbAutonomousDatabase#auto_refresh_point_lag_in_seconds}
        '''
        result = self._values.get("auto_refresh_point_lag_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def clone_type(self) -> typing.Optional[builtins.str]:
        '''Type of clone to create.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        '''
        result = self._values.get("clone_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def open_mode(self) -> typing.Optional[builtins.str]:
        '''Open mode of the refreshable clone.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#open_mode OdbAutonomousDatabase#open_mode}
        '''
        result = self._values.get("open_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def refreshable_mode(self) -> typing.Optional[builtins.str]:
        '''Refresh mode of the clone.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#refreshable_mode OdbAutonomousDatabase#refreshable_mode}
        '''
        result = self._values.get("refreshable_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def time_of_auto_refresh_start(self) -> typing.Optional[builtins.str]:
        '''Date and time when automatic refresh starts.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#time_of_auto_refresh_start OdbAutonomousDatabase#time_of_auto_refresh_start}
        '''
        result = self._values.get("time_of_auto_refresh_start")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1e2f7066edcbd2b0fb06a561337e142358ea045db40015874db4150cb896a778)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__769af4d8a2213e8be7fd4399a633a99d1e0c022dff72e2770c44d523dfd1e39a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f7b1766e615d12ce28ab06850c3a26b6580bf79f1d8d26cbd44fa99433a10e5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__295507b061cc2818779dd1c6b6729b7cc76f965da1c94ff7ae956760c4515b92)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetAutoRefreshFrequencyInSeconds")
    def reset_auto_refresh_frequency_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutoRefreshFrequencyInSeconds", []))

    @jsii.member(jsii_name="resetAutoRefreshPointLagInSeconds")
    def reset_auto_refresh_point_lag_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutoRefreshPointLagInSeconds", []))

    @jsii.member(jsii_name="resetCloneType")
    def reset_clone_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCloneType", []))

    @jsii.member(jsii_name="resetOpenMode")
    def reset_open_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOpenMode", []))

    @jsii.member(jsii_name="resetRefreshableMode")
    def reset_refreshable_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRefreshableMode", []))

    @jsii.member(jsii_name="resetTimeOfAutoRefreshStart")
    def reset_time_of_auto_refresh_start(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeOfAutoRefreshStart", []))

    @builtins.property
    @jsii.member(jsii_name="autoRefreshFrequencyInSecondsInput")
    def auto_refresh_frequency_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "autoRefreshFrequencyInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="autoRefreshPointLagInSecondsInput")
    def auto_refresh_point_lag_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "autoRefreshPointLagInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="cloneTypeInput")
    def clone_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "cloneTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="openModeInput")
    def open_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "openModeInput"))

    @builtins.property
    @jsii.member(jsii_name="refreshableModeInput")
    def refreshable_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "refreshableModeInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseIdInput")
    def source_autonomous_database_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceAutonomousDatabaseIdInput"))

    @builtins.property
    @jsii.member(jsii_name="timeOfAutoRefreshStartInput")
    def time_of_auto_refresh_start_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "timeOfAutoRefreshStartInput"))

    @builtins.property
    @jsii.member(jsii_name="autoRefreshFrequencyInSeconds")
    def auto_refresh_frequency_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "autoRefreshFrequencyInSeconds"))

    @auto_refresh_frequency_in_seconds.setter
    def auto_refresh_frequency_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7d9907db4fbadebc3626298944e059d6fe2d82bd7f5814c39b8d3b724a35470d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "autoRefreshFrequencyInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="autoRefreshPointLagInSeconds")
    def auto_refresh_point_lag_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "autoRefreshPointLagInSeconds"))

    @auto_refresh_point_lag_in_seconds.setter
    def auto_refresh_point_lag_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e09c9aac2f2c6335ccaab3139dd80c3df6adffcc09f7a96b2be6dfd9dd0908b4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "autoRefreshPointLagInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="cloneType")
    def clone_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "cloneType"))

    @clone_type.setter
    def clone_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__81962d27210e3a1779c2513bf5623ade2b3ac366ffd3ed8db1287dee741152ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cloneType", value)

    @builtins.property
    @jsii.member(jsii_name="openMode")
    def open_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "openMode"))

    @open_mode.setter
    def open_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ccdf6d4a74b200401473802710ddb8bb4c99f6d7157da5879541ddf0fb143e04)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "openMode", value)

    @builtins.property
    @jsii.member(jsii_name="refreshableMode")
    def refreshable_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "refreshableMode"))

    @refreshable_mode.setter
    def refreshable_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__240c066249e825335c84e43a9cec25fe65911bacfd5ad91cbbd3414df2c6ca5a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "refreshableMode", value)

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseId")
    def source_autonomous_database_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceAutonomousDatabaseId"))

    @source_autonomous_database_id.setter
    def source_autonomous_database_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f6218bd678f2efcdb66b359e588db86e23c93f7643374ec042397ad606f531e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceAutonomousDatabaseId", value)

    @builtins.property
    @jsii.member(jsii_name="timeOfAutoRefreshStart")
    def time_of_auto_refresh_start(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "timeOfAutoRefreshStart"))

    @time_of_auto_refresh_start.setter
    def time_of_auto_refresh_start(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4782c2ba17eb057e0e083ad954f565b3a5f963021e889508491c0c268499b7b5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "timeOfAutoRefreshStart", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7e54da3573f4566d8429ffd3efa1f122703ef34be2e96ccf5e1886c5ab5df557)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard",
    jsii_struct_bases=[],
    name_mapping={"source_autonomous_database_arn": "sourceAutonomousDatabaseArn"},
)
class OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard:
    def __init__(self, *, source_autonomous_database_arn: builtins.str) -> None:
        '''
        :param source_autonomous_database_arn: ARN of the source Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_arn OdbAutonomousDatabase#source_autonomous_database_arn}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b69088b7801b0a3c69ce2505da76139da288f84bfd97b492d8a1e9fb111b289)
            check_type(argname="argument source_autonomous_database_arn", value=source_autonomous_database_arn, expected_type=type_hints["source_autonomous_database_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "source_autonomous_database_arn": source_autonomous_database_arn,
        }

    @builtins.property
    def source_autonomous_database_arn(self) -> builtins.str:
        '''ARN of the source Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_arn OdbAutonomousDatabase#source_autonomous_database_arn}
        '''
        result = self._values.get("source_autonomous_database_arn")
        assert result is not None, "Required property 'source_autonomous_database_arn' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7b01d7cb81cd73375f8aae19cb7a8ff9508484fef1466e87b489cd163c97bf8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__962f9b94c224762673141efa76ea217fbfc4a3b9385a05c91aca4cf488f50d63)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8bf1d724506169e41f1ecb9c5e37d80ae61f63a78cc92e52ccafae71d1c6747c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c7f2f0919c8ab2077af9cb0daabf2391ae6811be10eae64bac1c59afa2502146)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseArnInput")
    def source_autonomous_database_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceAutonomousDatabaseArnInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseArn")
    def source_autonomous_database_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceAutonomousDatabaseArn"))

    @source_autonomous_database_arn.setter
    def source_autonomous_database_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__10a2ac1100fc69b7ea5714cf2d71265b8426115c4046026a173db990f8312d93)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceAutonomousDatabaseArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b1b75e56e1f3710df4721e79be35121a0b884de37f111222bfdcbf15940693d8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery",
    jsii_struct_bases=[],
    name_mapping={
        "remote_disaster_recovery_type": "remoteDisasterRecoveryType",
        "source_autonomous_database_arn": "sourceAutonomousDatabaseArn",
        "is_replicate_automatic_backups": "isReplicateAutomaticBackups",
    },
)
class OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery:
    def __init__(
        self,
        *,
        remote_disaster_recovery_type: builtins.str,
        source_autonomous_database_arn: builtins.str,
        is_replicate_automatic_backups: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param remote_disaster_recovery_type: Type of remote disaster recovery. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#remote_disaster_recovery_type OdbAutonomousDatabase#remote_disaster_recovery_type}
        :param source_autonomous_database_arn: ARN of the source Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_arn OdbAutonomousDatabase#source_autonomous_database_arn}
        :param is_replicate_automatic_backups: Whether automatic backups are replicated to the disaster recovery database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_replicate_automatic_backups OdbAutonomousDatabase#is_replicate_automatic_backups}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0bda6156394f3aea54d6ff34ea1e0761116849433c66aa0bc949f97ddff7b3d5)
            check_type(argname="argument remote_disaster_recovery_type", value=remote_disaster_recovery_type, expected_type=type_hints["remote_disaster_recovery_type"])
            check_type(argname="argument source_autonomous_database_arn", value=source_autonomous_database_arn, expected_type=type_hints["source_autonomous_database_arn"])
            check_type(argname="argument is_replicate_automatic_backups", value=is_replicate_automatic_backups, expected_type=type_hints["is_replicate_automatic_backups"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "remote_disaster_recovery_type": remote_disaster_recovery_type,
            "source_autonomous_database_arn": source_autonomous_database_arn,
        }
        if is_replicate_automatic_backups is not None:
            self._values["is_replicate_automatic_backups"] = is_replicate_automatic_backups

    @builtins.property
    def remote_disaster_recovery_type(self) -> builtins.str:
        '''Type of remote disaster recovery.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#remote_disaster_recovery_type OdbAutonomousDatabase#remote_disaster_recovery_type}
        '''
        result = self._values.get("remote_disaster_recovery_type")
        assert result is not None, "Required property 'remote_disaster_recovery_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def source_autonomous_database_arn(self) -> builtins.str:
        '''ARN of the source Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_arn OdbAutonomousDatabase#source_autonomous_database_arn}
        '''
        result = self._values.get("source_autonomous_database_arn")
        assert result is not None, "Required property 'source_autonomous_database_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def is_replicate_automatic_backups(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether automatic backups are replicated to the disaster recovery database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#is_replicate_automatic_backups OdbAutonomousDatabase#is_replicate_automatic_backups}
        '''
        result = self._values.get("is_replicate_automatic_backups")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a669f7b5c49e1f2a7e6f878830cae47173ae52339f21726660c42a490e0f8095)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6cd0c013f959bc3c4bc4f4cf71ea584c65ad7c1954a363063beab372aa9da30e)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eb1674f60bc7a81e7ef1c1b6a30eea146dd3f32010699b3d4fe4bc45c5adcdba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__88d5bf99ebaa8b0af770dbea5080797cd48d0bd8535b8cc0e749585fc97a349d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIsReplicateAutomaticBackups")
    def reset_is_replicate_automatic_backups(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsReplicateAutomaticBackups", []))

    @builtins.property
    @jsii.member(jsii_name="isReplicateAutomaticBackupsInput")
    def is_replicate_automatic_backups_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "isReplicateAutomaticBackupsInput"))

    @builtins.property
    @jsii.member(jsii_name="remoteDisasterRecoveryTypeInput")
    def remote_disaster_recovery_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "remoteDisasterRecoveryTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseArnInput")
    def source_autonomous_database_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceAutonomousDatabaseArnInput"))

    @builtins.property
    @jsii.member(jsii_name="isReplicateAutomaticBackups")
    def is_replicate_automatic_backups(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "isReplicateAutomaticBackups"))

    @is_replicate_automatic_backups.setter
    def is_replicate_automatic_backups(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__98e8ef360e29f16ddc8f6bc3cab5e0fcf2d752945143c2f7266c4bd454ea89db)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "isReplicateAutomaticBackups", value)

    @builtins.property
    @jsii.member(jsii_name="remoteDisasterRecoveryType")
    def remote_disaster_recovery_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "remoteDisasterRecoveryType"))

    @remote_disaster_recovery_type.setter
    def remote_disaster_recovery_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5a41157ae0bf7edc19639191607b301886524f8f5c7a285371b52f1cfe68c433)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "remoteDisasterRecoveryType", value)

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseArn")
    def source_autonomous_database_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceAutonomousDatabaseArn"))

    @source_autonomous_database_arn.setter
    def source_autonomous_database_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__86078162deef63217d327f0825363097487996d0d8dcfb7ff736256b45a5f711)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceAutonomousDatabaseArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3dee8199509a9971fe1cdc16a7ccc5950b61d6c563c2cd32050a0891f22c6ee5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationDatabaseClone",
    jsii_struct_bases=[],
    name_mapping={
        "clone_type": "cloneType",
        "source_autonomous_database_id": "sourceAutonomousDatabaseId",
    },
)
class OdbAutonomousDatabaseSourceConfigurationDatabaseClone:
    def __init__(
        self,
        *,
        clone_type: builtins.str,
        source_autonomous_database_id: builtins.str,
    ) -> None:
        '''
        :param clone_type: Type of clone to create. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        :param source_autonomous_database_id: ID of the source Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_id OdbAutonomousDatabase#source_autonomous_database_id}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__694f56a797b9507b72adb44f1cd1e2cc4ad6575f926b96a11f11796a99e1e4a9)
            check_type(argname="argument clone_type", value=clone_type, expected_type=type_hints["clone_type"])
            check_type(argname="argument source_autonomous_database_id", value=source_autonomous_database_id, expected_type=type_hints["source_autonomous_database_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "clone_type": clone_type,
            "source_autonomous_database_id": source_autonomous_database_id,
        }

    @builtins.property
    def clone_type(self) -> builtins.str:
        '''Type of clone to create.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        '''
        result = self._values.get("clone_type")
        assert result is not None, "Required property 'clone_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def source_autonomous_database_id(self) -> builtins.str:
        '''ID of the source Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_id OdbAutonomousDatabase#source_autonomous_database_id}
        '''
        result = self._values.get("source_autonomous_database_id")
        assert result is not None, "Required property 'source_autonomous_database_id' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfigurationDatabaseClone(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseSourceConfigurationDatabaseCloneList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationDatabaseCloneList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__437a2292e23411b50bf3e77ce3aa0a89008eb3ecf9b48c379c27304a7e79b19c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationDatabaseCloneOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b1cfc536f700a9f71dd69fd897300ebfd188553be08cfe7897602997368355c9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationDatabaseCloneOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__07d038b7c9a756dbf74e6bbead8d1ca1e43831a40e1ba8890318e02366996f54)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationDatabaseCloneOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationDatabaseCloneOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d0f962a93935517730b66eb23c607ef23b661814c2aca3ed5a771a4b26b6d248)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="cloneTypeInput")
    def clone_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "cloneTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseIdInput")
    def source_autonomous_database_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceAutonomousDatabaseIdInput"))

    @builtins.property
    @jsii.member(jsii_name="cloneType")
    def clone_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "cloneType"))

    @clone_type.setter
    def clone_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4c3fa6fa6cb4153cf8c150fd65429f65f1d2aea42ce29c8cd273189281b3dc81)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cloneType", value)

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseId")
    def source_autonomous_database_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceAutonomousDatabaseId"))

    @source_autonomous_database_id.setter
    def source_autonomous_database_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ac95cb8cfced142112afb6916fc0805bca9c0172bc16f1d99df06d7e00ad4fab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceAutonomousDatabaseId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b87a72f9682cca4e472fce866501a4f970ef363be20cf773425f08ed7c86826)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__201b9c4d89a1e480e82c27b3203e0bf8071097413c16d4beac66e41fac7ea419)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__14a9e5030b1fa8a58b8ffe980ec2748881cdfc1241015f4fa54d008e67a2b743)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f55cc00c5a1f4d379078403c193287f0fe156ee6367ebf03eb9113c53bbf683)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a3fdf31b31312d1649272416ae0bc9e6e8deb44a363eebf593db540c5295acd6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCloneToRefreshable")
    def put_clone_to_refreshable(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7cf365c780921aae9e31268a58b48770785482a9756bd1a54a3bc9a3fd906ae4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCloneToRefreshable", [value]))

    @jsii.member(jsii_name="putCrossRegionDataGuard")
    def put_cross_region_data_guard(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b4a3f4b29fe8a7a00e4b8800df0902aabeeebf9c78654412843031c555daee40)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCrossRegionDataGuard", [value]))

    @jsii.member(jsii_name="putCrossRegionDisasterRecovery")
    def put_cross_region_disaster_recovery(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cf48261325e83722e685e52ee16dfcf0e1a118b8fd320db2eb17b24c4846b3ae)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCrossRegionDisasterRecovery", [value]))

    @jsii.member(jsii_name="putDatabaseClone")
    def put_database_clone(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationDatabaseClone", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__572ac2df86baf15e1aee741eff39464668445e5af9bc51d3b48678cc551ed2cc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDatabaseClone", [value]))

    @jsii.member(jsii_name="putPointInTimeRestore")
    def put_point_in_time_restore(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3c5b536d0359e141f8068de057b9361c68db04fb0d2a9d00709a3043f9d06545)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPointInTimeRestore", [value]))

    @jsii.member(jsii_name="putRestoreFromBackup")
    def put_restore_from_backup(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8feeeb1a90ff9c45a8f2ee8f87263f7cdf27a62852d6cdf35e7b6a5d75b8e1a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRestoreFromBackup", [value]))

    @jsii.member(jsii_name="resetCloneToRefreshable")
    def reset_clone_to_refreshable(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCloneToRefreshable", []))

    @jsii.member(jsii_name="resetCrossRegionDataGuard")
    def reset_cross_region_data_guard(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCrossRegionDataGuard", []))

    @jsii.member(jsii_name="resetCrossRegionDisasterRecovery")
    def reset_cross_region_disaster_recovery(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCrossRegionDisasterRecovery", []))

    @jsii.member(jsii_name="resetDatabaseClone")
    def reset_database_clone(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDatabaseClone", []))

    @jsii.member(jsii_name="resetPointInTimeRestore")
    def reset_point_in_time_restore(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPointInTimeRestore", []))

    @jsii.member(jsii_name="resetRestoreFromBackup")
    def reset_restore_from_backup(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRestoreFromBackup", []))

    @builtins.property
    @jsii.member(jsii_name="cloneToRefreshable")
    def clone_to_refreshable(
        self,
    ) -> "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableList", jsii.get(self, "cloneToRefreshable"))

    @builtins.property
    @jsii.member(jsii_name="crossRegionDataGuard")
    def cross_region_data_guard(
        self,
    ) -> "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardList", jsii.get(self, "crossRegionDataGuard"))

    @builtins.property
    @jsii.member(jsii_name="crossRegionDisasterRecovery")
    def cross_region_disaster_recovery(
        self,
    ) -> "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryList", jsii.get(self, "crossRegionDisasterRecovery"))

    @builtins.property
    @jsii.member(jsii_name="databaseClone")
    def database_clone(
        self,
    ) -> "OdbAutonomousDatabaseSourceConfigurationDatabaseCloneList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationDatabaseCloneList", jsii.get(self, "databaseClone"))

    @builtins.property
    @jsii.member(jsii_name="pointInTimeRestore")
    def point_in_time_restore(
        self,
    ) -> "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreList", jsii.get(self, "pointInTimeRestore"))

    @builtins.property
    @jsii.member(jsii_name="restoreFromBackup")
    def restore_from_backup(
        self,
    ) -> "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupList":
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupList", jsii.get(self, "restoreFromBackup"))

    @builtins.property
    @jsii.member(jsii_name="cloneToRefreshableInput")
    def clone_to_refreshable_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable"]]], jsii.get(self, "cloneToRefreshableInput"))

    @builtins.property
    @jsii.member(jsii_name="crossRegionDataGuardInput")
    def cross_region_data_guard_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard"]]], jsii.get(self, "crossRegionDataGuardInput"))

    @builtins.property
    @jsii.member(jsii_name="crossRegionDisasterRecoveryInput")
    def cross_region_disaster_recovery_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery"]]], jsii.get(self, "crossRegionDisasterRecoveryInput"))

    @builtins.property
    @jsii.member(jsii_name="databaseCloneInput")
    def database_clone_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationDatabaseClone"]]], jsii.get(self, "databaseCloneInput"))

    @builtins.property
    @jsii.member(jsii_name="pointInTimeRestoreInput")
    def point_in_time_restore_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]], jsii.get(self, "pointInTimeRestoreInput"))

    @builtins.property
    @jsii.member(jsii_name="restoreFromBackupInput")
    def restore_from_backup_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]], jsii.get(self, "restoreFromBackupInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d5beeb3a3961fe5c36411b95f60be05f8863fff09e5aeee47702f71d00cc0b6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore",
    jsii_struct_bases=[],
    name_mapping={
        "clone_type": "cloneType",
        "source_autonomous_database_id": "sourceAutonomousDatabaseId",
        "clone_table_space_list": "cloneTableSpaceList",
        "timestamp": "timestamp",
        "use_latest_available_backup_timestamp": "useLatestAvailableBackupTimestamp",
    },
)
class OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore:
    def __init__(
        self,
        *,
        clone_type: builtins.str,
        source_autonomous_database_id: builtins.str,
        clone_table_space_list: typing.Optional[typing.Sequence[jsii.Number]] = None,
        timestamp: typing.Optional[builtins.str] = None,
        use_latest_available_backup_timestamp: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param clone_type: Type of clone to create. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        :param source_autonomous_database_id: ID of the source Autonomous Database. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_id OdbAutonomousDatabase#source_autonomous_database_id}
        :param clone_table_space_list: Tablespace IDs to clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_table_space_list OdbAutonomousDatabase#clone_table_space_list}
        :param timestamp: Date and time to which the database is restored. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#timestamp OdbAutonomousDatabase#timestamp}
        :param use_latest_available_backup_timestamp: Whether to use the latest available backup timestamp. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#use_latest_available_backup_timestamp OdbAutonomousDatabase#use_latest_available_backup_timestamp}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee63069541da4769a9c76da3eb26cb61efa50d4e727b880036983b6f962a69cf)
            check_type(argname="argument clone_type", value=clone_type, expected_type=type_hints["clone_type"])
            check_type(argname="argument source_autonomous_database_id", value=source_autonomous_database_id, expected_type=type_hints["source_autonomous_database_id"])
            check_type(argname="argument clone_table_space_list", value=clone_table_space_list, expected_type=type_hints["clone_table_space_list"])
            check_type(argname="argument timestamp", value=timestamp, expected_type=type_hints["timestamp"])
            check_type(argname="argument use_latest_available_backup_timestamp", value=use_latest_available_backup_timestamp, expected_type=type_hints["use_latest_available_backup_timestamp"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "clone_type": clone_type,
            "source_autonomous_database_id": source_autonomous_database_id,
        }
        if clone_table_space_list is not None:
            self._values["clone_table_space_list"] = clone_table_space_list
        if timestamp is not None:
            self._values["timestamp"] = timestamp
        if use_latest_available_backup_timestamp is not None:
            self._values["use_latest_available_backup_timestamp"] = use_latest_available_backup_timestamp

    @builtins.property
    def clone_type(self) -> builtins.str:
        '''Type of clone to create.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        '''
        result = self._values.get("clone_type")
        assert result is not None, "Required property 'clone_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def source_autonomous_database_id(self) -> builtins.str:
        '''ID of the source Autonomous Database.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#source_autonomous_database_id OdbAutonomousDatabase#source_autonomous_database_id}
        '''
        result = self._values.get("source_autonomous_database_id")
        assert result is not None, "Required property 'source_autonomous_database_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def clone_table_space_list(self) -> typing.Optional[typing.List[jsii.Number]]:
        '''Tablespace IDs to clone.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_table_space_list OdbAutonomousDatabase#clone_table_space_list}
        '''
        result = self._values.get("clone_table_space_list")
        return typing.cast(typing.Optional[typing.List[jsii.Number]], result)

    @builtins.property
    def timestamp(self) -> typing.Optional[builtins.str]:
        '''Date and time to which the database is restored.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#timestamp OdbAutonomousDatabase#timestamp}
        '''
        result = self._values.get("timestamp")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def use_latest_available_backup_timestamp(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether to use the latest available backup timestamp.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#use_latest_available_backup_timestamp OdbAutonomousDatabase#use_latest_available_backup_timestamp}
        '''
        result = self._values.get("use_latest_available_backup_timestamp")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4020327e5bab6d1cd58584963942b45dd7a946236758b743cb3d07461fdd036a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__488f5c17731778e2a5c6279c9253605dcb35c1876c41ca4c16e7153450ad0d76)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc4a6e2b6937ded89c163771d0c356fad9b27781e1cef7aa907e201b477a31d7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__750589b732fcf210e4e8772e2d84f85e4e4791a73e9dd1c9cc4a1100b3ad354e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetCloneTableSpaceList")
    def reset_clone_table_space_list(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCloneTableSpaceList", []))

    @jsii.member(jsii_name="resetTimestamp")
    def reset_timestamp(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimestamp", []))

    @jsii.member(jsii_name="resetUseLatestAvailableBackupTimestamp")
    def reset_use_latest_available_backup_timestamp(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUseLatestAvailableBackupTimestamp", []))

    @builtins.property
    @jsii.member(jsii_name="cloneTableSpaceListInput")
    def clone_table_space_list_input(self) -> typing.Optional[typing.List[jsii.Number]]:
        return typing.cast(typing.Optional[typing.List[jsii.Number]], jsii.get(self, "cloneTableSpaceListInput"))

    @builtins.property
    @jsii.member(jsii_name="cloneTypeInput")
    def clone_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "cloneTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseIdInput")
    def source_autonomous_database_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceAutonomousDatabaseIdInput"))

    @builtins.property
    @jsii.member(jsii_name="timestampInput")
    def timestamp_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "timestampInput"))

    @builtins.property
    @jsii.member(jsii_name="useLatestAvailableBackupTimestampInput")
    def use_latest_available_backup_timestamp_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "useLatestAvailableBackupTimestampInput"))

    @builtins.property
    @jsii.member(jsii_name="cloneTableSpaceList")
    def clone_table_space_list(self) -> typing.List[jsii.Number]:
        return typing.cast(typing.List[jsii.Number], jsii.get(self, "cloneTableSpaceList"))

    @clone_table_space_list.setter
    def clone_table_space_list(self, value: typing.List[jsii.Number]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6bb6a5995356c5ee5a2902c380b44b0ef01c6ee97fa8b55a5aa8793dd7717b95)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cloneTableSpaceList", value)

    @builtins.property
    @jsii.member(jsii_name="cloneType")
    def clone_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "cloneType"))

    @clone_type.setter
    def clone_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4e92cd4a20361bc0a56b65ab578832e9037496ef8bf1b2c5134c8337cd24af0e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cloneType", value)

    @builtins.property
    @jsii.member(jsii_name="sourceAutonomousDatabaseId")
    def source_autonomous_database_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceAutonomousDatabaseId"))

    @source_autonomous_database_id.setter
    def source_autonomous_database_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__138cc7a83a4b13cc8f8fce523a3d91215b0225a8beaf2722d586d5973819ef5f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceAutonomousDatabaseId", value)

    @builtins.property
    @jsii.member(jsii_name="timestamp")
    def timestamp(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "timestamp"))

    @timestamp.setter
    def timestamp(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__876737542f6ab8de14493e619d1f97f7ac418a130209c62d2b4d34252624a42a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "timestamp", value)

    @builtins.property
    @jsii.member(jsii_name="useLatestAvailableBackupTimestamp")
    def use_latest_available_backup_timestamp(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "useLatestAvailableBackupTimestamp"))

    @use_latest_available_backup_timestamp.setter
    def use_latest_available_backup_timestamp(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1778b74ccbb988d3b2429367289ce6090271dce6b4bc988272697da956488441)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "useLatestAvailableBackupTimestamp", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__38087ee53dd650d8d5653a77c241c9704feefb5349d42f1e9c4297d6e64ab8ec)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup",
    jsii_struct_bases=[],
    name_mapping={
        "autonomous_database_backup_id": "autonomousDatabaseBackupId",
        "clone_type": "cloneType",
        "clone_table_space_list": "cloneTableSpaceList",
    },
)
class OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup:
    def __init__(
        self,
        *,
        autonomous_database_backup_id: builtins.str,
        clone_type: builtins.str,
        clone_table_space_list: typing.Optional[typing.Sequence[jsii.Number]] = None,
    ) -> None:
        '''
        :param autonomous_database_backup_id: ID of the Autonomous Database backup. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#autonomous_database_backup_id OdbAutonomousDatabase#autonomous_database_backup_id}
        :param clone_type: Type of clone to create from the backup. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        :param clone_table_space_list: Tablespace IDs to clone. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_table_space_list OdbAutonomousDatabase#clone_table_space_list}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0ebf3e5737a9d82ccc95c881cb096c3e0f29b0ce13a568fb4a1d5186e34c3c3)
            check_type(argname="argument autonomous_database_backup_id", value=autonomous_database_backup_id, expected_type=type_hints["autonomous_database_backup_id"])
            check_type(argname="argument clone_type", value=clone_type, expected_type=type_hints["clone_type"])
            check_type(argname="argument clone_table_space_list", value=clone_table_space_list, expected_type=type_hints["clone_table_space_list"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "autonomous_database_backup_id": autonomous_database_backup_id,
            "clone_type": clone_type,
        }
        if clone_table_space_list is not None:
            self._values["clone_table_space_list"] = clone_table_space_list

    @builtins.property
    def autonomous_database_backup_id(self) -> builtins.str:
        '''ID of the Autonomous Database backup.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#autonomous_database_backup_id OdbAutonomousDatabase#autonomous_database_backup_id}
        '''
        result = self._values.get("autonomous_database_backup_id")
        assert result is not None, "Required property 'autonomous_database_backup_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def clone_type(self) -> builtins.str:
        '''Type of clone to create from the backup.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_type OdbAutonomousDatabase#clone_type}
        '''
        result = self._values.get("clone_type")
        assert result is not None, "Required property 'clone_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def clone_table_space_list(self) -> typing.Optional[typing.List[jsii.Number]]:
        '''Tablespace IDs to clone.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#clone_table_space_list OdbAutonomousDatabase#clone_table_space_list}
        '''
        result = self._values.get("clone_table_space_list")
        return typing.cast(typing.Optional[typing.List[jsii.Number]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__52496281183bafd8df3755ef2ba19dc9ff77fdf778768d7306dc9c9b112c0a63)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a34e5a0104bc9e86a74b6ea4673a0c27b26300507a0acccc1fb03ec162706bd9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e9c6a49e84ca7d7d99b660d772b5d44f42d288aecefdc728651a2229d8e33232)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__050a519c49eff9c537163cfbc695b67a3404dcc75da365a9ad1309101956b7d8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetCloneTableSpaceList")
    def reset_clone_table_space_list(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCloneTableSpaceList", []))

    @builtins.property
    @jsii.member(jsii_name="autonomousDatabaseBackupIdInput")
    def autonomous_database_backup_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "autonomousDatabaseBackupIdInput"))

    @builtins.property
    @jsii.member(jsii_name="cloneTableSpaceListInput")
    def clone_table_space_list_input(self) -> typing.Optional[typing.List[jsii.Number]]:
        return typing.cast(typing.Optional[typing.List[jsii.Number]], jsii.get(self, "cloneTableSpaceListInput"))

    @builtins.property
    @jsii.member(jsii_name="cloneTypeInput")
    def clone_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "cloneTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="autonomousDatabaseBackupId")
    def autonomous_database_backup_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "autonomousDatabaseBackupId"))

    @autonomous_database_backup_id.setter
    def autonomous_database_backup_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5ac0cd7439daced8fb8b7004543a9aad6940dd789df6e5cebe149ff28fcf7a34)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "autonomousDatabaseBackupId", value)

    @builtins.property
    @jsii.member(jsii_name="cloneTableSpaceList")
    def clone_table_space_list(self) -> typing.List[jsii.Number]:
        return typing.cast(typing.List[jsii.Number], jsii.get(self, "cloneTableSpaceList"))

    @clone_table_space_list.setter
    def clone_table_space_list(self, value: typing.List[jsii.Number]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11ffff4a788d3d8824fd298cbf393799f7d0f9077ebf2235c5cef7edded9ae08)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cloneTableSpaceList", value)

    @builtins.property
    @jsii.member(jsii_name="cloneType")
    def clone_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "cloneType"))

    @clone_type.setter
    def clone_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8072673f1dc15b0b987b90a92d4d3f887c6c0825b2cb9256f70f02a7ee0c36ee)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "cloneType", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b1b8d32d17096ed04ffff21ba10d8e79ced922d347ff2b2ca62e9acfffa6a982)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseTimeouts",
    jsii_struct_bases=[],
    name_mapping={"create": "create", "delete": "delete", "update": "update"},
)
class OdbAutonomousDatabaseTimeouts:
    def __init__(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#create OdbAutonomousDatabase#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#delete OdbAutonomousDatabase#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#update OdbAutonomousDatabase#update}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4346103de47a86f02415db2a52494f917e68f92dbfe26dde26a714de8dfa3fc5)
            check_type(argname="argument create", value=create, expected_type=type_hints["create"])
            check_type(argname="argument delete", value=delete, expected_type=type_hints["delete"])
            check_type(argname="argument update", value=update, expected_type=type_hints["update"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if create is not None:
            self._values["create"] = create
        if delete is not None:
            self._values["delete"] = delete
        if update is not None:
            self._values["update"] = update

    @builtins.property
    def create(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#create OdbAutonomousDatabase#create}
        '''
        result = self._values.get("create")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def delete(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#delete OdbAutonomousDatabase#delete}
        '''
        result = self._values.get("delete")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def update(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#update OdbAutonomousDatabase#update}
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseTimeouts(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseTimeoutsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseTimeoutsOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7bb43bfb05ec9a7de3b6f5beae182664458ef2020ee84d02a7dccd87cdee8b48)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="resetCreate")
    def reset_create(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreate", []))

    @jsii.member(jsii_name="resetDelete")
    def reset_delete(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDelete", []))

    @jsii.member(jsii_name="resetUpdate")
    def reset_update(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUpdate", []))

    @builtins.property
    @jsii.member(jsii_name="createInput")
    def create_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createInput"))

    @builtins.property
    @jsii.member(jsii_name="deleteInput")
    def delete_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "deleteInput"))

    @builtins.property
    @jsii.member(jsii_name="updateInput")
    def update_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "updateInput"))

    @builtins.property
    @jsii.member(jsii_name="create")
    def create(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "create"))

    @create.setter
    def create(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9472a186195d61522064f994ec728ba0725388dae85501191f0b248a2be7643a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "create", value)

    @builtins.property
    @jsii.member(jsii_name="delete")
    def delete(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "delete"))

    @delete.setter
    def delete(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c580c33734b3ea4594d9b058c60acd9eae24b7080582ec3f12c18134d852e5d9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "delete", value)

    @builtins.property
    @jsii.member(jsii_name="update")
    def update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "update"))

    @update.setter
    def update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a10e7cb19d014023ecd205c89a0bb088a765064116589cb886098c6f5b962778)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "update", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTimeouts"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTimeouts"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__594fe0e89b4682da167c45ad10f21b70cebfb205fd41451e9b90d3f7309326f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseTransportableTablespace",
    jsii_struct_bases=[],
    name_mapping={"tts_bundle_url": "ttsBundleUrl"},
)
class OdbAutonomousDatabaseTransportableTablespace:
    def __init__(self, *, tts_bundle_url: typing.Optional[builtins.str] = None) -> None:
        '''
        :param tts_bundle_url: URL of the transportable tablespace bundle. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#tts_bundle_url OdbAutonomousDatabase#tts_bundle_url}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83f76358d5e282da2a41d158092ffc54588de9c4978fc033a2df00eff5518579)
            check_type(argname="argument tts_bundle_url", value=tts_bundle_url, expected_type=type_hints["tts_bundle_url"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if tts_bundle_url is not None:
            self._values["tts_bundle_url"] = tts_bundle_url

    @builtins.property
    def tts_bundle_url(self) -> typing.Optional[builtins.str]:
        '''URL of the transportable tablespace bundle.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/odb_autonomous_database#tts_bundle_url OdbAutonomousDatabase#tts_bundle_url}
        '''
        result = self._values.get("tts_bundle_url")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "OdbAutonomousDatabaseTransportableTablespace(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class OdbAutonomousDatabaseTransportableTablespaceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseTransportableTablespaceList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c18fd47094e687c26ab7d8d9f75300fb2d391836217ca8e168f2e3a8c7272173)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "OdbAutonomousDatabaseTransportableTablespaceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2873dd6d632076d911f3c6a482c3693c42ccdaba94f18b0595dec04c9158bd6d)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("OdbAutonomousDatabaseTransportableTablespaceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["OdbAutonomousDatabaseTransportableTablespace"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dcab02b3c55e75e644711aebfe23e30fddb7ea4f65ee13329af7c096decf5394)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class OdbAutonomousDatabaseTransportableTablespaceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.odbAutonomousDatabase.OdbAutonomousDatabaseTransportableTablespaceOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0503514795295d54ddf741eedda5598f2590222e14a2321db619e3d213286ae6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTtsBundleUrl")
    def reset_tts_bundle_url(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTtsBundleUrl", []))

    @builtins.property
    @jsii.member(jsii_name="ttsBundleUrlInput")
    def tts_bundle_url_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ttsBundleUrlInput"))

    @builtins.property
    @jsii.member(jsii_name="ttsBundleUrl")
    def tts_bundle_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ttsBundleUrl"))

    @tts_bundle_url.setter
    def tts_bundle_url(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9131c0919b6b0dcfc47d6398dd601ce768a3ca198258782f7fb6426d9245b59d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ttsBundleUrl", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTransportableTablespace"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTransportableTablespace"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "OdbAutonomousDatabaseTransportableTablespace"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e75c38a917d506cd6f4c5eb8acc0f69bd65ad1f4bb0c3904224a309f821e757f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "OdbAutonomousDatabase",
    "OdbAutonomousDatabaseAdminPasswordSource",
    "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret",
    "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretList",
    "OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecretOutputReference",
    "OdbAutonomousDatabaseAdminPasswordSourceList",
    "OdbAutonomousDatabaseAdminPasswordSourceOutputReference",
    "OdbAutonomousDatabaseConfig",
    "OdbAutonomousDatabaseCustomerContactsToSendToOci",
    "OdbAutonomousDatabaseCustomerContactsToSendToOciList",
    "OdbAutonomousDatabaseCustomerContactsToSendToOciOutputReference",
    "OdbAutonomousDatabaseDbToolsDetails",
    "OdbAutonomousDatabaseDbToolsDetailsList",
    "OdbAutonomousDatabaseDbToolsDetailsOutputReference",
    "OdbAutonomousDatabaseLongTermBackupSchedule",
    "OdbAutonomousDatabaseLongTermBackupScheduleList",
    "OdbAutonomousDatabaseLongTermBackupScheduleOutputReference",
    "OdbAutonomousDatabaseResourcePoolSummary",
    "OdbAutonomousDatabaseResourcePoolSummaryList",
    "OdbAutonomousDatabaseResourcePoolSummaryOutputReference",
    "OdbAutonomousDatabaseScheduledOperations",
    "OdbAutonomousDatabaseScheduledOperationsList",
    "OdbAutonomousDatabaseScheduledOperationsOutputReference",
    "OdbAutonomousDatabaseSourceConfiguration",
    "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable",
    "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableList",
    "OdbAutonomousDatabaseSourceConfigurationCloneToRefreshableOutputReference",
    "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard",
    "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardList",
    "OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuardOutputReference",
    "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery",
    "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryList",
    "OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecoveryOutputReference",
    "OdbAutonomousDatabaseSourceConfigurationDatabaseClone",
    "OdbAutonomousDatabaseSourceConfigurationDatabaseCloneList",
    "OdbAutonomousDatabaseSourceConfigurationDatabaseCloneOutputReference",
    "OdbAutonomousDatabaseSourceConfigurationList",
    "OdbAutonomousDatabaseSourceConfigurationOutputReference",
    "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore",
    "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreList",
    "OdbAutonomousDatabaseSourceConfigurationPointInTimeRestoreOutputReference",
    "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup",
    "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupList",
    "OdbAutonomousDatabaseSourceConfigurationRestoreFromBackupOutputReference",
    "OdbAutonomousDatabaseTimeouts",
    "OdbAutonomousDatabaseTimeoutsOutputReference",
    "OdbAutonomousDatabaseTransportableTablespace",
    "OdbAutonomousDatabaseTransportableTablespaceList",
    "OdbAutonomousDatabaseTransportableTablespaceOutputReference",
]

publication.publish()

def _typecheckingstub__c5b068c866696af890b200d0077559767e4847fc49227b461e5e5cb050f106d2(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    admin_password: typing.Optional[builtins.str] = None,
    admin_password_source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseAdminPasswordSource, typing.Dict[builtins.str, typing.Any]]]]] = None,
    admin_password_wo: typing.Optional[builtins.str] = None,
    admin_password_wo_version: typing.Optional[jsii.Number] = None,
    allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
    autonomous_maintenance_schedule_type: typing.Optional[builtins.str] = None,
    auto_refresh_frequency_in_seconds: typing.Optional[jsii.Number] = None,
    auto_refresh_point_lag_in_seconds: typing.Optional[jsii.Number] = None,
    backup_retention_period_in_days: typing.Optional[jsii.Number] = None,
    byol_compute_count_limit: typing.Optional[jsii.Number] = None,
    character_set: typing.Optional[builtins.str] = None,
    compute_count: typing.Optional[jsii.Number] = None,
    cpu_core_count: typing.Optional[jsii.Number] = None,
    customer_contacts_to_send_to_oci: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseCustomerContactsToSendToOci, typing.Dict[builtins.str, typing.Any]]]]] = None,
    database_edition: typing.Optional[builtins.str] = None,
    data_storage_size_in_gbs: typing.Optional[jsii.Number] = None,
    data_storage_size_in_tbs: typing.Optional[jsii.Number] = None,
    db_name: typing.Optional[builtins.str] = None,
    db_tools_details: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseDbToolsDetails, typing.Dict[builtins.str, typing.Any]]]]] = None,
    db_version: typing.Optional[builtins.str] = None,
    db_workload: typing.Optional[builtins.str] = None,
    display_name: typing.Optional[builtins.str] = None,
    encryption_key_provider: typing.Optional[builtins.str] = None,
    is_auto_scaling_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_auto_scaling_for_storage_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_backup_retention_locked: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_local_data_guard_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_mtls_connection_required: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_refreshable_clone: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
    license_model: typing.Optional[builtins.str] = None,
    local_adg_auto_failover_max_data_loss_limit: typing.Optional[jsii.Number] = None,
    long_term_backup_schedule: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseLongTermBackupSchedule, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ncharacter_set: typing.Optional[builtins.str] = None,
    odb_network_id: typing.Optional[builtins.str] = None,
    open_mode: typing.Optional[builtins.str] = None,
    permission_level: typing.Optional[builtins.str] = None,
    private_endpoint_ip: typing.Optional[builtins.str] = None,
    private_endpoint_label: typing.Optional[builtins.str] = None,
    refreshable_mode: typing.Optional[builtins.str] = None,
    region: typing.Optional[builtins.str] = None,
    resource_pool_leader_id: typing.Optional[builtins.str] = None,
    resource_pool_summary: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseResourcePoolSummary, typing.Dict[builtins.str, typing.Any]]]]] = None,
    scheduled_operations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseScheduledOperations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    source: typing.Optional[builtins.str] = None,
    source_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    standby_allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
    standby_allowlisted_ips_source: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    time_of_auto_refresh_start: typing.Optional[builtins.str] = None,
    timeouts: typing.Optional[typing.Union[OdbAutonomousDatabaseTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    transportable_tablespace: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseTransportableTablespace, typing.Dict[builtins.str, typing.Any]]]]] = None,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ea3a59ef4bf7c5b27d07620268753655333eb2035f7a665ef1baf9336a375f39(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c50b2b5bdd1815ebfbb3ac88055a168592e1d4e20024244b08beacf52bcc2be(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseAdminPasswordSource, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a76dbd8d7b503ca4783ee184c1373fcdce4d9204289889312090691b1f97651(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseCustomerContactsToSendToOci, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bb08521d7046cd81dfb909786842a619d09b1dc0269377907abfc85ba97c4f6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseDbToolsDetails, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c03e6951d7ad87a8cce3fb7483c39a45edb103579d1b28311886b30c204df69(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseLongTermBackupSchedule, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf257e9b504ee258c9e152fcd4862fbf5d47a22eaccd56e3685991a538bf3819(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseResourcePoolSummary, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b85b61e95df7765c06273a8d72c7b81cd6f50c9a13a5ec502fcfd1df16ef7962(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseScheduledOperations, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__01c77984028c3a676109d5b6ef7c7f9495eefec97b60fea2fcd8d0d7b8ddc4c6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5a6d371be242e9e1c9068efdee2fc1b9f49c7cc2ede08d4b37710446699f2df2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseTransportableTablespace, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__118de2fc990bb26f345cfb145ac26cfb9e76440f98c02b519e79bc96a995a377(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e650608274016f2d730767f786a1cff7ee645dd2fd0795c2957e83122011f12c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b0653024add7f1e3637bf8b3c33a2f2b616aedb20d2115d6929984d6958f7db9(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56df5403649a99df6b36ce831eb3d42bca14f094394f3d4d3e269f1ffda9ccb8(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f17c67e1a41703649cc160d728085364c5ebc328d058d50a3ed648ba6928948(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__699da4143d3ed54c962fa4591f7babd3aabd2c882682df97c5f4ca4c05dcf7e6(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79b2bb9feaa95c71153ceb6daf4ff21bdad5a3f4392ade41466532562a5b9fdd(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e7bda2135607837d221ccc4277173ab765df950aae9367f17ec9e8e01d85ef5(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f686cd152c3ec894fca399f42c6e08013462e8d7c3bbb655faca82a2298c3bd1(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c23684b7f01c6365cedc950057d26c3ccf7f94c599184364d162de6abc7ea31c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__879ee8504f45c07e5004e8b921708a9982e385ac4f068a3cbc29f0c8fa788991(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__71dc4f3eb3313cbe38d8972d167e160944b6c5ee09d8ec61314cc91a3da281e2(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c9963bc5612bb4a4af2d3477480dc7d60bf1c9ef9b9c0bc036c18cc3816fdc4f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e278adc45469c2a44d369316c93da5fdf350707237193299043834c9765797d(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79c8812d76961ebdeda201d96d10fa9af6ce220528cbb43e6c42c70f336c0274(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c6b87016c0f957f480bd7f267728d0101c6ca09dc1b067e50f431b4b243a227c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d0f3346c99be0c5fa9ed7e1beb186d2134a71110756d84ac093983ee5aeaecfa(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d488c13d38c56764c7e71a79b9a1e966e95ee729282379a586406a49fc3412fe(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80f50d3d9d2173901f91b880a7d3c515532c712c9263558f2d9dc2c1253774d0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7cd8fde0cbe76b1ea6c0a9b28c05a7f6a41e8f089043b92b14a6ef27f189891(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3aef1490d1a8b2f1702b1d13a24131666bcb907ffc7e20593e9050afc95ef433(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b68fc524ef4bdb4a9643300a767689cf161cfa6e217719924374df1c8f25c79(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__759878834f2bfa4c3303d80666a6f305fe5fc0a652c9344f957afd4b0f17c087(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd68100885f4eeb6a92df2aceb23dd0619f0881ef6a6c49e9647fb797bcb59c8(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fda54a18540a180760437947a4e45474801c37b437083dab6ddc9d50cbfbff46(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b29d0712a9d834a211e27a200237e6d4416981ba7527db6fe1697686aef2f84(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f6c6cf607db90a1df98d357302af286bb3bf423d5ebf656c0788029588d32c93(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__57b3f4ed89fff6f808d82e9c6f23dd18f7102392b9ad34e86b94f1e390820135(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc6b5d70fe93d0aba7205e338ed9196b14dcc6f399c090a538ef38c8a2d52907(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9695ea30eecadb3a1cb89186ed14dbd38c28335351ada5a71713ab8a41997eab(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ecfa9066b68d4d63d15cf18961926d00242992e49884a029a41d93fd24fc5d8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e6b884c34dfb57ef1730a4cde48919c5280e3104a92f33ffbede38f2c49685d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b0e02c69823065473e632f6b6ff8f9c01d5cb4750d012898ff4bfcd6fe6b8e6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a5f43960d210706e5ea15ab85cd7c21e01710233b3e9cf80f3add7f700f3bc9e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93f0e0c88d33114e9af4be696fdde163d4ac1a5770fc1cde3c5d7a0ba3c7f7dc(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f2ce40379694bbb0331f441eb7f28daa3247d043e73450e8153e8b937a9b2d1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f10bde911e1303dca9b6b7a4c974563e8755bdf170d5755567adc55fc0d909f2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76cbab0534cc69baab4fc9bc9cfef17422194ecac36470039da559a790b590aa(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8afb5a90c9650a7fec5d9049d8bde23a968bb534711e59351c30d752298a9215(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2dc23eab98da4b0bce45710309e225824eb73c6ae82002811d6f9503744fe95(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb0dcd41e377b52219919568555250a0ca9ac7a60a4bf43362619479a65a0648(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__054679084909f3c81882a82ac0b89a1ec4e4bc8dec11e02f8c8d23000ddd3627(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76cc011d743733babeb1aa80f364fe0d49392822a8c8a30f1e164d9e58b15884(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__69104cc59c996c2df80a5fd436310c12b67fc1d7cafbe03476fbb5860cf90756(
    *,
    customer_managed_aws_secret: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a6361601dfbc8b8a047ad5bf93a7506f97dbeedc7c0cdd7cca236800babe8aed(
    *,
    external_id_type: builtins.str,
    iam_role_arn: builtins.str,
    secret_arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f85e769038a87305e91d981701b1e43508aafdab6ce07505ad9cf054f7dcb03(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5911310c484aadcbde9ba7e7a45182b375538ab0e375bbbc634135b78d078171(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__396e7cb24f818d51eabe6f93a95b43f9f60a7dcab376b52bd37cae0487ac0ffb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b2c21a3cbb64fa97d12f4f0e850b095add305b0832dec79ba9a71d4763dffeb6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__433931744f23b67e205c325bcaa36ae966a8cbd6da48ba7798eeab55ecf698d2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e3ae13eaebf7e98f62cd5cb7ca149ff440ae4470ced5bad5bd029e85e0cceb9b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b1bc77c956bf9de51c30f1e7964f8318b68474fabb77290cd5de3bf1abcec89(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__05543e197c667f07798b852f386c5feb746f4f371c23be4d131054f84123bd94(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a58af496fe897085e028bf0a783b063a9e878372cb4681d48d40fafb6a7a72e1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80cc0eebf41e1d79807155f00ccd8b9a199c39ad2c960bb60ce4c01cb7322652(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d525fb5456cb46d576763b05cff53a224a53b170bcff37a0b871b314eaf7aa23(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseAdminPasswordSource]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1e4a665e136ec71561a8dbc4bb3e4962a1bc6cb01460b639d953881d67f4df1b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6abe0472b410a7c2cf6acd660f692fa706533f5f3be659791fa6bbd0b5298e02(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseAdminPasswordSourceCustomerManagedAwsSecret, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9e80dd69dca6620842de1777746455be027b834d0482baa3dbffd2140d32238d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseAdminPasswordSource]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11202a86779c2f41a937a37a93b7c7ee64ab9626f04edc1082cee924cb9bdb69(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    admin_password: typing.Optional[builtins.str] = None,
    admin_password_source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseAdminPasswordSource, typing.Dict[builtins.str, typing.Any]]]]] = None,
    admin_password_wo: typing.Optional[builtins.str] = None,
    admin_password_wo_version: typing.Optional[jsii.Number] = None,
    allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
    autonomous_maintenance_schedule_type: typing.Optional[builtins.str] = None,
    auto_refresh_frequency_in_seconds: typing.Optional[jsii.Number] = None,
    auto_refresh_point_lag_in_seconds: typing.Optional[jsii.Number] = None,
    backup_retention_period_in_days: typing.Optional[jsii.Number] = None,
    byol_compute_count_limit: typing.Optional[jsii.Number] = None,
    character_set: typing.Optional[builtins.str] = None,
    compute_count: typing.Optional[jsii.Number] = None,
    cpu_core_count: typing.Optional[jsii.Number] = None,
    customer_contacts_to_send_to_oci: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseCustomerContactsToSendToOci, typing.Dict[builtins.str, typing.Any]]]]] = None,
    database_edition: typing.Optional[builtins.str] = None,
    data_storage_size_in_gbs: typing.Optional[jsii.Number] = None,
    data_storage_size_in_tbs: typing.Optional[jsii.Number] = None,
    db_name: typing.Optional[builtins.str] = None,
    db_tools_details: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseDbToolsDetails, typing.Dict[builtins.str, typing.Any]]]]] = None,
    db_version: typing.Optional[builtins.str] = None,
    db_workload: typing.Optional[builtins.str] = None,
    display_name: typing.Optional[builtins.str] = None,
    encryption_key_provider: typing.Optional[builtins.str] = None,
    is_auto_scaling_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_auto_scaling_for_storage_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_backup_retention_locked: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_local_data_guard_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_mtls_connection_required: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    is_refreshable_clone: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
    license_model: typing.Optional[builtins.str] = None,
    local_adg_auto_failover_max_data_loss_limit: typing.Optional[jsii.Number] = None,
    long_term_backup_schedule: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseLongTermBackupSchedule, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ncharacter_set: typing.Optional[builtins.str] = None,
    odb_network_id: typing.Optional[builtins.str] = None,
    open_mode: typing.Optional[builtins.str] = None,
    permission_level: typing.Optional[builtins.str] = None,
    private_endpoint_ip: typing.Optional[builtins.str] = None,
    private_endpoint_label: typing.Optional[builtins.str] = None,
    refreshable_mode: typing.Optional[builtins.str] = None,
    region: typing.Optional[builtins.str] = None,
    resource_pool_leader_id: typing.Optional[builtins.str] = None,
    resource_pool_summary: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseResourcePoolSummary, typing.Dict[builtins.str, typing.Any]]]]] = None,
    scheduled_operations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseScheduledOperations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    source: typing.Optional[builtins.str] = None,
    source_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    standby_allowlisted_ips: typing.Optional[typing.Sequence[builtins.str]] = None,
    standby_allowlisted_ips_source: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    time_of_auto_refresh_start: typing.Optional[builtins.str] = None,
    timeouts: typing.Optional[typing.Union[OdbAutonomousDatabaseTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    transportable_tablespace: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseTransportableTablespace, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11293edda6a810b71db297c0c6214e3fe3f750adc21bc6a6d27d5a193f694f16(
    *,
    email: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab912d531df3703d4ca3abb1bac3a10c9deb4b6f6cf28591ace5a95036b9d095(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e9057a0ba1975ce7caf70a965ee96de34fa9f11d3c7aec62de906da0fd7896a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e090b9dd3dca2f3513ac89e6922b0f78fd5d7f58871dd1d0bf28318526aebbb3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseCustomerContactsToSendToOci]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00387255d5bbb53ff0eca5a7967dfdfbf567dfc85bf3b70a566611015e7e2548(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__418a4d210350e5baba43251eef3d9a8aef9a19f1dd04e147a061cc191c07a0a4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__457539646137bb8047cff0a8265fabd75d49beb8c288c046a26d4817df423b5f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseCustomerContactsToSendToOci]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0463b8bd3b9fef8d03734aad982c83742fa5164936816835e42ba48add4eba36(
    *,
    compute_count: typing.Optional[jsii.Number] = None,
    is_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    max_idle_time_in_minutes: typing.Optional[jsii.Number] = None,
    name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4958cdc1686ab3750e0d37f1a5827e5af7d0184ae3b35a6852ace56c7bac9136(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ae935b1acfc9adb5628d9d05fe8a91c85dfcf3cd3abf50d73c627d54230f43e(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41ecbf71e087363d51a0f7c7f926e56219d75a9d01d82c28acc4c197bcaf4c06(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseDbToolsDetails]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__86dcab58dc2c18f451b47bf4cd8af7f3a92b23405a31c0743c35e76b381c02f9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9e934610d14d5dfde7d6da0ef0bd6fcfb94132f075751bd7c10933b0c7a7a95(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e9bc1b0703dc47f2f567874fc1bc955955e7fc05e89e1d5806de69a3e364636e(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e97c28585a5620778c97bb19850d0f15f3508ed52d6403bd02334252c316d87a(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ce44aa7aad0e322a36bdf24fb6f2c223a862063f79799759a9ea0bb13ba16dd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef437bb8d12538b7bd033e852c32f4182e66b584c9f0353a3a622b896caac4cd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseDbToolsDetails]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__72df316368482a21e03227eb9218b3aa7a860632fb1bc046243fcf2c296ddc87(
    *,
    is_disabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    repeat_cadence: typing.Optional[builtins.str] = None,
    retention_period_in_days: typing.Optional[jsii.Number] = None,
    time_of_backup: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4bd9370025211817b9a146de9fae9c5b1808a0e104de0547063d960bef5c916e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b16075062f106f55ebda2d8714b1968d5dd951681b477763deb8468a98c32d54(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__528819581acaa201ac5232e7cb70fe06e255ae2e2950d13186de64742f9c9f37(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseLongTermBackupSchedule]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a00104301854537e5cc49c6b099873e4de3a0672f44f33455a47933622bdce6e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5acb3dbf00704591d0cbcefd607c73ea5e9e89a06c8d1c1d31d98e25033fb3cc(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a23362721dc4232e92fe0380794cf5f0bb070945941b31393626cad2be98f65(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd52b558dcf1041838cc87f625dc56c6c5b1d60164538a190e13b7a3ca4f62e5(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b9f214f84d5600714af5571e656bf4bf9761fad441faf3ef8bef33ea5d7ab4c8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__96982a114b905620f4a9377ea8ac533cb8cf876ddc43b62ae7b0bb9c736f8c82(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseLongTermBackupSchedule]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__49a6934be058cf6193b7bd7e47de81dc1ae30a16d59f676ee4ca57a7744b3727(
    *,
    is_disabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    pool_size: typing.Optional[jsii.Number] = None,
    pool_storage_size_in_tbs: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f924b562786e54f8e4634383cd6f95a34b3a70d682c5f8cf3d70d7db12493f4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30d3deae17055e43dd81edeab81d20a655d4c18436aadeb0122208bd053431f2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aea498bf27cc20612a0bb60b0d3eb857aa616fbf52db8863bf8b0424001060a2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseResourcePoolSummary]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0fae2aad1a83ae9e10ad7292372a06b3a8dea1966c9dbad6b1627c2ac0b5f4e1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ac6b8346f861a777df3fec9150519f21afc4a6d817624d59f097d5fcbaec85a1(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe0e510e9ad84efe2aff387b517d054e171ee84c3e8b52f878e1c93b56b77132(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d224e2e4415c52466c322a301ab265559a2cb9c7a923586b44c003e17c988fe(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c9f05ee1336ae336f77d2af26ca584fcfe40615a39b18802687100ff1073f7b1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseResourcePoolSummary]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8fe0617488e9670a2ef465d44282733b07700a8ee59fe9f1d5c504e36e33ff1b(
    *,
    day_of_week: builtins.str,
    scheduled_start_time: typing.Optional[builtins.str] = None,
    scheduled_stop_time: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1fd97b6027feb93c1d74ddcba6fc0ccf9af1de6f2a0f58e3edda1ab32f2bd0d3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ec96a968567293250e89d9b46d73a36312f65c238d17bcf25c5855c7239307c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1dd95c69be2822f0a2d83178bbb74bde9de5be369f9e1a90d1228a1d639a1360(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseScheduledOperations]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__274f8f62511872ac88fcfdfc984d9ee6e19cb5e364a33cbe760eaa91def4144d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__42b8f0ae465ba59fe65fdb3e9ef7c1901eb8dcf5d7090189ce0604f5b82f756d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a8224f52e63a3ea74d016d0e4460ec863692405e7716d72dff27ab0da4a2d14(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fc93f487932546bcf482499a565449d9929d8848cb492b432e6b3ba667a54b1c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f6a6d8c0bbfb90bffdaf06692b71f3c0fe21f76b0df277ba7136fc5db85f33ce(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseScheduledOperations]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ba9d18618bb24fca4a69f04a56edcfe8b53f2b3a10adeb9bfd0c65349b04191(
    *,
    clone_to_refreshable: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable, typing.Dict[builtins.str, typing.Any]]]]] = None,
    cross_region_data_guard: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard, typing.Dict[builtins.str, typing.Any]]]]] = None,
    cross_region_disaster_recovery: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery, typing.Dict[builtins.str, typing.Any]]]]] = None,
    database_clone: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationDatabaseClone, typing.Dict[builtins.str, typing.Any]]]]] = None,
    point_in_time_restore: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore, typing.Dict[builtins.str, typing.Any]]]]] = None,
    restore_from_backup: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce1339fc2d1082a548d380c98fa00a20f0af111e02dd6ded41b44bae27e42a7a(
    *,
    source_autonomous_database_id: builtins.str,
    auto_refresh_frequency_in_seconds: typing.Optional[jsii.Number] = None,
    auto_refresh_point_lag_in_seconds: typing.Optional[jsii.Number] = None,
    clone_type: typing.Optional[builtins.str] = None,
    open_mode: typing.Optional[builtins.str] = None,
    refreshable_mode: typing.Optional[builtins.str] = None,
    time_of_auto_refresh_start: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1e2f7066edcbd2b0fb06a561337e142358ea045db40015874db4150cb896a778(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__769af4d8a2213e8be7fd4399a633a99d1e0c022dff72e2770c44d523dfd1e39a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f7b1766e615d12ce28ab06850c3a26b6580bf79f1d8d26cbd44fa99433a10e5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__295507b061cc2818779dd1c6b6729b7cc76f965da1c94ff7ae956760c4515b92(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7d9907db4fbadebc3626298944e059d6fe2d82bd7f5814c39b8d3b724a35470d(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e09c9aac2f2c6335ccaab3139dd80c3df6adffcc09f7a96b2be6dfd9dd0908b4(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__81962d27210e3a1779c2513bf5623ade2b3ac366ffd3ed8db1287dee741152ea(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ccdf6d4a74b200401473802710ddb8bb4c99f6d7157da5879541ddf0fb143e04(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__240c066249e825335c84e43a9cec25fe65911bacfd5ad91cbbd3414df2c6ca5a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f6218bd678f2efcdb66b359e588db86e23c93f7643374ec042397ad606f531e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4782c2ba17eb057e0e083ad954f565b3a5f963021e889508491c0c268499b7b5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e54da3573f4566d8429ffd3efa1f122703ef34be2e96ccf5e1886c5ab5df557(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b69088b7801b0a3c69ce2505da76139da288f84bfd97b492d8a1e9fb111b289(
    *,
    source_autonomous_database_arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7b01d7cb81cd73375f8aae19cb7a8ff9508484fef1466e87b489cd163c97bf8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__962f9b94c224762673141efa76ea217fbfc4a3b9385a05c91aca4cf488f50d63(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8bf1d724506169e41f1ecb9c5e37d80ae61f63a78cc92e52ccafae71d1c6747c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c7f2f0919c8ab2077af9cb0daabf2391ae6811be10eae64bac1c59afa2502146(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10a2ac1100fc69b7ea5714cf2d71265b8426115c4046026a173db990f8312d93(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b1b75e56e1f3710df4721e79be35121a0b884de37f111222bfdcbf15940693d8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0bda6156394f3aea54d6ff34ea1e0761116849433c66aa0bc949f97ddff7b3d5(
    *,
    remote_disaster_recovery_type: builtins.str,
    source_autonomous_database_arn: builtins.str,
    is_replicate_automatic_backups: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a669f7b5c49e1f2a7e6f878830cae47173ae52339f21726660c42a490e0f8095(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6cd0c013f959bc3c4bc4f4cf71ea584c65ad7c1954a363063beab372aa9da30e(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb1674f60bc7a81e7ef1c1b6a30eea146dd3f32010699b3d4fe4bc45c5adcdba(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__88d5bf99ebaa8b0af770dbea5080797cd48d0bd8535b8cc0e749585fc97a349d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__98e8ef360e29f16ddc8f6bc3cab5e0fcf2d752945143c2f7266c4bd454ea89db(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5a41157ae0bf7edc19639191607b301886524f8f5c7a285371b52f1cfe68c433(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__86078162deef63217d327f0825363097487996d0d8dcfb7ff736256b45a5f711(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3dee8199509a9971fe1cdc16a7ccc5950b61d6c563c2cd32050a0891f22c6ee5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__694f56a797b9507b72adb44f1cd1e2cc4ad6575f926b96a11f11796a99e1e4a9(
    *,
    clone_type: builtins.str,
    source_autonomous_database_id: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__437a2292e23411b50bf3e77ce3aa0a89008eb3ecf9b48c379c27304a7e79b19c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b1cfc536f700a9f71dd69fd897300ebfd188553be08cfe7897602997368355c9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__07d038b7c9a756dbf74e6bbead8d1ca1e43831a40e1ba8890318e02366996f54(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfigurationDatabaseClone]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d0f962a93935517730b66eb23c607ef23b661814c2aca3ed5a771a4b26b6d248(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4c3fa6fa6cb4153cf8c150fd65429f65f1d2aea42ce29c8cd273189281b3dc81(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ac95cb8cfced142112afb6916fc0805bca9c0172bc16f1d99df06d7e00ad4fab(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b87a72f9682cca4e472fce866501a4f970ef363be20cf773425f08ed7c86826(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfigurationDatabaseClone]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__201b9c4d89a1e480e82c27b3203e0bf8071097413c16d4beac66e41fac7ea419(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14a9e5030b1fa8a58b8ffe980ec2748881cdfc1241015f4fa54d008e67a2b743(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f55cc00c5a1f4d379078403c193287f0fe156ee6367ebf03eb9113c53bbf683(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3fdf31b31312d1649272416ae0bc9e6e8deb44a363eebf593db540c5295acd6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7cf365c780921aae9e31268a58b48770785482a9756bd1a54a3bc9a3fd906ae4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationCloneToRefreshable, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b4a3f4b29fe8a7a00e4b8800df0902aabeeebf9c78654412843031c555daee40(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationCrossRegionDataGuard, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf48261325e83722e685e52ee16dfcf0e1a118b8fd320db2eb17b24c4846b3ae(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationCrossRegionDisasterRecovery, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__572ac2df86baf15e1aee741eff39464668445e5af9bc51d3b48678cc551ed2cc(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationDatabaseClone, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c5b536d0359e141f8068de057b9361c68db04fb0d2a9d00709a3043f9d06545(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8feeeb1a90ff9c45a8f2ee8f87263f7cdf27a62852d6cdf35e7b6a5d75b8e1a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d5beeb3a3961fe5c36411b95f60be05f8863fff09e5aeee47702f71d00cc0b6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee63069541da4769a9c76da3eb26cb61efa50d4e727b880036983b6f962a69cf(
    *,
    clone_type: builtins.str,
    source_autonomous_database_id: builtins.str,
    clone_table_space_list: typing.Optional[typing.Sequence[jsii.Number]] = None,
    timestamp: typing.Optional[builtins.str] = None,
    use_latest_available_backup_timestamp: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4020327e5bab6d1cd58584963942b45dd7a946236758b743cb3d07461fdd036a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__488f5c17731778e2a5c6279c9253605dcb35c1876c41ca4c16e7153450ad0d76(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc4a6e2b6937ded89c163771d0c356fad9b27781e1cef7aa907e201b477a31d7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__750589b732fcf210e4e8772e2d84f85e4e4791a73e9dd1c9cc4a1100b3ad354e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6bb6a5995356c5ee5a2902c380b44b0ef01c6ee97fa8b55a5aa8793dd7717b95(
    value: typing.List[jsii.Number],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e92cd4a20361bc0a56b65ab578832e9037496ef8bf1b2c5134c8337cd24af0e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__138cc7a83a4b13cc8f8fce523a3d91215b0225a8beaf2722d586d5973819ef5f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__876737542f6ab8de14493e619d1f97f7ac418a130209c62d2b4d34252624a42a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1778b74ccbb988d3b2429367289ce6090271dce6b4bc988272697da956488441(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__38087ee53dd650d8d5653a77c241c9704feefb5349d42f1e9c4297d6e64ab8ec(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfigurationPointInTimeRestore]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0ebf3e5737a9d82ccc95c881cb096c3e0f29b0ce13a568fb4a1d5186e34c3c3(
    *,
    autonomous_database_backup_id: builtins.str,
    clone_type: builtins.str,
    clone_table_space_list: typing.Optional[typing.Sequence[jsii.Number]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52496281183bafd8df3755ef2ba19dc9ff77fdf778768d7306dc9c9b112c0a63(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a34e5a0104bc9e86a74b6ea4673a0c27b26300507a0acccc1fb03ec162706bd9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e9c6a49e84ca7d7d99b660d772b5d44f42d288aecefdc728651a2229d8e33232(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__050a519c49eff9c537163cfbc695b67a3404dcc75da365a9ad1309101956b7d8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ac0cd7439daced8fb8b7004543a9aad6940dd789df6e5cebe149ff28fcf7a34(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11ffff4a788d3d8824fd298cbf393799f7d0f9077ebf2235c5cef7edded9ae08(
    value: typing.List[jsii.Number],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8072673f1dc15b0b987b90a92d4d3f887c6c0825b2cb9256f70f02a7ee0c36ee(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b1b8d32d17096ed04ffff21ba10d8e79ced922d347ff2b2ca62e9acfffa6a982(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseSourceConfigurationRestoreFromBackup]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4346103de47a86f02415db2a52494f917e68f92dbfe26dde26a714de8dfa3fc5(
    *,
    create: typing.Optional[builtins.str] = None,
    delete: typing.Optional[builtins.str] = None,
    update: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7bb43bfb05ec9a7de3b6f5beae182664458ef2020ee84d02a7dccd87cdee8b48(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9472a186195d61522064f994ec728ba0725388dae85501191f0b248a2be7643a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c580c33734b3ea4594d9b058c60acd9eae24b7080582ec3f12c18134d852e5d9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a10e7cb19d014023ecd205c89a0bb088a765064116589cb886098c6f5b962778(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__594fe0e89b4682da167c45ad10f21b70cebfb205fd41451e9b90d3f7309326f6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseTimeouts]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83f76358d5e282da2a41d158092ffc54588de9c4978fc033a2df00eff5518579(
    *,
    tts_bundle_url: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c18fd47094e687c26ab7d8d9f75300fb2d391836217ca8e168f2e3a8c7272173(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2873dd6d632076d911f3c6a482c3693c42ccdaba94f18b0595dec04c9158bd6d(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dcab02b3c55e75e644711aebfe23e30fddb7ea4f65ee13329af7c096decf5394(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[OdbAutonomousDatabaseTransportableTablespace]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0503514795295d54ddf741eedda5598f2590222e14a2321db619e3d213286ae6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9131c0919b6b0dcfc47d6398dd601ce768a3ca198258782f7fb6426d9245b59d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e75c38a917d506cd6f4c5eb8acc0f69bd65ad1f4bb0c3904224a309f821e757f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, OdbAutonomousDatabaseTransportableTablespace]],
) -> None:
    """Type checking stubs"""
    pass
