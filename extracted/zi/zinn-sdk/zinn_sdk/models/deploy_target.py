from enum import StrEnum


class DeployTarget(StrEnum):
    AWS_AMPLIFY = "aws_amplify"
    AWS_CLOUD = "aws_cloud"
    AZURE_SWA = "azure_swa"
    CF_PAGES = "cf_pages"
    EXTERNAL = "external"
    FLEET = "fleet"
    GCP_CLOUD = "gcp_cloud"
    GITHUB_PAGES = "github_pages"
    GITLAB_PAGES = "gitlab_pages"
    NETLIFY = "netlify"
    OWN_CLOUD = "own_cloud"
    PLESK = "plesk"
    RENDER = "render"
    TWENTYI_CLOUD = "twentyi_cloud"
    TWENTYI_SHARED = "twentyi_shared"
    TWENTYI_VPS = "twentyi_vps"
    VERCEL = "vercel"

    def __str__(self) -> str:
        return str(self.value)
