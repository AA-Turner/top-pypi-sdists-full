CREATE_OR_UPDATE_MONTE_CARLO_CONFIG_TEMPLATE_ASYNC = """
mutation createOrUpdateMonteCarloConfigTemplateAsync(
    $namespace: String!,
    $configTemplateJson: String!,
    $dryRun: Boolean,
    $misconfiguredAsWarning: Boolean,
    $resource: String,
    $createNonIngestedTables: Boolean,
    $sqlValidation: Boolean,
    $domain: String
) {
    createOrUpdateMonteCarloConfigTemplateAsync(
        configTemplateJson: $configTemplateJson,
        namespace: $namespace,
        dryRun: $dryRun,
        misconfiguredAsWarning: $misconfiguredAsWarning,
        resource: $resource,
        createNonIngestedTables: $createNonIngestedTables,
        sqlValidation: $sqlValidation,
        domain: $domain
    ) {
        response {
            updateUuid
            errorsAsJson
            warningsAsJson
        }
    }
}
"""

# Same mutation with onlyTag. Kept separate so applies without --only-tag
# don't send an argument that older servers reject.
CREATE_OR_UPDATE_MONTE_CARLO_CONFIG_TEMPLATE_ASYNC_ONLY_TAG = """
mutation createOrUpdateMonteCarloConfigTemplateAsync(
    $namespace: String!,
    $configTemplateJson: String!,
    $dryRun: Boolean,
    $misconfiguredAsWarning: Boolean,
    $resource: String,
    $createNonIngestedTables: Boolean,
    $sqlValidation: Boolean,
    $domain: String,
    $onlyTag: TagKeyValuePairInput
) {
    createOrUpdateMonteCarloConfigTemplateAsync(
        configTemplateJson: $configTemplateJson,
        namespace: $namespace,
        dryRun: $dryRun,
        misconfiguredAsWarning: $misconfiguredAsWarning,
        resource: $resource,
        createNonIngestedTables: $createNonIngestedTables,
        sqlValidation: $sqlValidation,
        domain: $domain,
        onlyTag: $onlyTag
    ) {
        response {
            updateUuid
            errorsAsJson
            warningsAsJson
        }
    }
}
"""

GET_MONTE_CARLO_CONFIG_TEMPLATE_UPDATE_STATE = """
query getMonteCarloConfigTemplateUpdateState($updateUuid: UUID!) {
    getMonteCarloConfigTemplateUpdateState(updateUuid: $updateUuid) {
        state
        resourceModifications {
            type
            description
            isSignificantChange
            diffString
            resourceType
            resourceIndex
            estimatedCredits {
                creditsPerDay
                scale
                segmentCountSource
                warnings
            }
        }
        changesApplied
        errorsAsJson
        warningsAsJson
    }
}
"""

DELETE_MONTE_CARLO_CONFIG_TEMPLATE = """
mutation deleteMonteCarloConfigTemplate($namespace: String!, $dryRun: Boolean) {
  deleteMonteCarloConfigTemplate(
    namespace: $namespace,
    dryRun: $dryRun
  ) {
    response {
      changesApplied
      numDeleted
    }
  }
}
"""
