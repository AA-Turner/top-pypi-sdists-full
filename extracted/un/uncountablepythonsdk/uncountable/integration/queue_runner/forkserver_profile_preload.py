from uncountable.integration.construct_client import preload_auth_secret_retrievals
from uncountable.integration.scan_profiles import load_profiles

for profile_metadata in load_profiles():
    preload_auth_secret_retrievals(profile_meta=profile_metadata)
