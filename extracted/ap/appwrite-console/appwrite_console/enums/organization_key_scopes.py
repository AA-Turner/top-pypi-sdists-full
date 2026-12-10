from enum import Enum


class OrganizationKeyScopes(Enum):
    PROJECTS_READ = "projects.read"
    PROJECTS_WRITE = "projects.write"
    ORGANIZATION_PROJECTS_KEYS_READ = "organization.projects.keys.read"
    ORGANIZATION_PROJECTS_KEYS_WRITE = "organization.projects.keys.write"
    MONITORS_READ = "monitors.read"
    MONITORS_WRITE = "monitors.write"
    ESCALATIONS_READ = "escalations.read"
    ESCALATIONS_WRITE = "escalations.write"
    ORGANIZATION_INSTALLATIONS_READ = "organization.installations.read"
    ORGANIZATION_INSTALLATIONS_WRITE = "organization.installations.write"
    ORGANIZATION_MEMBERSHIPS_READ = "organization.memberships.read"
    ORGANIZATION_MEMBERSHIPS_WRITE = "organization.memberships.write"
    ORGANIZATION_READ = "organization.read"
    ORGANIZATION_WRITE = "organization.write"
    DOMAINS_READ = "domains.read"
    DOMAINS_WRITE = "domains.write"
    KEYS_READ = "keys.read"
    KEYS_WRITE = "keys.write"
