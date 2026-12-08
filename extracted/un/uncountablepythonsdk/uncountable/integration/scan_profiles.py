import functools
from importlib import resources

from pkgs.argument_parser import CachedParser
from uncountable.core import environment
from uncountable.types import integration_server_t, job_definition_t

profile_parser = CachedParser(job_definition_t.ProfileDefinition)

_PROFILE_FILE_NAME = "profile.yaml"
_DEFAULT_PROFILE_ENV = integration_server_t.IntegrationEnvironment.PROD
_IGNORED_PROFILE_FOLDERS = ["__pycache__"]


@functools.cache
def load_profiles() -> list[job_definition_t.ProfileMetadata]:
    profiles_module = environment.get_profiles_module()
    integration_envs = environment.get_integration_envs()
    profiles = [
        entry
        for entry in resources.files(profiles_module).iterdir()
        if entry.is_dir()
        and entry.name not in _IGNORED_PROFILE_FOLDERS
        and entry.joinpath(_PROFILE_FILE_NAME).is_file()
    ]
    profile_details: list[job_definition_t.ProfileMetadata] = []
    seen_ids: set[str] = set()
    for profile_file in profiles:
        profile_name = profile_file.name
        definition = profile_parser.parse_yaml_resource(
            package=f"{profiles_module}.{profile_name}",
            resource=_PROFILE_FILE_NAME,
        )
        for job in definition.jobs:
            if job.id in seen_ids:
                raise Exception(f"multiple jobs or services with id {job.id}")
            seen_ids.add(job.id)
        services = definition.services if definition.services is not None else []
        for service in services:
            if service.id in seen_ids:
                raise Exception(f"multiple jobs or services with id {service.id}")
            seen_ids.add(service.id)

        if definition.environments is not None:
            for integration_env in integration_envs:
                environment_config = definition.environments.get(integration_env)
                if environment_config is not None:
                    profile_details.append(
                        job_definition_t.ProfileMetadata(
                            name=profile_name,
                            jobs=definition.jobs,
                            services=services,
                            base_url=environment_config.base_url,
                            integration_server_base_url=environment_config.integration_server_base_url,
                            app_base_url=environment_config.app_base_url,
                            auth_retrieval=environment_config.auth_retrieval,
                            client_options=environment_config.client_options,
                        )
                    )
        elif _DEFAULT_PROFILE_ENV in integration_envs:
            assert (
                definition.base_url is not None
                and definition.auth_retrieval is not None
            ), f"define environments in {_PROFILE_FILE_NAME} for {profile_name}"
            profile_details.append(
                job_definition_t.ProfileMetadata(
                    name=profile_name,
                    jobs=definition.jobs,
                    services=services,
                    base_url=definition.base_url,
                    integration_server_base_url=definition.integration_server_base_url,
                    app_base_url=definition.app_base_url,
                    auth_retrieval=definition.auth_retrieval,
                    client_options=definition.client_options,
                )
            )
    return profile_details
