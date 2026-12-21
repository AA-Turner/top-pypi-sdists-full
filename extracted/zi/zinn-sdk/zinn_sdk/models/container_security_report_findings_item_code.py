from enum import StrEnum


class ContainerSecurityReportFindingsItemCode(StrEnum):
    CORS_WILDCARD_CREDENTIALS = "cors_wildcard_credentials"
    DB_DUMP = "db_dump"
    DIRECTORY_LISTING = "directory_listing"
    DS_STORE = "ds_store"
    ENV_FILE = "env_file"
    GIT_DIR = "git_dir"
    INSECURE_COOKIE = "insecure_cookie"
    MISSING_CSP = "missing_csp"
    MISSING_FRAME_PROTECTION = "missing_frame_protection"
    MISSING_HSTS = "missing_hsts"
    MISSING_NOSNIFF = "missing_nosniff"
    MISSING_REFERRER_POLICY = "missing_referrer_policy"
    PHPINFO = "phpinfo"
    SERVER_STATUS = "server_status"
    VERSION_BANNER = "version_banner"

    def __str__(self) -> str:
        return str(self.value)
