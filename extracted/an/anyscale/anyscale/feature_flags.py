# Enable byod in anyscale cli.
FLAG_KEY_ENABLE_BYOD = "enable-byod"

FLAG_DEFAULT_WORKING_DIR_FOR_PROJ = "default-working-dir-for-proj"

FLAG_USE_INFRASTRUCTURE_MANAGER = "use-infrastructure-manager"

# CI-894. Per cloud: on for a cloud whose customer bucket is organized by project. The
# older working dir upload flow (`{org}/{cloud}/{jobs|scheduled_jobs|services}/` zips the
# CLI builds itself) asks for it with the cloud, then puts the zip under
# `{jobs|scheduled_jobs|services}/{project_id}/`.
FLAG_PROJECT_WORKLOAD_BUCKET_PATHS = "enable-project-workload-bucket-paths"
