from __future__ import annotations

from pkgutil import extend_path
__path__ = extend_path(__path__, __name__)

import abc
import builtins
import datetime
import enum
import importlib as _importlib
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

    import constructs as _constructs_77d1e7e8
    import projen as _projen_04054675
    import projen.github.workflows as _workflows_2b7f1587
    import projen.vscode as _vscode_b521b30a
else:

    _constructs_77d1e7e8 = _LazyImport("constructs")
    _projen_04054675 = _LazyImport("projen")
    _vscode_b521b30a = _LazyImport("projen.vscode")
    _workflows_2b7f1587 = _LazyImport("projen.github.workflows")


class ActionRefs(metaclass=jsii.JSIIMeta, jsii_type="projen.github.ActionRefs"):
    '''(experimental) Fully qualified references (``owner/repo@ref``) for GitHub Actions.

    Use these when authoring workflow steps, so that every step references a
    reviewed action version.

    :stability: experimental
    '''

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_CHECKOUT")
    @builtins.classmethod
    def ACTIONS_CHECKOUT(cls) -> builtins.str:
        '''(experimental) actions/checkout at v7.0.1.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_CHECKOUT"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_CREATE_GITHUB_APP_TOKEN")
    @builtins.classmethod
    def ACTIONS_CREATE_GITHUB_APP_TOKEN(cls) -> builtins.str:
        '''(experimental) actions/create-github-app-token at v3.4.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_CREATE_GITHUB_APP_TOKEN"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_DEPENDENCY_REVIEW_ACTION")
    @builtins.classmethod
    def ACTIONS_DEPENDENCY_REVIEW_ACTION(cls) -> builtins.str:
        '''(experimental) actions/dependency-review-action at v5.0.1 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_DEPENDENCY_REVIEW_ACTION"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_DOWNLOAD_ARTIFACT")
    @builtins.classmethod
    def ACTIONS_DOWNLOAD_ARTIFACT(cls) -> builtins.str:
        '''(experimental) actions/download-artifact at v8.0.2.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_DOWNLOAD_ARTIFACT"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_GITHUB_SCRIPT")
    @builtins.classmethod
    def ACTIONS_GITHUB_SCRIPT(cls) -> builtins.str:
        '''(experimental) actions/github-script at v9.0.0.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_GITHUB_SCRIPT"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_SETUP_DOTNET")
    @builtins.classmethod
    def ACTIONS_SETUP_DOTNET(cls) -> builtins.str:
        '''(experimental) actions/setup-dotnet at v6.1.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_SETUP_DOTNET"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_SETUP_GO")
    @builtins.classmethod
    def ACTIONS_SETUP_GO(cls) -> builtins.str:
        '''(experimental) actions/setup-go at v7.1.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_SETUP_GO"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_SETUP_JAVA")
    @builtins.classmethod
    def ACTIONS_SETUP_JAVA(cls) -> builtins.str:
        '''(experimental) actions/setup-java at v6.3.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_SETUP_JAVA"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_SETUP_NODE")
    @builtins.classmethod
    def ACTIONS_SETUP_NODE(cls) -> builtins.str:
        '''(experimental) actions/setup-node at v7.2.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_SETUP_NODE"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_SETUP_PYTHON")
    @builtins.classmethod
    def ACTIONS_SETUP_PYTHON(cls) -> builtins.str:
        '''(experimental) actions/setup-python at v7.1.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_SETUP_PYTHON"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_STALE")
    @builtins.classmethod
    def ACTIONS_STALE(cls) -> builtins.str:
        '''(experimental) actions/stale at v11.0.0 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_STALE"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="ACTIONS_UPLOAD_ARTIFACT")
    @builtins.classmethod
    def ACTIONS_UPLOAD_ARTIFACT(cls) -> builtins.str:
        '''(experimental) actions/upload-artifact at v7.0.2.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "ACTIONS_UPLOAD_ARTIFACT"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="AMANNN_ACTION_SEMANTIC_PULL_REQUEST")
    @builtins.classmethod
    def AMANNN_ACTION_SEMANTIC_PULL_REQUEST(cls) -> builtins.str:
        '''(experimental) amannn/action-semantic-pull-request at v6.1.4 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "AMANNN_ACTION_SEMANTIC_PULL_REQUEST"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="AWS_ACTIONS_CONFIGURE_AWS_CREDENTIALS")
    @builtins.classmethod
    def AWS_ACTIONS_CONFIGURE_AWS_CREDENTIALS(cls) -> builtins.str:
        '''(experimental) aws-actions/configure-aws-credentials at v6.3.2 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "AWS_ACTIONS_CONFIGURE_AWS_CREDENTIALS"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="CODECOV_CODECOV_ACTION")
    @builtins.classmethod
    def CODECOV_CODECOV_ACTION(cls) -> builtins.str:
        '''(experimental) codecov/codecov-action at v7.1.1 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "CODECOV_CODECOV_ACTION"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="OVEN_SH_SETUP_BUN")
    @builtins.classmethod
    def OVEN_SH_SETUP_BUN(cls) -> builtins.str:
        '''(experimental) oven-sh/setup-bun at v2.2.0.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "OVEN_SH_SETUP_BUN"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="PETER_EVANS_CREATE_PULL_REQUEST")
    @builtins.classmethod
    def PETER_EVANS_CREATE_PULL_REQUEST(cls) -> builtins.str:
        '''(experimental) peter-evans/create-pull-request at v8.1.4 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "PETER_EVANS_CREATE_PULL_REQUEST"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="PNPM_ACTION_SETUP")
    @builtins.classmethod
    def PNPM_ACTION_SETUP(cls) -> builtins.str:
        '''(experimental) pnpm/action-setup at v6.1.1 (immutable).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "PNPM_ACTION_SETUP"))

    @jsii.python.classproperty
    @jsii.member(jsii_name="SQREN_BACKPORT_GITHUB_ACTION")
    @builtins.classmethod
    def SQREN_BACKPORT_GITHUB_ACTION(cls) -> builtins.str:
        '''(experimental) sqren/backport-github-action at v12.0.4.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.sget(cls, "SQREN_BACKPORT_GITHUB_ACTION"))


class AutoApprove(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.AutoApprove",
):
    '''(experimental) Auto approve pull requests that meet a criteria.

    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
        credentials: typing.Optional["GithubCredentials"] = None,
        label: typing.Optional[builtins.str] = None,
        secret: typing.Optional[builtins.str] = None,
        sources: typing.Optional[typing.Sequence["PullRequestSource"]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param github: -
        :param allowed_usernames: (deprecated) Only pull requests authored by these Github usernames will be auto-approved. An empty list approves pull requests from any user. Default: ['github-actions[bot]']
        :param credentials: (experimental) The credentials used to approve pull requests. Github forbids an identity to approve its own pull request. These credentials must belong to a different identity than the one creating the pull requests. Use ``environment`` on the credentials to restrict which branches can access them. Default: - the workflow's ``GITHUB_TOKEN``
        :param label: (experimental) Only pull requests with this label will be auto-approved. This is required in addition to matching one of the ``sources``. Default: 'auto-approve'
        :param secret: (deprecated) A GitHub secret name which contains a GitHub Access Token with write permissions for the ``pull_request`` scope. This token is used to approve pull requests. Github forbids an identity to approve its own pull request. If your project produces automated pull requests using the Github default token - {@link https://docs.github.com/en/actions/reference/authentication-in-a-workflow | ``GITHUB_TOKEN``} - that you would like auto approved, such as when using the ``depsUpgrade`` property in ``NodeProjectOptions``, then you must use a different token here. Default: "GITHUB_TOKEN"
        :param sources: (experimental) Only pull requests from one of these sources will be auto-approved. Components that create pull requests can add more sources with ``AutoApprove.addSource()``. Providing sources, either here or with ``addSource()``, replaces the default source. Default: [PullRequestSource.fromUsers({ logins: ["github-actions[bot]"] })]
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b9950225018303493365be2cb651e0d7d64a1e6439bed8efe63e4e98ab101e8a)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = AutoApproveOptions(
            allowed_usernames=allowed_usernames,
            credentials=credentials,
            label=label,
            secret=secret,
            sources=sources,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [github, options])

    @jsii.member(jsii_name="addSource")
    def add_source(self, source: "PullRequestSource") -> None:
        '''(experimental) Auto-approve pull requests from this source, in addition to the configured sources.

        Adding a source replaces the default source.

        :param source: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b8023d0b7156c8eb2a1e3a8a12621b907db983d764ee63436bcf0af586b5f70)
            check_type(argname="argument source", value=source, expected_type=type_hints["source"])
        return typing.cast(None, jsii.invoke(self, "addSource", [source]))

    @builtins.property
    @jsii.member(jsii_name="label")
    def label(self) -> builtins.str:
        '''
        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "label"))


@jsii.data_type(
    jsii_type="projen.github.AutoApproveOptions",
    jsii_struct_bases=[_projen_04054675.RunsOnOptions],
    name_mapping={
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "allowed_usernames": "allowedUsernames",
        "credentials": "credentials",
        "label": "label",
        "secret": "secret",
        "sources": "sources",
    },
)
class AutoApproveOptions(_projen_04054675.RunsOnOptions):
    def __init__(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
        credentials: typing.Optional["GithubCredentials"] = None,
        label: typing.Optional[builtins.str] = None,
        secret: typing.Optional[builtins.str] = None,
        sources: typing.Optional[typing.Sequence["PullRequestSource"]] = None,
    ) -> None:
        '''(experimental) Options for 'AutoApprove'.

        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param allowed_usernames: (deprecated) Only pull requests authored by these Github usernames will be auto-approved. An empty list approves pull requests from any user. Default: ['github-actions[bot]']
        :param credentials: (experimental) The credentials used to approve pull requests. Github forbids an identity to approve its own pull request. These credentials must belong to a different identity than the one creating the pull requests. Use ``environment`` on the credentials to restrict which branches can access them. Default: - the workflow's ``GITHUB_TOKEN``
        :param label: (experimental) Only pull requests with this label will be auto-approved. This is required in addition to matching one of the ``sources``. Default: 'auto-approve'
        :param secret: (deprecated) A GitHub secret name which contains a GitHub Access Token with write permissions for the ``pull_request`` scope. This token is used to approve pull requests. Github forbids an identity to approve its own pull request. If your project produces automated pull requests using the Github default token - {@link https://docs.github.com/en/actions/reference/authentication-in-a-workflow | ``GITHUB_TOKEN``} - that you would like auto approved, such as when using the ``depsUpgrade`` property in ``NodeProjectOptions``, then you must use a different token here. Default: "GITHUB_TOKEN"
        :param sources: (experimental) Only pull requests from one of these sources will be auto-approved. Components that create pull requests can add more sources with ``AutoApprove.addSource()``. Providing sources, either here or with ``addSource()``, replaces the default source. Default: [PullRequestSource.fromUsers({ logins: ["github-actions[bot]"] })]

        :stability: experimental
        '''
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f9c4613bc56be10f461d808c77225c1917fcd25ebccedbc39aa410ff163ca51)
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument allowed_usernames", value=allowed_usernames, expected_type=type_hints["allowed_usernames"])
            check_type(argname="argument credentials", value=credentials, expected_type=type_hints["credentials"])
            check_type(argname="argument label", value=label, expected_type=type_hints["label"])
            check_type(argname="argument secret", value=secret, expected_type=type_hints["secret"])
            check_type(argname="argument sources", value=sources, expected_type=type_hints["sources"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if allowed_usernames is not None:
            self._values["allowed_usernames"] = allowed_usernames
        if credentials is not None:
            self._values["credentials"] = credentials
        if label is not None:
            self._values["label"] = label
        if secret is not None:
            self._values["secret"] = secret
        if sources is not None:
            self._values["sources"] = sources

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def allowed_usernames(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(deprecated) Only pull requests authored by these Github usernames will be auto-approved.

        An empty list approves pull requests from any user.

        :default: ['github-actions[bot]']

        :deprecated: Use ``sources`` with ``PullRequestSource.fromUsers({ logins })`` instead.

        :stability: deprecated
        '''
        result = self._values.get("allowed_usernames")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def credentials(self) -> typing.Optional["GithubCredentials"]:
        '''(experimental) The credentials used to approve pull requests.

        Github forbids an identity to approve its own pull request.
        These credentials must belong to a different identity than the one creating the pull requests.
        Use ``environment`` on the credentials to restrict which branches can access them.

        :default: - the workflow's ``GITHUB_TOKEN``

        :stability: experimental
        '''
        result = self._values.get("credentials")
        return typing.cast(typing.Optional["GithubCredentials"], result)

    @builtins.property
    def label(self) -> typing.Optional[builtins.str]:
        '''(experimental) Only pull requests with this label will be auto-approved.

        This is required in addition to matching one of the ``sources``.

        :default: 'auto-approve'

        :stability: experimental
        '''
        result = self._values.get("label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def secret(self) -> typing.Optional[builtins.str]:
        '''(deprecated) A GitHub secret name which contains a GitHub Access Token with write permissions for the ``pull_request`` scope.

        This token is used to approve pull requests.

        Github forbids an identity to approve its own pull request.
        If your project produces automated pull requests using the Github default token -
        {@link https://docs.github.com/en/actions/reference/authentication-in-a-workflow | ``GITHUB_TOKEN``}

        - that you would like auto approved, such as when using the ``depsUpgrade`` property in
          ``NodeProjectOptions``, then you must use a different token here.

        :default: "GITHUB_TOKEN"

        :deprecated: Use ``credentials`` with ``GithubCredentials.fromPersonalAccessToken({ secret })`` instead.

        :stability: deprecated
        '''
        result = self._values.get("secret")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def sources(self) -> typing.Optional[typing.List["PullRequestSource"]]:
        '''(experimental) Only pull requests from one of these sources will be auto-approved.

        Components that create pull requests can add more sources with ``AutoApprove.addSource()``.
        Providing sources, either here or with ``addSource()``, replaces the default source.

        :default: [PullRequestSource.fromUsers({ logins: ["github-actions[bot]"] })]

        :stability: experimental
        '''
        result = self._values.get("sources")
        return typing.cast(typing.Optional[typing.List["PullRequestSource"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "AutoApproveOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class AutoMerge(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.AutoMerge",
):
    '''(experimental) Automatically merge Pull Requests using Mergify.

    .. epigraph::

       [!NOTE]
       GitHub now natively provides the same features, so you don't need Mergify
       anymore. See ``GitHubOptions.mergeQueue`` and ``MergeQueueOptions.autoQueue``.

    If ``buildJob`` is specified, the specified GitHub workflow job ID is required
    to succeed in order for the PR to be merged.

    ``approvedReviews`` specified the number of code review approvals required for
    the PR to be merged.

    :see: https://mergify.com/
    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        approved_reviews: typing.Optional[jsii.Number] = None,
        blocking_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        queue_name: typing.Optional[builtins.str] = None,
        rule_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param github: -
        :param approved_reviews: (experimental) Number of approved code reviews. Default: 1
        :param blocking_labels: (experimental) List of labels that will prevent auto-merging. Default: ['do-not-merge']
        :param queue_name: (experimental) Name of the mergify queue. Default: 'default'
        :param rule_name: (experimental) Name of the mergify rule. Default: 'Automatic merge on approval and successful build'

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a125392ca9d07df0a091430c42a2b3667d34352f1988581c1a676ea6b97b23ee)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = AutoMergeOptions(
            approved_reviews=approved_reviews,
            blocking_labels=blocking_labels,
            queue_name=queue_name,
            rule_name=rule_name,
        )

        jsii.create(self.__class__, self, [github, options])

    @jsii.member(jsii_name="addConditions")
    def add_conditions(self, *conditions: builtins.str) -> None:
        '''(experimental) Adds conditions to the auto merge rule.

        :param conditions: The conditions to add (mergify syntax).

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7fc6f0a71e209ec5af66ae78f6e33286352ce740d2b4f5322d49235524925962)
            check_type(argname="argument conditions", value=conditions, expected_type=typing.Tuple[type_hints["conditions"], ...]) # pyright: ignore [reportGeneralTypeIssues]
        return typing.cast(None, jsii.invoke(self, "addConditions", [*conditions]))

    @jsii.member(jsii_name="addConditionsLater")
    def add_conditions_later(self, later: "IAddConditionsLater") -> None:
        '''(experimental) Adds conditions that will be rendered only during synthesis.

        :param later: The later.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d31a0b1fd99df9d992f0152c47af38a540e5f5ced1936de9b0aa46f305ec5355)
            check_type(argname="argument later", value=later, expected_type=type_hints["later"])
        return typing.cast(None, jsii.invoke(self, "addConditionsLater", [later]))


@jsii.data_type(
    jsii_type="projen.github.AutoMergeOptions",
    jsii_struct_bases=[],
    name_mapping={
        "approved_reviews": "approvedReviews",
        "blocking_labels": "blockingLabels",
        "queue_name": "queueName",
        "rule_name": "ruleName",
    },
)
class AutoMergeOptions:
    def __init__(
        self,
        *,
        approved_reviews: typing.Optional[jsii.Number] = None,
        blocking_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        queue_name: typing.Optional[builtins.str] = None,
        rule_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param approved_reviews: (experimental) Number of approved code reviews. Default: 1
        :param blocking_labels: (experimental) List of labels that will prevent auto-merging. Default: ['do-not-merge']
        :param queue_name: (experimental) Name of the mergify queue. Default: 'default'
        :param rule_name: (experimental) Name of the mergify rule. Default: 'Automatic merge on approval and successful build'

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a8ab02e50aae05e5a55d4a4adc4369d19ed7205ed83b7ca13d32b3d6250e676a)
            check_type(argname="argument approved_reviews", value=approved_reviews, expected_type=type_hints["approved_reviews"])
            check_type(argname="argument blocking_labels", value=blocking_labels, expected_type=type_hints["blocking_labels"])
            check_type(argname="argument queue_name", value=queue_name, expected_type=type_hints["queue_name"])
            check_type(argname="argument rule_name", value=rule_name, expected_type=type_hints["rule_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if approved_reviews is not None:
            self._values["approved_reviews"] = approved_reviews
        if blocking_labels is not None:
            self._values["blocking_labels"] = blocking_labels
        if queue_name is not None:
            self._values["queue_name"] = queue_name
        if rule_name is not None:
            self._values["rule_name"] = rule_name

    @builtins.property
    def approved_reviews(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Number of approved code reviews.

        :default: 1

        :stability: experimental
        '''
        result = self._values.get("approved_reviews")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def blocking_labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of labels that will prevent auto-merging.

        :default: ['do-not-merge']

        :stability: experimental
        '''
        result = self._values.get("blocking_labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def queue_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the mergify queue.

        :default: 'default'

        :stability: experimental
        '''
        result = self._values.get("queue_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def rule_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the mergify rule.

        :default: 'Automatic merge on approval and successful build'

        :stability: experimental
        '''
        result = self._values.get("rule_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "AutoMergeOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class AutoQueue(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.AutoQueue",
):
    '''(experimental) Automatically add pull requests to the merge queue PRs will be merged once they pass required checks.

    :stability: experimental
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        *,
        allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        merge_method: typing.Optional["MergeMethod"] = None,
        projen_credentials: typing.Optional["GithubCredentials"] = None,
        target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param scope: -
        :param allowed_usernames: (experimental) Only pull requests authored by these Github usernames will have auto-queue enabled. Default: - pull requests from all users are eligible for auto-queuing
        :param labels: (experimental) Only pull requests with one of this labels will have auto-queue enabled. Default: - all pull requests are eligible for auto-queueing
        :param merge_method: (experimental) The method used to add the PR to the merge queue Any branch protection rules must allow this merge method. Default: MergeMethod.SQUASH
        :param projen_credentials: (experimental) Choose a method for authenticating with GitHub to enable auto-queue on pull requests. The workflow cannot use a default github token. Queuing a PR with the default token will not trigger any merge queue workflows, which results in the PR just not getting merged at all. Default: - uses credentials from the GitHub component
        :param target_branches: (experimental) The branch names that we should auto-queue for. This set of branches should be a subset of ``MergeQueueOptions.targetBranches``. .. epigraph:: [!IMPORTANT] Be sure not to enable ``autoQueue`` for branches that don't have branch rules with merge requirements set up, otherwise new PRs will be merged immediately after creating without a chance for review. Even worse, if you have any PRs that get merged without human review, like dependency upgrades, an attacker can have quickly automerge their own PR into the automerged dependency upgrade PR! Automatically merging a set of Stacked PRs If you set this to ``['main']`` (the default) you can automatically merge a set of Stacked PRs in the right order. It works like this: - Create PR #1 from branch ``a``, targeting ``main``. - Create PR #2 from branch ``b``, targeting branch ``a``. - Create PR #3 from branch ``c``, targeting branch ``b``. Initially, PR #1 will be set to auto-merge, PRs #2 and #3 will not. Once PR #1 passes all of its requirements it will merge. That will delete branch ``a`` and change the target branch of PR #2 change to ``main``. At that point, auto-queueing will switch on for PR #2 and it gets merged, etc. .. epigraph:: [!IMPORTANT] This component will never disable AutoMerge, only enable it. So if a PR is initially targeted at one of the branches in this list, and then subsequently retargeted to another branch, *AutoMerge is not automatically turned off*. Default: ['main']
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d1a61bf6b1de263219ae71fb7c610ca1482abce41103e188b62ebe38e0314b58)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
        options = AutoQueueOptions(
            allowed_usernames=allowed_usernames,
            labels=labels,
            merge_method=merge_method,
            projen_credentials=projen_credentials,
            target_branches=target_branches,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [scope, options])


@jsii.data_type(
    jsii_type="projen.github.AutoQueueOptions",
    jsii_struct_bases=[_projen_04054675.RunsOnOptions],
    name_mapping={
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "allowed_usernames": "allowedUsernames",
        "labels": "labels",
        "merge_method": "mergeMethod",
        "projen_credentials": "projenCredentials",
        "target_branches": "targetBranches",
    },
)
class AutoQueueOptions(_projen_04054675.RunsOnOptions):
    def __init__(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        merge_method: typing.Optional["MergeMethod"] = None,
        projen_credentials: typing.Optional["GithubCredentials"] = None,
        target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for 'AutoQueue'.

        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param allowed_usernames: (experimental) Only pull requests authored by these Github usernames will have auto-queue enabled. Default: - pull requests from all users are eligible for auto-queuing
        :param labels: (experimental) Only pull requests with one of this labels will have auto-queue enabled. Default: - all pull requests are eligible for auto-queueing
        :param merge_method: (experimental) The method used to add the PR to the merge queue Any branch protection rules must allow this merge method. Default: MergeMethod.SQUASH
        :param projen_credentials: (experimental) Choose a method for authenticating with GitHub to enable auto-queue on pull requests. The workflow cannot use a default github token. Queuing a PR with the default token will not trigger any merge queue workflows, which results in the PR just not getting merged at all. Default: - uses credentials from the GitHub component
        :param target_branches: (experimental) The branch names that we should auto-queue for. This set of branches should be a subset of ``MergeQueueOptions.targetBranches``. .. epigraph:: [!IMPORTANT] Be sure not to enable ``autoQueue`` for branches that don't have branch rules with merge requirements set up, otherwise new PRs will be merged immediately after creating without a chance for review. Even worse, if you have any PRs that get merged without human review, like dependency upgrades, an attacker can have quickly automerge their own PR into the automerged dependency upgrade PR! Automatically merging a set of Stacked PRs If you set this to ``['main']`` (the default) you can automatically merge a set of Stacked PRs in the right order. It works like this: - Create PR #1 from branch ``a``, targeting ``main``. - Create PR #2 from branch ``b``, targeting branch ``a``. - Create PR #3 from branch ``c``, targeting branch ``b``. Initially, PR #1 will be set to auto-merge, PRs #2 and #3 will not. Once PR #1 passes all of its requirements it will merge. That will delete branch ``a`` and change the target branch of PR #2 change to ``main``. At that point, auto-queueing will switch on for PR #2 and it gets merged, etc. .. epigraph:: [!IMPORTANT] This component will never disable AutoMerge, only enable it. So if a PR is initially targeted at one of the branches in this list, and then subsequently retargeted to another branch, *AutoMerge is not automatically turned off*. Default: ['main']

        :stability: experimental
        '''
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f138097d225158d553505a4839bf1c114c4a0e41bc55b7d24234176015382a5d)
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument allowed_usernames", value=allowed_usernames, expected_type=type_hints["allowed_usernames"])
            check_type(argname="argument labels", value=labels, expected_type=type_hints["labels"])
            check_type(argname="argument merge_method", value=merge_method, expected_type=type_hints["merge_method"])
            check_type(argname="argument projen_credentials", value=projen_credentials, expected_type=type_hints["projen_credentials"])
            check_type(argname="argument target_branches", value=target_branches, expected_type=type_hints["target_branches"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if allowed_usernames is not None:
            self._values["allowed_usernames"] = allowed_usernames
        if labels is not None:
            self._values["labels"] = labels
        if merge_method is not None:
            self._values["merge_method"] = merge_method
        if projen_credentials is not None:
            self._values["projen_credentials"] = projen_credentials
        if target_branches is not None:
            self._values["target_branches"] = target_branches

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def allowed_usernames(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Only pull requests authored by these Github usernames will have auto-queue enabled.

        :default: - pull requests from all users are eligible for auto-queuing

        :stability: experimental
        '''
        result = self._values.get("allowed_usernames")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Only pull requests with one of this labels will have auto-queue enabled.

        :default: - all pull requests are eligible for auto-queueing

        :stability: experimental
        '''
        result = self._values.get("labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def merge_method(self) -> typing.Optional["MergeMethod"]:
        '''(experimental) The method used to add the PR to the merge queue Any branch protection rules must allow this merge method.

        :default: MergeMethod.SQUASH

        :stability: experimental
        '''
        result = self._values.get("merge_method")
        return typing.cast(typing.Optional["MergeMethod"], result)

    @builtins.property
    def projen_credentials(self) -> typing.Optional["GithubCredentials"]:
        '''(experimental) Choose a method for authenticating with GitHub to enable auto-queue on pull requests.

        The workflow cannot use a default github token. Queuing a PR
        with the default token will not trigger any merge queue workflows,
        which results in the PR just not getting merged at all.

        :default: - uses credentials from the GitHub component

        :see: https://projen.io/docs/integrations/github/
        :stability: experimental
        '''
        result = self._values.get("projen_credentials")
        return typing.cast(typing.Optional["GithubCredentials"], result)

    @builtins.property
    def target_branches(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The branch names that we should auto-queue for.

        This set of branches should be a subset of ``MergeQueueOptions.targetBranches``.
        .. epigraph::

           [!IMPORTANT]
           Be sure not to enable ``autoQueue`` for branches that don't have branch rules
           with merge requirements set up, otherwise new PRs will be merged
           immediately after creating without a chance for review. Even worse, if you
           have any PRs that get merged without human review, like dependency upgrades,
           an attacker can have quickly automerge their own PR into the automerged
           dependency upgrade PR!


        Automatically merging a set of Stacked PRs

        If you set this to ``['main']`` (the default) you can automatically merge a
        set of Stacked PRs in the right order. It works like this:

        - Create PR #1 from branch ``a``, targeting ``main``.
        - Create PR #2 from branch ``b``, targeting branch ``a``.
        - Create PR #3 from branch ``c``, targeting branch ``b``.

        Initially, PR #1 will be set to auto-merge, PRs #2 and #3 will not.

        Once PR #1 passes all of its requirements it will merge. That will delete
        branch ``a`` and change  the target branch of PR #2 change to ``main``. At that
        point, auto-queueing will switch on for PR #2 and it gets merged, etc.
        .. epigraph::

           [!IMPORTANT]
           This component will never disable AutoMerge, only enable it. So if a PR is
           initially targeted at one of the branches in this list, and then
           subsequently retargeted to another branch, *AutoMerge is not
           automatically turned off*.

        :default: ['main']

        :stability: experimental
        '''
        result = self._values.get("target_branches")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "AutoQueueOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.CheckoutOptions",
    jsii_struct_bases=[_workflows_2b7f1587.JobStepConfiguration],
    name_mapping={
        "env": "env",
        "id": "id",
        "if_": "if",
        "name": "name",
        "shell": "shell",
        "working_directory": "workingDirectory",
        "background": "background",
        "cancel": "cancel",
        "continue_on_error": "continueOnError",
        "parallel": "parallel",
        "timeout_minutes": "timeoutMinutes",
        "wait": "wait",
        "wait_all": "waitAll",
        "with_": "with",
    },
)
class CheckoutOptions(_workflows_2b7f1587.JobStepConfiguration):
    def __init__(
        self,
        *,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        with_: typing.Optional[typing.Union["CheckoutWith", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param with_: (experimental) Options for ``checkout``.

        :stability: experimental
        '''
        if isinstance(with_, dict):
            with_ = CheckoutWith(**with_)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a17b4445d77135e079ad1d957d41f1a5ade398e6b6ba84b471b26b6adab221ac)
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument if_", value=if_, expected_type=type_hints["if_"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument shell", value=shell, expected_type=type_hints["shell"])
            check_type(argname="argument working_directory", value=working_directory, expected_type=type_hints["working_directory"])
            check_type(argname="argument background", value=background, expected_type=type_hints["background"])
            check_type(argname="argument cancel", value=cancel, expected_type=type_hints["cancel"])
            check_type(argname="argument continue_on_error", value=continue_on_error, expected_type=type_hints["continue_on_error"])
            check_type(argname="argument parallel", value=parallel, expected_type=type_hints["parallel"])
            check_type(argname="argument timeout_minutes", value=timeout_minutes, expected_type=type_hints["timeout_minutes"])
            check_type(argname="argument wait", value=wait, expected_type=type_hints["wait"])
            check_type(argname="argument wait_all", value=wait_all, expected_type=type_hints["wait_all"])
            check_type(argname="argument with_", value=with_, expected_type=type_hints["with_"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if env is not None:
            self._values["env"] = env
        if id is not None:
            self._values["id"] = id
        if if_ is not None:
            self._values["if_"] = if_
        if name is not None:
            self._values["name"] = name
        if shell is not None:
            self._values["shell"] = shell
        if working_directory is not None:
            self._values["working_directory"] = working_directory
        if background is not None:
            self._values["background"] = background
        if cancel is not None:
            self._values["cancel"] = cancel
        if continue_on_error is not None:
            self._values["continue_on_error"] = continue_on_error
        if parallel is not None:
            self._values["parallel"] = parallel
        if timeout_minutes is not None:
            self._values["timeout_minutes"] = timeout_minutes
        if wait is not None:
            self._values["wait"] = wait
        if wait_all is not None:
            self._values["wait_all"] = wait_all
        if with_ is not None:
            self._values["with_"] = with_

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Sets environment variables for steps to use in the runner environment.

        You can also set environment variables for the entire workflow or a job.

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def id(self) -> typing.Optional[builtins.str]:
        '''(experimental) A unique identifier for the step.

        You can use the id to reference the
        step in contexts.

        :stability: experimental
        '''
        result = self._values.get("id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def if_(self) -> typing.Optional[builtins.str]:
        '''(experimental) You can use the if conditional to prevent a job from running unless a condition is met.

        You can use any supported context and expression to
        create a conditional.

        :stability: experimental
        '''
        result = self._values.get("if_")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) A name for your step to display on GitHub.

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def shell(self) -> typing.Optional[builtins.str]:
        '''(experimental) Overrides the default shell settings in the runner's operating system and the job's default.

        Refer to GitHub documentation for allowed values.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsshell
        :stability: experimental
        '''
        result = self._values.get("shell")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def working_directory(self) -> typing.Optional[builtins.str]:
        '''(experimental) Specifies a working directory for a step.

        Overrides a job's working directory.

        :stability: experimental
        '''
        result = self._values.get("working_directory")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def background(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish.

        Use for long-running processes, such as
        databases, servers, or monitoring tasks, that need to run alongside other
        steps.

        Synchronize with background steps later using ``wait`` or ``waitAll``, or
        stop them with ``cancel``. Give the step an ``id`` so it can be referenced.

        A maximum of 10 background steps can run concurrently in a single job;
        additional background steps are queued until a slot is free.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsbackground
        :stability: experimental
        '''
        result = self._values.get("background")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def cancel(self) -> typing.Optional[builtins.str]:
        '''(experimental) Gracefully terminates a running background step, referenced by its ``id``.

        The runner sends the step's process a termination signal (SIGTERM) so it
        can clean up, and forcibly stops it (SIGKILL) if it does not exit within
        a short grace period.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepscancel
        :stability: experimental
        '''
        result = self._values.get("cancel")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def continue_on_error(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Prevents a job from failing when a step fails.

        Set to true to allow a job
        to pass when this step fails.

        :stability: experimental
        '''
        result = self._values.get("continue_on_error")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def parallel(self) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing.

        This is shorthand for declaring each step with
        ``background: true`` followed by a ``wait`` step.

        Use this when you have a self-contained group of independent steps that
        can all run at the same time and don't need to be referenced
        individually. Use ``background`` instead when you need finer control, such
        as starting a long-running process that stays up while later steps run.

        Each step in the group is subject to the same 10-step concurrency limit
        as other background steps. Cannot be used inside a composite action.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsparallel
        :stability: experimental
        '''
        result = self._values.get("parallel")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def timeout_minutes(self) -> typing.Optional[jsii.Number]:
        '''(experimental) The maximum number of minutes to run the step before killing the process.

        :stability: experimental
        '''
        result = self._values.get("timeout_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def wait(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for.

        This step performs no work itself; it only blocks until the referenced
        background steps finish. If a referenced background step failed, the
        ``wait`` step fails too.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait
        :stability: experimental
        '''
        result = self._values.get("wait")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def wait_all(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Pauses the job until all active background steps complete.

        Fails if any
        of the background steps it waits on failed, unless ``continueOnError`` is
        set on this step.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait-all
        :stability: experimental
        '''
        result = self._values.get("wait_all")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def with_(self) -> typing.Optional["CheckoutWith"]:
        '''(experimental) Options for ``checkout``.

        :stability: experimental
        '''
        result = self._values.get("with_")
        return typing.cast(typing.Optional["CheckoutWith"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "CheckoutOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.CheckoutSubmodules")
class CheckoutSubmodules(enum.Enum):
    '''(experimental) Whether to checkout Git submodules in CI workflows.

    :stability: experimental
    '''

    DISABLED = "DISABLED"
    '''(experimental) Don't checkout submodules.

    :stability: experimental
    '''
    ENABLED = "ENABLED"
    '''(experimental) Checkout only top-level submodules.

    :stability: experimental
    '''
    RECURSIVE = "RECURSIVE"
    '''(experimental) Checkout submodules recursively.

    :stability: experimental
    '''


@jsii.data_type(
    jsii_type="projen.github.CheckoutWith",
    jsii_struct_bases=[],
    name_mapping={
        "allow_unsafe_pr_checkout": "allowUnsafePrCheckout",
        "fetch_depth": "fetchDepth",
        "lfs": "lfs",
        "path": "path",
        "ref": "ref",
        "repository": "repository",
        "submodules": "submodules",
        "token": "token",
    },
)
class CheckoutWith:
    def __init__(
        self,
        *,
        allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
        fetch_depth: typing.Optional[jsii.Number] = None,
        lfs: typing.Optional[builtins.bool] = None,
        path: typing.Optional[builtins.str] = None,
        ref: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        submodules: typing.Optional["CheckoutSubmodules"] = None,
        token: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for ``checkout``.

        :param allow_unsafe_pr_checkout: (experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow. Only enable this if the workflow never executes the checked out code. Default: false
        :param fetch_depth: (experimental) Number of commits to fetch. 0 indicates all history for all branches and tags. Default: 1
        :param lfs: (experimental) Whether LFS is enabled for the GitHub repository. Default: false
        :param path: (experimental) Relative path under $GITHUB_WORKSPACE to place the repository. Default: - $GITHUB_WORKSPACE
        :param ref: (experimental) Branch or tag name. Default: - the default branch is implicitly used
        :param repository: (experimental) The repository (owner/repo) to use. Default: - the default repository is implicitly used
        :param submodules: (experimental) Whether to checkout Git submodules. Default: CheckoutSubmodules.DISABLED
        :param token: (experimental) A GitHub token to use when checking out the repository. If the intent is to push changes back to the branch, then you must use a PAT with ``repo`` (and possibly ``workflows``) permissions. Default: - the default GITHUB_TOKEN is implicitly used

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__57379070911f0df36ef38a23c138780de73f270c4e64ea8e6b7f4f128eb8ac6a)
            check_type(argname="argument allow_unsafe_pr_checkout", value=allow_unsafe_pr_checkout, expected_type=type_hints["allow_unsafe_pr_checkout"])
            check_type(argname="argument fetch_depth", value=fetch_depth, expected_type=type_hints["fetch_depth"])
            check_type(argname="argument lfs", value=lfs, expected_type=type_hints["lfs"])
            check_type(argname="argument path", value=path, expected_type=type_hints["path"])
            check_type(argname="argument ref", value=ref, expected_type=type_hints["ref"])
            check_type(argname="argument repository", value=repository, expected_type=type_hints["repository"])
            check_type(argname="argument submodules", value=submodules, expected_type=type_hints["submodules"])
            check_type(argname="argument token", value=token, expected_type=type_hints["token"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if allow_unsafe_pr_checkout is not None:
            self._values["allow_unsafe_pr_checkout"] = allow_unsafe_pr_checkout
        if fetch_depth is not None:
            self._values["fetch_depth"] = fetch_depth
        if lfs is not None:
            self._values["lfs"] = lfs
        if path is not None:
            self._values["path"] = path
        if ref is not None:
            self._values["ref"] = ref
        if repository is not None:
            self._values["repository"] = repository
        if submodules is not None:
            self._values["submodules"] = submodules
        if token is not None:
            self._values["token"] = token

    @builtins.property
    def allow_unsafe_pr_checkout(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow.

        Only enable this if the workflow never executes the checked out code.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("allow_unsafe_pr_checkout")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def fetch_depth(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Number of commits to fetch.

        0 indicates all history for all branches and tags.

        :default: 1

        :stability: experimental
        '''
        result = self._values.get("fetch_depth")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def lfs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether LFS is enabled for the GitHub repository.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("lfs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def path(self) -> typing.Optional[builtins.str]:
        '''(experimental) Relative path under $GITHUB_WORKSPACE to place the repository.

        :default: - $GITHUB_WORKSPACE

        :stability: experimental
        '''
        result = self._values.get("path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def ref(self) -> typing.Optional[builtins.str]:
        '''(experimental) Branch or tag name.

        :default: - the default branch is implicitly used

        :stability: experimental
        '''
        result = self._values.get("ref")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repository(self) -> typing.Optional[builtins.str]:
        '''(experimental) The repository (owner/repo) to use.

        :default: - the default repository is implicitly used

        :stability: experimental
        '''
        result = self._values.get("repository")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def submodules(self) -> typing.Optional["CheckoutSubmodules"]:
        '''(experimental) Whether to checkout Git submodules.

        :default: CheckoutSubmodules.DISABLED

        :stability: experimental
        '''
        result = self._values.get("submodules")
        return typing.cast(typing.Optional["CheckoutSubmodules"], result)

    @builtins.property
    def token(self) -> typing.Optional[builtins.str]:
        '''(experimental) A GitHub token to use when checking out the repository.

        If the intent is to push changes back to the branch, then you must use a
        PAT with ``repo`` (and possibly ``workflows``) permissions.

        :default: - the default GITHUB_TOKEN is implicitly used

        :stability: experimental
        '''
        result = self._values.get("token")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "CheckoutWith(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.CheckoutWithPatchOptions",
    jsii_struct_bases=[CheckoutWith],
    name_mapping={
        "allow_unsafe_pr_checkout": "allowUnsafePrCheckout",
        "fetch_depth": "fetchDepth",
        "lfs": "lfs",
        "path": "path",
        "ref": "ref",
        "repository": "repository",
        "submodules": "submodules",
        "token": "token",
        "patch_file": "patchFile",
    },
)
class CheckoutWithPatchOptions(CheckoutWith):
    def __init__(
        self,
        *,
        allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
        fetch_depth: typing.Optional[jsii.Number] = None,
        lfs: typing.Optional[builtins.bool] = None,
        path: typing.Optional[builtins.str] = None,
        ref: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        submodules: typing.Optional["CheckoutSubmodules"] = None,
        token: typing.Optional[builtins.str] = None,
        patch_file: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for ``checkoutWithPatch``.

        :param allow_unsafe_pr_checkout: (experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow. Only enable this if the workflow never executes the checked out code. Default: false
        :param fetch_depth: (experimental) Number of commits to fetch. 0 indicates all history for all branches and tags. Default: 1
        :param lfs: (experimental) Whether LFS is enabled for the GitHub repository. Default: false
        :param path: (experimental) Relative path under $GITHUB_WORKSPACE to place the repository. Default: - $GITHUB_WORKSPACE
        :param ref: (experimental) Branch or tag name. Default: - the default branch is implicitly used
        :param repository: (experimental) The repository (owner/repo) to use. Default: - the default repository is implicitly used
        :param submodules: (experimental) Whether to checkout Git submodules. Default: CheckoutSubmodules.DISABLED
        :param token: (experimental) A GitHub token to use when checking out the repository. If the intent is to push changes back to the branch, then you must use a PAT with ``repo`` (and possibly ``workflows``) permissions. Default: - the default GITHUB_TOKEN is implicitly used
        :param patch_file: (experimental) The name of the artifact the patch is stored as. Default: ".repo.patch"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c7405ea05e49b1f743e00dc103618fbd659c979bbec234492b8928ed6cf37e9b)
            check_type(argname="argument allow_unsafe_pr_checkout", value=allow_unsafe_pr_checkout, expected_type=type_hints["allow_unsafe_pr_checkout"])
            check_type(argname="argument fetch_depth", value=fetch_depth, expected_type=type_hints["fetch_depth"])
            check_type(argname="argument lfs", value=lfs, expected_type=type_hints["lfs"])
            check_type(argname="argument path", value=path, expected_type=type_hints["path"])
            check_type(argname="argument ref", value=ref, expected_type=type_hints["ref"])
            check_type(argname="argument repository", value=repository, expected_type=type_hints["repository"])
            check_type(argname="argument submodules", value=submodules, expected_type=type_hints["submodules"])
            check_type(argname="argument token", value=token, expected_type=type_hints["token"])
            check_type(argname="argument patch_file", value=patch_file, expected_type=type_hints["patch_file"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if allow_unsafe_pr_checkout is not None:
            self._values["allow_unsafe_pr_checkout"] = allow_unsafe_pr_checkout
        if fetch_depth is not None:
            self._values["fetch_depth"] = fetch_depth
        if lfs is not None:
            self._values["lfs"] = lfs
        if path is not None:
            self._values["path"] = path
        if ref is not None:
            self._values["ref"] = ref
        if repository is not None:
            self._values["repository"] = repository
        if submodules is not None:
            self._values["submodules"] = submodules
        if token is not None:
            self._values["token"] = token
        if patch_file is not None:
            self._values["patch_file"] = patch_file

    @builtins.property
    def allow_unsafe_pr_checkout(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow.

        Only enable this if the workflow never executes the checked out code.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("allow_unsafe_pr_checkout")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def fetch_depth(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Number of commits to fetch.

        0 indicates all history for all branches and tags.

        :default: 1

        :stability: experimental
        '''
        result = self._values.get("fetch_depth")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def lfs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether LFS is enabled for the GitHub repository.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("lfs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def path(self) -> typing.Optional[builtins.str]:
        '''(experimental) Relative path under $GITHUB_WORKSPACE to place the repository.

        :default: - $GITHUB_WORKSPACE

        :stability: experimental
        '''
        result = self._values.get("path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def ref(self) -> typing.Optional[builtins.str]:
        '''(experimental) Branch or tag name.

        :default: - the default branch is implicitly used

        :stability: experimental
        '''
        result = self._values.get("ref")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repository(self) -> typing.Optional[builtins.str]:
        '''(experimental) The repository (owner/repo) to use.

        :default: - the default repository is implicitly used

        :stability: experimental
        '''
        result = self._values.get("repository")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def submodules(self) -> typing.Optional["CheckoutSubmodules"]:
        '''(experimental) Whether to checkout Git submodules.

        :default: CheckoutSubmodules.DISABLED

        :stability: experimental
        '''
        result = self._values.get("submodules")
        return typing.cast(typing.Optional["CheckoutSubmodules"], result)

    @builtins.property
    def token(self) -> typing.Optional[builtins.str]:
        '''(experimental) A GitHub token to use when checking out the repository.

        If the intent is to push changes back to the branch, then you must use a
        PAT with ``repo`` (and possibly ``workflows``) permissions.

        :default: - the default GITHUB_TOKEN is implicitly used

        :stability: experimental
        '''
        result = self._values.get("token")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def patch_file(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the artifact the patch is stored as.

        :default: ".repo.patch"

        :stability: experimental
        '''
        result = self._values.get("patch_file")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "CheckoutWithPatchOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.ConcurrencyOptions",
    jsii_struct_bases=[],
    name_mapping={"cancel_in_progress": "cancelInProgress", "group": "group"},
)
class ConcurrencyOptions:
    def __init__(
        self,
        *,
        cancel_in_progress: typing.Optional[builtins.bool] = None,
        group: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for ``concurrency``.

        :param cancel_in_progress: (experimental) When a workflow is triggered while another one (in the same group) is running, should GitHub cancel the running workflow? Default: false
        :param group: (experimental) Concurrency group controls which workflow runs will share the same concurrency limit. For example, if you specify ``${{ github.workflow }}-${{ github.ref }}``, workflow runs triggered on the same branch cannot run concurrently, but workflows runs triggered on different branches can. Default: - ${{ github.workflow }}

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c4114f6f3330f94beb00dba1183281a663b31179a714c1f1412277b784153015)
            check_type(argname="argument cancel_in_progress", value=cancel_in_progress, expected_type=type_hints["cancel_in_progress"])
            check_type(argname="argument group", value=group, expected_type=type_hints["group"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if cancel_in_progress is not None:
            self._values["cancel_in_progress"] = cancel_in_progress
        if group is not None:
            self._values["group"] = group

    @builtins.property
    def cancel_in_progress(self) -> typing.Optional[builtins.bool]:
        '''(experimental) When a workflow is triggered while another one (in the same group) is running, should GitHub cancel the running workflow?

        :default: false

        :stability: experimental
        '''
        result = self._values.get("cancel_in_progress")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def group(self) -> typing.Optional[builtins.str]:
        '''(experimental) Concurrency group controls which workflow runs will share the same concurrency limit.

        For example, if you specify ``${{ github.workflow }}-${{ github.ref }}``, workflow runs triggered
        on the same branch cannot run concurrently, but workflows runs triggered on different branches can.

        :default: - ${{ github.workflow }}

        :see: https://docs.github.com/en/actions/writing-workflows/choosing-what-your-workflow-does/using-concurrency#example-concurrency-groups
        :stability: experimental
        '''
        result = self._values.get("group")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "ConcurrencyOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.ContributorStatementOptions",
    jsii_struct_bases=[],
    name_mapping={"exempt_labels": "exemptLabels", "exempt_users": "exemptUsers"},
)
class ContributorStatementOptions:
    def __init__(
        self,
        *,
        exempt_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        exempt_users: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for requiring a contributor statement on Pull Requests.

        :param exempt_labels: (experimental) Pull requests with one of these labels are exempted from a contributor statement. Default: - no labels are excluded
        :param exempt_users: (experimental) Pull requests from these GitHub users are exempted from a contributor statement. Default: - no users are exempted

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4bf4a36aad325b457168493fe21f1efbc534c83e8685d03341390fcbf3d1c0bc)
            check_type(argname="argument exempt_labels", value=exempt_labels, expected_type=type_hints["exempt_labels"])
            check_type(argname="argument exempt_users", value=exempt_users, expected_type=type_hints["exempt_users"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if exempt_labels is not None:
            self._values["exempt_labels"] = exempt_labels
        if exempt_users is not None:
            self._values["exempt_users"] = exempt_users

    @builtins.property
    def exempt_labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Pull requests with one of these labels are exempted from a contributor statement.

        :default: - no labels are excluded

        :stability: experimental
        '''
        result = self._values.get("exempt_labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def exempt_users(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Pull requests from these GitHub users are exempted from a contributor statement.

        :default: - no users are exempted

        :stability: experimental
        '''
        result = self._values.get("exempt_users")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "ContributorStatementOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.CreatePullRequestOptions",
    jsii_struct_bases=[],
    name_mapping={
        "pull_request_description": "pullRequestDescription",
        "pull_request_title": "pullRequestTitle",
        "workflow_name": "workflowName",
        "add_paths": "addPaths",
        "assignees": "assignees",
        "base_branch": "baseBranch",
        "branch_name": "branchName",
        "credentials": "credentials",
        "delete_branch": "deleteBranch",
        "git_identity": "gitIdentity",
        "labels": "labels",
        "signoff": "signoff",
        "step_id": "stepId",
        "step_name": "stepName",
    },
)
class CreatePullRequestOptions:
    def __init__(
        self,
        *,
        pull_request_description: builtins.str,
        pull_request_title: builtins.str,
        workflow_name: builtins.str,
        add_paths: typing.Optional[typing.Sequence[builtins.str]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        base_branch: typing.Optional[builtins.str] = None,
        branch_name: typing.Optional[builtins.str] = None,
        credentials: typing.Optional["GithubCredentials"] = None,
        delete_branch: typing.Optional[builtins.bool] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        signoff: typing.Optional[builtins.bool] = None,
        step_id: typing.Optional[builtins.str] = None,
        step_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param pull_request_description: (experimental) Description added to the pull request. Providence information are automatically added.
        :param pull_request_title: (experimental) The full title used to create the pull request. If PR titles are validated in this repo, the title should comply with the respective rules.
        :param workflow_name: (experimental) The name of the workflow that will create the PR.
        :param add_paths: (experimental) Paths to add to the commit, mapping to the action's ``add-paths`` input. Default: - all paths
        :param assignees: (experimental) Assignees to add on the PR. Default: - no assignees
        :param base_branch: (experimental) Sets the pull request base branch. Default: - The branch checked out in the workflow.
        :param branch_name: (experimental) The pull request branch name. Default: ``github-actions/${options.workflowName}``
        :param credentials: (experimental) The job credentials used to create the pull request. Provided credentials must have permissions to create a pull request on the repository.
        :param delete_branch: (experimental) Whether to delete the pull request branch when the pull request is closed, mapping to the action's ``delete-branch`` input. Default: false
        :param git_identity: (experimental) The git identity used to create the commit. Default: - default GitHub Actions user
        :param labels: (experimental) Labels to apply on the PR. Default: - no labels.
        :param signoff: (experimental) Add Signed-off-by line by the committer at the end of the commit log message. Default: true
        :param step_id: (experimental) The step ID which produces the output which indicates if a patch was created. Default: "create_pr"
        :param step_name: (experimental) The name of the step displayed on GitHub. Default: "Create Pull Request"

        :stability: experimental
        '''
        if isinstance(git_identity, dict):
            git_identity = GitIdentity(**git_identity)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__42dbc4c6e52abbc74605066eb4f3323d0948617836847a6b99285ed9034e48d7)
            check_type(argname="argument pull_request_description", value=pull_request_description, expected_type=type_hints["pull_request_description"])
            check_type(argname="argument pull_request_title", value=pull_request_title, expected_type=type_hints["pull_request_title"])
            check_type(argname="argument workflow_name", value=workflow_name, expected_type=type_hints["workflow_name"])
            check_type(argname="argument add_paths", value=add_paths, expected_type=type_hints["add_paths"])
            check_type(argname="argument assignees", value=assignees, expected_type=type_hints["assignees"])
            check_type(argname="argument base_branch", value=base_branch, expected_type=type_hints["base_branch"])
            check_type(argname="argument branch_name", value=branch_name, expected_type=type_hints["branch_name"])
            check_type(argname="argument credentials", value=credentials, expected_type=type_hints["credentials"])
            check_type(argname="argument delete_branch", value=delete_branch, expected_type=type_hints["delete_branch"])
            check_type(argname="argument git_identity", value=git_identity, expected_type=type_hints["git_identity"])
            check_type(argname="argument labels", value=labels, expected_type=type_hints["labels"])
            check_type(argname="argument signoff", value=signoff, expected_type=type_hints["signoff"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
            check_type(argname="argument step_name", value=step_name, expected_type=type_hints["step_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "pull_request_description": pull_request_description,
            "pull_request_title": pull_request_title,
            "workflow_name": workflow_name,
        }
        if add_paths is not None:
            self._values["add_paths"] = add_paths
        if assignees is not None:
            self._values["assignees"] = assignees
        if base_branch is not None:
            self._values["base_branch"] = base_branch
        if branch_name is not None:
            self._values["branch_name"] = branch_name
        if credentials is not None:
            self._values["credentials"] = credentials
        if delete_branch is not None:
            self._values["delete_branch"] = delete_branch
        if git_identity is not None:
            self._values["git_identity"] = git_identity
        if labels is not None:
            self._values["labels"] = labels
        if signoff is not None:
            self._values["signoff"] = signoff
        if step_id is not None:
            self._values["step_id"] = step_id
        if step_name is not None:
            self._values["step_name"] = step_name

    @builtins.property
    def pull_request_description(self) -> builtins.str:
        '''(experimental) Description added to the pull request.

        Providence information are automatically added.

        :stability: experimental
        '''
        result = self._values.get("pull_request_description")
        assert result is not None, "Required property 'pull_request_description' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def pull_request_title(self) -> builtins.str:
        '''(experimental) The full title used to create the pull request.

        If PR titles are validated in this repo, the title should comply with the respective rules.

        :stability: experimental
        '''
        result = self._values.get("pull_request_title")
        assert result is not None, "Required property 'pull_request_title' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def workflow_name(self) -> builtins.str:
        '''(experimental) The name of the workflow that will create the PR.

        :stability: experimental
        '''
        result = self._values.get("workflow_name")
        assert result is not None, "Required property 'workflow_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def add_paths(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Paths to add to the commit, mapping to the action's ``add-paths`` input.

        :default: - all paths

        :stability: experimental
        '''
        result = self._values.get("add_paths")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def assignees(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Assignees to add on the PR.

        :default: - no assignees

        :stability: experimental
        '''
        result = self._values.get("assignees")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def base_branch(self) -> typing.Optional[builtins.str]:
        '''(experimental) Sets the pull request base branch.

        :default: - The branch checked out in the workflow.

        :stability: experimental
        '''
        result = self._values.get("base_branch")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def branch_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The pull request branch name.

        :default: ``github-actions/${options.workflowName}``

        :stability: experimental
        '''
        result = self._values.get("branch_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def credentials(self) -> typing.Optional["GithubCredentials"]:
        '''(experimental) The job credentials used to create the pull request.

        Provided credentials must have permissions to create a pull request on the repository.

        :stability: experimental
        '''
        result = self._values.get("credentials")
        return typing.cast(typing.Optional["GithubCredentials"], result)

    @builtins.property
    def delete_branch(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether to delete the pull request branch when the pull request is closed, mapping to the action's ``delete-branch`` input.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("delete_branch")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def git_identity(self) -> typing.Optional["GitIdentity"]:
        '''(experimental) The git identity used to create the commit.

        :default: - default GitHub Actions user

        :stability: experimental
        '''
        result = self._values.get("git_identity")
        return typing.cast(typing.Optional["GitIdentity"], result)

    @builtins.property
    def labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Labels to apply on the PR.

        :default: - no labels.

        :stability: experimental
        '''
        result = self._values.get("labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def signoff(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add Signed-off-by line by the committer at the end of the commit log message.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("signoff")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def step_id(self) -> typing.Optional[builtins.str]:
        '''(experimental) The step ID which produces the output which indicates if a patch was created.

        :default: "create_pr"

        :stability: experimental
        '''
        result = self._values.get("step_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def step_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the step displayed on GitHub.

        :default: "Create Pull Request"

        :stability: experimental
        '''
        result = self._values.get("step_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "CreatePullRequestOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Dependabot(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.Dependabot",
):
    '''(experimental) Defines dependabot configuration for node projects.

    Since module versions are managed in projen, the versioning strategy will be
    configured to "lockfile-only" which means that only updates that can be done
    on the lockfile itself will be proposed.

    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        allow: typing.Optional[typing.Sequence[typing.Union["DependabotAllow", typing.Dict[builtins.str, typing.Any]]]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        cooldown: typing.Optional[typing.Union["DependabotCooldown", typing.Dict[builtins.str, typing.Any]]] = None,
        groups: typing.Optional[typing.Mapping[builtins.str, typing.Union["DependabotGroup", typing.Dict[builtins.str, typing.Any]]]] = None,
        ignore: typing.Optional[typing.Sequence[typing.Union["DependabotIgnore", typing.Dict[builtins.str, typing.Any]]]] = None,
        ignore_projen: typing.Optional[builtins.bool] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        open_pull_requests_limit: typing.Optional[jsii.Number] = None,
        registries: typing.Optional[typing.Mapping[builtins.str, typing.Union["DependabotRegistry", typing.Dict[builtins.str, typing.Any]]]] = None,
        reviewers: typing.Optional[typing.Sequence[builtins.str]] = None,
        schedule_interval: typing.Optional["DependabotScheduleInterval"] = None,
        target_branch: typing.Optional[builtins.str] = None,
        versioning_strategy: typing.Optional["VersioningStrategy"] = None,
    ) -> None:
        '''
        :param github: -
        :param allow: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#allow. Use the allow option to customize which dependencies are updated. This applies to both version and security updates. Default: []
        :param assignees: (experimental) Specify individual assignees or teams of assignees for all pull requests raised for a package manager. Default: []
        :param cooldown: (experimental) Defines a cooldown period for dependency version updates. During the cooldown, Dependabot will not propose updates for a dependency. This only applies to version updates, not security updates. Default: - no cooldown
        :param groups: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#groups. You can create groups to package dependency updates together into a single PR. Default: []
        :param ignore: (experimental) You can use the ``ignore`` option to customize which dependencies are updated. The ignore option supports the following options. Default: []
        :param ignore_projen: (experimental) Ignores updates to ``projen``. This is required since projen updates may cause changes in committed files and anti-tamper checks will fail. Projen upgrades are covered through the ``UpgradeDependencies`` component, which cannot be enabled together with Dependabot. Default: true
        :param labels: (experimental) List of labels to apply to the created PR's.
        :param open_pull_requests_limit: (experimental) Sets the maximum of pull requests Dependabot opens for version updates. Dependabot will not open any new requests until some of those open requests are merged or closed. Default: 5
        :param registries: (experimental) Map of package registries to use. Default: - use public registries
        :param reviewers: (experimental) Specify individual reviewers or teams of reviewers for all pull requests raised for a package manager. Default: []
        :param schedule_interval: (experimental) How often to check for new versions and raise pull requests. Default: ScheduleInterval.DAILY
        :param target_branch: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#target-branch You can configure the target branch for raising pull requests for version updates against.
        :param versioning_strategy: (experimental) The strategy to use when edits manifest and lock files. Default: VersioningStrategy.LOCKFILE_ONLY The default is to only update the lock file because package.json is controlled by projen and any outside updates will fail the build.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2caae883697ce14c090e89c8fd0dbbab7e7c0f31d6d4d66311f05a6793bd9e92)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = DependabotOptions(
            allow=allow,
            assignees=assignees,
            cooldown=cooldown,
            groups=groups,
            ignore=ignore,
            ignore_projen=ignore_projen,
            labels=labels,
            open_pull_requests_limit=open_pull_requests_limit,
            registries=registries,
            reviewers=reviewers,
            schedule_interval=schedule_interval,
            target_branch=target_branch,
            versioning_strategy=versioning_strategy,
        )

        jsii.create(self.__class__, self, [github, options])

    @jsii.member(jsii_name="addAllow")
    def add_allow(self, dependency_name: builtins.str) -> None:
        '''(experimental) Allows a dependency from automatic updates.

        :param dependency_name: Use to allow updates for dependencies with matching names, optionally using ``*`` to match zero or more characters.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2f6be8925f643f55a433390fc13649104d3b8fc8654622add1c5222d49b92a79)
            check_type(argname="argument dependency_name", value=dependency_name, expected_type=type_hints["dependency_name"])
        return typing.cast(None, jsii.invoke(self, "addAllow", [dependency_name]))

    @jsii.member(jsii_name="addIgnore")
    def add_ignore(
        self,
        dependency_name: builtins.str,
        *versions: builtins.str,
    ) -> None:
        '''(experimental) Ignores a dependency from automatic updates.

        :param dependency_name: Use to ignore updates for dependencies with matching names, optionally using ``*`` to match zero or more characters.
        :param versions: Use to ignore specific versions or ranges of versions. If you want to define a range, use the standard pattern for the package manager (for example: ``^1.0.0`` for npm, or ``~> 2.0`` for Bundler).

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7691a54ace72067f7bae441e5ddeb589e23479b335d208490ece30b03e170d02)
            check_type(argname="argument dependency_name", value=dependency_name, expected_type=type_hints["dependency_name"])
            check_type(argname="argument versions", value=versions, expected_type=typing.Tuple[type_hints["versions"], ...]) # pyright: ignore [reportGeneralTypeIssues]
        return typing.cast(None, jsii.invoke(self, "addIgnore", [dependency_name, *versions]))

    @builtins.property
    @jsii.member(jsii_name="config")
    def config(self) -> typing.Any:
        '''(experimental) The raw dependabot configuration.

        :see: https://docs.github.com/en/github/administering-a-repository/configuration-options-for-dependency-updates
        :stability: experimental
        '''
        return typing.cast(typing.Any, jsii.get(self, "config"))

    @builtins.property
    @jsii.member(jsii_name="ignoresProjen")
    def ignores_projen(self) -> builtins.bool:
        '''(experimental) Whether or not projen is also upgraded in this config,.

        :stability: experimental
        '''
        return typing.cast(builtins.bool, jsii.get(self, "ignoresProjen"))


@jsii.data_type(
    jsii_type="projen.github.DependabotAllow",
    jsii_struct_bases=[],
    name_mapping={"dependency_name": "dependencyName"},
)
class DependabotAllow:
    def __init__(self, *, dependency_name: builtins.str) -> None:
        '''(experimental) You can use the ``allow`` option to customize which dependencies are updated.

        The allow option supports the following options.

        :param dependency_name: (experimental) Use to allow updates for dependencies with matching names, optionally using ``*`` to match zero or more characters. For Java dependencies, the format of the dependency-name attribute is: ``groupId:artifactId``, for example: ``org.kohsuke:github-api``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__95f7e72bd3f0d0b83df633a27522aaab6cab1baeaf4b90de44beff99283e2be2)
            check_type(argname="argument dependency_name", value=dependency_name, expected_type=type_hints["dependency_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "dependency_name": dependency_name,
        }

    @builtins.property
    def dependency_name(self) -> builtins.str:
        '''(experimental) Use to allow updates for dependencies with matching names, optionally using ``*`` to match zero or more characters.

        For Java dependencies, the format of the dependency-name attribute is:
        ``groupId:artifactId``, for example: ``org.kohsuke:github-api``.

        :stability: experimental
        '''
        result = self._values.get("dependency_name")
        assert result is not None, "Required property 'dependency_name' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependabotAllow(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.DependabotCooldown",
    jsii_struct_bases=[],
    name_mapping={
        "default_days": "defaultDays",
        "exclude": "exclude",
        "include": "include",
        "semver_major_days": "semverMajorDays",
        "semver_minor_days": "semverMinorDays",
        "semver_patch_days": "semverPatchDays",
    },
)
class DependabotCooldown:
    def __init__(
        self,
        *,
        default_days: typing.Optional[jsii.Number] = None,
        exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
        include: typing.Optional[typing.Sequence[builtins.str]] = None,
        semver_major_days: typing.Optional[jsii.Number] = None,
        semver_minor_days: typing.Optional[jsii.Number] = None,
        semver_patch_days: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''(experimental) Defines a cooldown period for dependency version updates.

        :param default_days: (experimental) Default cooldown period (in days) for all dependencies without specific semver rules. Default: - no default cooldown
        :param exclude: (experimental) List of dependencies excluded from cooldown. Supports wildcards. Takes precedence over ``include``. Default: - no exclusions
        :param include: (experimental) List of dependencies to apply cooldown to. Supports wildcards. Default: - all dependencies
        :param semver_major_days: (experimental) Cooldown period (in days) for major version updates. Default: - uses defaultDays
        :param semver_minor_days: (experimental) Cooldown period (in days) for minor version updates. Default: - uses defaultDays
        :param semver_patch_days: (experimental) Cooldown period (in days) for patch version updates. Default: - uses defaultDays

        :see: https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#cooldown-
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__668dcc7d83ed6999074523659402b5e391317ab3cfed4e3e1e323aa22ea1c3cf)
            check_type(argname="argument default_days", value=default_days, expected_type=type_hints["default_days"])
            check_type(argname="argument exclude", value=exclude, expected_type=type_hints["exclude"])
            check_type(argname="argument include", value=include, expected_type=type_hints["include"])
            check_type(argname="argument semver_major_days", value=semver_major_days, expected_type=type_hints["semver_major_days"])
            check_type(argname="argument semver_minor_days", value=semver_minor_days, expected_type=type_hints["semver_minor_days"])
            check_type(argname="argument semver_patch_days", value=semver_patch_days, expected_type=type_hints["semver_patch_days"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if default_days is not None:
            self._values["default_days"] = default_days
        if exclude is not None:
            self._values["exclude"] = exclude
        if include is not None:
            self._values["include"] = include
        if semver_major_days is not None:
            self._values["semver_major_days"] = semver_major_days
        if semver_minor_days is not None:
            self._values["semver_minor_days"] = semver_minor_days
        if semver_patch_days is not None:
            self._values["semver_patch_days"] = semver_patch_days

    @builtins.property
    def default_days(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Default cooldown period (in days) for all dependencies without specific semver rules.

        :default: - no default cooldown

        :stability: experimental
        '''
        result = self._values.get("default_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def exclude(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of dependencies excluded from cooldown.

        Supports wildcards.
        Takes precedence over ``include``.

        :default: - no exclusions

        :stability: experimental
        '''
        result = self._values.get("exclude")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def include(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of dependencies to apply cooldown to.

        Supports wildcards.

        :default: - all dependencies

        :stability: experimental
        '''
        result = self._values.get("include")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def semver_major_days(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Cooldown period (in days) for major version updates.

        :default: - uses defaultDays

        :stability: experimental
        '''
        result = self._values.get("semver_major_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def semver_minor_days(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Cooldown period (in days) for minor version updates.

        :default: - uses defaultDays

        :stability: experimental
        '''
        result = self._values.get("semver_minor_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def semver_patch_days(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Cooldown period (in days) for patch version updates.

        :default: - uses defaultDays

        :stability: experimental
        '''
        result = self._values.get("semver_patch_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependabotCooldown(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.DependabotGroup",
    jsii_struct_bases=[],
    name_mapping={
        "patterns": "patterns",
        "applies_to": "appliesTo",
        "dependency_type": "dependencyType",
        "exclude_patterns": "excludePatterns",
        "update_types": "updateTypes",
    },
)
class DependabotGroup:
    def __init__(
        self,
        *,
        patterns: typing.Sequence[builtins.str],
        applies_to: typing.Optional["DependabotGroupAppliesTo"] = None,
        dependency_type: typing.Optional["DependabotGroupDependencyType"] = None,
        exclude_patterns: typing.Optional[typing.Sequence[builtins.str]] = None,
        update_types: typing.Optional[typing.Sequence["DependabotGroupUpdateType"]] = None,
    ) -> None:
        '''(experimental) Defines a single group for dependency updates.

        :param patterns: (experimental) Define a list of strings (with or without wildcards) that will match package names to form this dependency group.
        :param applies_to: (experimental) Specify which type of update the group applies to. Default: - version updates
        :param dependency_type: (experimental) Limit the group to a type of dependency. Default: - all types of dependencies
        :param exclude_patterns: (experimental) Optionally you can use this to exclude certain dependencies from the group.
        :param update_types: (experimental) Limit the group to one or more semantic versioning levels. If specified, must contain at least one element and elements must be unique. Default: - all semantic versioning levels

        :see: https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference#groups--
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__97650f1e1a170d34a5bd50211445090d04d890ec494749c1eb3f5a1fabbec7d4)
            check_type(argname="argument patterns", value=patterns, expected_type=type_hints["patterns"])
            check_type(argname="argument applies_to", value=applies_to, expected_type=type_hints["applies_to"])
            check_type(argname="argument dependency_type", value=dependency_type, expected_type=type_hints["dependency_type"])
            check_type(argname="argument exclude_patterns", value=exclude_patterns, expected_type=type_hints["exclude_patterns"])
            check_type(argname="argument update_types", value=update_types, expected_type=type_hints["update_types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "patterns": patterns,
        }
        if applies_to is not None:
            self._values["applies_to"] = applies_to
        if dependency_type is not None:
            self._values["dependency_type"] = dependency_type
        if exclude_patterns is not None:
            self._values["exclude_patterns"] = exclude_patterns
        if update_types is not None:
            self._values["update_types"] = update_types

    @builtins.property
    def patterns(self) -> typing.List[builtins.str]:
        '''(experimental) Define a list of strings (with or without wildcards) that will match package names to form this dependency group.

        :stability: experimental
        '''
        result = self._values.get("patterns")
        assert result is not None, "Required property 'patterns' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def applies_to(self) -> typing.Optional["DependabotGroupAppliesTo"]:
        '''(experimental) Specify which type of update the group applies to.

        :default: - version updates

        :stability: experimental
        '''
        result = self._values.get("applies_to")
        return typing.cast(typing.Optional["DependabotGroupAppliesTo"], result)

    @builtins.property
    def dependency_type(self) -> typing.Optional["DependabotGroupDependencyType"]:
        '''(experimental) Limit the group to a type of dependency.

        :default: - all types of dependencies

        :see: https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference#dependency-type-groups
        :stability: experimental
        '''
        result = self._values.get("dependency_type")
        return typing.cast(typing.Optional["DependabotGroupDependencyType"], result)

    @builtins.property
    def exclude_patterns(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Optionally you can use this to exclude certain dependencies from the group.

        :stability: experimental
        '''
        result = self._values.get("exclude_patterns")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def update_types(self) -> typing.Optional[typing.List["DependabotGroupUpdateType"]]:
        '''(experimental) Limit the group to one or more semantic versioning levels.

        If specified, must contain at least one element and elements must be unique.

        :default: - all semantic versioning levels

        :see: https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference#update-types-groups
        :stability: experimental
        '''
        result = self._values.get("update_types")
        return typing.cast(typing.Optional[typing.List["DependabotGroupUpdateType"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependabotGroup(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.DependabotGroupAppliesTo")
class DependabotGroupAppliesTo(enum.Enum):
    '''(experimental) The type of update a group applies to.

    :stability: experimental
    '''

    VERSION_UPDATES = "VERSION_UPDATES"
    '''(experimental) Apply only to version updates.

    :stability: experimental
    '''
    SECURITY_UPDATES = "SECURITY_UPDATES"
    '''(experimental) Apply only to security updates.

    :stability: experimental
    '''


@jsii.enum(jsii_type="projen.github.DependabotGroupDependencyType")
class DependabotGroupDependencyType(enum.Enum):
    '''(experimental) The type of dependency a group may be limited to.

    :stability: experimental
    '''

    DEVELOPMENT = "DEVELOPMENT"
    '''(experimental) Include only dependencies in the "Development dependency group".

    :stability: experimental
    '''
    PRODUCTION = "PRODUCTION"
    '''(experimental) Include only dependencies in the "Production dependency group".

    :stability: experimental
    '''


@jsii.enum(jsii_type="projen.github.DependabotGroupUpdateType")
class DependabotGroupUpdateType(enum.Enum):
    '''(experimental) The semantic versioning levels a group may be limited to.

    :stability: experimental
    '''

    MAJOR = "MAJOR"
    '''(experimental) Include major releases.

    :stability: experimental
    '''
    MINOR = "MINOR"
    '''(experimental) Include minor releases.

    :stability: experimental
    '''
    PATCH = "PATCH"
    '''(experimental) Include patch releases.

    :stability: experimental
    '''


@jsii.data_type(
    jsii_type="projen.github.DependabotIgnore",
    jsii_struct_bases=[],
    name_mapping={"dependency_name": "dependencyName", "versions": "versions"},
)
class DependabotIgnore:
    def __init__(
        self,
        *,
        dependency_name: builtins.str,
        versions: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) You can use the ``ignore`` option to customize which dependencies are updated.

        The ignore option supports the following options.

        :param dependency_name: (experimental) Use to ignore updates for dependencies with matching names, optionally using ``*`` to match zero or more characters. For Java dependencies, the format of the dependency-name attribute is: ``groupId:artifactId``, for example: ``org.kohsuke:github-api``.
        :param versions: (experimental) Use to ignore specific versions or ranges of versions. If you want to define a range, use the standard pattern for the package manager (for example: ``^1.0.0`` for npm, or ``~> 2.0`` for Bundler).

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e56f402ddf44883464ec12efeaccc97a7e042d533028c01db1fcda57dd3859c8)
            check_type(argname="argument dependency_name", value=dependency_name, expected_type=type_hints["dependency_name"])
            check_type(argname="argument versions", value=versions, expected_type=type_hints["versions"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "dependency_name": dependency_name,
        }
        if versions is not None:
            self._values["versions"] = versions

    @builtins.property
    def dependency_name(self) -> builtins.str:
        '''(experimental) Use to ignore updates for dependencies with matching names, optionally using ``*`` to match zero or more characters.

        For Java dependencies, the format of the dependency-name attribute is:
        ``groupId:artifactId``, for example: ``org.kohsuke:github-api``.

        :stability: experimental
        '''
        result = self._values.get("dependency_name")
        assert result is not None, "Required property 'dependency_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def versions(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Use to ignore specific versions or ranges of versions.

        If you want to
        define a range, use the standard pattern for the package manager (for
        example: ``^1.0.0`` for npm, or ``~> 2.0`` for Bundler).

        :stability: experimental
        '''
        result = self._values.get("versions")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependabotIgnore(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.DependabotOptions",
    jsii_struct_bases=[],
    name_mapping={
        "allow": "allow",
        "assignees": "assignees",
        "cooldown": "cooldown",
        "groups": "groups",
        "ignore": "ignore",
        "ignore_projen": "ignoreProjen",
        "labels": "labels",
        "open_pull_requests_limit": "openPullRequestsLimit",
        "registries": "registries",
        "reviewers": "reviewers",
        "schedule_interval": "scheduleInterval",
        "target_branch": "targetBranch",
        "versioning_strategy": "versioningStrategy",
    },
)
class DependabotOptions:
    def __init__(
        self,
        *,
        allow: typing.Optional[typing.Sequence[typing.Union["DependabotAllow", typing.Dict[builtins.str, typing.Any]]]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        cooldown: typing.Optional[typing.Union["DependabotCooldown", typing.Dict[builtins.str, typing.Any]]] = None,
        groups: typing.Optional[typing.Mapping[builtins.str, typing.Union["DependabotGroup", typing.Dict[builtins.str, typing.Any]]]] = None,
        ignore: typing.Optional[typing.Sequence[typing.Union["DependabotIgnore", typing.Dict[builtins.str, typing.Any]]]] = None,
        ignore_projen: typing.Optional[builtins.bool] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        open_pull_requests_limit: typing.Optional[jsii.Number] = None,
        registries: typing.Optional[typing.Mapping[builtins.str, typing.Union["DependabotRegistry", typing.Dict[builtins.str, typing.Any]]]] = None,
        reviewers: typing.Optional[typing.Sequence[builtins.str]] = None,
        schedule_interval: typing.Optional["DependabotScheduleInterval"] = None,
        target_branch: typing.Optional[builtins.str] = None,
        versioning_strategy: typing.Optional["VersioningStrategy"] = None,
    ) -> None:
        '''
        :param allow: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#allow. Use the allow option to customize which dependencies are updated. This applies to both version and security updates. Default: []
        :param assignees: (experimental) Specify individual assignees or teams of assignees for all pull requests raised for a package manager. Default: []
        :param cooldown: (experimental) Defines a cooldown period for dependency version updates. During the cooldown, Dependabot will not propose updates for a dependency. This only applies to version updates, not security updates. Default: - no cooldown
        :param groups: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#groups. You can create groups to package dependency updates together into a single PR. Default: []
        :param ignore: (experimental) You can use the ``ignore`` option to customize which dependencies are updated. The ignore option supports the following options. Default: []
        :param ignore_projen: (experimental) Ignores updates to ``projen``. This is required since projen updates may cause changes in committed files and anti-tamper checks will fail. Projen upgrades are covered through the ``UpgradeDependencies`` component, which cannot be enabled together with Dependabot. Default: true
        :param labels: (experimental) List of labels to apply to the created PR's.
        :param open_pull_requests_limit: (experimental) Sets the maximum of pull requests Dependabot opens for version updates. Dependabot will not open any new requests until some of those open requests are merged or closed. Default: 5
        :param registries: (experimental) Map of package registries to use. Default: - use public registries
        :param reviewers: (experimental) Specify individual reviewers or teams of reviewers for all pull requests raised for a package manager. Default: []
        :param schedule_interval: (experimental) How often to check for new versions and raise pull requests. Default: ScheduleInterval.DAILY
        :param target_branch: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#target-branch You can configure the target branch for raising pull requests for version updates against.
        :param versioning_strategy: (experimental) The strategy to use when edits manifest and lock files. Default: VersioningStrategy.LOCKFILE_ONLY The default is to only update the lock file because package.json is controlled by projen and any outside updates will fail the build.

        :stability: experimental
        '''
        if isinstance(cooldown, dict):
            cooldown = DependabotCooldown(**cooldown)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d0078e67a79ce21c460b876a72b4fbd4a358306502062bdf9bdb13085805a3f2)
            check_type(argname="argument allow", value=allow, expected_type=type_hints["allow"])
            check_type(argname="argument assignees", value=assignees, expected_type=type_hints["assignees"])
            check_type(argname="argument cooldown", value=cooldown, expected_type=type_hints["cooldown"])
            check_type(argname="argument groups", value=groups, expected_type=type_hints["groups"])
            check_type(argname="argument ignore", value=ignore, expected_type=type_hints["ignore"])
            check_type(argname="argument ignore_projen", value=ignore_projen, expected_type=type_hints["ignore_projen"])
            check_type(argname="argument labels", value=labels, expected_type=type_hints["labels"])
            check_type(argname="argument open_pull_requests_limit", value=open_pull_requests_limit, expected_type=type_hints["open_pull_requests_limit"])
            check_type(argname="argument registries", value=registries, expected_type=type_hints["registries"])
            check_type(argname="argument reviewers", value=reviewers, expected_type=type_hints["reviewers"])
            check_type(argname="argument schedule_interval", value=schedule_interval, expected_type=type_hints["schedule_interval"])
            check_type(argname="argument target_branch", value=target_branch, expected_type=type_hints["target_branch"])
            check_type(argname="argument versioning_strategy", value=versioning_strategy, expected_type=type_hints["versioning_strategy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if allow is not None:
            self._values["allow"] = allow
        if assignees is not None:
            self._values["assignees"] = assignees
        if cooldown is not None:
            self._values["cooldown"] = cooldown
        if groups is not None:
            self._values["groups"] = groups
        if ignore is not None:
            self._values["ignore"] = ignore
        if ignore_projen is not None:
            self._values["ignore_projen"] = ignore_projen
        if labels is not None:
            self._values["labels"] = labels
        if open_pull_requests_limit is not None:
            self._values["open_pull_requests_limit"] = open_pull_requests_limit
        if registries is not None:
            self._values["registries"] = registries
        if reviewers is not None:
            self._values["reviewers"] = reviewers
        if schedule_interval is not None:
            self._values["schedule_interval"] = schedule_interval
        if target_branch is not None:
            self._values["target_branch"] = target_branch
        if versioning_strategy is not None:
            self._values["versioning_strategy"] = versioning_strategy

    @builtins.property
    def allow(self) -> typing.Optional[typing.List["DependabotAllow"]]:
        '''(experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#allow.

        Use the allow option to customize which dependencies are updated. This
        applies to both version and security updates.

        :default: []

        :stability: experimental
        '''
        result = self._values.get("allow")
        return typing.cast(typing.Optional[typing.List["DependabotAllow"]], result)

    @builtins.property
    def assignees(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Specify individual assignees or teams of assignees for all pull requests raised for a package manager.

        :default: []

        :stability: experimental
        '''
        result = self._values.get("assignees")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def cooldown(self) -> typing.Optional["DependabotCooldown"]:
        '''(experimental) Defines a cooldown period for dependency version updates.

        During the cooldown, Dependabot will not propose updates for a dependency.
        This only applies to version updates, not security updates.

        :default: - no cooldown

        :see: https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#cooldown-
        :stability: experimental
        '''
        result = self._values.get("cooldown")
        return typing.cast(typing.Optional["DependabotCooldown"], result)

    @builtins.property
    def groups(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, "DependabotGroup"]]:
        '''(experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#groups.

        You can create groups to package dependency updates together into a single PR.

        :default: []

        :stability: experimental
        '''
        result = self._values.get("groups")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, "DependabotGroup"]], result)

    @builtins.property
    def ignore(self) -> typing.Optional[typing.List["DependabotIgnore"]]:
        '''(experimental) You can use the ``ignore`` option to customize which dependencies are updated.

        The ignore option supports the following options.

        :default: []

        :stability: experimental
        '''
        result = self._values.get("ignore")
        return typing.cast(typing.Optional[typing.List["DependabotIgnore"]], result)

    @builtins.property
    def ignore_projen(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Ignores updates to ``projen``.

        This is required since projen updates may cause changes in committed files
        and anti-tamper checks will fail.

        Projen upgrades are covered through the ``UpgradeDependencies`` component,
        which cannot be enabled together with Dependabot.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("ignore_projen")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of labels to apply to the created PR's.

        :stability: experimental
        '''
        result = self._values.get("labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def open_pull_requests_limit(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Sets the maximum of pull requests Dependabot opens for version updates.

        Dependabot will not open any new requests until some of those open requests
        are merged or closed.

        :default: 5

        :stability: experimental
        '''
        result = self._values.get("open_pull_requests_limit")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def registries(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, "DependabotRegistry"]]:
        '''(experimental) Map of package registries to use.

        :default: - use public registries

        :stability: experimental
        '''
        result = self._values.get("registries")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, "DependabotRegistry"]], result)

    @builtins.property
    def reviewers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Specify individual reviewers or teams of reviewers for all pull requests raised for a package manager.

        :default: []

        :stability: experimental
        '''
        result = self._values.get("reviewers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def schedule_interval(self) -> typing.Optional["DependabotScheduleInterval"]:
        '''(experimental) How often to check for new versions and raise pull requests.

        :default: ScheduleInterval.DAILY

        :stability: experimental
        '''
        result = self._values.get("schedule_interval")
        return typing.cast(typing.Optional["DependabotScheduleInterval"], result)

    @builtins.property
    def target_branch(self) -> typing.Optional[builtins.str]:
        '''(experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#target-branch You can configure the target branch for raising pull requests for version updates against.

        :stability: experimental
        '''
        result = self._values.get("target_branch")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def versioning_strategy(self) -> typing.Optional["VersioningStrategy"]:
        '''(experimental) The strategy to use when edits manifest and lock files.

        :default:

        VersioningStrategy.LOCKFILE_ONLY The default is to only update the
        lock file because package.json is controlled by projen and any outside
        updates will fail the build.

        :stability: experimental
        '''
        result = self._values.get("versioning_strategy")
        return typing.cast(typing.Optional["VersioningStrategy"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependabotOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.DependabotRegistry",
    jsii_struct_bases=[],
    name_mapping={
        "type": "type",
        "url": "url",
        "key": "key",
        "organization": "organization",
        "password": "password",
        "replaces_base": "replacesBase",
        "token": "token",
        "username": "username",
    },
)
class DependabotRegistry:
    def __init__(
        self,
        *,
        type: "DependabotRegistryType",
        url: builtins.str,
        key: typing.Optional[builtins.str] = None,
        organization: typing.Optional[builtins.str] = None,
        password: typing.Optional[builtins.str] = None,
        replaces_base: typing.Optional[builtins.bool] = None,
        token: typing.Optional[builtins.str] = None,
        username: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Use to add private registry support for dependabot.

        :param type: (experimental) Registry type e.g. 'npm-registry' or 'docker-registry'.
        :param url: (experimental) Url for the registry e.g. 'https://npm.pkg.github.com' or 'registry.hub.docker.com'.
        :param key: (experimental) A reference to a Dependabot secret containing an access key for this registry. Default: undefined
        :param organization: (experimental) Used with the hex-organization registry type. Default: undefined
        :param password: (experimental) A reference to a Dependabot secret containing the password for the specified user. Default: undefined
        :param replaces_base: (experimental) For registries with type: python-index, if the boolean value is true, pip esolves dependencies by using the specified URL rather than the base URL of the Python Package Index (by default https://pypi.org/simple). Default: undefined
        :param token: (experimental) Secret token for dependabot access e.g. '${{ secrets.DEPENDABOT_PACKAGE_TOKEN }}'. Default: undefined
        :param username: (experimental) The username that Dependabot uses to access the registry. Default: - do not authenticate

        :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#configuration-options-for-private-registries
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__71dcef0810bce091e26ea45c125fc125b6b541331dd4f1fa62466d1f52b108d4)
            check_type(argname="argument type", value=type, expected_type=type_hints["type"])
            check_type(argname="argument url", value=url, expected_type=type_hints["url"])
            check_type(argname="argument key", value=key, expected_type=type_hints["key"])
            check_type(argname="argument organization", value=organization, expected_type=type_hints["organization"])
            check_type(argname="argument password", value=password, expected_type=type_hints["password"])
            check_type(argname="argument replaces_base", value=replaces_base, expected_type=type_hints["replaces_base"])
            check_type(argname="argument token", value=token, expected_type=type_hints["token"])
            check_type(argname="argument username", value=username, expected_type=type_hints["username"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "type": type,
            "url": url,
        }
        if key is not None:
            self._values["key"] = key
        if organization is not None:
            self._values["organization"] = organization
        if password is not None:
            self._values["password"] = password
        if replaces_base is not None:
            self._values["replaces_base"] = replaces_base
        if token is not None:
            self._values["token"] = token
        if username is not None:
            self._values["username"] = username

    @builtins.property
    def type(self) -> "DependabotRegistryType":
        '''(experimental) Registry type e.g. 'npm-registry' or 'docker-registry'.

        :stability: experimental
        '''
        result = self._values.get("type")
        assert result is not None, "Required property 'type' is missing"
        return typing.cast("DependabotRegistryType", result)

    @builtins.property
    def url(self) -> builtins.str:
        '''(experimental) Url for the registry e.g. 'https://npm.pkg.github.com' or 'registry.hub.docker.com'.

        :stability: experimental
        '''
        result = self._values.get("url")
        assert result is not None, "Required property 'url' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def key(self) -> typing.Optional[builtins.str]:
        '''(experimental) A reference to a Dependabot secret containing an access key for this registry.

        :default: undefined

        :stability: experimental
        '''
        result = self._values.get("key")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def organization(self) -> typing.Optional[builtins.str]:
        '''(experimental) Used with the hex-organization registry type.

        :default: undefined

        :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#hex-organization
        :stability: experimental
        '''
        result = self._values.get("organization")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def password(self) -> typing.Optional[builtins.str]:
        '''(experimental) A reference to a Dependabot secret containing the password for the specified user.

        :default: undefined

        :stability: experimental
        '''
        result = self._values.get("password")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def replaces_base(self) -> typing.Optional[builtins.bool]:
        '''(experimental) For registries with type: python-index, if the boolean value is true, pip esolves dependencies by using the specified URL rather than the base URL of the Python Package Index (by default https://pypi.org/simple).

        :default: undefined

        :stability: experimental
        '''
        result = self._values.get("replaces_base")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def token(self) -> typing.Optional[builtins.str]:
        '''(experimental) Secret token for dependabot access e.g. '${{ secrets.DEPENDABOT_PACKAGE_TOKEN }}'.

        :default: undefined

        :stability: experimental
        '''
        result = self._values.get("token")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def username(self) -> typing.Optional[builtins.str]:
        '''(experimental) The username that Dependabot uses to access the registry.

        :default: - do not authenticate

        :stability: experimental
        '''
        result = self._values.get("username")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependabotRegistry(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.DependabotRegistryType")
class DependabotRegistryType(enum.Enum):
    '''(experimental) Each configuration type requires you to provide particular settings.

    Some types allow more than one way to connect

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#configuration-options-for-private-registries
    :stability: experimental
    '''

    COMPOSER_REGISTRY = "COMPOSER_REGISTRY"
    '''(experimental) The composer-repository type supports username and password.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#composer-repository
    :stability: experimental
    '''
    DOCKER_REGISTRY = "DOCKER_REGISTRY"
    '''(experimental) The docker-registry type supports username and password.

    The docker-registry type can also be used to pull from Amazon ECR using static AWS credentials

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#docker-registry
    :stability: experimental
    '''
    GIT = "GIT"
    '''(experimental) The git type supports username and password.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#git
    :stability: experimental
    '''
    HEX_ORGANIZATION = "HEX_ORGANIZATION"
    '''(experimental) The hex-organization type supports organization and key.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#hex-organization
    :stability: experimental
    '''
    MAVEN_REPOSITORY = "MAVEN_REPOSITORY"
    '''(experimental) The maven-repository type supports username and password, or token.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#maven-repository
    :stability: experimental
    '''
    NPM_REGISTRY = "NPM_REGISTRY"
    '''(experimental) The npm-registry type supports username and password, or token.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#npm-registry
    :stability: experimental
    '''
    NUGET_FEED = "NUGET_FEED"
    '''(experimental) The nuget-feed type supports username and password, or token.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#nuget-feed
    :stability: experimental
    '''
    PYTHON_INDEX = "PYTHON_INDEX"
    '''(experimental) The python-index type supports username and password, or token.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#python-index
    :stability: experimental
    '''
    RUBYGEMS_SERVER = "RUBYGEMS_SERVER"
    '''(experimental) The rubygems-server type supports username and password, or token.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#rubygems-server
    :stability: experimental
    '''
    TERRAFORM_REGISTRY = "TERRAFORM_REGISTRY"
    '''(experimental) The terraform-registry type supports a token.

    :see: https://docs.github.com/en/code-security/supply-chain-security/keeping-your-dependencies-updated-automatically/configuration-options-for-dependency-updates#terraform-registry
    :stability: experimental
    '''


@jsii.enum(jsii_type="projen.github.DependabotScheduleInterval")
class DependabotScheduleInterval(enum.Enum):
    '''(experimental) How often to check for new versions and raise pull requests for version updates.

    :stability: experimental
    '''

    DAILY = "DAILY"
    '''(experimental) Runs on every weekday, Monday to Friday.

    :stability: experimental
    '''
    WEEKLY = "WEEKLY"
    '''(experimental) Runs once each week.

    By default, this is on Monday.

    :stability: experimental
    '''
    MONTHLY = "MONTHLY"
    '''(experimental) Runs once each month.

    This is on the first day of the month.

    :stability: experimental
    '''


class DependencyReview(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.DependencyReview",
):
    '''(experimental) Adds a GitHub workflow that runs the dependency-review-action on pull requests.

    This action scans pull requests for dependency changes and raises an error
    if any vulnerabilities or invalid licenses are introduced.

    :see: https://github.com/actions/dependency-review-action
    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        allow_ghsas: typing.Optional[typing.Sequence[builtins.str]] = None,
        allow_licenses: typing.Optional[typing.Sequence[builtins.str]] = None,
        comment_summary_in_pr: typing.Optional[builtins.str] = None,
        config_file: typing.Optional[builtins.str] = None,
        deny_packages: typing.Optional[typing.Sequence[builtins.str]] = None,
        fail_on_scopes: typing.Optional[typing.Sequence[builtins.str]] = None,
        fail_on_severity: typing.Optional[builtins.str] = None,
        license_check: typing.Optional[builtins.bool] = None,
        show_open_ssf_scorecard: typing.Optional[builtins.bool] = None,
        vulnerability_check: typing.Optional[builtins.bool] = None,
        warn_only: typing.Optional[builtins.bool] = None,
        warn_on_open_ssf_scorecard_level: typing.Optional[jsii.Number] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param github: -
        :param allow_ghsas: (experimental) GitHub Advisory Database IDs that can be skipped during detection. Default: - no advisories are skipped
        :param allow_licenses: (experimental) List of allowed SPDX license identifiers. Default: - no license allow-list
        :param comment_summary_in_pr: (experimental) Whether to post a comment summary on the PR. Default: "always"
        :param config_file: (experimental) Path to an external configuration file. Default: - no external config
        :param deny_packages: (experimental) Packages to block in a PR (in purl format). Default: - no packages are denied
        :param fail_on_scopes: (experimental) Scopes of dependencies to fail on. Default: - no scopes filter (action default is "runtime")
        :param fail_on_severity: (experimental) The severity level at which the action will fail. Default: - no minimum severity (action default is "low")
        :param license_check: (experimental) Enable or disable the license check. Default: true
        :param show_open_ssf_scorecard: (experimental) Show OpenSSF Scorecard scores for dependencies. Default: true
        :param vulnerability_check: (experimental) Enable or disable the vulnerability check. Default: true
        :param warn_only: (experimental) When true, the action will only warn and not fail. Default: false
        :param warn_on_open_ssf_scorecard_level: (experimental) Score threshold for OpenSSF Scorecard warnings. Default: 3
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d1a93740635d98ed2858c12bde3e4024184432c48c6ca7bd06ba503c1d3dabf)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = DependencyReviewOptions(
            allow_ghsas=allow_ghsas,
            allow_licenses=allow_licenses,
            comment_summary_in_pr=comment_summary_in_pr,
            config_file=config_file,
            deny_packages=deny_packages,
            fail_on_scopes=fail_on_scopes,
            fail_on_severity=fail_on_severity,
            license_check=license_check,
            show_open_ssf_scorecard=show_open_ssf_scorecard,
            vulnerability_check=vulnerability_check,
            warn_only=warn_only,
            warn_on_open_ssf_scorecard_level=warn_on_open_ssf_scorecard_level,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [github, options])


@jsii.data_type(
    jsii_type="projen.github.DependencyReviewOptions",
    jsii_struct_bases=[_projen_04054675.RunsOnOptions],
    name_mapping={
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "allow_ghsas": "allowGhsas",
        "allow_licenses": "allowLicenses",
        "comment_summary_in_pr": "commentSummaryInPr",
        "config_file": "configFile",
        "deny_packages": "denyPackages",
        "fail_on_scopes": "failOnScopes",
        "fail_on_severity": "failOnSeverity",
        "license_check": "licenseCheck",
        "show_open_ssf_scorecard": "showOpenSSFScorecard",
        "vulnerability_check": "vulnerabilityCheck",
        "warn_only": "warnOnly",
        "warn_on_open_ssf_scorecard_level": "warnOnOpenSSFScorecardLevel",
    },
)
class DependencyReviewOptions(_projen_04054675.RunsOnOptions):
    def __init__(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        allow_ghsas: typing.Optional[typing.Sequence[builtins.str]] = None,
        allow_licenses: typing.Optional[typing.Sequence[builtins.str]] = None,
        comment_summary_in_pr: typing.Optional[builtins.str] = None,
        config_file: typing.Optional[builtins.str] = None,
        deny_packages: typing.Optional[typing.Sequence[builtins.str]] = None,
        fail_on_scopes: typing.Optional[typing.Sequence[builtins.str]] = None,
        fail_on_severity: typing.Optional[builtins.str] = None,
        license_check: typing.Optional[builtins.bool] = None,
        show_open_ssf_scorecard: typing.Optional[builtins.bool] = None,
        vulnerability_check: typing.Optional[builtins.bool] = None,
        warn_only: typing.Optional[builtins.bool] = None,
        warn_on_open_ssf_scorecard_level: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''(experimental) Options for the DependencyReview component.

        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param allow_ghsas: (experimental) GitHub Advisory Database IDs that can be skipped during detection. Default: - no advisories are skipped
        :param allow_licenses: (experimental) List of allowed SPDX license identifiers. Default: - no license allow-list
        :param comment_summary_in_pr: (experimental) Whether to post a comment summary on the PR. Default: "always"
        :param config_file: (experimental) Path to an external configuration file. Default: - no external config
        :param deny_packages: (experimental) Packages to block in a PR (in purl format). Default: - no packages are denied
        :param fail_on_scopes: (experimental) Scopes of dependencies to fail on. Default: - no scopes filter (action default is "runtime")
        :param fail_on_severity: (experimental) The severity level at which the action will fail. Default: - no minimum severity (action default is "low")
        :param license_check: (experimental) Enable or disable the license check. Default: true
        :param show_open_ssf_scorecard: (experimental) Show OpenSSF Scorecard scores for dependencies. Default: true
        :param vulnerability_check: (experimental) Enable or disable the vulnerability check. Default: true
        :param warn_only: (experimental) When true, the action will only warn and not fail. Default: false
        :param warn_on_open_ssf_scorecard_level: (experimental) Score threshold for OpenSSF Scorecard warnings. Default: 3

        :stability: experimental
        '''
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e65ca485637cc926ed0db9d01876f7212e4f08726ceed0e5ffec8be73e88bdcb)
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument allow_ghsas", value=allow_ghsas, expected_type=type_hints["allow_ghsas"])
            check_type(argname="argument allow_licenses", value=allow_licenses, expected_type=type_hints["allow_licenses"])
            check_type(argname="argument comment_summary_in_pr", value=comment_summary_in_pr, expected_type=type_hints["comment_summary_in_pr"])
            check_type(argname="argument config_file", value=config_file, expected_type=type_hints["config_file"])
            check_type(argname="argument deny_packages", value=deny_packages, expected_type=type_hints["deny_packages"])
            check_type(argname="argument fail_on_scopes", value=fail_on_scopes, expected_type=type_hints["fail_on_scopes"])
            check_type(argname="argument fail_on_severity", value=fail_on_severity, expected_type=type_hints["fail_on_severity"])
            check_type(argname="argument license_check", value=license_check, expected_type=type_hints["license_check"])
            check_type(argname="argument show_open_ssf_scorecard", value=show_open_ssf_scorecard, expected_type=type_hints["show_open_ssf_scorecard"])
            check_type(argname="argument vulnerability_check", value=vulnerability_check, expected_type=type_hints["vulnerability_check"])
            check_type(argname="argument warn_only", value=warn_only, expected_type=type_hints["warn_only"])
            check_type(argname="argument warn_on_open_ssf_scorecard_level", value=warn_on_open_ssf_scorecard_level, expected_type=type_hints["warn_on_open_ssf_scorecard_level"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if allow_ghsas is not None:
            self._values["allow_ghsas"] = allow_ghsas
        if allow_licenses is not None:
            self._values["allow_licenses"] = allow_licenses
        if comment_summary_in_pr is not None:
            self._values["comment_summary_in_pr"] = comment_summary_in_pr
        if config_file is not None:
            self._values["config_file"] = config_file
        if deny_packages is not None:
            self._values["deny_packages"] = deny_packages
        if fail_on_scopes is not None:
            self._values["fail_on_scopes"] = fail_on_scopes
        if fail_on_severity is not None:
            self._values["fail_on_severity"] = fail_on_severity
        if license_check is not None:
            self._values["license_check"] = license_check
        if show_open_ssf_scorecard is not None:
            self._values["show_open_ssf_scorecard"] = show_open_ssf_scorecard
        if vulnerability_check is not None:
            self._values["vulnerability_check"] = vulnerability_check
        if warn_only is not None:
            self._values["warn_only"] = warn_only
        if warn_on_open_ssf_scorecard_level is not None:
            self._values["warn_on_open_ssf_scorecard_level"] = warn_on_open_ssf_scorecard_level

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def allow_ghsas(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) GitHub Advisory Database IDs that can be skipped during detection.

        :default: - no advisories are skipped

        :stability: experimental
        '''
        result = self._values.get("allow_ghsas")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def allow_licenses(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of allowed SPDX license identifiers.

        :default: - no license allow-list

        :stability: experimental
        '''
        result = self._values.get("allow_licenses")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def comment_summary_in_pr(self) -> typing.Optional[builtins.str]:
        '''(experimental) Whether to post a comment summary on the PR.

        :default: "always"

        :stability: experimental
        '''
        result = self._values.get("comment_summary_in_pr")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def config_file(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to an external configuration file.

        :default: - no external config

        :stability: experimental
        '''
        result = self._values.get("config_file")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def deny_packages(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Packages to block in a PR (in purl format).

        :default: - no packages are denied

        :stability: experimental
        '''
        result = self._values.get("deny_packages")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def fail_on_scopes(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Scopes of dependencies to fail on.

        :default: - no scopes filter (action default is "runtime")

        :stability: experimental
        '''
        result = self._values.get("fail_on_scopes")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def fail_on_severity(self) -> typing.Optional[builtins.str]:
        '''(experimental) The severity level at which the action will fail.

        :default: - no minimum severity (action default is "low")

        :stability: experimental
        '''
        result = self._values.get("fail_on_severity")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license_check(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable or disable the license check.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("license_check")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def show_open_ssf_scorecard(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Show OpenSSF Scorecard scores for dependencies.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("show_open_ssf_scorecard")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def vulnerability_check(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable or disable the vulnerability check.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("vulnerability_check")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def warn_only(self) -> typing.Optional[builtins.bool]:
        '''(experimental) When true, the action will only warn and not fail.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("warn_only")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def warn_on_open_ssf_scorecard_level(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Score threshold for OpenSSF Scorecard warnings.

        :default: 3

        :stability: experimental
        '''
        result = self._values.get("warn_on_open_ssf_scorecard_level")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DependencyReviewOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.DownloadArtifactOptions",
    jsii_struct_bases=[_workflows_2b7f1587.JobStepConfiguration],
    name_mapping={
        "env": "env",
        "id": "id",
        "if_": "if",
        "name": "name",
        "shell": "shell",
        "working_directory": "workingDirectory",
        "background": "background",
        "cancel": "cancel",
        "continue_on_error": "continueOnError",
        "parallel": "parallel",
        "timeout_minutes": "timeoutMinutes",
        "wait": "wait",
        "wait_all": "waitAll",
        "with_": "with",
    },
)
class DownloadArtifactOptions(_workflows_2b7f1587.JobStepConfiguration):
    def __init__(
        self,
        *,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        with_: typing.Union["DownloadArtifactWith", typing.Dict[builtins.str, typing.Any]],
    ) -> None:
        '''
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param with_: (experimental) Options for ``download-artifact``.

        :stability: experimental
        '''
        if isinstance(with_, dict):
            with_ = DownloadArtifactWith(**with_)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c7f153d5c1001fcb119385a05448ea85e212f46cc420d578734261b8353a641b)
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument if_", value=if_, expected_type=type_hints["if_"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument shell", value=shell, expected_type=type_hints["shell"])
            check_type(argname="argument working_directory", value=working_directory, expected_type=type_hints["working_directory"])
            check_type(argname="argument background", value=background, expected_type=type_hints["background"])
            check_type(argname="argument cancel", value=cancel, expected_type=type_hints["cancel"])
            check_type(argname="argument continue_on_error", value=continue_on_error, expected_type=type_hints["continue_on_error"])
            check_type(argname="argument parallel", value=parallel, expected_type=type_hints["parallel"])
            check_type(argname="argument timeout_minutes", value=timeout_minutes, expected_type=type_hints["timeout_minutes"])
            check_type(argname="argument wait", value=wait, expected_type=type_hints["wait"])
            check_type(argname="argument wait_all", value=wait_all, expected_type=type_hints["wait_all"])
            check_type(argname="argument with_", value=with_, expected_type=type_hints["with_"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "with_": with_,
        }
        if env is not None:
            self._values["env"] = env
        if id is not None:
            self._values["id"] = id
        if if_ is not None:
            self._values["if_"] = if_
        if name is not None:
            self._values["name"] = name
        if shell is not None:
            self._values["shell"] = shell
        if working_directory is not None:
            self._values["working_directory"] = working_directory
        if background is not None:
            self._values["background"] = background
        if cancel is not None:
            self._values["cancel"] = cancel
        if continue_on_error is not None:
            self._values["continue_on_error"] = continue_on_error
        if parallel is not None:
            self._values["parallel"] = parallel
        if timeout_minutes is not None:
            self._values["timeout_minutes"] = timeout_minutes
        if wait is not None:
            self._values["wait"] = wait
        if wait_all is not None:
            self._values["wait_all"] = wait_all

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Sets environment variables for steps to use in the runner environment.

        You can also set environment variables for the entire workflow or a job.

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def id(self) -> typing.Optional[builtins.str]:
        '''(experimental) A unique identifier for the step.

        You can use the id to reference the
        step in contexts.

        :stability: experimental
        '''
        result = self._values.get("id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def if_(self) -> typing.Optional[builtins.str]:
        '''(experimental) You can use the if conditional to prevent a job from running unless a condition is met.

        You can use any supported context and expression to
        create a conditional.

        :stability: experimental
        '''
        result = self._values.get("if_")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) A name for your step to display on GitHub.

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def shell(self) -> typing.Optional[builtins.str]:
        '''(experimental) Overrides the default shell settings in the runner's operating system and the job's default.

        Refer to GitHub documentation for allowed values.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsshell
        :stability: experimental
        '''
        result = self._values.get("shell")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def working_directory(self) -> typing.Optional[builtins.str]:
        '''(experimental) Specifies a working directory for a step.

        Overrides a job's working directory.

        :stability: experimental
        '''
        result = self._values.get("working_directory")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def background(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish.

        Use for long-running processes, such as
        databases, servers, or monitoring tasks, that need to run alongside other
        steps.

        Synchronize with background steps later using ``wait`` or ``waitAll``, or
        stop them with ``cancel``. Give the step an ``id`` so it can be referenced.

        A maximum of 10 background steps can run concurrently in a single job;
        additional background steps are queued until a slot is free.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsbackground
        :stability: experimental
        '''
        result = self._values.get("background")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def cancel(self) -> typing.Optional[builtins.str]:
        '''(experimental) Gracefully terminates a running background step, referenced by its ``id``.

        The runner sends the step's process a termination signal (SIGTERM) so it
        can clean up, and forcibly stops it (SIGKILL) if it does not exit within
        a short grace period.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepscancel
        :stability: experimental
        '''
        result = self._values.get("cancel")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def continue_on_error(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Prevents a job from failing when a step fails.

        Set to true to allow a job
        to pass when this step fails.

        :stability: experimental
        '''
        result = self._values.get("continue_on_error")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def parallel(self) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing.

        This is shorthand for declaring each step with
        ``background: true`` followed by a ``wait`` step.

        Use this when you have a self-contained group of independent steps that
        can all run at the same time and don't need to be referenced
        individually. Use ``background`` instead when you need finer control, such
        as starting a long-running process that stays up while later steps run.

        Each step in the group is subject to the same 10-step concurrency limit
        as other background steps. Cannot be used inside a composite action.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsparallel
        :stability: experimental
        '''
        result = self._values.get("parallel")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def timeout_minutes(self) -> typing.Optional[jsii.Number]:
        '''(experimental) The maximum number of minutes to run the step before killing the process.

        :stability: experimental
        '''
        result = self._values.get("timeout_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def wait(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for.

        This step performs no work itself; it only blocks until the referenced
        background steps finish. If a referenced background step failed, the
        ``wait`` step fails too.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait
        :stability: experimental
        '''
        result = self._values.get("wait")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def wait_all(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Pauses the job until all active background steps complete.

        Fails if any
        of the background steps it waits on failed, unless ``continueOnError`` is
        set on this step.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait-all
        :stability: experimental
        '''
        result = self._values.get("wait_all")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def with_(self) -> "DownloadArtifactWith":
        '''(experimental) Options for ``download-artifact``.

        :stability: experimental
        '''
        result = self._values.get("with_")
        assert result is not None, "Required property 'with_' is missing"
        return typing.cast("DownloadArtifactWith", result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DownloadArtifactOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.DownloadArtifactWith",
    jsii_struct_bases=[],
    name_mapping={
        "artifact_ids": "artifactIds",
        "merge_multiple": "mergeMultiple",
        "name": "name",
        "path": "path",
        "pattern": "pattern",
        "repository": "repository",
        "run_id": "runId",
        "token": "token",
    },
)
class DownloadArtifactWith:
    def __init__(
        self,
        *,
        artifact_ids: typing.Optional[typing.Sequence[builtins.str]] = None,
        merge_multiple: typing.Optional[builtins.bool] = None,
        name: typing.Optional[builtins.str] = None,
        path: typing.Optional[builtins.str] = None,
        pattern: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        run_id: typing.Optional[builtins.str] = None,
        token: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param artifact_ids: (experimental) IDs of the artifacts to download. Either inputs ``artifact-ids`` or ``name`` can be used, but not both.
        :param merge_multiple: (experimental) When multiple artifacts are matched, this changes the behavior of the destination directories If true, the downloaded artifacts will be in the same directory specified by path If false, the downloaded artifacts will be extracted into individual named directories within the specified path. Default: false
        :param name: (experimental) Name of the artifact to download. Default: - If unspecified, all artifacts for the run are downloaded
        :param path: (experimental) A file, directory or wildcard pattern that describes what to download. Supports basic tilde expansion. Default: - $GITHUB_WORKSPACE
        :param pattern: (experimental) A glob pattern to the artifacts that should be downloaded This is ignored if name is specified.
        :param repository: (experimental) The repository owner and the repository name joined together by "/" If github-token is specified, this is the repository that artifacts will be downloaded from. Default: - ${{ github.repository }}
        :param run_id: (experimental) The id of the workflow run where the desired download artifact was uploaded from If github-token is specified, this is the run that artifacts will be downloaded from. Default: - ${{ github.run_id }}
        :param token: (experimental) The GitHub token used to authenticate with the GitHub API to download artifacts from a different repository or from a different workflow run. Default: - If unspecified, the action will download artifacts from the current repo and the current workflow run

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3e5008f68a85d8490ecf62a54f413b82cc795d9a14d3bc8eabcc2720f31de50c)
            check_type(argname="argument artifact_ids", value=artifact_ids, expected_type=type_hints["artifact_ids"])
            check_type(argname="argument merge_multiple", value=merge_multiple, expected_type=type_hints["merge_multiple"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument path", value=path, expected_type=type_hints["path"])
            check_type(argname="argument pattern", value=pattern, expected_type=type_hints["pattern"])
            check_type(argname="argument repository", value=repository, expected_type=type_hints["repository"])
            check_type(argname="argument run_id", value=run_id, expected_type=type_hints["run_id"])
            check_type(argname="argument token", value=token, expected_type=type_hints["token"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if artifact_ids is not None:
            self._values["artifact_ids"] = artifact_ids
        if merge_multiple is not None:
            self._values["merge_multiple"] = merge_multiple
        if name is not None:
            self._values["name"] = name
        if path is not None:
            self._values["path"] = path
        if pattern is not None:
            self._values["pattern"] = pattern
        if repository is not None:
            self._values["repository"] = repository
        if run_id is not None:
            self._values["run_id"] = run_id
        if token is not None:
            self._values["token"] = token

    @builtins.property
    def artifact_ids(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) IDs of the artifacts to download.

        Either inputs ``artifact-ids`` or ``name`` can be used, but not both.

        :stability: experimental
        '''
        result = self._values.get("artifact_ids")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def merge_multiple(self) -> typing.Optional[builtins.bool]:
        '''(experimental) When multiple artifacts are matched, this changes the behavior of the destination directories If true, the downloaded artifacts will be in the same directory specified by path If false, the downloaded artifacts will be extracted into individual named directories within the specified path.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("merge_multiple")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the artifact to download.

        :default: - If unspecified, all artifacts for the run are downloaded

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def path(self) -> typing.Optional[builtins.str]:
        '''(experimental) A file, directory or wildcard pattern that describes what to download.

        Supports basic tilde expansion.

        :default: - $GITHUB_WORKSPACE

        :stability: experimental
        '''
        result = self._values.get("path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def pattern(self) -> typing.Optional[builtins.str]:
        '''(experimental) A glob pattern to the artifacts that should be downloaded This is ignored if name is specified.

        :stability: experimental
        '''
        result = self._values.get("pattern")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repository(self) -> typing.Optional[builtins.str]:
        '''(experimental) The repository owner and the repository name joined together by "/" If github-token is specified, this is the repository that artifacts will be downloaded from.

        :default: - ${{ github.repository }}

        :stability: experimental
        '''
        result = self._values.get("repository")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def run_id(self) -> typing.Optional[builtins.str]:
        '''(experimental) The id of the workflow run where the desired download artifact was uploaded from If github-token is specified, this is the run that artifacts will be downloaded from.

        :default: - ${{ github.run_id }}

        :stability: experimental
        '''
        result = self._values.get("run_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def token(self) -> typing.Optional[builtins.str]:
        '''(experimental) The GitHub token used to authenticate with the GitHub API to download artifacts from a different repository or from a different workflow run.

        :default: - If unspecified, the action will download artifacts from the current repo and the current workflow run

        :stability: experimental
        '''
        result = self._values.get("token")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DownloadArtifactWith(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GitHub(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.GitHub",
):
    '''
    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        checkout_submodules: typing.Optional["CheckoutSubmodules"] = None,
        dependency_review: typing.Optional[builtins.bool] = None,
        dependency_review_options: typing.Optional[typing.Union["DependencyReviewOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        download_lfs: typing.Optional[builtins.bool] = None,
        kodiak: typing.Optional[builtins.bool] = None,
        kodiak_options: typing.Optional[typing.Union["KodiakOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        merge_queue: typing.Optional[builtins.bool] = None,
        merge_queue_options: typing.Optional[typing.Union["MergeQueueOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        mergify: typing.Optional[builtins.bool] = None,
        mergify_options: typing.Optional[typing.Union["MergifyOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        projen_credentials: typing.Optional["GithubCredentials"] = None,
        pull_request_backport: typing.Optional[builtins.bool] = None,
        pull_request_backport_options: typing.Optional[typing.Union["PullRequestBackportOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request_lint: typing.Optional[builtins.bool] = None,
        pull_request_lint_options: typing.Optional[typing.Union["PullRequestLintOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflow_runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        workflow_runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflows: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''
        :param project: -
        :param checkout_submodules: (experimental) Whether to checkout Git submodules. Default: CheckoutSubmodules.DISABLED
        :param dependency_review: (experimental) Enable the dependency-review-action workflow on pull requests. Adds a separate workflow that runs ``actions/dependency-review-action`` to scan pull requests for newly introduced vulnerable or non-compliant dependencies. Default: false
        :param dependency_review_options: (experimental) Options for the dependency review workflow. Only used when ``dependencyReview`` is ``true``. Default: - default options
        :param download_lfs: (experimental) Download files in LFS in workflows. Default: true if the associated project has ``lfsPatterns``, ``false`` otherwise
        :param kodiak: (experimental) Whether Kodiak (``.kodiak.toml``) should be enabled on this repository. Default: false
        :param kodiak_options: (experimental) Options for Kodiak. Default: - default options
        :param merge_queue: (experimental) Whether a merge queue should be used on this repository to merge pull requests. Requires additional configuration of the repositories branch protection rules. Default: false
        :param merge_queue_options: (experimental) Options for MergeQueue. Default: - default options
        :param mergify: (experimental) Whether mergify should be enabled on this repository or not. Default: true
        :param mergify_options: (experimental) Options for Mergify. Default: - default options
        :param projen_credentials: (experimental) Choose a method of providing GitHub API access for projen workflows. Default: - use a personal access token named PROJEN_GITHUB_TOKEN
        :param pull_request_backport: (experimental) Add a workflow that allows backport of PRs to other branches using labels. When opening a new PR add a backport label to it, and the PR will be backported to the target branches once the PR is merged. Should not be used together with mergify. Default: false
        :param pull_request_backport_options: (experimental) Options for configuring pull request backport. Default: - see defaults in ``PullRequestBackportOptions``
        :param pull_request_lint: (experimental) Add a workflow that performs basic checks for pull requests, like validating that PRs follow Conventional Commits. Default: true
        :param pull_request_lint_options: (experimental) Options for configuring a pull request linter. Default: - see defaults in ``PullRequestLintOptions``
        :param workflow_runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param workflow_runs_on_group: (experimental) Github Runner Group selection options.
        :param workflows: (experimental) Enables GitHub workflows. If this is set to ``false``, workflows will not be created. Default: true

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__65db11e8703472c7fa4e013294c649e43b7f8634b29ca11be71b46d8c549c4d1)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = GitHubOptions(
            checkout_submodules=checkout_submodules,
            dependency_review=dependency_review,
            dependency_review_options=dependency_review_options,
            download_lfs=download_lfs,
            kodiak=kodiak,
            kodiak_options=kodiak_options,
            merge_queue=merge_queue,
            merge_queue_options=merge_queue_options,
            mergify=mergify,
            mergify_options=mergify_options,
            projen_credentials=projen_credentials,
            pull_request_backport=pull_request_backport,
            pull_request_backport_options=pull_request_backport_options,
            pull_request_lint=pull_request_lint,
            pull_request_lint_options=pull_request_lint_options,
            workflow_runs_on=workflow_runs_on,
            workflow_runs_on_group=workflow_runs_on_group,
            workflows=workflows,
        )

        jsii.create(self.__class__, self, [project, options])

    @jsii.member(jsii_name="of")
    @builtins.classmethod
    def of(cls, project: "_projen_04054675.Project") -> typing.Optional["GitHub"]:
        '''(experimental) Returns the ``GitHub`` component of a project or ``undefined`` if the project does not have a GitHub component.

        :param project: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f1f9f6e10bd4208bf86fd269c2d9b1be37bfe497219300efebf37a151efc972e)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        return typing.cast(typing.Optional["GitHub"], jsii.sinvoke(cls, "of", [project]))

    @jsii.member(jsii_name="addDependabot")
    def add_dependabot(
        self,
        *,
        allow: typing.Optional[typing.Sequence[typing.Union["DependabotAllow", typing.Dict[builtins.str, typing.Any]]]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        cooldown: typing.Optional[typing.Union["DependabotCooldown", typing.Dict[builtins.str, typing.Any]]] = None,
        groups: typing.Optional[typing.Mapping[builtins.str, typing.Union["DependabotGroup", typing.Dict[builtins.str, typing.Any]]]] = None,
        ignore: typing.Optional[typing.Sequence[typing.Union["DependabotIgnore", typing.Dict[builtins.str, typing.Any]]]] = None,
        ignore_projen: typing.Optional[builtins.bool] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        open_pull_requests_limit: typing.Optional[jsii.Number] = None,
        registries: typing.Optional[typing.Mapping[builtins.str, typing.Union["DependabotRegistry", typing.Dict[builtins.str, typing.Any]]]] = None,
        reviewers: typing.Optional[typing.Sequence[builtins.str]] = None,
        schedule_interval: typing.Optional["DependabotScheduleInterval"] = None,
        target_branch: typing.Optional[builtins.str] = None,
        versioning_strategy: typing.Optional["VersioningStrategy"] = None,
    ) -> "Dependabot":
        '''
        :param allow: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#allow. Use the allow option to customize which dependencies are updated. This applies to both version and security updates. Default: []
        :param assignees: (experimental) Specify individual assignees or teams of assignees for all pull requests raised for a package manager. Default: []
        :param cooldown: (experimental) Defines a cooldown period for dependency version updates. During the cooldown, Dependabot will not propose updates for a dependency. This only applies to version updates, not security updates. Default: - no cooldown
        :param groups: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#groups. You can create groups to package dependency updates together into a single PR. Default: []
        :param ignore: (experimental) You can use the ``ignore`` option to customize which dependencies are updated. The ignore option supports the following options. Default: []
        :param ignore_projen: (experimental) Ignores updates to ``projen``. This is required since projen updates may cause changes in committed files and anti-tamper checks will fail. Projen upgrades are covered through the ``UpgradeDependencies`` component, which cannot be enabled together with Dependabot. Default: true
        :param labels: (experimental) List of labels to apply to the created PR's.
        :param open_pull_requests_limit: (experimental) Sets the maximum of pull requests Dependabot opens for version updates. Dependabot will not open any new requests until some of those open requests are merged or closed. Default: 5
        :param registries: (experimental) Map of package registries to use. Default: - use public registries
        :param reviewers: (experimental) Specify individual reviewers or teams of reviewers for all pull requests raised for a package manager. Default: []
        :param schedule_interval: (experimental) How often to check for new versions and raise pull requests. Default: ScheduleInterval.DAILY
        :param target_branch: (experimental) https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file#target-branch You can configure the target branch for raising pull requests for version updates against.
        :param versioning_strategy: (experimental) The strategy to use when edits manifest and lock files. Default: VersioningStrategy.LOCKFILE_ONLY The default is to only update the lock file because package.json is controlled by projen and any outside updates will fail the build.

        :stability: experimental
        '''
        options = DependabotOptions(
            allow=allow,
            assignees=assignees,
            cooldown=cooldown,
            groups=groups,
            ignore=ignore,
            ignore_projen=ignore_projen,
            labels=labels,
            open_pull_requests_limit=open_pull_requests_limit,
            registries=registries,
            reviewers=reviewers,
            schedule_interval=schedule_interval,
            target_branch=target_branch,
            versioning_strategy=versioning_strategy,
        )

        return typing.cast("Dependabot", jsii.invoke(self, "addDependabot", [options]))

    @jsii.member(jsii_name="addPullRequestTemplate")
    def add_pull_request_template(
        self,
        *content: builtins.str,
    ) -> "PullRequestTemplate":
        '''
        :param content: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4837ecd412981af090d26642873c81c7ca7b69a5c2079c390fb0d3d7168522ff)
            check_type(argname="argument content", value=content, expected_type=typing.Tuple[type_hints["content"], ...]) # pyright: ignore [reportGeneralTypeIssues]
        return typing.cast("PullRequestTemplate", jsii.invoke(self, "addPullRequestTemplate", [*content]))

    @jsii.member(jsii_name="addWorkflow")
    def add_workflow(self, name: builtins.str) -> "GithubWorkflow":
        '''(experimental) Adds a workflow to the project.

        :param name: Name of the workflow.

        :return: a GithubWorkflow instance

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79e4dc466f25fa1bf920982b1e4d0a98ce7f5ac928835c4607e7f8879a2e1d06)
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        return typing.cast("GithubWorkflow", jsii.invoke(self, "addWorkflow", [name]))

    @jsii.member(jsii_name="runsOnConfig")
    def runs_on_config(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> "_projen_04054675.RunsOnConfig":
        '''(experimental) Resolves the ``runsOn``/``runsOnGroup`` config for a job, falling back to the project's global runner selection (``workflowRunsOn``/``workflowRunsOnGroup``) when ``options`` does not specify one.

        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        options = _projen_04054675.RunsOnOptions(
            runs_on=runs_on, runs_on_group=runs_on_group
        )

        return typing.cast("_projen_04054675.RunsOnConfig", jsii.invoke(self, "runsOnConfig", [options]))

    @jsii.member(jsii_name="tryFindWorkflow")
    def try_find_workflow(
        self,
        name: builtins.str,
    ) -> typing.Optional["GithubWorkflow"]:
        '''(experimental) Finds a GitHub workflow by name.

        Returns ``undefined`` if the workflow cannot be found.

        :param name: The name of the GitHub workflow.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f821cd3bc9db1cb000e2f440c05596f751009b48915d68cabe70e35b8d76b9b)
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        return typing.cast(typing.Optional["GithubWorkflow"], jsii.invoke(self, "tryFindWorkflow", [name]))

    @builtins.property
    @jsii.member(jsii_name="actions")
    def actions(self) -> "GitHubActionsProvider":
        '''(experimental) The GitHub Actions provider used to manage the versions of actions used in steps.

        :stability: experimental
        '''
        return typing.cast("GitHubActionsProvider", jsii.get(self, "actions"))

    @builtins.property
    @jsii.member(jsii_name="checkoutSubmodules")
    def checkout_submodules(self) -> "CheckoutSubmodules":
        '''(experimental) Whether checking out Git submodules is enabled for this GitHub project.

        :stability: experimental
        '''
        return typing.cast("CheckoutSubmodules", jsii.get(self, "checkoutSubmodules"))

    @builtins.property
    @jsii.member(jsii_name="downloadLfs")
    def download_lfs(self) -> builtins.bool:
        '''(experimental) Whether downloading from LFS is enabled for this GitHub project.

        :stability: experimental
        '''
        return typing.cast(builtins.bool, jsii.get(self, "downloadLfs"))

    @builtins.property
    @jsii.member(jsii_name="projenCredentials")
    def projen_credentials(self) -> "GithubCredentials":
        '''(experimental) GitHub API authentication method used by projen workflows.

        :stability: experimental
        '''
        return typing.cast("GithubCredentials", jsii.get(self, "projenCredentials"))

    @builtins.property
    @jsii.member(jsii_name="workflows")
    def workflows(self) -> typing.List["GithubWorkflow"]:
        '''(experimental) All workflows.

        :stability: experimental
        '''
        return typing.cast(typing.List["GithubWorkflow"], jsii.get(self, "workflows"))

    @builtins.property
    @jsii.member(jsii_name="workflowsEnabled")
    def workflows_enabled(self) -> builtins.bool:
        '''(experimental) Are workflows enabled?

        :stability: experimental
        '''
        return typing.cast(builtins.bool, jsii.get(self, "workflowsEnabled"))

    @builtins.property
    @jsii.member(jsii_name="kodiak")
    def kodiak(self) -> typing.Optional["Kodiak"]:
        '''(experimental) The ``Kodiak`` component configured on this repository This is ``undefined`` if Kodiak is not enabled for this repository.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["Kodiak"], jsii.get(self, "kodiak"))

    @builtins.property
    @jsii.member(jsii_name="mergeQueue")
    def merge_queue(self) -> typing.Optional["MergeQueue"]:
        '''(experimental) The ``MergeQueue`` component configured on this repository This is ``undefined`` if merge queues are not enabled for this repository.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["MergeQueue"], jsii.get(self, "mergeQueue"))

    @builtins.property
    @jsii.member(jsii_name="mergify")
    def mergify(self) -> typing.Optional["Mergify"]:
        '''(experimental) The ``Mergify`` component configured on this repository This is ``undefined`` if Mergify is not enabled for this repository.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["Mergify"], jsii.get(self, "mergify"))


class GitHubActionsProvider(
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.GitHubActionsProvider",
):
    '''(experimental) Manage the versions used for GitHub Actions used in steps.

    :stability: experimental
    '''

    def __init__(self) -> None:
        '''
        :stability: experimental
        '''
        jsii.create(self.__class__, self, [])

    @jsii.member(jsii_name="get")
    def get(self, action: builtins.str) -> builtins.str:
        '''(experimental) Resolve an action name to the version that should be used, taking into account any overrides.

        :param action: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__24cff0cda4c3df59446abb56b6381699178c88cc41a2184a819684d64a6d343c)
            check_type(argname="argument action", value=action, expected_type=type_hints["action"])
        return typing.cast(builtins.str, jsii.invoke(self, "get", [action]))

    @jsii.member(jsii_name="set")
    def set(self, action: builtins.str, override: builtins.str) -> None:
        '''(experimental) Define an override for a given action.

        Specify the action name without a version to override all usages of the action.
        You can also override a specific action version, by providing the version string.
        Specific overrides take precedence over overrides without a version.

        If an override for the same action name is set multiple times, the last override is used.

        :param action: -
        :param override: -

        :stability: experimental

        Example::

            // Force any use of `actions/checkout` to use a pin a specific commit
            project.github.actions.set("actions/checkout", "actions/checkout@aaaaaa");
            
            // But pin usage of `v4` to a different commit
            project.github.actions.set("actions/checkout@v6", "actions/checkout@ffffff");
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__20166ac47381861e1a45b550a5e9646380c52a927fca9ebf00ec36dab0f295ed)
            check_type(argname="argument action", value=action, expected_type=type_hints["action"])
            check_type(argname="argument override", value=override, expected_type=type_hints["override"])
        return typing.cast(None, jsii.invoke(self, "set", [action, override]))


@jsii.data_type(
    jsii_type="projen.github.GitHubOptions",
    jsii_struct_bases=[],
    name_mapping={
        "checkout_submodules": "checkoutSubmodules",
        "dependency_review": "dependencyReview",
        "dependency_review_options": "dependencyReviewOptions",
        "download_lfs": "downloadLfs",
        "kodiak": "kodiak",
        "kodiak_options": "kodiakOptions",
        "merge_queue": "mergeQueue",
        "merge_queue_options": "mergeQueueOptions",
        "mergify": "mergify",
        "mergify_options": "mergifyOptions",
        "projen_credentials": "projenCredentials",
        "pull_request_backport": "pullRequestBackport",
        "pull_request_backport_options": "pullRequestBackportOptions",
        "pull_request_lint": "pullRequestLint",
        "pull_request_lint_options": "pullRequestLintOptions",
        "workflow_runs_on": "workflowRunsOn",
        "workflow_runs_on_group": "workflowRunsOnGroup",
        "workflows": "workflows",
    },
)
class GitHubOptions:
    def __init__(
        self,
        *,
        checkout_submodules: typing.Optional["CheckoutSubmodules"] = None,
        dependency_review: typing.Optional[builtins.bool] = None,
        dependency_review_options: typing.Optional[typing.Union["DependencyReviewOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        download_lfs: typing.Optional[builtins.bool] = None,
        kodiak: typing.Optional[builtins.bool] = None,
        kodiak_options: typing.Optional[typing.Union["KodiakOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        merge_queue: typing.Optional[builtins.bool] = None,
        merge_queue_options: typing.Optional[typing.Union["MergeQueueOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        mergify: typing.Optional[builtins.bool] = None,
        mergify_options: typing.Optional[typing.Union["MergifyOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        projen_credentials: typing.Optional["GithubCredentials"] = None,
        pull_request_backport: typing.Optional[builtins.bool] = None,
        pull_request_backport_options: typing.Optional[typing.Union["PullRequestBackportOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request_lint: typing.Optional[builtins.bool] = None,
        pull_request_lint_options: typing.Optional[typing.Union["PullRequestLintOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflow_runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        workflow_runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflows: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''
        :param checkout_submodules: (experimental) Whether to checkout Git submodules. Default: CheckoutSubmodules.DISABLED
        :param dependency_review: (experimental) Enable the dependency-review-action workflow on pull requests. Adds a separate workflow that runs ``actions/dependency-review-action`` to scan pull requests for newly introduced vulnerable or non-compliant dependencies. Default: false
        :param dependency_review_options: (experimental) Options for the dependency review workflow. Only used when ``dependencyReview`` is ``true``. Default: - default options
        :param download_lfs: (experimental) Download files in LFS in workflows. Default: true if the associated project has ``lfsPatterns``, ``false`` otherwise
        :param kodiak: (experimental) Whether Kodiak (``.kodiak.toml``) should be enabled on this repository. Default: false
        :param kodiak_options: (experimental) Options for Kodiak. Default: - default options
        :param merge_queue: (experimental) Whether a merge queue should be used on this repository to merge pull requests. Requires additional configuration of the repositories branch protection rules. Default: false
        :param merge_queue_options: (experimental) Options for MergeQueue. Default: - default options
        :param mergify: (experimental) Whether mergify should be enabled on this repository or not. Default: true
        :param mergify_options: (experimental) Options for Mergify. Default: - default options
        :param projen_credentials: (experimental) Choose a method of providing GitHub API access for projen workflows. Default: - use a personal access token named PROJEN_GITHUB_TOKEN
        :param pull_request_backport: (experimental) Add a workflow that allows backport of PRs to other branches using labels. When opening a new PR add a backport label to it, and the PR will be backported to the target branches once the PR is merged. Should not be used together with mergify. Default: false
        :param pull_request_backport_options: (experimental) Options for configuring pull request backport. Default: - see defaults in ``PullRequestBackportOptions``
        :param pull_request_lint: (experimental) Add a workflow that performs basic checks for pull requests, like validating that PRs follow Conventional Commits. Default: true
        :param pull_request_lint_options: (experimental) Options for configuring a pull request linter. Default: - see defaults in ``PullRequestLintOptions``
        :param workflow_runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param workflow_runs_on_group: (experimental) Github Runner Group selection options.
        :param workflows: (experimental) Enables GitHub workflows. If this is set to ``false``, workflows will not be created. Default: true

        :stability: experimental
        '''
        if isinstance(dependency_review_options, dict):
            dependency_review_options = DependencyReviewOptions(**dependency_review_options)
        if isinstance(kodiak_options, dict):
            kodiak_options = KodiakOptions(**kodiak_options)
        if isinstance(merge_queue_options, dict):
            merge_queue_options = MergeQueueOptions(**merge_queue_options)
        if isinstance(mergify_options, dict):
            mergify_options = MergifyOptions(**mergify_options)
        if isinstance(pull_request_backport_options, dict):
            pull_request_backport_options = PullRequestBackportOptions(**pull_request_backport_options)
        if isinstance(pull_request_lint_options, dict):
            pull_request_lint_options = PullRequestLintOptions(**pull_request_lint_options)
        if isinstance(workflow_runs_on_group, dict):
            workflow_runs_on_group = _projen_04054675.GroupRunnerOptions(**workflow_runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c22e66f011c96f13a6f4e5b07bb676bf98b477678e968ee61f79ee107a7d2bd7)
            check_type(argname="argument checkout_submodules", value=checkout_submodules, expected_type=type_hints["checkout_submodules"])
            check_type(argname="argument dependency_review", value=dependency_review, expected_type=type_hints["dependency_review"])
            check_type(argname="argument dependency_review_options", value=dependency_review_options, expected_type=type_hints["dependency_review_options"])
            check_type(argname="argument download_lfs", value=download_lfs, expected_type=type_hints["download_lfs"])
            check_type(argname="argument kodiak", value=kodiak, expected_type=type_hints["kodiak"])
            check_type(argname="argument kodiak_options", value=kodiak_options, expected_type=type_hints["kodiak_options"])
            check_type(argname="argument merge_queue", value=merge_queue, expected_type=type_hints["merge_queue"])
            check_type(argname="argument merge_queue_options", value=merge_queue_options, expected_type=type_hints["merge_queue_options"])
            check_type(argname="argument mergify", value=mergify, expected_type=type_hints["mergify"])
            check_type(argname="argument mergify_options", value=mergify_options, expected_type=type_hints["mergify_options"])
            check_type(argname="argument projen_credentials", value=projen_credentials, expected_type=type_hints["projen_credentials"])
            check_type(argname="argument pull_request_backport", value=pull_request_backport, expected_type=type_hints["pull_request_backport"])
            check_type(argname="argument pull_request_backport_options", value=pull_request_backport_options, expected_type=type_hints["pull_request_backport_options"])
            check_type(argname="argument pull_request_lint", value=pull_request_lint, expected_type=type_hints["pull_request_lint"])
            check_type(argname="argument pull_request_lint_options", value=pull_request_lint_options, expected_type=type_hints["pull_request_lint_options"])
            check_type(argname="argument workflow_runs_on", value=workflow_runs_on, expected_type=type_hints["workflow_runs_on"])
            check_type(argname="argument workflow_runs_on_group", value=workflow_runs_on_group, expected_type=type_hints["workflow_runs_on_group"])
            check_type(argname="argument workflows", value=workflows, expected_type=type_hints["workflows"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if checkout_submodules is not None:
            self._values["checkout_submodules"] = checkout_submodules
        if dependency_review is not None:
            self._values["dependency_review"] = dependency_review
        if dependency_review_options is not None:
            self._values["dependency_review_options"] = dependency_review_options
        if download_lfs is not None:
            self._values["download_lfs"] = download_lfs
        if kodiak is not None:
            self._values["kodiak"] = kodiak
        if kodiak_options is not None:
            self._values["kodiak_options"] = kodiak_options
        if merge_queue is not None:
            self._values["merge_queue"] = merge_queue
        if merge_queue_options is not None:
            self._values["merge_queue_options"] = merge_queue_options
        if mergify is not None:
            self._values["mergify"] = mergify
        if mergify_options is not None:
            self._values["mergify_options"] = mergify_options
        if projen_credentials is not None:
            self._values["projen_credentials"] = projen_credentials
        if pull_request_backport is not None:
            self._values["pull_request_backport"] = pull_request_backport
        if pull_request_backport_options is not None:
            self._values["pull_request_backport_options"] = pull_request_backport_options
        if pull_request_lint is not None:
            self._values["pull_request_lint"] = pull_request_lint
        if pull_request_lint_options is not None:
            self._values["pull_request_lint_options"] = pull_request_lint_options
        if workflow_runs_on is not None:
            self._values["workflow_runs_on"] = workflow_runs_on
        if workflow_runs_on_group is not None:
            self._values["workflow_runs_on_group"] = workflow_runs_on_group
        if workflows is not None:
            self._values["workflows"] = workflows

    @builtins.property
    def checkout_submodules(self) -> typing.Optional["CheckoutSubmodules"]:
        '''(experimental) Whether to checkout Git submodules.

        :default: CheckoutSubmodules.DISABLED

        :stability: experimental
        '''
        result = self._values.get("checkout_submodules")
        return typing.cast(typing.Optional["CheckoutSubmodules"], result)

    @builtins.property
    def dependency_review(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable the dependency-review-action workflow on pull requests.

        Adds a separate workflow that runs ``actions/dependency-review-action``
        to scan pull requests for newly introduced vulnerable or non-compliant
        dependencies.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("dependency_review")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def dependency_review_options(self) -> typing.Optional["DependencyReviewOptions"]:
        '''(experimental) Options for the dependency review workflow.

        Only used when ``dependencyReview`` is ``true``.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("dependency_review_options")
        return typing.cast(typing.Optional["DependencyReviewOptions"], result)

    @builtins.property
    def download_lfs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Download files in LFS in workflows.

        :default: true if the associated project has ``lfsPatterns``, ``false`` otherwise

        :stability: experimental
        '''
        result = self._values.get("download_lfs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def kodiak(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether Kodiak (``.kodiak.toml``) should be enabled on this repository.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("kodiak")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def kodiak_options(self) -> typing.Optional["KodiakOptions"]:
        '''(experimental) Options for Kodiak.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("kodiak_options")
        return typing.cast(typing.Optional["KodiakOptions"], result)

    @builtins.property
    def merge_queue(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether a merge queue should be used on this repository to merge pull requests.

        Requires additional configuration of the repositories branch protection rules.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("merge_queue")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def merge_queue_options(self) -> typing.Optional["MergeQueueOptions"]:
        '''(experimental) Options for MergeQueue.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("merge_queue_options")
        return typing.cast(typing.Optional["MergeQueueOptions"], result)

    @builtins.property
    def mergify(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether mergify should be enabled on this repository or not.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("mergify")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def mergify_options(self) -> typing.Optional["MergifyOptions"]:
        '''(experimental) Options for Mergify.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("mergify_options")
        return typing.cast(typing.Optional["MergifyOptions"], result)

    @builtins.property
    def projen_credentials(self) -> typing.Optional["GithubCredentials"]:
        '''(experimental) Choose a method of providing GitHub API access for projen workflows.

        :default: - use a personal access token named PROJEN_GITHUB_TOKEN

        :stability: experimental
        '''
        result = self._values.get("projen_credentials")
        return typing.cast(typing.Optional["GithubCredentials"], result)

    @builtins.property
    def pull_request_backport(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a workflow that allows backport of PRs to other branches using labels.

        When opening a new PR add a backport label to it,
        and the PR will be backported to the target branches once the PR is merged.

        Should not be used together with mergify.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("pull_request_backport")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def pull_request_backport_options(
        self,
    ) -> typing.Optional["PullRequestBackportOptions"]:
        '''(experimental) Options for configuring pull request backport.

        :default: - see defaults in ``PullRequestBackportOptions``

        :stability: experimental
        '''
        result = self._values.get("pull_request_backport_options")
        return typing.cast(typing.Optional["PullRequestBackportOptions"], result)

    @builtins.property
    def pull_request_lint(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a workflow that performs basic checks for pull requests, like validating that PRs follow Conventional Commits.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("pull_request_lint")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def pull_request_lint_options(self) -> typing.Optional["PullRequestLintOptions"]:
        '''(experimental) Options for configuring a pull request linter.

        :default: - see defaults in ``PullRequestLintOptions``

        :stability: experimental
        '''
        result = self._values.get("pull_request_lint_options")
        return typing.cast(typing.Optional["PullRequestLintOptions"], result)

    @builtins.property
    def workflow_runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description:

        Defines a target Runner by labels for all workflows.
        Can be overridden on a per-component basis.
        :throws: {Error} if both ``workflowRunsOn`` and ``workflowRunsOnGroup`` are specified
        '''
        result = self._values.get("workflow_runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def workflow_runs_on_group(
        self,
    ) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description:

        Defines a target Runner Group by name and/or labels for all workflows.
        Can be overridden on a per-component basis.
        :throws: {Error} if both ``workflowRunsOn`` and ``workflowRunsOnGroup`` are specified
        '''
        result = self._values.get("workflow_runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def workflows(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enables GitHub workflows.

        If this is set to ``false``, workflows will not be created.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("workflows")
        return typing.cast(typing.Optional[builtins.bool], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GitHubOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GitHubProject(
    _projen_04054675.Project,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.GitHubProject",
):
    '''(deprecated) GitHub-based project.

    :deprecated:

    This is a *temporary* class. At the moment, our base project
    types such as ``NodeProject`` and ``JavaProject`` are derived from this, but we
    want to be able to use these project types outside of GitHub as well. One of
    the next steps to address this is to abstract workflows so that different
    "engines" can be used to implement our CI/CD solutions.

    :stability: deprecated
    '''

    def __init__(
        self,
        *,
        auto_approve_options: typing.Optional[typing.Union["AutoApproveOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_merge: typing.Optional[builtins.bool] = None,
        auto_merge_options: typing.Optional[typing.Union["AutoMergeOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        clobber: typing.Optional[builtins.bool] = None,
        dev_container: typing.Optional[builtins.bool] = None,
        github: typing.Optional[builtins.bool] = None,
        github_options: typing.Optional[typing.Union["GitHubOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        gitpod: typing.Optional[builtins.bool] = None,
        projen_credentials: typing.Optional["GithubCredentials"] = None,
        readme: typing.Optional[typing.Union["_projen_04054675.SampleReadmeProps", typing.Dict[builtins.str, typing.Any]]] = None,
        stale: typing.Optional[builtins.bool] = None,
        stale_options: typing.Optional[typing.Union["StaleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        vscode: typing.Optional[builtins.bool] = None,
        name: builtins.str,
        commit_generated: typing.Optional[builtins.bool] = None,
        git_ignore_options: typing.Optional[typing.Union["_projen_04054675.IgnoreFileOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        git_options: typing.Optional[typing.Union["_projen_04054675.GitOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        logging: typing.Optional[typing.Union["_projen_04054675.LoggerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        outdir: typing.Optional[builtins.str] = None,
        parent: typing.Optional["_projen_04054675.Project"] = None,
        project_tree: typing.Optional[builtins.bool] = None,
        projen_command: typing.Optional[builtins.str] = None,
        projenrc_json: typing.Optional[builtins.bool] = None,
        projenrc_json_options: typing.Optional[typing.Union["_projen_04054675.ProjenrcJsonOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        renovatebot: typing.Optional[builtins.bool] = None,
        renovatebot_options: typing.Optional[typing.Union["_projen_04054675.RenovatebotOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param auto_approve_options: (experimental) Enable and configure the 'auto approve' workflow. Default: - auto approve is disabled
        :param auto_merge: (experimental) Enable automatic merging on GitHub. Has no effect if ``github.mergify`` is set to false. Default: true
        :param auto_merge_options: (experimental) Configure options for automatic merging on GitHub. Has no effect if ``github.mergify`` or ``autoMerge`` is set to false. Default: - see defaults in ``AutoMergeOptions``
        :param clobber: (experimental) Add a ``clobber`` task which resets the repo to origin. Default: - true, but false for subprojects
        :param dev_container: (experimental) Add a VSCode development environment (used for GitHub Codespaces). Default: false
        :param github: (experimental) Enable GitHub integration. Enabled by default for root projects. Disabled for non-root projects. Default: true
        :param github_options: (experimental) Options for GitHub integration. Default: - see GitHubOptions
        :param gitpod: (experimental) Add a Gitpod development environment. Default: false
        :param projen_credentials: (experimental) Choose a method of providing GitHub API access for projen workflows. Default: - use a personal access token named PROJEN_GITHUB_TOKEN
        :param readme: (experimental) The README setup. Default: - { filename: 'README.md', contents: '# replace this' }
        :param stale: (experimental) Auto-close of stale issues and pull request. See ``staleOptions`` for options. Default: false
        :param stale_options: (experimental) Auto-close stale issues and pull requests. To disable set ``stale`` to ``false``. Default: - see defaults in ``StaleOptions``
        :param vscode: (experimental) Enable VSCode integration. Enabled by default for root projects. Disabled for non-root projects. Default: true
        :param name: (experimental) This is the name of your project. Default: $BASEDIR
        :param commit_generated: (experimental) Whether to commit the managed files by default. Default: true
        :param git_ignore_options: (experimental) Configuration options for .gitignore file.
        :param git_options: (experimental) Configuration options for git.
        :param logging: (experimental) Configure logging options such as verbosity. Default: {}
        :param outdir: (experimental) The root directory of the project. Relative to this directory, all files are synthesized. If this project has a parent, this directory is relative to the parent directory and it cannot be the same as the parent or any of it's other subprojects. Default: "."
        :param parent: (experimental) The parent project, if this project is part of a bigger project.
        :param project_tree: (experimental) Generate a project tree file (``.projen/tree.json``) that shows all components and their relationships. Useful for understanding your project structure and debugging. Default: false
        :param projen_command: (experimental) The shell command to use in order to run the projen CLI. Inserted verbatim into task steps, workflows and IDE configuration, and run by each of their shells - locally, in CI and in dev containers. Keep it a plain unquoted command, since shell syntax in it executes in all of them. Can be used to customize in special environments. Default: "npx projen"
        :param projenrc_json: (experimental) Generate (once) .projenrc.json (in JSON). Set to ``false`` in order to disable .projenrc.json generation. Default: false
        :param projenrc_json_options: (experimental) Options for .projenrc.json. Default: - default options
        :param renovatebot: (experimental) Use renovatebot to handle dependency upgrades. Default: false
        :param renovatebot_options: (experimental) Options for renovatebot. Default: - default options

        :stability: deprecated
        '''
        options = GitHubProjectOptions(
            auto_approve_options=auto_approve_options,
            auto_merge=auto_merge,
            auto_merge_options=auto_merge_options,
            clobber=clobber,
            dev_container=dev_container,
            github=github,
            github_options=github_options,
            gitpod=gitpod,
            projen_credentials=projen_credentials,
            readme=readme,
            stale=stale,
            stale_options=stale_options,
            vscode=vscode,
            name=name,
            commit_generated=commit_generated,
            git_ignore_options=git_ignore_options,
            git_options=git_options,
            logging=logging,
            outdir=outdir,
            parent=parent,
            project_tree=project_tree,
            projen_command=projen_command,
            projenrc_json=projenrc_json,
            projenrc_json_options=projenrc_json_options,
            renovatebot=renovatebot,
            renovatebot_options=renovatebot_options,
        )

        jsii.create(self.__class__, self, [options])

    @jsii.member(jsii_name="annotateGenerated")
    def annotate_generated(self, glob: builtins.str) -> None:
        '''(deprecated) Marks the provided file(s) as being generated.

        This is achieved using the
        github-linguist attributes. Generated files do not count against the
        repository statistics and language breakdown.

        :param glob: the glob pattern to match (could be a file path).

        :see: https://github.com/github/linguist/blob/master/docs/overrides.md
        :stability: deprecated
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d5a31d0302f973c0cd7ab51b14219e96872615cf2769150b28c23b8bb3a09fc)
            check_type(argname="argument glob", value=glob, expected_type=type_hints["glob"])
        return typing.cast(None, jsii.invoke(self, "annotateGenerated", [glob]))

    @builtins.property
    @jsii.member(jsii_name="autoApprove")
    def auto_approve(self) -> typing.Optional["AutoApprove"]:
        '''(deprecated) Auto approve set up for this project.

        :stability: deprecated
        '''
        return typing.cast(typing.Optional["AutoApprove"], jsii.get(self, "autoApprove"))

    @builtins.property
    @jsii.member(jsii_name="devContainer")
    def dev_container(self) -> typing.Optional["_vscode_b521b30a.DevContainer"]:
        '''(deprecated) Access for .devcontainer.json (used for GitHub Codespaces).

        This will be ``undefined`` if devContainer boolean is false

        :stability: deprecated
        '''
        return typing.cast(typing.Optional["_vscode_b521b30a.DevContainer"], jsii.get(self, "devContainer"))

    @builtins.property
    @jsii.member(jsii_name="github")
    def github(self) -> typing.Optional["GitHub"]:
        '''(deprecated) Access all github components.

        This will be ``undefined`` for subprojects.

        :stability: deprecated
        '''
        return typing.cast(typing.Optional["GitHub"], jsii.get(self, "github"))

    @builtins.property
    @jsii.member(jsii_name="gitpod")
    def gitpod(self) -> typing.Optional["_projen_04054675.Gitpod"]:
        '''(deprecated) Access for Gitpod.

        This will be ``undefined`` if gitpod boolean is false

        :stability: deprecated
        '''
        return typing.cast(typing.Optional["_projen_04054675.Gitpod"], jsii.get(self, "gitpod"))

    @builtins.property
    @jsii.member(jsii_name="vscode")
    def vscode(self) -> typing.Optional["_vscode_b521b30a.VsCode"]:
        '''(deprecated) Access all VSCode components.

        This will be ``undefined`` for subprojects.

        :stability: deprecated
        '''
        return typing.cast(typing.Optional["_vscode_b521b30a.VsCode"], jsii.get(self, "vscode"))


@jsii.data_type(
    jsii_type="projen.github.GitHubProjectOptions",
    jsii_struct_bases=[_projen_04054675.ProjectOptions],
    name_mapping={
        "name": "name",
        "commit_generated": "commitGenerated",
        "git_ignore_options": "gitIgnoreOptions",
        "git_options": "gitOptions",
        "logging": "logging",
        "outdir": "outdir",
        "parent": "parent",
        "project_tree": "projectTree",
        "projen_command": "projenCommand",
        "projenrc_json": "projenrcJson",
        "projenrc_json_options": "projenrcJsonOptions",
        "renovatebot": "renovatebot",
        "renovatebot_options": "renovatebotOptions",
        "auto_approve_options": "autoApproveOptions",
        "auto_merge": "autoMerge",
        "auto_merge_options": "autoMergeOptions",
        "clobber": "clobber",
        "dev_container": "devContainer",
        "github": "github",
        "github_options": "githubOptions",
        "gitpod": "gitpod",
        "projen_credentials": "projenCredentials",
        "readme": "readme",
        "stale": "stale",
        "stale_options": "staleOptions",
        "vscode": "vscode",
    },
)
class GitHubProjectOptions(_projen_04054675.ProjectOptions):
    def __init__(
        self,
        *,
        name: builtins.str,
        commit_generated: typing.Optional[builtins.bool] = None,
        git_ignore_options: typing.Optional[typing.Union["_projen_04054675.IgnoreFileOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        git_options: typing.Optional[typing.Union["_projen_04054675.GitOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        logging: typing.Optional[typing.Union["_projen_04054675.LoggerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        outdir: typing.Optional[builtins.str] = None,
        parent: typing.Optional["_projen_04054675.Project"] = None,
        project_tree: typing.Optional[builtins.bool] = None,
        projen_command: typing.Optional[builtins.str] = None,
        projenrc_json: typing.Optional[builtins.bool] = None,
        projenrc_json_options: typing.Optional[typing.Union["_projen_04054675.ProjenrcJsonOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        renovatebot: typing.Optional[builtins.bool] = None,
        renovatebot_options: typing.Optional[typing.Union["_projen_04054675.RenovatebotOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_approve_options: typing.Optional[typing.Union["AutoApproveOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_merge: typing.Optional[builtins.bool] = None,
        auto_merge_options: typing.Optional[typing.Union["AutoMergeOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        clobber: typing.Optional[builtins.bool] = None,
        dev_container: typing.Optional[builtins.bool] = None,
        github: typing.Optional[builtins.bool] = None,
        github_options: typing.Optional[typing.Union["GitHubOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        gitpod: typing.Optional[builtins.bool] = None,
        projen_credentials: typing.Optional["GithubCredentials"] = None,
        readme: typing.Optional[typing.Union["_projen_04054675.SampleReadmeProps", typing.Dict[builtins.str, typing.Any]]] = None,
        stale: typing.Optional[builtins.bool] = None,
        stale_options: typing.Optional[typing.Union["StaleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        vscode: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''(experimental) Options for ``GitHubProject``.

        :param name: (experimental) This is the name of your project. Default: $BASEDIR
        :param commit_generated: (experimental) Whether to commit the managed files by default. Default: true
        :param git_ignore_options: (experimental) Configuration options for .gitignore file.
        :param git_options: (experimental) Configuration options for git.
        :param logging: (experimental) Configure logging options such as verbosity. Default: {}
        :param outdir: (experimental) The root directory of the project. Relative to this directory, all files are synthesized. If this project has a parent, this directory is relative to the parent directory and it cannot be the same as the parent or any of it's other subprojects. Default: "."
        :param parent: (experimental) The parent project, if this project is part of a bigger project.
        :param project_tree: (experimental) Generate a project tree file (``.projen/tree.json``) that shows all components and their relationships. Useful for understanding your project structure and debugging. Default: false
        :param projen_command: (experimental) The shell command to use in order to run the projen CLI. Inserted verbatim into task steps, workflows and IDE configuration, and run by each of their shells - locally, in CI and in dev containers. Keep it a plain unquoted command, since shell syntax in it executes in all of them. Can be used to customize in special environments. Default: "npx projen"
        :param projenrc_json: (experimental) Generate (once) .projenrc.json (in JSON). Set to ``false`` in order to disable .projenrc.json generation. Default: false
        :param projenrc_json_options: (experimental) Options for .projenrc.json. Default: - default options
        :param renovatebot: (experimental) Use renovatebot to handle dependency upgrades. Default: false
        :param renovatebot_options: (experimental) Options for renovatebot. Default: - default options
        :param auto_approve_options: (experimental) Enable and configure the 'auto approve' workflow. Default: - auto approve is disabled
        :param auto_merge: (experimental) Enable automatic merging on GitHub. Has no effect if ``github.mergify`` is set to false. Default: true
        :param auto_merge_options: (experimental) Configure options for automatic merging on GitHub. Has no effect if ``github.mergify`` or ``autoMerge`` is set to false. Default: - see defaults in ``AutoMergeOptions``
        :param clobber: (experimental) Add a ``clobber`` task which resets the repo to origin. Default: - true, but false for subprojects
        :param dev_container: (experimental) Add a VSCode development environment (used for GitHub Codespaces). Default: false
        :param github: (experimental) Enable GitHub integration. Enabled by default for root projects. Disabled for non-root projects. Default: true
        :param github_options: (experimental) Options for GitHub integration. Default: - see GitHubOptions
        :param gitpod: (experimental) Add a Gitpod development environment. Default: false
        :param projen_credentials: (experimental) Choose a method of providing GitHub API access for projen workflows. Default: - use a personal access token named PROJEN_GITHUB_TOKEN
        :param readme: (experimental) The README setup. Default: - { filename: 'README.md', contents: '# replace this' }
        :param stale: (experimental) Auto-close of stale issues and pull request. See ``staleOptions`` for options. Default: false
        :param stale_options: (experimental) Auto-close stale issues and pull requests. To disable set ``stale`` to ``false``. Default: - see defaults in ``StaleOptions``
        :param vscode: (experimental) Enable VSCode integration. Enabled by default for root projects. Disabled for non-root projects. Default: true

        :stability: experimental
        '''
        if isinstance(git_ignore_options, dict):
            git_ignore_options = _projen_04054675.IgnoreFileOptions(**git_ignore_options)
        if isinstance(git_options, dict):
            git_options = _projen_04054675.GitOptions(**git_options)
        if isinstance(logging, dict):
            logging = _projen_04054675.LoggerOptions(**logging)
        if isinstance(projenrc_json_options, dict):
            projenrc_json_options = _projen_04054675.ProjenrcJsonOptions(**projenrc_json_options)
        if isinstance(renovatebot_options, dict):
            renovatebot_options = _projen_04054675.RenovatebotOptions(**renovatebot_options)
        if isinstance(auto_approve_options, dict):
            auto_approve_options = AutoApproveOptions(**auto_approve_options)
        if isinstance(auto_merge_options, dict):
            auto_merge_options = AutoMergeOptions(**auto_merge_options)
        if isinstance(github_options, dict):
            github_options = GitHubOptions(**github_options)
        if isinstance(readme, dict):
            readme = _projen_04054675.SampleReadmeProps(**readme)
        if isinstance(stale_options, dict):
            stale_options = StaleOptions(**stale_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e987504475149e2e7d9b25ee3320e9bdd8afa45a0da64af7b3a153489524cd70)
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument commit_generated", value=commit_generated, expected_type=type_hints["commit_generated"])
            check_type(argname="argument git_ignore_options", value=git_ignore_options, expected_type=type_hints["git_ignore_options"])
            check_type(argname="argument git_options", value=git_options, expected_type=type_hints["git_options"])
            check_type(argname="argument logging", value=logging, expected_type=type_hints["logging"])
            check_type(argname="argument outdir", value=outdir, expected_type=type_hints["outdir"])
            check_type(argname="argument parent", value=parent, expected_type=type_hints["parent"])
            check_type(argname="argument project_tree", value=project_tree, expected_type=type_hints["project_tree"])
            check_type(argname="argument projen_command", value=projen_command, expected_type=type_hints["projen_command"])
            check_type(argname="argument projenrc_json", value=projenrc_json, expected_type=type_hints["projenrc_json"])
            check_type(argname="argument projenrc_json_options", value=projenrc_json_options, expected_type=type_hints["projenrc_json_options"])
            check_type(argname="argument renovatebot", value=renovatebot, expected_type=type_hints["renovatebot"])
            check_type(argname="argument renovatebot_options", value=renovatebot_options, expected_type=type_hints["renovatebot_options"])
            check_type(argname="argument auto_approve_options", value=auto_approve_options, expected_type=type_hints["auto_approve_options"])
            check_type(argname="argument auto_merge", value=auto_merge, expected_type=type_hints["auto_merge"])
            check_type(argname="argument auto_merge_options", value=auto_merge_options, expected_type=type_hints["auto_merge_options"])
            check_type(argname="argument clobber", value=clobber, expected_type=type_hints["clobber"])
            check_type(argname="argument dev_container", value=dev_container, expected_type=type_hints["dev_container"])
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
            check_type(argname="argument github_options", value=github_options, expected_type=type_hints["github_options"])
            check_type(argname="argument gitpod", value=gitpod, expected_type=type_hints["gitpod"])
            check_type(argname="argument projen_credentials", value=projen_credentials, expected_type=type_hints["projen_credentials"])
            check_type(argname="argument readme", value=readme, expected_type=type_hints["readme"])
            check_type(argname="argument stale", value=stale, expected_type=type_hints["stale"])
            check_type(argname="argument stale_options", value=stale_options, expected_type=type_hints["stale_options"])
            check_type(argname="argument vscode", value=vscode, expected_type=type_hints["vscode"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
        }
        if commit_generated is not None:
            self._values["commit_generated"] = commit_generated
        if git_ignore_options is not None:
            self._values["git_ignore_options"] = git_ignore_options
        if git_options is not None:
            self._values["git_options"] = git_options
        if logging is not None:
            self._values["logging"] = logging
        if outdir is not None:
            self._values["outdir"] = outdir
        if parent is not None:
            self._values["parent"] = parent
        if project_tree is not None:
            self._values["project_tree"] = project_tree
        if projen_command is not None:
            self._values["projen_command"] = projen_command
        if projenrc_json is not None:
            self._values["projenrc_json"] = projenrc_json
        if projenrc_json_options is not None:
            self._values["projenrc_json_options"] = projenrc_json_options
        if renovatebot is not None:
            self._values["renovatebot"] = renovatebot
        if renovatebot_options is not None:
            self._values["renovatebot_options"] = renovatebot_options
        if auto_approve_options is not None:
            self._values["auto_approve_options"] = auto_approve_options
        if auto_merge is not None:
            self._values["auto_merge"] = auto_merge
        if auto_merge_options is not None:
            self._values["auto_merge_options"] = auto_merge_options
        if clobber is not None:
            self._values["clobber"] = clobber
        if dev_container is not None:
            self._values["dev_container"] = dev_container
        if github is not None:
            self._values["github"] = github
        if github_options is not None:
            self._values["github_options"] = github_options
        if gitpod is not None:
            self._values["gitpod"] = gitpod
        if projen_credentials is not None:
            self._values["projen_credentials"] = projen_credentials
        if readme is not None:
            self._values["readme"] = readme
        if stale is not None:
            self._values["stale"] = stale
        if stale_options is not None:
            self._values["stale_options"] = stale_options
        if vscode is not None:
            self._values["vscode"] = vscode

    @builtins.property
    def name(self) -> builtins.str:
        '''(experimental) This is the name of your project.

        :default: $BASEDIR

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def commit_generated(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether to commit the managed files by default.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("commit_generated")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def git_ignore_options(
        self,
    ) -> typing.Optional["_projen_04054675.IgnoreFileOptions"]:
        '''(experimental) Configuration options for .gitignore file.

        :stability: experimental
        '''
        result = self._values.get("git_ignore_options")
        return typing.cast(typing.Optional["_projen_04054675.IgnoreFileOptions"], result)

    @builtins.property
    def git_options(self) -> typing.Optional["_projen_04054675.GitOptions"]:
        '''(experimental) Configuration options for git.

        :stability: experimental
        '''
        result = self._values.get("git_options")
        return typing.cast(typing.Optional["_projen_04054675.GitOptions"], result)

    @builtins.property
    def logging(self) -> typing.Optional["_projen_04054675.LoggerOptions"]:
        '''(experimental) Configure logging options such as verbosity.

        :default: {}

        :stability: experimental
        '''
        result = self._values.get("logging")
        return typing.cast(typing.Optional["_projen_04054675.LoggerOptions"], result)

    @builtins.property
    def outdir(self) -> typing.Optional[builtins.str]:
        '''(experimental) The root directory of the project.

        Relative to this directory, all files are synthesized.

        If this project has a parent, this directory is relative to the parent
        directory and it cannot be the same as the parent or any of it's other
        subprojects.

        :default: "."

        :stability: experimental
        '''
        result = self._values.get("outdir")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def parent(self) -> typing.Optional["_projen_04054675.Project"]:
        '''(experimental) The parent project, if this project is part of a bigger project.

        :stability: experimental
        '''
        result = self._values.get("parent")
        return typing.cast(typing.Optional["_projen_04054675.Project"], result)

    @builtins.property
    def project_tree(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Generate a project tree file (``.projen/tree.json``) that shows all components and their relationships. Useful for understanding your project structure and debugging.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("project_tree")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projen_command(self) -> typing.Optional[builtins.str]:
        '''(experimental) The shell command to use in order to run the projen CLI.

        Inserted verbatim into task steps, workflows and IDE configuration, and run
        by each of their shells - locally, in CI and in dev containers. Keep it a
        plain unquoted command, since shell syntax in it executes in all of them.

        Can be used to customize in special environments.

        :default: "npx projen"

        :stability: experimental
        '''
        result = self._values.get("projen_command")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def projenrc_json(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Generate (once) .projenrc.json (in JSON). Set to ``false`` in order to disable .projenrc.json generation.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("projenrc_json")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projenrc_json_options(
        self,
    ) -> typing.Optional["_projen_04054675.ProjenrcJsonOptions"]:
        '''(experimental) Options for .projenrc.json.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("projenrc_json_options")
        return typing.cast(typing.Optional["_projen_04054675.ProjenrcJsonOptions"], result)

    @builtins.property
    def renovatebot(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use renovatebot to handle dependency upgrades.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("renovatebot")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def renovatebot_options(
        self,
    ) -> typing.Optional["_projen_04054675.RenovatebotOptions"]:
        '''(experimental) Options for renovatebot.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("renovatebot_options")
        return typing.cast(typing.Optional["_projen_04054675.RenovatebotOptions"], result)

    @builtins.property
    def auto_approve_options(self) -> typing.Optional["AutoApproveOptions"]:
        '''(experimental) Enable and configure the 'auto approve' workflow.

        :default: - auto approve is disabled

        :stability: experimental
        '''
        result = self._values.get("auto_approve_options")
        return typing.cast(typing.Optional["AutoApproveOptions"], result)

    @builtins.property
    def auto_merge(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable automatic merging on GitHub.

        Has no effect if ``github.mergify``
        is set to false.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("auto_merge")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def auto_merge_options(self) -> typing.Optional["AutoMergeOptions"]:
        '''(experimental) Configure options for automatic merging on GitHub.

        Has no effect if
        ``github.mergify`` or ``autoMerge`` is set to false.

        :default: - see defaults in ``AutoMergeOptions``

        :stability: experimental
        '''
        result = self._values.get("auto_merge_options")
        return typing.cast(typing.Optional["AutoMergeOptions"], result)

    @builtins.property
    def clobber(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a ``clobber`` task which resets the repo to origin.

        :default: - true, but false for subprojects

        :stability: experimental
        '''
        result = self._values.get("clobber")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def dev_container(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a VSCode development environment (used for GitHub Codespaces).

        :default: false

        :stability: experimental
        '''
        result = self._values.get("dev_container")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def github(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable GitHub integration.

        Enabled by default for root projects. Disabled for non-root projects.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("github")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def github_options(self) -> typing.Optional["GitHubOptions"]:
        '''(experimental) Options for GitHub integration.

        :default: - see GitHubOptions

        :stability: experimental
        '''
        result = self._values.get("github_options")
        return typing.cast(typing.Optional["GitHubOptions"], result)

    @builtins.property
    def gitpod(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a Gitpod development environment.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("gitpod")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projen_credentials(self) -> typing.Optional["GithubCredentials"]:
        '''(experimental) Choose a method of providing GitHub API access for projen workflows.

        :default: - use a personal access token named PROJEN_GITHUB_TOKEN

        :stability: experimental
        '''
        result = self._values.get("projen_credentials")
        return typing.cast(typing.Optional["GithubCredentials"], result)

    @builtins.property
    def readme(self) -> typing.Optional["_projen_04054675.SampleReadmeProps"]:
        '''(experimental) The README setup.

        :default: - { filename: 'README.md', contents: '# replace this' }

        :stability: experimental

        Example::

            "{ filename: 'readme.md', contents: '# title' }"
        '''
        result = self._values.get("readme")
        return typing.cast(typing.Optional["_projen_04054675.SampleReadmeProps"], result)

    @builtins.property
    def stale(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Auto-close of stale issues and pull request.

        See ``staleOptions`` for options.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("stale")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def stale_options(self) -> typing.Optional["StaleOptions"]:
        '''(experimental) Auto-close stale issues and pull requests.

        To disable set ``stale`` to ``false``.

        :default: - see defaults in ``StaleOptions``

        :stability: experimental
        '''
        result = self._values.get("stale_options")
        return typing.cast(typing.Optional["StaleOptions"], result)

    @builtins.property
    def vscode(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable VSCode integration.

        Enabled by default for root projects. Disabled for non-root projects.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("vscode")
        return typing.cast(typing.Optional[builtins.bool], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GitHubProjectOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.GitIdentity",
    jsii_struct_bases=[],
    name_mapping={"email": "email", "name": "name"},
)
class GitIdentity:
    def __init__(self, *, email: builtins.str, name: builtins.str) -> None:
        '''(experimental) Represents the git identity.

        :param email: (experimental) The email address of the git user.
        :param name: (experimental) The name of the user.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9975d58a3cca9992aa51d0da1572c207d374c146dec0474fc911a56739c487e)
            check_type(argname="argument email", value=email, expected_type=type_hints["email"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "email": email,
            "name": name,
        }

    @builtins.property
    def email(self) -> builtins.str:
        '''(experimental) The email address of the git user.

        :stability: experimental
        '''
        result = self._values.get("email")
        assert result is not None, "Required property 'email' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def name(self) -> builtins.str:
        '''(experimental) The name of the user.

        :stability: experimental
        '''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GitIdentity(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GithubCredentials(
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.GithubCredentials",
):
    '''(experimental) Represents a method of providing GitHub API access for projen workflows.

    :stability: experimental
    '''

    @jsii.member(jsii_name="fromApp")
    @builtins.classmethod
    def from_app(
        cls,
        *,
        app_id_secret: typing.Optional[builtins.str] = None,
        client_id_secret: typing.Optional[builtins.str] = None,
        environment: typing.Optional[builtins.str] = None,
        owner: typing.Optional[builtins.str] = None,
        permissions: typing.Optional[typing.Union["_workflows_2b7f1587.AppPermissions", typing.Dict[builtins.str, typing.Any]]] = None,
        private_key_secret: typing.Optional[builtins.str] = None,
        repositories: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> "GithubCredentials":
        '''(experimental) Provide API access through a GitHub App.

        The GitHub App must be installed on the GitHub repo, and its Client ID and
        a private key must be added as secrets to the repo. Until the Client ID
        secret is added, the App ID secret is used in its place. The name of the
        secrets can be specified here.

        :param app_id_secret: (deprecated) The secret containing the GitHub App ID. When ``clientIdSecret`` is also set, this is used only as a fallback while that secret is empty. When only this is set, it is passed as ``client-id`` and the workflow logs a warning to set ``clientIdSecret``. Default: - "PROJEN_APP_ID", unless ``clientIdSecret`` is set
        :param client_id_secret: (experimental) The secret containing the GitHub App's Client ID. The token step passes it as ``client-id``. The Client ID is shown on the App's settings page (e.g. ``Iv23li...``) and is a different value from the App ID. When neither this nor ``appIdSecret`` is set, the default secret names are used, and the App ID is passed in its place while the Client ID secret is empty, with a warning, so a repo switches to the Client ID as soon as the secret is added. When both are set, the same fallback applies to the names given. When only this is set, there is no fallback. Default: - "PROJEN_APP_CLIENT_ID", unless ``appIdSecret`` is set
        :param environment: (experimental) The GitHub Actions environment the secrets are added to. This can be used to add explicit approval steps to access the secrets. Default: - no environment used
        :param owner: (experimental) The owner of the GitHub App installation. Default: - if empty, defaults to the current repository owner
        :param permissions: (experimental) The permissions granted to the token. Default: - all permissions granted to the app
        :param private_key_secret: (experimental) The secret containing the GitHub App private key. Escaped newlines (\\n) will be automatically replaced with actual newlines. Default: "PROJEN_APP_PRIVATE_KEY"
        :param repositories: (experimental) List of repositories to grant access to. Default: - if owner is set and repositories is empty, access will be scoped to all repositories in the provided repository owner's installation. If owner and repositories are empty, access will be scoped to only the current repository.

        :default: - client id stored in "PROJEN_APP_CLIENT_ID" (falling back to the app id stored in "PROJEN_APP_ID") and private key stored in "PROJEN_APP_PRIVATE_KEY" with all permissions attached to the app

        :see: https://projen.io/docs/integrations/github/#github-app
        :stability: experimental
        '''
        options = GithubCredentialsAppOptions(
            app_id_secret=app_id_secret,
            client_id_secret=client_id_secret,
            environment=environment,
            owner=owner,
            permissions=permissions,
            private_key_secret=private_key_secret,
            repositories=repositories,
        )

        return typing.cast("GithubCredentials", jsii.sinvoke(cls, "fromApp", [options]))

    @jsii.member(jsii_name="fromPersonalAccessToken")
    @builtins.classmethod
    def from_personal_access_token(
        cls,
        *,
        environment: typing.Optional[builtins.str] = None,
        secret: typing.Optional[builtins.str] = None,
    ) -> "GithubCredentials":
        '''(experimental) Provide API access through a GitHub personal access token.

        The token must be added as a secret to the GitHub repo, and the name of the
        secret can be specified here.

        :param environment: (experimental) The GitHub Actions environment the secrets is added to. This can be used to add explicit approval steps to access the secret. Default: - no environment used
        :param secret: (experimental) The name of the secret that holds the GitHub personal access token. Default: "PROJEN_GITHUB_TOKEN"

        :default: - a secret named "PROJEN_GITHUB_TOKEN"

        :see: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token
        :stability: experimental
        '''
        options = GithubCredentialsPersonalAccessTokenOptions(
            environment=environment, secret=secret
        )

        return typing.cast("GithubCredentials", jsii.sinvoke(cls, "fromPersonalAccessToken", [options]))

    @builtins.property
    @jsii.member(jsii_name="setupSteps")
    def setup_steps(self) -> typing.List["_workflows_2b7f1587.JobStep"]:
        '''(experimental) Setup steps to obtain GitHub credentials.

        :stability: experimental
        '''
        return typing.cast(typing.List["_workflows_2b7f1587.JobStep"], jsii.get(self, "setupSteps"))

    @builtins.property
    @jsii.member(jsii_name="tokenRef")
    def token_ref(self) -> builtins.str:
        '''(experimental) The value to use in a workflow when a GitHub token is expected.

        This
        typically looks like "${{ some.path.to.a.value }}".

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "tokenRef"))

    @builtins.property
    @jsii.member(jsii_name="environment")
    def environment(self) -> typing.Optional[builtins.str]:
        '''(experimental) The GitHub Actions environment the credentials have been added to.

        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "environment"))


@jsii.data_type(
    jsii_type="projen.github.GithubCredentialsAppOptions",
    jsii_struct_bases=[],
    name_mapping={
        "app_id_secret": "appIdSecret",
        "client_id_secret": "clientIdSecret",
        "environment": "environment",
        "owner": "owner",
        "permissions": "permissions",
        "private_key_secret": "privateKeySecret",
        "repositories": "repositories",
    },
)
class GithubCredentialsAppOptions:
    def __init__(
        self,
        *,
        app_id_secret: typing.Optional[builtins.str] = None,
        client_id_secret: typing.Optional[builtins.str] = None,
        environment: typing.Optional[builtins.str] = None,
        owner: typing.Optional[builtins.str] = None,
        permissions: typing.Optional[typing.Union["_workflows_2b7f1587.AppPermissions", typing.Dict[builtins.str, typing.Any]]] = None,
        private_key_secret: typing.Optional[builtins.str] = None,
        repositories: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for ``GithubCredentials.fromApp``.

        :param app_id_secret: (deprecated) The secret containing the GitHub App ID. When ``clientIdSecret`` is also set, this is used only as a fallback while that secret is empty. When only this is set, it is passed as ``client-id`` and the workflow logs a warning to set ``clientIdSecret``. Default: - "PROJEN_APP_ID", unless ``clientIdSecret`` is set
        :param client_id_secret: (experimental) The secret containing the GitHub App's Client ID. The token step passes it as ``client-id``. The Client ID is shown on the App's settings page (e.g. ``Iv23li...``) and is a different value from the App ID. When neither this nor ``appIdSecret`` is set, the default secret names are used, and the App ID is passed in its place while the Client ID secret is empty, with a warning, so a repo switches to the Client ID as soon as the secret is added. When both are set, the same fallback applies to the names given. When only this is set, there is no fallback. Default: - "PROJEN_APP_CLIENT_ID", unless ``appIdSecret`` is set
        :param environment: (experimental) The GitHub Actions environment the secrets are added to. This can be used to add explicit approval steps to access the secrets. Default: - no environment used
        :param owner: (experimental) The owner of the GitHub App installation. Default: - if empty, defaults to the current repository owner
        :param permissions: (experimental) The permissions granted to the token. Default: - all permissions granted to the app
        :param private_key_secret: (experimental) The secret containing the GitHub App private key. Escaped newlines (\\n) will be automatically replaced with actual newlines. Default: "PROJEN_APP_PRIVATE_KEY"
        :param repositories: (experimental) List of repositories to grant access to. Default: - if owner is set and repositories is empty, access will be scoped to all repositories in the provided repository owner's installation. If owner and repositories are empty, access will be scoped to only the current repository.

        :stability: experimental
        '''
        if isinstance(permissions, dict):
            permissions = _workflows_2b7f1587.AppPermissions(**permissions)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cfe552d6288d1f706792afe5f041e666db050b8d0d3bb7062899a3bdefe652a8)
            check_type(argname="argument app_id_secret", value=app_id_secret, expected_type=type_hints["app_id_secret"])
            check_type(argname="argument client_id_secret", value=client_id_secret, expected_type=type_hints["client_id_secret"])
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument owner", value=owner, expected_type=type_hints["owner"])
            check_type(argname="argument permissions", value=permissions, expected_type=type_hints["permissions"])
            check_type(argname="argument private_key_secret", value=private_key_secret, expected_type=type_hints["private_key_secret"])
            check_type(argname="argument repositories", value=repositories, expected_type=type_hints["repositories"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if app_id_secret is not None:
            self._values["app_id_secret"] = app_id_secret
        if client_id_secret is not None:
            self._values["client_id_secret"] = client_id_secret
        if environment is not None:
            self._values["environment"] = environment
        if owner is not None:
            self._values["owner"] = owner
        if permissions is not None:
            self._values["permissions"] = permissions
        if private_key_secret is not None:
            self._values["private_key_secret"] = private_key_secret
        if repositories is not None:
            self._values["repositories"] = repositories

    @builtins.property
    def app_id_secret(self) -> typing.Optional[builtins.str]:
        '''(deprecated) The secret containing the GitHub App ID.

        When ``clientIdSecret`` is also set, this is used only as a fallback while
        that secret is empty. When only this is set, it is passed as ``client-id``
        and the workflow logs a warning to set ``clientIdSecret``.

        :default: - "PROJEN_APP_ID", unless ``clientIdSecret`` is set

        :deprecated:

        ``actions/create-github-app-token`` has deprecated the App ID in
        favor of the Client ID. Add the App's Client ID as a secret and use
        ``clientIdSecret`` instead.

        :stability: deprecated
        '''
        result = self._values.get("app_id_secret")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def client_id_secret(self) -> typing.Optional[builtins.str]:
        '''(experimental) The secret containing the GitHub App's Client ID.

        The token step passes it as ``client-id``. The Client ID is shown on the
        App's settings page (e.g. ``Iv23li...``) and is a different value from the
        App ID.

        When neither this nor ``appIdSecret`` is set, the default secret names are
        used, and the App ID is passed in its place while the Client ID secret is
        empty, with a warning, so a repo switches to the Client ID as soon as the
        secret is added. When both are set, the same fallback applies to the
        names given. When only this is set, there is no fallback.

        :default: - "PROJEN_APP_CLIENT_ID", unless ``appIdSecret`` is set

        :stability: experimental
        '''
        result = self._values.get("client_id_secret")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def environment(self) -> typing.Optional[builtins.str]:
        '''(experimental) The GitHub Actions environment the secrets are added to.

        This can be used to add explicit approval steps to access the secrets.

        :default: - no environment used

        :stability: experimental
        '''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def owner(self) -> typing.Optional[builtins.str]:
        '''(experimental) The owner of the GitHub App installation.

        :default: - if empty, defaults to the current repository owner

        :stability: experimental
        '''
        result = self._values.get("owner")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def permissions(self) -> typing.Optional["_workflows_2b7f1587.AppPermissions"]:
        '''(experimental) The permissions granted to the token.

        :default: - all permissions granted to the app

        :stability: experimental
        '''
        result = self._values.get("permissions")
        return typing.cast(typing.Optional["_workflows_2b7f1587.AppPermissions"], result)

    @builtins.property
    def private_key_secret(self) -> typing.Optional[builtins.str]:
        '''(experimental) The secret containing the GitHub App private key.

        Escaped newlines (\\n) will be automatically replaced with actual newlines.

        :default: "PROJEN_APP_PRIVATE_KEY"

        :stability: experimental
        '''
        result = self._values.get("private_key_secret")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repositories(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of repositories to grant access to.

        :default:

        - if owner is set and repositories is empty, access will be scoped to all repositories in the provided repository owner's installation.
        If owner and repositories are empty, access will be scoped to only the current repository.

        :stability: experimental
        '''
        result = self._values.get("repositories")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GithubCredentialsAppOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.GithubCredentialsPersonalAccessTokenOptions",
    jsii_struct_bases=[],
    name_mapping={"environment": "environment", "secret": "secret"},
)
class GithubCredentialsPersonalAccessTokenOptions:
    def __init__(
        self,
        *,
        environment: typing.Optional[builtins.str] = None,
        secret: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for ``GithubCredentials.fromPersonalAccessToken``.

        :param environment: (experimental) The GitHub Actions environment the secrets is added to. This can be used to add explicit approval steps to access the secret. Default: - no environment used
        :param secret: (experimental) The name of the secret that holds the GitHub personal access token. Default: "PROJEN_GITHUB_TOKEN"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e78a929d8dcc77b9b129a8219f48eb2caa427b99d226997aadfbbccaaa8bbc1)
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument secret", value=secret, expected_type=type_hints["secret"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if environment is not None:
            self._values["environment"] = environment
        if secret is not None:
            self._values["secret"] = secret

    @builtins.property
    def environment(self) -> typing.Optional[builtins.str]:
        '''(experimental) The GitHub Actions environment the secrets is added to.

        This can be used to add explicit approval steps to access the secret.

        :default: - no environment used

        :stability: experimental
        '''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def secret(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the secret that holds the GitHub personal access token.

        :default: "PROJEN_GITHUB_TOKEN"

        :stability: experimental
        '''
        result = self._values.get("secret")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GithubCredentialsPersonalAccessTokenOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GithubWorkflow(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.GithubWorkflow",
):
    '''(experimental) Workflow for GitHub.

    A workflow is a configurable automated process made up of one or more jobs.

    :see: https://docs.github.com/en/actions/reference/workflow-syntax-for-github-actions
    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        name: builtins.str,
        *,
        concurrency_options: typing.Optional[typing.Union["ConcurrencyOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        file_name: typing.Optional[builtins.str] = None,
        force: typing.Optional[builtins.bool] = None,
        limit_concurrency: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''
        :param github: The GitHub component of the project this workflow belongs to.
        :param name: The name of the workflow, displayed under the repository's "Actions" tab.
        :param concurrency_options: (experimental) Concurrency ensures that only a single job or workflow using the same concurrency group will run at a time. Currently in beta. Default: - { group: ${{ github.workflow }}, cancelInProgress: false }
        :param env: (experimental) Additional environment variables to set for the workflow. Default: - no additional environment variables
        :param file_name: (experimental) Set a custom file name for the workflow definition file. Must include either a .yml or .yaml file extension. Use this option to set a file name for the workflow file, that is different than the display name. Default: - a path-safe version of the workflow name plus the .yml file ending, e.g. build.yml
        :param force: (experimental) Force the creation of the workflow even if ``workflows`` is disabled in ``GitHub``. Default: false
        :param limit_concurrency: (experimental) Enable concurrency limitations. Use ``concurrencyOptions`` to configure specific non default values. Default: false

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca4f375b4fda039fc4fb5b2f4ad26a9d1695085d170d2d76e6d720c7cc22d02a)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        options = GithubWorkflowOptions(
            concurrency_options=concurrency_options,
            env=env,
            file_name=file_name,
            force=force,
            limit_concurrency=limit_concurrency,
        )

        jsii.create(self.__class__, self, [github, name, options])

    @jsii.member(jsii_name="addJob")
    def add_job(
        self,
        id: builtins.str,
        job: typing.Union[typing.Union["_workflows_2b7f1587.Job", typing.Dict[builtins.str, typing.Any]], typing.Union["_workflows_2b7f1587.JobCallingReusableWorkflow", typing.Dict[builtins.str, typing.Any]]],
    ) -> None:
        '''(experimental) Adds a single job to the workflow.

        :param id: The job name (unique within the workflow).
        :param job: The job specification.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41cabee474513917adfff8f9da118269944812886b749e97c9b0d6a0c6b27c68)
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument job", value=job, expected_type=type_hints["job"])
        return typing.cast(None, jsii.invoke(self, "addJob", [id, job]))

    @jsii.member(jsii_name="addJobs")
    def add_jobs(
        self,
        jobs: typing.Mapping[builtins.str, typing.Union[typing.Union["_workflows_2b7f1587.Job", typing.Dict[builtins.str, typing.Any]], typing.Union["_workflows_2b7f1587.JobCallingReusableWorkflow", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''(experimental) Add jobs to the workflow.

        :param jobs: Jobs to add.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__35b214ee606f61696719b92d704439e37a0a249e846714952fe087dd08b962c4)
            check_type(argname="argument jobs", value=jobs, expected_type=type_hints["jobs"])
        return typing.cast(None, jsii.invoke(self, "addJobs", [jobs]))

    @jsii.member(jsii_name="appendStep")
    def append_step(
        self,
        job_id: builtins.str,
        *,
        run: typing.Optional[builtins.str] = None,
        uses: typing.Optional[builtins.str] = None,
        with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Appends a step to the end of a job's step list.

        :param job_id: The job name (unique within the workflow).
        :param run: (experimental) Runs command-line programs using the operating system's shell. If you do not provide a name, the step name will default to the text specified in the run command.
        :param uses: (experimental) Selects an action to run as part of a step in your job. An action is a reusable unit of code. You can use an action defined in the same repository as the workflow, a public repository, or in a published Docker container image.
        :param with_: (experimental) A map of the input parameters defined by the action. Each input parameter is a key/value pair. Input parameters are set as environment variables. The variable is prefixed with INPUT_ and converted to upper case.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2c1da253367f5ac8878af3a7061301a73b14e7ddab7d0bf125b384473df4b84)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
        step = _workflows_2b7f1587.JobStep(
            run=run,
            uses=uses,
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast(None, jsii.invoke(self, "appendStep", [job_id, step]))

    @jsii.member(jsii_name="getJob")
    def get_job(
        self,
        id: builtins.str,
    ) -> typing.Union["_workflows_2b7f1587.Job", "_workflows_2b7f1587.JobCallingReusableWorkflow"]:
        '''(experimental) Get a single job from the workflow.

        :param id: The job name (unique within the workflow).

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f6eb2f09bb8f2d945c8f2826934c657ba552c34bd0514dcd4dfea5bae7172af5)
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        return typing.cast(typing.Union["_workflows_2b7f1587.Job", "_workflows_2b7f1587.JobCallingReusableWorkflow"], jsii.invoke(self, "getJob", [id]))

    @jsii.member(jsii_name="getStep")
    def get_step(
        self,
        job_id: builtins.str,
        step_id: builtins.str,
    ) -> "_workflows_2b7f1587.JobStep":
        '''(experimental) Gets a single step from a job by step ID.

        The returned object is frozen and read-only. Use ``replaceStep`` or
        ``patchStep`` to modify a step.

        :param job_id: The job name (unique within the workflow).
        :param step_id: The step ID to look up.

        :return: A read-only copy of the step

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__98ca96efd0e35c2a249c17c816c681f0586cde5056d99e7abf2fe2fbd6b65649)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
        return typing.cast("_workflows_2b7f1587.JobStep", jsii.invoke(self, "getStep", [job_id, step_id]))

    @jsii.member(jsii_name="insertStepAfter")
    def insert_step_after(
        self,
        job_id: builtins.str,
        reference_step_id: builtins.str,
        *,
        run: typing.Optional[builtins.str] = None,
        uses: typing.Optional[builtins.str] = None,
        with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Inserts a step after an existing step, identified by ID.

        :param job_id: The job name (unique within the workflow).
        :param reference_step_id: The ID of the step to insert after.
        :param run: (experimental) Runs command-line programs using the operating system's shell. If you do not provide a name, the step name will default to the text specified in the run command.
        :param uses: (experimental) Selects an action to run as part of a step in your job. An action is a reusable unit of code. You can use an action defined in the same repository as the workflow, a public repository, or in a published Docker container image.
        :param with_: (experimental) A map of the input parameters defined by the action. Each input parameter is a key/value pair. Input parameters are set as environment variables. The variable is prefixed with INPUT_ and converted to upper case.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ad17047f6d44720906e0616128e61d58d605c2541a07f1f200dbf28e2c0a6b66)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument reference_step_id", value=reference_step_id, expected_type=type_hints["reference_step_id"])
        step = _workflows_2b7f1587.JobStep(
            run=run,
            uses=uses,
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast(None, jsii.invoke(self, "insertStepAfter", [job_id, reference_step_id, step]))

    @jsii.member(jsii_name="insertStepBefore")
    def insert_step_before(
        self,
        job_id: builtins.str,
        reference_step_id: builtins.str,
        *,
        run: typing.Optional[builtins.str] = None,
        uses: typing.Optional[builtins.str] = None,
        with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Inserts a step before an existing step, identified by ID.

        :param job_id: The job name (unique within the workflow).
        :param reference_step_id: The ID of the step to insert before.
        :param run: (experimental) Runs command-line programs using the operating system's shell. If you do not provide a name, the step name will default to the text specified in the run command.
        :param uses: (experimental) Selects an action to run as part of a step in your job. An action is a reusable unit of code. You can use an action defined in the same repository as the workflow, a public repository, or in a published Docker container image.
        :param with_: (experimental) A map of the input parameters defined by the action. Each input parameter is a key/value pair. Input parameters are set as environment variables. The variable is prefixed with INPUT_ and converted to upper case.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a72fad6a72387bf7e8273ac5cdaf456177096c97bb4ca95c845eebd5b4f2d4d8)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument reference_step_id", value=reference_step_id, expected_type=type_hints["reference_step_id"])
        step = _workflows_2b7f1587.JobStep(
            run=run,
            uses=uses,
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast(None, jsii.invoke(self, "insertStepBefore", [job_id, reference_step_id, step]))

    @jsii.member(jsii_name="on")
    def on(
        self,
        *,
        branch_protection_rule: typing.Optional[typing.Union["_workflows_2b7f1587.BranchProtectionRuleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        check_run: typing.Optional[typing.Union["_workflows_2b7f1587.CheckRunOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        check_suite: typing.Optional[typing.Union["_workflows_2b7f1587.CheckSuiteOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        create: typing.Optional[typing.Union["_workflows_2b7f1587.CreateOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        delete: typing.Optional[typing.Union["_workflows_2b7f1587.DeleteOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        deployment: typing.Optional[typing.Union["_workflows_2b7f1587.DeploymentOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        deployment_status: typing.Optional[typing.Union["_workflows_2b7f1587.DeploymentStatusOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        discussion: typing.Optional[typing.Union["_workflows_2b7f1587.DiscussionOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        discussion_comment: typing.Optional[typing.Union["_workflows_2b7f1587.DiscussionCommentOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        fork: typing.Optional[typing.Union["_workflows_2b7f1587.ForkOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        gollum: typing.Optional[typing.Union["_workflows_2b7f1587.GollumOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        issue_comment: typing.Optional[typing.Union["_workflows_2b7f1587.IssueCommentOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        issues: typing.Optional[typing.Union["_workflows_2b7f1587.IssuesOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        label: typing.Optional[typing.Union["_workflows_2b7f1587.LabelOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        merge_group: typing.Optional[typing.Union["_workflows_2b7f1587.MergeGroupOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        milestone: typing.Optional[typing.Union["_workflows_2b7f1587.MilestoneOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        page_build: typing.Optional[typing.Union["_workflows_2b7f1587.PageBuildOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        project: typing.Optional[typing.Union["_workflows_2b7f1587.ProjectOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        project_card: typing.Optional[typing.Union["_workflows_2b7f1587.ProjectCardOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        project_column: typing.Optional[typing.Union["_workflows_2b7f1587.ProjectColumnOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        public: typing.Optional[typing.Union["_workflows_2b7f1587.PublicOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request: typing.Optional[typing.Union["_workflows_2b7f1587.PullRequestOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request_review: typing.Optional[typing.Union["_workflows_2b7f1587.PullRequestReviewOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request_review_comment: typing.Optional[typing.Union["_workflows_2b7f1587.PullRequestReviewCommentOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request_target: typing.Optional[typing.Union["_workflows_2b7f1587.PullRequestTargetOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        push: typing.Optional[typing.Union["_workflows_2b7f1587.PushOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        registry_package: typing.Optional[typing.Union["_workflows_2b7f1587.RegistryPackageOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        release: typing.Optional[typing.Union["_workflows_2b7f1587.ReleaseOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        repository_dispatch: typing.Optional[typing.Union["_workflows_2b7f1587.RepositoryDispatchOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        schedule: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.CronScheduleOptions", typing.Dict[builtins.str, typing.Any]]]] = None,
        status: typing.Optional[typing.Union["_workflows_2b7f1587.StatusOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        watch: typing.Optional[typing.Union["_workflows_2b7f1587.WatchOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflow_call: typing.Optional[typing.Union["_workflows_2b7f1587.WorkflowCallOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflow_dispatch: typing.Optional[typing.Union["_workflows_2b7f1587.WorkflowDispatchOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        workflow_run: typing.Optional[typing.Union["_workflows_2b7f1587.WorkflowRunOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Add events to triggers the workflow.

        :param branch_protection_rule: (experimental) Runs your workflow anytime the branch_protection_rule event occurs.
        :param check_run: (experimental) Runs your workflow anytime the check_run event occurs.
        :param check_suite: (experimental) Runs your workflow anytime the check_suite event occurs.
        :param create: (experimental) Runs your workflow anytime someone creates a branch or tag, which triggers the create event.
        :param delete: (experimental) Runs your workflow anytime someone deletes a branch or tag, which triggers the delete event.
        :param deployment: (experimental) Runs your workflow anytime someone creates a deployment, which triggers the deployment event. Deployments created with a commit SHA may not have a Git ref.
        :param deployment_status: (experimental) Runs your workflow anytime a third party provides a deployment status, which triggers the deployment_status event. Deployments created with a commit SHA may not have a Git ref.
        :param discussion: (experimental) Runs your workflow anytime the discussion event occurs. More than one activity type triggers this event.
        :param discussion_comment: (experimental) Runs your workflow anytime the discussion_comment event occurs. More than one activity type triggers this event.
        :param fork: (experimental) Runs your workflow anytime when someone forks a repository, which triggers the fork event.
        :param gollum: (experimental) Runs your workflow when someone creates or updates a Wiki page, which triggers the gollum event.
        :param issue_comment: (experimental) Runs your workflow anytime the issue_comment event occurs.
        :param issues: (experimental) Runs your workflow anytime the issues event occurs.
        :param label: (experimental) Runs your workflow anytime the label event occurs.
        :param merge_group: (experimental) Runs your workflow when a pull request is added to a merge queue, which adds the pull request to a merge group.
        :param milestone: (experimental) Runs your workflow anytime the milestone event occurs.
        :param page_build: (experimental) Runs your workflow anytime someone pushes to a GitHub Pages-enabled branch, which triggers the page_build event.
        :param project: (experimental) Runs your workflow anytime the project event occurs.
        :param project_card: (experimental) Runs your workflow anytime the project_card event occurs.
        :param project_column: (experimental) Runs your workflow anytime the project_column event occurs.
        :param public: (experimental) Runs your workflow anytime someone makes a private repository public, which triggers the public event.
        :param pull_request: (experimental) Runs your workflow anytime the pull_request event occurs.
        :param pull_request_review: (experimental) Runs your workflow anytime the pull_request_review event occurs.
        :param pull_request_review_comment: (experimental) Runs your workflow anytime a comment on a pull request's unified diff is modified, which triggers the pull_request_review_comment event.
        :param pull_request_target: (experimental) This event runs in the context of the base of the pull request, rather than in the merge commit as the pull_request event does. This prevents executing unsafe workflow code from the head of the pull request that could alter your repository or steal any secrets you use in your workflow. This event allows you to do things like create workflows that label and comment on pull requests based on the contents of the event payload. WARNING: The ``pull_request_target`` event is granted read/write repository token and can access secrets, even when it is triggered from a fork. Although the workflow runs in the context of the base of the pull request, you should make sure that you do not check out, build, or run untrusted code from the pull request with this event. Additionally, any caches share the same scope as the base branch, and to help prevent cache poisoning, you should not save the cache if there is a possibility that the cache contents were altered.
        :param push: (experimental) Runs your workflow when someone pushes to a repository branch, which triggers the push event.
        :param registry_package: (experimental) Runs your workflow anytime a package is published or updated.
        :param release: (experimental) Runs your workflow anytime the release event occurs.
        :param repository_dispatch: (experimental) You can use the GitHub API to trigger a webhook event called repository_dispatch when you want to trigger a workflow for activity that happens outside of GitHub.
        :param schedule: (experimental) You can schedule a workflow to run at specific times using POSIX cron syntax. Times are in UTC unless a ``timezone`` is set. Scheduled workflows run on the latest commit on the default or base branch. The shortest interval you can run scheduled workflows is once every 5 minutes.
        :param status: (experimental) Runs your workflow anytime the status of a Git commit changes, which triggers the status event.
        :param watch: (experimental) Runs your workflow anytime the watch event occurs.
        :param workflow_call: (experimental) Can be called from another workflow.
        :param workflow_dispatch: (experimental) You can configure custom-defined input properties, default input values, and required inputs for the event directly in your workflow. When the workflow runs, you can access the input values in the github.event.inputs context.
        :param workflow_run: (experimental) This event occurs when a workflow run is requested or completed, and allows you to execute a workflow based on the finished result of another workflow. A workflow run is triggered regardless of the result of the previous workflow.

        :stability: experimental
        '''
        events = _workflows_2b7f1587.Triggers(
            branch_protection_rule=branch_protection_rule,
            check_run=check_run,
            check_suite=check_suite,
            create=create,
            delete=delete,
            deployment=deployment,
            deployment_status=deployment_status,
            discussion=discussion,
            discussion_comment=discussion_comment,
            fork=fork,
            gollum=gollum,
            issue_comment=issue_comment,
            issues=issues,
            label=label,
            merge_group=merge_group,
            milestone=milestone,
            page_build=page_build,
            project=project,
            project_card=project_card,
            project_column=project_column,
            public=public,
            pull_request=pull_request,
            pull_request_review=pull_request_review,
            pull_request_review_comment=pull_request_review_comment,
            pull_request_target=pull_request_target,
            push=push,
            registry_package=registry_package,
            release=release,
            repository_dispatch=repository_dispatch,
            schedule=schedule,
            status=status,
            watch=watch,
            workflow_call=workflow_call,
            workflow_dispatch=workflow_dispatch,
            workflow_run=workflow_run,
        )

        return typing.cast(None, jsii.invoke(self, "on", [events]))

    @jsii.member(jsii_name="patchStep")
    def patch_step(
        self,
        job_id: builtins.str,
        step_id: builtins.str,
        *,
        run: typing.Optional[builtins.str] = None,
        uses: typing.Optional[builtins.str] = None,
        with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Applies a surgical modification to an existing step.

        The provided patch is shallow-merged onto the existing step. Fields not
        present in the patch are preserved unchanged. Use ``getStep`` to read the
        current step values before constructing the patch.

        :param job_id: The job name (unique within the workflow).
        :param step_id: The ID of the step to patch.
        :param run: (experimental) Runs command-line programs using the operating system's shell. If you do not provide a name, the step name will default to the text specified in the run command.
        :param uses: (experimental) Selects an action to run as part of a step in your job. An action is a reusable unit of code. You can use an action defined in the same repository as the workflow, a public repository, or in a published Docker container image.
        :param with_: (experimental) A map of the input parameters defined by the action. Each input parameter is a key/value pair. Input parameters are set as environment variables. The variable is prefixed with INPUT_ and converted to upper case.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :stability: experimental

        Example::

            // Add an env var without replacing existing ones:
            const step = workflow.getStep("build", "install");
            workflow.patchStep("build", "install", {
              env: { ...step.env, NODE_AUTH_TOKEN: "${{ steps.jfrog.outputs.oidc-token }}" },
            });
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6129b91aa6568d6255d3afc17889aca4acec2c8f8e39ca1a835d0b052a76ad24)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
        patch = _workflows_2b7f1587.JobStep(
            run=run,
            uses=uses,
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast(None, jsii.invoke(self, "patchStep", [job_id, step_id, patch]))

    @jsii.member(jsii_name="removeJob")
    def remove_job(self, id: builtins.str) -> None:
        '''(experimental) Removes a single job to the workflow.

        :param id: The job name (unique within the workflow).

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d6238e02d0487983eac268e7d911b4e6700414a64c33fafe83136f926e10e255)
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        return typing.cast(None, jsii.invoke(self, "removeJob", [id]))

    @jsii.member(jsii_name="removeStep")
    def remove_step(self, job_id: builtins.str, step_id: builtins.str) -> None:
        '''(experimental) Removes a step from a job by step ID.

        :param job_id: The job name (unique within the workflow).
        :param step_id: The ID of the step to remove.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fabaeab4a16e99bd6827b8ca47f7de5c9162cb4b06d574177a36e7bd6f29e62c)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
        return typing.cast(None, jsii.invoke(self, "removeStep", [job_id, step_id]))

    @jsii.member(jsii_name="replaceStep")
    def replace_step(
        self,
        job_id: builtins.str,
        step_id: builtins.str,
        *,
        run: typing.Optional[builtins.str] = None,
        uses: typing.Optional[builtins.str] = None,
        with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Replaces an existing step in a job, preserving its position.

        :param job_id: The job name (unique within the workflow).
        :param step_id: The ID of the step to replace.
        :param run: (experimental) Runs command-line programs using the operating system's shell. If you do not provide a name, the step name will default to the text specified in the run command.
        :param uses: (experimental) Selects an action to run as part of a step in your job. An action is a reusable unit of code. You can use an action defined in the same repository as the workflow, a public repository, or in a published Docker container image.
        :param with_: (experimental) A map of the input parameters defined by the action. Each input parameter is a key/value pair. Input parameters are set as environment variables. The variable is prefixed with INPUT_ and converted to upper case.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__594bb401fd1b92fb9e008e53dc73d7d77e660fe98c491aecc6996fffee383bb1)
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
        replacement_step = _workflows_2b7f1587.JobStep(
            run=run,
            uses=uses,
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast(None, jsii.invoke(self, "replaceStep", [job_id, step_id, replacement_step]))

    @jsii.member(jsii_name="updateJob")
    def update_job(
        self,
        id: builtins.str,
        job: typing.Union[typing.Union["_workflows_2b7f1587.Job", typing.Dict[builtins.str, typing.Any]], typing.Union["_workflows_2b7f1587.JobCallingReusableWorkflow", typing.Dict[builtins.str, typing.Any]]],
    ) -> None:
        '''(experimental) Updates a single job to the workflow.

        :param id: The job name (unique within the workflow).
        :param job: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f94d2f725bca7bfcc9d04d8f1edba76829d02bb3d36b41c2102d987f4124a5e0)
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument job", value=job, expected_type=type_hints["job"])
        return typing.cast(None, jsii.invoke(self, "updateJob", [id, job]))

    @jsii.member(jsii_name="updateJobs")
    def update_jobs(
        self,
        jobs: typing.Mapping[builtins.str, typing.Union[typing.Union["_workflows_2b7f1587.Job", typing.Dict[builtins.str, typing.Any]], typing.Union["_workflows_2b7f1587.JobCallingReusableWorkflow", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''(experimental) Updates jobs for this workflow Does a complete replace, it does not try to merge the jobs.

        :param jobs: Jobs to update.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e001ff456c44e6bf864c623b78e14cf21c2f18b1311c5a89b0ac92606e46d94f)
            check_type(argname="argument jobs", value=jobs, expected_type=type_hints["jobs"])
        return typing.cast(None, jsii.invoke(self, "updateJobs", [jobs]))

    @builtins.property
    @jsii.member(jsii_name="jobs")
    def jobs(
        self,
    ) -> typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.Job", "_workflows_2b7f1587.JobCallingReusableWorkflow"]]:
        '''(experimental) All current jobs of the workflow.

        This is a read-only copy, use the respective helper methods to add, update or remove jobs.

        :stability: experimental
        '''
        return typing.cast(typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.Job", "_workflows_2b7f1587.JobCallingReusableWorkflow"]], jsii.get(self, "jobs"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        '''(experimental) The name of the workflow.

        GitHub displays the names of your workflows under your repository's
        "Actions" tab.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#name
        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @builtins.property
    @jsii.member(jsii_name="projenCredentials")
    def projen_credentials(self) -> "GithubCredentials":
        '''(experimental) GitHub API authentication method used by projen workflows.

        :stability: experimental
        '''
        return typing.cast("GithubCredentials", jsii.get(self, "projenCredentials"))

    @builtins.property
    @jsii.member(jsii_name="concurrency")
    def concurrency(self) -> typing.Optional["ConcurrencyOptions"]:
        '''(experimental) The concurrency configuration of the workflow.

        undefined means no concurrency limitations.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["ConcurrencyOptions"], jsii.get(self, "concurrency"))

    @builtins.property
    @jsii.member(jsii_name="env")
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Additional environment variables to set for the workflow.

        :stability: experimental
        '''
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "env"))

    @builtins.property
    @jsii.member(jsii_name="file")
    def file(self) -> typing.Optional["_projen_04054675.YamlFile"]:
        '''(experimental) The workflow YAML file.

        May not exist if ``workflowsEnabled`` is false on ``GitHub``.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["_projen_04054675.YamlFile"], jsii.get(self, "file"))

    @builtins.property
    @jsii.member(jsii_name="runName")
    def run_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name for workflow runs generated from the workflow.

        GitHub displays the
        workflow run name in the list of workflow runs on your repository's
        "Actions" tab. If ``run-name`` is omitted or is only whitespace, then the run
        name is set to event-specific information for the workflow run. For
        example, for a workflow triggered by a ``push`` or ``pull_request`` event, it
        is set as the commit message.

        This value can include expressions and can reference ``github`` and ``inputs``
        contexts.

        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "runName"))

    @run_name.setter
    def run_name(self, value: typing.Optional[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a6273080200c7722c9774364ee8460bccd3337cd48edc420530ca75f7c2974d9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "runName", value)


@jsii.data_type(
    jsii_type="projen.github.GithubWorkflowOptions",
    jsii_struct_bases=[],
    name_mapping={
        "concurrency_options": "concurrencyOptions",
        "env": "env",
        "file_name": "fileName",
        "force": "force",
        "limit_concurrency": "limitConcurrency",
    },
)
class GithubWorkflowOptions:
    def __init__(
        self,
        *,
        concurrency_options: typing.Optional[typing.Union["ConcurrencyOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        file_name: typing.Optional[builtins.str] = None,
        force: typing.Optional[builtins.bool] = None,
        limit_concurrency: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''(experimental) Options for ``GithubWorkflow``.

        :param concurrency_options: (experimental) Concurrency ensures that only a single job or workflow using the same concurrency group will run at a time. Currently in beta. Default: - { group: ${{ github.workflow }}, cancelInProgress: false }
        :param env: (experimental) Additional environment variables to set for the workflow. Default: - no additional environment variables
        :param file_name: (experimental) Set a custom file name for the workflow definition file. Must include either a .yml or .yaml file extension. Use this option to set a file name for the workflow file, that is different than the display name. Default: - a path-safe version of the workflow name plus the .yml file ending, e.g. build.yml
        :param force: (experimental) Force the creation of the workflow even if ``workflows`` is disabled in ``GitHub``. Default: false
        :param limit_concurrency: (experimental) Enable concurrency limitations. Use ``concurrencyOptions`` to configure specific non default values. Default: false

        :stability: experimental
        '''
        if isinstance(concurrency_options, dict):
            concurrency_options = ConcurrencyOptions(**concurrency_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c779b00d3df0cff3a9570cc6ed35339952399a898d5854423c3329b55bf736ec)
            check_type(argname="argument concurrency_options", value=concurrency_options, expected_type=type_hints["concurrency_options"])
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument file_name", value=file_name, expected_type=type_hints["file_name"])
            check_type(argname="argument force", value=force, expected_type=type_hints["force"])
            check_type(argname="argument limit_concurrency", value=limit_concurrency, expected_type=type_hints["limit_concurrency"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if concurrency_options is not None:
            self._values["concurrency_options"] = concurrency_options
        if env is not None:
            self._values["env"] = env
        if file_name is not None:
            self._values["file_name"] = file_name
        if force is not None:
            self._values["force"] = force
        if limit_concurrency is not None:
            self._values["limit_concurrency"] = limit_concurrency

    @builtins.property
    def concurrency_options(self) -> typing.Optional["ConcurrencyOptions"]:
        '''(experimental) Concurrency ensures that only a single job or workflow using the same concurrency group will run at a time.

        Currently in beta.

        :default: - { group: ${{ github.workflow }}, cancelInProgress: false }

        :see: https://docs.github.com/en/actions/learn-github-actions/workflow-syntax-for-github-actions#concurrency
        :stability: experimental
        '''
        result = self._values.get("concurrency_options")
        return typing.cast(typing.Optional["ConcurrencyOptions"], result)

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Additional environment variables to set for the workflow.

        :default: - no additional environment variables

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def file_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Set a custom file name for the workflow definition file. Must include either a .yml or .yaml file extension.

        Use this option to set a file name for the workflow file, that is different than the display name.

        :default: - a path-safe version of the workflow name plus the .yml file ending, e.g. build.yml

        :stability: experimental

        Example::

            "my-workflow.yaml"
        '''
        result = self._values.get("file_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def force(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Force the creation of the workflow even if ``workflows`` is disabled in ``GitHub``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("force")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def limit_concurrency(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable concurrency limitations.

        Use ``concurrencyOptions`` to configure specific non default values.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("limit_concurrency")
        return typing.cast(typing.Optional[builtins.bool], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GithubWorkflowOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.interface(jsii_type="projen.github.IAddConditionsLater")
class IAddConditionsLater(typing_extensions.Protocol):
    '''
    :stability: experimental
    '''

    @jsii.member(jsii_name="render")
    def render(self) -> typing.List[builtins.str]:
        '''
        :stability: experimental
        '''
        ...


class _IAddConditionsLaterProxy:
    '''
    :stability: experimental
    '''

    __jsii_type__: typing.ClassVar[str] = "projen.github.IAddConditionsLater"

    @jsii.member(jsii_name="render")
    def render(self) -> typing.List[builtins.str]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.List[builtins.str], jsii.invoke(self, "render", []))

# Adding a "__jsii_proxy_class__(): typing.Type" function to the interface
typing.cast(typing.Any, IAddConditionsLater).__jsii_proxy_class__ = lambda : _IAddConditionsLaterProxy


class Kodiak(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.Kodiak",
):
    '''(experimental) Configure pull request merging via Kodiak (``.kodiak.toml``).

    :see: https://kodiakhq.com/
    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        approve: typing.Optional[typing.Union["KodiakApproveOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        disable_bot_label: typing.Optional[builtins.str] = None,
        merge: typing.Optional[typing.Union["KodiakMergeOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        update: typing.Optional[typing.Union["KodiakUpdateOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        version: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param github: -
        :param approve: (experimental) Auto-approval settings (``[approve]``). Default: - no auto-approval rules configured
        :param disable_bot_label: (experimental) Label that disables Kodiak on a pull request. Default: "kodiak:disabled"
        :param merge: (experimental) Merge settings (``[merge]``). Default: - default Kodiak merge behavior
        :param update: (experimental) Branch update settings (``[update]``). Default: - default Kodiak update behavior
        :param version: (experimental) Kodiak configuration format version. Default: 1

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__124682c2424d4a9aecce040b1b7953a31df2389614d2e0b0b0f2d450139c9eb0)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = KodiakOptions(
            approve=approve,
            disable_bot_label=disable_bot_label,
            merge=merge,
            update=update,
            version=version,
        )

        jsii.create(self.__class__, self, [github, options])


@jsii.data_type(
    jsii_type="projen.github.KodiakApproveOptions",
    jsii_struct_bases=[],
    name_mapping={
        "auto_approve_labels": "autoApproveLabels",
        "auto_approve_usernames": "autoApproveUsernames",
    },
)
class KodiakApproveOptions:
    def __init__(
        self,
        *,
        auto_approve_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        auto_approve_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for Kodiak ``[approve]``.

        :param auto_approve_labels: (experimental) Automatically approve pull requests that have any of these labels. Default: - no labels auto-approved
        :param auto_approve_usernames: (experimental) Automatically approve pull requests opened by these usernames. Default: - no usernames auto-approved

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a30dc63db3298de34b6ddcbf598e058937d6a9ca5cc526e51069a00a4959df1a)
            check_type(argname="argument auto_approve_labels", value=auto_approve_labels, expected_type=type_hints["auto_approve_labels"])
            check_type(argname="argument auto_approve_usernames", value=auto_approve_usernames, expected_type=type_hints["auto_approve_usernames"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if auto_approve_labels is not None:
            self._values["auto_approve_labels"] = auto_approve_labels
        if auto_approve_usernames is not None:
            self._values["auto_approve_usernames"] = auto_approve_usernames

    @builtins.property
    def auto_approve_labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Automatically approve pull requests that have any of these labels.

        :default: - no labels auto-approved

        :stability: experimental
        '''
        result = self._values.get("auto_approve_labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def auto_approve_usernames(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Automatically approve pull requests opened by these usernames.

        :default: - no usernames auto-approved

        :stability: experimental
        '''
        result = self._values.get("auto_approve_usernames")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "KodiakApproveOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.KodiakAutomergeDependencies",
    jsii_struct_bases=[],
    name_mapping={"usernames": "usernames", "versions": "versions"},
)
class KodiakAutomergeDependencies:
    def __init__(
        self,
        *,
        usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
        versions: typing.Optional[typing.Sequence["KodiakDependencyVersion"]] = None,
    ) -> None:
        '''(experimental) Options for Kodiak ``[merge.automerge_dependencies]``.

        :param usernames: (experimental) Restrict dependency auto-merging to specific bot or user logins. Default: - no username filter
        :param versions: (experimental) Restrict auto-merging to specific semver upgrade levels. Default: - no dependency upgrade levels are auto-merged

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d38315a0edc7ed32ba90e972998b5620721a41f86df6e6e2ea1addcd59a6218)
            check_type(argname="argument usernames", value=usernames, expected_type=type_hints["usernames"])
            check_type(argname="argument versions", value=versions, expected_type=type_hints["versions"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if usernames is not None:
            self._values["usernames"] = usernames
        if versions is not None:
            self._values["versions"] = versions

    @builtins.property
    def usernames(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Restrict dependency auto-merging to specific bot or user logins.

        :default: - no username filter

        :stability: experimental
        '''
        result = self._values.get("usernames")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def versions(self) -> typing.Optional[typing.List["KodiakDependencyVersion"]]:
        '''(experimental) Restrict auto-merging to specific semver upgrade levels.

        :default: - no dependency upgrade levels are auto-merged

        :stability: experimental
        '''
        result = self._values.get("versions")
        return typing.cast(typing.Optional[typing.List["KodiakDependencyVersion"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "KodiakAutomergeDependencies(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.KodiakDependencyVersion")
class KodiakDependencyVersion(enum.Enum):
    '''(experimental) Dependency version bump levels eligible for Kodiak auto-merge.

    :stability: experimental
    '''

    MAJOR = "MAJOR"
    '''(experimental) Major semver updates.

    :stability: experimental
    '''
    MINOR = "MINOR"
    '''(experimental) Minor semver updates.

    :stability: experimental
    '''
    PATCH = "PATCH"
    '''(experimental) Patch semver updates.

    :stability: experimental
    '''


@jsii.data_type(
    jsii_type="projen.github.KodiakMergeMessageOptions",
    jsii_struct_bases=[],
    name_mapping={
        "body": "body",
        "body_type": "bodyType",
        "cut_body_after": "cutBodyAfter",
        "cut_body_and_text": "cutBodyAndText",
        "cut_body_before": "cutBodyBefore",
        "include_coauthors": "includeCoauthors",
        "include_pr_number": "includePrNumber",
        "include_pull_request_author": "includePullRequestAuthor",
        "include_pull_request_url": "includePullRequestUrl",
        "strip_html_comments": "stripHtmlComments",
        "title": "title",
    },
)
class KodiakMergeMessageOptions:
    def __init__(
        self,
        *,
        body: typing.Optional["KodiakMessageBody"] = None,
        body_type: typing.Optional["KodiakMessageBodyType"] = None,
        cut_body_after: typing.Optional[builtins.str] = None,
        cut_body_and_text: typing.Optional[builtins.bool] = None,
        cut_body_before: typing.Optional[builtins.str] = None,
        include_coauthors: typing.Optional[builtins.bool] = None,
        include_pr_number: typing.Optional[builtins.bool] = None,
        include_pull_request_author: typing.Optional[builtins.bool] = None,
        include_pull_request_url: typing.Optional[builtins.bool] = None,
        strip_html_comments: typing.Optional[builtins.bool] = None,
        title: typing.Optional["KodiakMessageTitle"] = None,
    ) -> None:
        '''(experimental) Options for Kodiak ``[merge.message]``.

        :param body: (experimental) Body of the merge commit. Default: KodiakMessageBody.GITHUB_DEFAULT
        :param body_type: (experimental) Format used to render the pull request body in the merge commit. Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``. Default: KodiakMessageBodyType.MARKDOWN
        :param cut_body_after: (experimental) Remove all content after this string in the pull request body. Only applies when ``bodyType`` is ``KodiakMessageBodyType.MARKDOWN``. Default: - no content is removed
        :param cut_body_and_text: (experimental) Also remove the strings set in ``cutBodyBefore`` and ``cutBodyAfter``. Default: false
        :param cut_body_before: (experimental) Remove all content before this string in the pull request body. Only applies when ``bodyType`` is ``KodiakMessageBodyType.MARKDOWN``. Default: - no content is removed
        :param include_coauthors: (experimental) Add authors of the pull request's commits as coauthors of the merge commit. Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``. Default: false
        :param include_pr_number: (experimental) Add the pull request number to the merge commit title. Only applies when ``title`` is not ``KodiakMessageTitle.GITHUB_DEFAULT``. Default: true
        :param include_pull_request_author: (experimental) Add the pull request author as a coauthor of the merge commit. Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``. Default: false
        :param include_pull_request_url: (experimental) Append the pull request URL to the merge commit body. Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``. Default: false
        :param strip_html_comments: (experimental) Strip HTML comments from the merge commit body. Only applies when ``bodyType`` is ``KodiakMessageBodyType.MARKDOWN``. Default: false
        :param title: (experimental) Title of the merge commit. Default: KodiakMessageTitle.GITHUB_DEFAULT

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8730cafbb5af94c87d4cb4c717429efebac9b1a4ed66f97be163179e9431bfc0)
            check_type(argname="argument body", value=body, expected_type=type_hints["body"])
            check_type(argname="argument body_type", value=body_type, expected_type=type_hints["body_type"])
            check_type(argname="argument cut_body_after", value=cut_body_after, expected_type=type_hints["cut_body_after"])
            check_type(argname="argument cut_body_and_text", value=cut_body_and_text, expected_type=type_hints["cut_body_and_text"])
            check_type(argname="argument cut_body_before", value=cut_body_before, expected_type=type_hints["cut_body_before"])
            check_type(argname="argument include_coauthors", value=include_coauthors, expected_type=type_hints["include_coauthors"])
            check_type(argname="argument include_pr_number", value=include_pr_number, expected_type=type_hints["include_pr_number"])
            check_type(argname="argument include_pull_request_author", value=include_pull_request_author, expected_type=type_hints["include_pull_request_author"])
            check_type(argname="argument include_pull_request_url", value=include_pull_request_url, expected_type=type_hints["include_pull_request_url"])
            check_type(argname="argument strip_html_comments", value=strip_html_comments, expected_type=type_hints["strip_html_comments"])
            check_type(argname="argument title", value=title, expected_type=type_hints["title"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if body is not None:
            self._values["body"] = body
        if body_type is not None:
            self._values["body_type"] = body_type
        if cut_body_after is not None:
            self._values["cut_body_after"] = cut_body_after
        if cut_body_and_text is not None:
            self._values["cut_body_and_text"] = cut_body_and_text
        if cut_body_before is not None:
            self._values["cut_body_before"] = cut_body_before
        if include_coauthors is not None:
            self._values["include_coauthors"] = include_coauthors
        if include_pr_number is not None:
            self._values["include_pr_number"] = include_pr_number
        if include_pull_request_author is not None:
            self._values["include_pull_request_author"] = include_pull_request_author
        if include_pull_request_url is not None:
            self._values["include_pull_request_url"] = include_pull_request_url
        if strip_html_comments is not None:
            self._values["strip_html_comments"] = strip_html_comments
        if title is not None:
            self._values["title"] = title

    @builtins.property
    def body(self) -> typing.Optional["KodiakMessageBody"]:
        '''(experimental) Body of the merge commit.

        :default: KodiakMessageBody.GITHUB_DEFAULT

        :stability: experimental
        '''
        result = self._values.get("body")
        return typing.cast(typing.Optional["KodiakMessageBody"], result)

    @builtins.property
    def body_type(self) -> typing.Optional["KodiakMessageBodyType"]:
        '''(experimental) Format used to render the pull request body in the merge commit.

        Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``.

        :default: KodiakMessageBodyType.MARKDOWN

        :stability: experimental
        '''
        result = self._values.get("body_type")
        return typing.cast(typing.Optional["KodiakMessageBodyType"], result)

    @builtins.property
    def cut_body_after(self) -> typing.Optional[builtins.str]:
        '''(experimental) Remove all content after this string in the pull request body.

        Only applies when ``bodyType`` is ``KodiakMessageBodyType.MARKDOWN``.

        :default: - no content is removed

        :stability: experimental
        '''
        result = self._values.get("cut_body_after")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def cut_body_and_text(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Also remove the strings set in ``cutBodyBefore`` and ``cutBodyAfter``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("cut_body_and_text")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def cut_body_before(self) -> typing.Optional[builtins.str]:
        '''(experimental) Remove all content before this string in the pull request body.

        Only applies when ``bodyType`` is ``KodiakMessageBodyType.MARKDOWN``.

        :default: - no content is removed

        :stability: experimental
        '''
        result = self._values.get("cut_body_before")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def include_coauthors(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add authors of the pull request's commits as coauthors of the merge commit.

        Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("include_coauthors")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def include_pr_number(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add the pull request number to the merge commit title.

        Only applies when ``title`` is not ``KodiakMessageTitle.GITHUB_DEFAULT``.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("include_pr_number")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def include_pull_request_author(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add the pull request author as a coauthor of the merge commit.

        Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("include_pull_request_author")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def include_pull_request_url(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Append the pull request URL to the merge commit body.

        Only applies when ``body`` is ``KodiakMessageBody.PULL_REQUEST_BODY``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("include_pull_request_url")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def strip_html_comments(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Strip HTML comments from the merge commit body.

        Only applies when ``bodyType`` is ``KodiakMessageBodyType.MARKDOWN``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("strip_html_comments")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def title(self) -> typing.Optional["KodiakMessageTitle"]:
        '''(experimental) Title of the merge commit.

        :default: KodiakMessageTitle.GITHUB_DEFAULT

        :stability: experimental
        '''
        result = self._values.get("title")
        return typing.cast(typing.Optional["KodiakMessageTitle"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "KodiakMergeMessageOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.KodiakMergeOptions",
    jsii_struct_bases=[],
    name_mapping={
        "automerge_dependencies": "automergeDependencies",
        "automerge_label": "automergeLabel",
        "blocking_labels": "blockingLabels",
        "blocking_title_regex": "blockingTitleRegex",
        "block_on_neutral_required_check_runs": "blockOnNeutralRequiredCheckRuns",
        "delete_branch_on_merge": "deleteBranchOnMerge",
        "do_not_merge": "doNotMerge",
        "dont_wait_on_status_checks": "dontWaitOnStatusChecks",
        "message": "message",
        "method": "method",
        "notify_on_conflict": "notifyOnConflict",
        "optimistic_updates": "optimisticUpdates",
        "prioritize_ready_to_merge": "prioritizeReadyToMerge",
        "priority_merge_label": "priorityMergeLabel",
        "require_automerge_label": "requireAutomergeLabel",
        "show_missing_automerge_label_message": "showMissingAutomergeLabelMessage",
    },
)
class KodiakMergeOptions:
    def __init__(
        self,
        *,
        automerge_dependencies: typing.Optional[typing.Union["KodiakAutomergeDependencies", typing.Dict[builtins.str, typing.Any]]] = None,
        automerge_label: typing.Optional[builtins.str] = None,
        blocking_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        blocking_title_regex: typing.Optional[builtins.str] = None,
        block_on_neutral_required_check_runs: typing.Optional[builtins.bool] = None,
        delete_branch_on_merge: typing.Optional[builtins.bool] = None,
        do_not_merge: typing.Optional[builtins.bool] = None,
        dont_wait_on_status_checks: typing.Optional[typing.Sequence[builtins.str]] = None,
        message: typing.Optional[typing.Union["KodiakMergeMessageOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        method: typing.Optional["MergeMethod"] = None,
        notify_on_conflict: typing.Optional[builtins.bool] = None,
        optimistic_updates: typing.Optional[builtins.bool] = None,
        prioritize_ready_to_merge: typing.Optional[builtins.bool] = None,
        priority_merge_label: typing.Optional[builtins.str] = None,
        require_automerge_label: typing.Optional[builtins.bool] = None,
        show_missing_automerge_label_message: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''(experimental) Options for Kodiak ``[merge]``.

        :param automerge_dependencies: (experimental) Configure automatic merging for dependency update bots such as Dependabot or Renovate. Default: - dependency auto-merge is not configured
        :param automerge_label: (experimental) Label required on a pull request to trigger auto-merge. Default: "automerge"
        :param blocking_labels: (experimental) Do not merge pull requests that have any of these labels. Default: - no blocking labels
        :param blocking_title_regex: (experimental) Do not merge pull requests whose title matches this regex. Set to ``""`` to disable. Default: "^WIP:.*"
        :param block_on_neutral_required_check_runs: (experimental) Do not merge pull requests when a required check run has a neutral conclusion. Default: false
        :param delete_branch_on_merge: (experimental) Automatically delete the head branch after merging. Default: false
        :param do_not_merge: (experimental) Prevent Kodiak from merging pull requests while still allowing updates. Default: false
        :param dont_wait_on_status_checks: (experimental) Names of status checks not to wait for when merging. Pull requests with any of these checks still running are skipped. Default: - wait for all status checks
        :param message: (experimental) Merge commit message settings (``[merge.message]``). Default: - GitHub's default merge commit message
        :param method: (experimental) Merge strategy used when merging pull requests. Default: - the first merge method enabled on the repository (merge, then squash, then rebase)
        :param notify_on_conflict: (experimental) Comment on the pull request and remove the automerge label when there is a merge conflict. Only applies when ``requireAutomergeLabel`` is enabled. Default: true
        :param optimistic_updates: (experimental) Update out-of-date pull requests without waiting for running status checks to finish. Default: true
        :param prioritize_ready_to_merge: (experimental) Prioritize pull requests that are already up-to-date and passing checks. Default: false
        :param priority_merge_label: (experimental) Label that moves a pull request to the front of the merge queue. Default: - no priority label
        :param require_automerge_label: (experimental) Whether pull requests must have ``automergeLabel`` to be merged by Kodiak. Default: true
        :param show_missing_automerge_label_message: (experimental) Show a status message when the automerge label is required but missing on a pull request. Default: true

        :stability: experimental
        '''
        if isinstance(automerge_dependencies, dict):
            automerge_dependencies = KodiakAutomergeDependencies(**automerge_dependencies)
        if isinstance(message, dict):
            message = KodiakMergeMessageOptions(**message)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7232e0af7ecb8c371be6944dc0dd7c2b6d072637e017f8c883458b6867029aac)
            check_type(argname="argument automerge_dependencies", value=automerge_dependencies, expected_type=type_hints["automerge_dependencies"])
            check_type(argname="argument automerge_label", value=automerge_label, expected_type=type_hints["automerge_label"])
            check_type(argname="argument blocking_labels", value=blocking_labels, expected_type=type_hints["blocking_labels"])
            check_type(argname="argument blocking_title_regex", value=blocking_title_regex, expected_type=type_hints["blocking_title_regex"])
            check_type(argname="argument block_on_neutral_required_check_runs", value=block_on_neutral_required_check_runs, expected_type=type_hints["block_on_neutral_required_check_runs"])
            check_type(argname="argument delete_branch_on_merge", value=delete_branch_on_merge, expected_type=type_hints["delete_branch_on_merge"])
            check_type(argname="argument do_not_merge", value=do_not_merge, expected_type=type_hints["do_not_merge"])
            check_type(argname="argument dont_wait_on_status_checks", value=dont_wait_on_status_checks, expected_type=type_hints["dont_wait_on_status_checks"])
            check_type(argname="argument message", value=message, expected_type=type_hints["message"])
            check_type(argname="argument method", value=method, expected_type=type_hints["method"])
            check_type(argname="argument notify_on_conflict", value=notify_on_conflict, expected_type=type_hints["notify_on_conflict"])
            check_type(argname="argument optimistic_updates", value=optimistic_updates, expected_type=type_hints["optimistic_updates"])
            check_type(argname="argument prioritize_ready_to_merge", value=prioritize_ready_to_merge, expected_type=type_hints["prioritize_ready_to_merge"])
            check_type(argname="argument priority_merge_label", value=priority_merge_label, expected_type=type_hints["priority_merge_label"])
            check_type(argname="argument require_automerge_label", value=require_automerge_label, expected_type=type_hints["require_automerge_label"])
            check_type(argname="argument show_missing_automerge_label_message", value=show_missing_automerge_label_message, expected_type=type_hints["show_missing_automerge_label_message"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if automerge_dependencies is not None:
            self._values["automerge_dependencies"] = automerge_dependencies
        if automerge_label is not None:
            self._values["automerge_label"] = automerge_label
        if blocking_labels is not None:
            self._values["blocking_labels"] = blocking_labels
        if blocking_title_regex is not None:
            self._values["blocking_title_regex"] = blocking_title_regex
        if block_on_neutral_required_check_runs is not None:
            self._values["block_on_neutral_required_check_runs"] = block_on_neutral_required_check_runs
        if delete_branch_on_merge is not None:
            self._values["delete_branch_on_merge"] = delete_branch_on_merge
        if do_not_merge is not None:
            self._values["do_not_merge"] = do_not_merge
        if dont_wait_on_status_checks is not None:
            self._values["dont_wait_on_status_checks"] = dont_wait_on_status_checks
        if message is not None:
            self._values["message"] = message
        if method is not None:
            self._values["method"] = method
        if notify_on_conflict is not None:
            self._values["notify_on_conflict"] = notify_on_conflict
        if optimistic_updates is not None:
            self._values["optimistic_updates"] = optimistic_updates
        if prioritize_ready_to_merge is not None:
            self._values["prioritize_ready_to_merge"] = prioritize_ready_to_merge
        if priority_merge_label is not None:
            self._values["priority_merge_label"] = priority_merge_label
        if require_automerge_label is not None:
            self._values["require_automerge_label"] = require_automerge_label
        if show_missing_automerge_label_message is not None:
            self._values["show_missing_automerge_label_message"] = show_missing_automerge_label_message

    @builtins.property
    def automerge_dependencies(self) -> typing.Optional["KodiakAutomergeDependencies"]:
        '''(experimental) Configure automatic merging for dependency update bots such as Dependabot or Renovate.

        :default: - dependency auto-merge is not configured

        :stability: experimental
        '''
        result = self._values.get("automerge_dependencies")
        return typing.cast(typing.Optional["KodiakAutomergeDependencies"], result)

    @builtins.property
    def automerge_label(self) -> typing.Optional[builtins.str]:
        '''(experimental) Label required on a pull request to trigger auto-merge.

        :default: "automerge"

        :stability: experimental
        '''
        result = self._values.get("automerge_label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def blocking_labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Do not merge pull requests that have any of these labels.

        :default: - no blocking labels

        :stability: experimental
        '''
        result = self._values.get("blocking_labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def blocking_title_regex(self) -> typing.Optional[builtins.str]:
        '''(experimental) Do not merge pull requests whose title matches this regex.

        Set to ``""`` to disable.

        :default: "^WIP:.*"

        :stability: experimental
        '''
        result = self._values.get("blocking_title_regex")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def block_on_neutral_required_check_runs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Do not merge pull requests when a required check run has a neutral conclusion.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("block_on_neutral_required_check_runs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def delete_branch_on_merge(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Automatically delete the head branch after merging.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("delete_branch_on_merge")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def do_not_merge(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Prevent Kodiak from merging pull requests while still allowing updates.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("do_not_merge")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def dont_wait_on_status_checks(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Names of status checks not to wait for when merging.

        Pull requests with any of these checks still running are skipped.

        :default: - wait for all status checks

        :stability: experimental
        '''
        result = self._values.get("dont_wait_on_status_checks")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def message(self) -> typing.Optional["KodiakMergeMessageOptions"]:
        '''(experimental) Merge commit message settings (``[merge.message]``).

        :default: - GitHub's default merge commit message

        :stability: experimental
        '''
        result = self._values.get("message")
        return typing.cast(typing.Optional["KodiakMergeMessageOptions"], result)

    @builtins.property
    def method(self) -> typing.Optional["MergeMethod"]:
        '''(experimental) Merge strategy used when merging pull requests.

        :default: - the first merge method enabled on the repository (merge, then squash, then rebase)

        :stability: experimental
        '''
        result = self._values.get("method")
        return typing.cast(typing.Optional["MergeMethod"], result)

    @builtins.property
    def notify_on_conflict(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Comment on the pull request and remove the automerge label when there is a merge conflict.

        Only applies when ``requireAutomergeLabel`` is enabled.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("notify_on_conflict")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def optimistic_updates(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Update out-of-date pull requests without waiting for running status checks to finish.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("optimistic_updates")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def prioritize_ready_to_merge(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Prioritize pull requests that are already up-to-date and passing checks.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("prioritize_ready_to_merge")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def priority_merge_label(self) -> typing.Optional[builtins.str]:
        '''(experimental) Label that moves a pull request to the front of the merge queue.

        :default: - no priority label

        :stability: experimental
        '''
        result = self._values.get("priority_merge_label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def require_automerge_label(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether pull requests must have ``automergeLabel`` to be merged by Kodiak.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("require_automerge_label")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def show_missing_automerge_label_message(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Show a status message when the automerge label is required but missing on a pull request.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("show_missing_automerge_label_message")
        return typing.cast(typing.Optional[builtins.bool], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "KodiakMergeOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.KodiakMessageBody")
class KodiakMessageBody(enum.Enum):
    '''(experimental) Merge commit body styles for Kodiak ``merge.message.body``.

    :stability: experimental
    '''

    GITHUB_DEFAULT = "GITHUB_DEFAULT"
    '''(experimental) Use GitHub's default body, which combines the titles of the pull request's commits.

    :stability: experimental
    '''
    PULL_REQUEST_BODY = "PULL_REQUEST_BODY"
    '''(experimental) Use the pull request body.

    :stability: experimental
    '''
    EMPTY = "EMPTY"
    '''(experimental) Use an empty body.

    :stability: experimental
    '''


@jsii.enum(jsii_type="projen.github.KodiakMessageBodyType")
class KodiakMessageBodyType(enum.Enum):
    '''(experimental) Text formats for Kodiak ``merge.message.body_type``.

    :stability: experimental
    '''

    MARKDOWN = "MARKDOWN"
    '''(experimental) Markdown.

    :stability: experimental
    '''
    PLAIN_TEXT = "PLAIN_TEXT"
    '''(experimental) Plain text.

    :stability: experimental
    '''
    HTML = "HTML"
    '''(experimental) HTML.

    :stability: experimental
    '''


@jsii.enum(jsii_type="projen.github.KodiakMessageTitle")
class KodiakMessageTitle(enum.Enum):
    '''(experimental) Merge commit title styles for Kodiak ``merge.message.title``.

    :stability: experimental
    '''

    GITHUB_DEFAULT = "GITHUB_DEFAULT"
    '''(experimental) Use GitHub's default title for the merge method.

    :stability: experimental
    '''
    PULL_REQUEST_TITLE = "PULL_REQUEST_TITLE"
    '''(experimental) Use the pull request title.

    :stability: experimental
    '''


@jsii.data_type(
    jsii_type="projen.github.KodiakOptions",
    jsii_struct_bases=[],
    name_mapping={
        "approve": "approve",
        "disable_bot_label": "disableBotLabel",
        "merge": "merge",
        "update": "update",
        "version": "version",
    },
)
class KodiakOptions:
    def __init__(
        self,
        *,
        approve: typing.Optional[typing.Union["KodiakApproveOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        disable_bot_label: typing.Optional[builtins.str] = None,
        merge: typing.Optional[typing.Union["KodiakMergeOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        update: typing.Optional[typing.Union["KodiakUpdateOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        version: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''(experimental) Configure Kodiak (``.kodiak.toml``).

        :param approve: (experimental) Auto-approval settings (``[approve]``). Default: - no auto-approval rules configured
        :param disable_bot_label: (experimental) Label that disables Kodiak on a pull request. Default: "kodiak:disabled"
        :param merge: (experimental) Merge settings (``[merge]``). Default: - default Kodiak merge behavior
        :param update: (experimental) Branch update settings (``[update]``). Default: - default Kodiak update behavior
        :param version: (experimental) Kodiak configuration format version. Default: 1

        :see: https://kodiakhq.com/docs/config-reference
        :stability: experimental
        '''
        if isinstance(approve, dict):
            approve = KodiakApproveOptions(**approve)
        if isinstance(merge, dict):
            merge = KodiakMergeOptions(**merge)
        if isinstance(update, dict):
            update = KodiakUpdateOptions(**update)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8c3f8494d6e4102e99560bcc6da888269a4807c102745887604b904cb6f9585)
            check_type(argname="argument approve", value=approve, expected_type=type_hints["approve"])
            check_type(argname="argument disable_bot_label", value=disable_bot_label, expected_type=type_hints["disable_bot_label"])
            check_type(argname="argument merge", value=merge, expected_type=type_hints["merge"])
            check_type(argname="argument update", value=update, expected_type=type_hints["update"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if approve is not None:
            self._values["approve"] = approve
        if disable_bot_label is not None:
            self._values["disable_bot_label"] = disable_bot_label
        if merge is not None:
            self._values["merge"] = merge
        if update is not None:
            self._values["update"] = update
        if version is not None:
            self._values["version"] = version

    @builtins.property
    def approve(self) -> typing.Optional["KodiakApproveOptions"]:
        '''(experimental) Auto-approval settings (``[approve]``).

        :default: - no auto-approval rules configured

        :stability: experimental
        '''
        result = self._values.get("approve")
        return typing.cast(typing.Optional["KodiakApproveOptions"], result)

    @builtins.property
    def disable_bot_label(self) -> typing.Optional[builtins.str]:
        '''(experimental) Label that disables Kodiak on a pull request.

        :default: "kodiak:disabled"

        :stability: experimental
        '''
        result = self._values.get("disable_bot_label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def merge(self) -> typing.Optional["KodiakMergeOptions"]:
        '''(experimental) Merge settings (``[merge]``).

        :default: - default Kodiak merge behavior

        :stability: experimental
        '''
        result = self._values.get("merge")
        return typing.cast(typing.Optional["KodiakMergeOptions"], result)

    @builtins.property
    def update(self) -> typing.Optional["KodiakUpdateOptions"]:
        '''(experimental) Branch update settings (``[update]``).

        :default: - default Kodiak update behavior

        :stability: experimental
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional["KodiakUpdateOptions"], result)

    @builtins.property
    def version(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Kodiak configuration format version.

        :default: 1

        :stability: experimental
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "KodiakOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.KodiakUpdateOptions",
    jsii_struct_bases=[],
    name_mapping={
        "always": "always",
        "autoupdate_label": "autoupdateLabel",
        "ignored_usernames": "ignoredUsernames",
        "require_automerge_label": "requireAutomergeLabel",
    },
)
class KodiakUpdateOptions:
    def __init__(
        self,
        *,
        always: typing.Optional[builtins.bool] = None,
        autoupdate_label: typing.Optional[builtins.str] = None,
        ignored_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
        require_automerge_label: typing.Optional[builtins.bool] = None,
    ) -> None:
        '''(experimental) Options for Kodiak ``[update]``.

        :param always: (experimental) Automatically update out-of-date pull requests rather than waiting until queued for merge. Default: false
        :param autoupdate_label: (experimental) Only update pull requests carrying this label. Default: - no label-based auto-update (see ``update.always``)
        :param ignored_usernames: (experimental) Usernames whose pull requests should not be automatically updated. Default: - no usernames ignored
        :param require_automerge_label: (experimental) Only update pull requests that have the automerge label. Only applies when ``always`` is enabled. Default: true

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__47e2262cac055d11fc244929b7256d2f235f9d3bf84aa401626156051ed297f8)
            check_type(argname="argument always", value=always, expected_type=type_hints["always"])
            check_type(argname="argument autoupdate_label", value=autoupdate_label, expected_type=type_hints["autoupdate_label"])
            check_type(argname="argument ignored_usernames", value=ignored_usernames, expected_type=type_hints["ignored_usernames"])
            check_type(argname="argument require_automerge_label", value=require_automerge_label, expected_type=type_hints["require_automerge_label"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if always is not None:
            self._values["always"] = always
        if autoupdate_label is not None:
            self._values["autoupdate_label"] = autoupdate_label
        if ignored_usernames is not None:
            self._values["ignored_usernames"] = ignored_usernames
        if require_automerge_label is not None:
            self._values["require_automerge_label"] = require_automerge_label

    @builtins.property
    def always(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Automatically update out-of-date pull requests rather than waiting until queued for merge.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("always")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def autoupdate_label(self) -> typing.Optional[builtins.str]:
        '''(experimental) Only update pull requests carrying this label.

        :default: - no label-based auto-update (see ``update.always``)

        :stability: experimental
        '''
        result = self._values.get("autoupdate_label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def ignored_usernames(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Usernames whose pull requests should not be automatically updated.

        :default: - no usernames ignored

        :stability: experimental
        '''
        result = self._values.get("ignored_usernames")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def require_automerge_label(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Only update pull requests that have the automerge label.

        Only applies when ``always`` is enabled.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("require_automerge_label")
        return typing.cast(typing.Optional[builtins.bool], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "KodiakUpdateOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.MergeMethod")
class MergeMethod(enum.Enum):
    '''(experimental) The merge method used to add the PR to the merge queue.

    Behavior can be further configured in repository settings.

    :stability: experimental
    '''

    SQUASH = "SQUASH"
    '''
    :stability: experimental
    '''
    MERGE = "MERGE"
    '''
    :stability: experimental
    '''
    REBASE = "REBASE"
    '''
    :stability: experimental
    '''


class MergeQueue(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.MergeQueue",
):
    '''(experimental) Merge pull requests using a merge queue.

    :stability: experimental
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        *,
        auto_queue: typing.Optional[builtins.bool] = None,
        auto_queue_options: typing.Optional[typing.Union["AutoQueueOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param scope: -
        :param auto_queue: (experimental) Should pull requests be queued automatically to be merged once they pass required checks. Default: true
        :param auto_queue_options: (experimental) Configure auto-queue pull requests. Default: - see AutoQueueOptions
        :param target_branches: (experimental) The branches that can be merged into using MergeQueue. Default: - all branches

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d0860f4805d4f3404f9b940157e555ab934aaea8c3deecc2681f63f23129dc7)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
        options = MergeQueueOptions(
            auto_queue=auto_queue,
            auto_queue_options=auto_queue_options,
            target_branches=target_branches,
        )

        jsii.create(self.__class__, self, [scope, options])

    @jsii.member(jsii_name="preSynthesize")
    def pre_synthesize(self) -> None:
        '''(experimental) Called before synthesis.

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "preSynthesize", []))


@jsii.data_type(
    jsii_type="projen.github.MergeQueueOptions",
    jsii_struct_bases=[],
    name_mapping={
        "auto_queue": "autoQueue",
        "auto_queue_options": "autoQueueOptions",
        "target_branches": "targetBranches",
    },
)
class MergeQueueOptions:
    def __init__(
        self,
        *,
        auto_queue: typing.Optional[builtins.bool] = None,
        auto_queue_options: typing.Optional[typing.Union["AutoQueueOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for 'MergeQueue'.

        :param auto_queue: (experimental) Should pull requests be queued automatically to be merged once they pass required checks. Default: true
        :param auto_queue_options: (experimental) Configure auto-queue pull requests. Default: - see AutoQueueOptions
        :param target_branches: (experimental) The branches that can be merged into using MergeQueue. Default: - all branches

        :stability: experimental
        '''
        if isinstance(auto_queue_options, dict):
            auto_queue_options = AutoQueueOptions(**auto_queue_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5ed41b74ffbee4fd52a12674b58bd68e113a707d7c3dec6e1ecb7f9647debbc3)
            check_type(argname="argument auto_queue", value=auto_queue, expected_type=type_hints["auto_queue"])
            check_type(argname="argument auto_queue_options", value=auto_queue_options, expected_type=type_hints["auto_queue_options"])
            check_type(argname="argument target_branches", value=target_branches, expected_type=type_hints["target_branches"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if auto_queue is not None:
            self._values["auto_queue"] = auto_queue
        if auto_queue_options is not None:
            self._values["auto_queue_options"] = auto_queue_options
        if target_branches is not None:
            self._values["target_branches"] = target_branches

    @builtins.property
    def auto_queue(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Should pull requests be queued automatically to be merged once they pass required checks.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("auto_queue")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def auto_queue_options(self) -> typing.Optional["AutoQueueOptions"]:
        '''(experimental) Configure auto-queue pull requests.

        :default: - see AutoQueueOptions

        :stability: experimental
        '''
        result = self._values.get("auto_queue_options")
        return typing.cast(typing.Optional["AutoQueueOptions"], result)

    @builtins.property
    def target_branches(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The branches that can be merged into using MergeQueue.

        :default: - all branches

        :stability: experimental
        '''
        result = self._values.get("target_branches")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MergeQueueOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Mergify(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.Mergify",
):
    '''
    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        queues: typing.Optional[typing.Sequence[typing.Union["MergifyQueue", typing.Dict[builtins.str, typing.Any]]]] = None,
        rules: typing.Optional[typing.Sequence[typing.Union["MergifyRule", typing.Dict[builtins.str, typing.Any]]]] = None,
    ) -> None:
        '''
        :param github: -
        :param queues: (experimental) The available merge queues.
        :param rules: (experimental) Pull request automation rules.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__98cefc8f23feb67fa3f26fe0afa2490919ec4c7078182e46e92ccd4220389a8c)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = MergifyOptions(queues=queues, rules=rules)

        jsii.create(self.__class__, self, [github, options])

    @jsii.member(jsii_name="addQueue")
    def add_queue(
        self,
        *,
        name: builtins.str,
        commit_message_format: typing.Optional[typing.Union["MergifyCommitMessageFormat", typing.Dict[builtins.str, typing.Any]]] = None,
        commit_message_template: typing.Optional[builtins.str] = None,
        merge_conditions: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]]] = None,
        merge_method: typing.Optional[builtins.str] = None,
        queue_conditions: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]]] = None,
        update_method: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param name: (experimental) The name of the queue.
        :param commit_message_format: (experimental) When merging with the merge or squash method, configure the title, body, and trailers of the resulting commit.
        :param commit_message_template: (deprecated) Template to use as the commit message when using the merge or squash merge method.
        :param merge_conditions: (experimental) The list of conditions to match to get the queued pull request merged. This automatically includes the queueConditions. In case of speculative merge pull request, the merge conditions are evaluated against the temporary pull request instead of the original one.
        :param merge_method: (experimental) Merge method to use. Possible values are ``merge``, ``squash``, ``rebase`` or ``fast-forward``. ``fast-forward`` is not supported on queues with ``speculative_checks`` > 1, ``batch_size`` > 1, or with ``allow_inplace_checks`` set to false. Default: "merge"
        :param queue_conditions: (experimental) The list of conditions that needs to match to queue the pull request.
        :param update_method: (experimental) Method to use to update the pull request with its base branch when the speculative check is done in-place. Possible values: - ``merge`` to merge the base branch into the pull request. - ``rebase`` to rebase the pull request against its base branch. Note that the ``rebase`` method has some drawbacks, see Mergify docs for details. Default: - ``merge`` for all merge methods except ``fast-forward`` where ``rebase`` is used

        :stability: experimental
        '''
        queue = MergifyQueue(
            name=name,
            commit_message_format=commit_message_format,
            commit_message_template=commit_message_template,
            merge_conditions=merge_conditions,
            merge_method=merge_method,
            queue_conditions=queue_conditions,
            update_method=update_method,
        )

        return typing.cast(None, jsii.invoke(self, "addQueue", [queue]))

    @jsii.member(jsii_name="addRule")
    def add_rule(
        self,
        *,
        actions: typing.Mapping[builtins.str, typing.Any],
        conditions: typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]],
        name: builtins.str,
    ) -> None:
        '''
        :param actions: (experimental) A dictionary made of Actions that will be executed on the matching pull requests.
        :param conditions: (experimental) A list of Conditions string that must match against the pull request for the rule to be applied.
        :param name: (experimental) The name of the rule. This is not used by the engine directly, but is used when reporting information about a rule.

        :stability: experimental
        '''
        rule = MergifyRule(actions=actions, conditions=conditions, name=name)

        return typing.cast(None, jsii.invoke(self, "addRule", [rule]))


@jsii.data_type(
    jsii_type="projen.github.MergifyCommitMessageFormat",
    jsii_struct_bases=[],
    name_mapping={"body": "body", "title": "title", "trailers": "trailers"},
)
class MergifyCommitMessageFormat:
    def __init__(
        self,
        *,
        body: typing.Optional[builtins.str] = None,
        title: typing.Optional[builtins.str] = None,
        trailers: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Declarative configuration for Mergify ``commit_message_format``.

        :param body: (experimental) Commit body format. - ``inherit``: use the GitHub repository default merge commit body format - ``pr-body``: use the pull request body - ``empty``: set the commit body to be empty
        :param title: (experimental) Commit title format. - ``inherit``: use the GitHub repository default merge commit title format - ``pr-title``: use the pull request title (with the PR number appended)
        :param trailers: (experimental) Optional list of trailers to append to the commit message.

        :see: https://docs.mergify.com/workflow/actions/merge/#customizing-the-commit-message
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eaf974c9c38a82c453776b75290a6fc12b4b52de3d470c8f3be0c61bbcd29942)
            check_type(argname="argument body", value=body, expected_type=type_hints["body"])
            check_type(argname="argument title", value=title, expected_type=type_hints["title"])
            check_type(argname="argument trailers", value=trailers, expected_type=type_hints["trailers"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if body is not None:
            self._values["body"] = body
        if title is not None:
            self._values["title"] = title
        if trailers is not None:
            self._values["trailers"] = trailers

    @builtins.property
    def body(self) -> typing.Optional[builtins.str]:
        '''(experimental) Commit body format.

        - ``inherit``: use the GitHub repository default merge commit body format
        - ``pr-body``: use the pull request body
        - ``empty``: set the commit body to be empty

        :stability: experimental
        '''
        result = self._values.get("body")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def title(self) -> typing.Optional[builtins.str]:
        '''(experimental) Commit title format.

        - ``inherit``: use the GitHub repository default merge commit title format
        - ``pr-title``: use the pull request title (with the PR number appended)

        :stability: experimental
        '''
        result = self._values.get("title")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def trailers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Optional list of trailers to append to the commit message.

        :stability: experimental
        '''
        result = self._values.get("trailers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MergifyCommitMessageFormat(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.MergifyConditionalOperator",
    jsii_struct_bases=[],
    name_mapping={"and_": "and", "or_": "or"},
)
class MergifyConditionalOperator:
    def __init__(
        self,
        *,
        and_: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]]] = None,
        or_: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''(experimental) The Mergify conditional operators that can be used are: ``or`` and ``and``.

        Note: The number of nested conditions is limited to 3.

        :param and_: 
        :param or_: 

        :see: https://docs.mergify.io/conditions/#combining-conditions-with-operators
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c18537aa65489dcd3a6af1268daa4ec994e84f0720a3e846460acbcbf8e1474d)
            check_type(argname="argument and_", value=and_, expected_type=type_hints["and_"])
            check_type(argname="argument or_", value=or_, expected_type=type_hints["or_"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if and_ is not None:
            self._values["and_"] = and_
        if or_ is not None:
            self._values["or_"] = or_

    @builtins.property
    def and_(
        self,
    ) -> typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("and_")
        return typing.cast(typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]], result)

    @builtins.property
    def or_(
        self,
    ) -> typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("or_")
        return typing.cast(typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MergifyConditionalOperator(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.MergifyOptions",
    jsii_struct_bases=[],
    name_mapping={"queues": "queues", "rules": "rules"},
)
class MergifyOptions:
    def __init__(
        self,
        *,
        queues: typing.Optional[typing.Sequence[typing.Union["MergifyQueue", typing.Dict[builtins.str, typing.Any]]]] = None,
        rules: typing.Optional[typing.Sequence[typing.Union["MergifyRule", typing.Dict[builtins.str, typing.Any]]]] = None,
    ) -> None:
        '''(experimental) Configure Mergify.

        This currently only offers a subset of options available.

        :param queues: (experimental) The available merge queues.
        :param rules: (experimental) Pull request automation rules.

        :see: https://docs.mergify.com/configuration/file-format/
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__527734fcd5357c536553ff5f47fe5062b93958305a451f587c870879e4f2c441)
            check_type(argname="argument queues", value=queues, expected_type=type_hints["queues"])
            check_type(argname="argument rules", value=rules, expected_type=type_hints["rules"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if queues is not None:
            self._values["queues"] = queues
        if rules is not None:
            self._values["rules"] = rules

    @builtins.property
    def queues(self) -> typing.Optional[typing.List["MergifyQueue"]]:
        '''(experimental) The available merge queues.

        :stability: experimental
        '''
        result = self._values.get("queues")
        return typing.cast(typing.Optional[typing.List["MergifyQueue"]], result)

    @builtins.property
    def rules(self) -> typing.Optional[typing.List["MergifyRule"]]:
        '''(experimental) Pull request automation rules.

        :stability: experimental
        '''
        result = self._values.get("rules")
        return typing.cast(typing.Optional[typing.List["MergifyRule"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MergifyOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.MergifyQueue",
    jsii_struct_bases=[],
    name_mapping={
        "name": "name",
        "commit_message_format": "commitMessageFormat",
        "commit_message_template": "commitMessageTemplate",
        "merge_conditions": "mergeConditions",
        "merge_method": "mergeMethod",
        "queue_conditions": "queueConditions",
        "update_method": "updateMethod",
    },
)
class MergifyQueue:
    def __init__(
        self,
        *,
        name: builtins.str,
        commit_message_format: typing.Optional[typing.Union["MergifyCommitMessageFormat", typing.Dict[builtins.str, typing.Any]]] = None,
        commit_message_template: typing.Optional[builtins.str] = None,
        merge_conditions: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]]] = None,
        merge_method: typing.Optional[builtins.str] = None,
        queue_conditions: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]]] = None,
        update_method: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param name: (experimental) The name of the queue.
        :param commit_message_format: (experimental) When merging with the merge or squash method, configure the title, body, and trailers of the resulting commit.
        :param commit_message_template: (deprecated) Template to use as the commit message when using the merge or squash merge method.
        :param merge_conditions: (experimental) The list of conditions to match to get the queued pull request merged. This automatically includes the queueConditions. In case of speculative merge pull request, the merge conditions are evaluated against the temporary pull request instead of the original one.
        :param merge_method: (experimental) Merge method to use. Possible values are ``merge``, ``squash``, ``rebase`` or ``fast-forward``. ``fast-forward`` is not supported on queues with ``speculative_checks`` > 1, ``batch_size`` > 1, or with ``allow_inplace_checks`` set to false. Default: "merge"
        :param queue_conditions: (experimental) The list of conditions that needs to match to queue the pull request.
        :param update_method: (experimental) Method to use to update the pull request with its base branch when the speculative check is done in-place. Possible values: - ``merge`` to merge the base branch into the pull request. - ``rebase`` to rebase the pull request against its base branch. Note that the ``rebase`` method has some drawbacks, see Mergify docs for details. Default: - ``merge`` for all merge methods except ``fast-forward`` where ``rebase`` is used

        :stability: experimental
        '''
        if isinstance(commit_message_format, dict):
            commit_message_format = MergifyCommitMessageFormat(**commit_message_format)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0471efd0a49bc64e556512e765a1df23d4a975f26cb6de765579b4173907f467)
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument commit_message_format", value=commit_message_format, expected_type=type_hints["commit_message_format"])
            check_type(argname="argument commit_message_template", value=commit_message_template, expected_type=type_hints["commit_message_template"])
            check_type(argname="argument merge_conditions", value=merge_conditions, expected_type=type_hints["merge_conditions"])
            check_type(argname="argument merge_method", value=merge_method, expected_type=type_hints["merge_method"])
            check_type(argname="argument queue_conditions", value=queue_conditions, expected_type=type_hints["queue_conditions"])
            check_type(argname="argument update_method", value=update_method, expected_type=type_hints["update_method"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
        }
        if commit_message_format is not None:
            self._values["commit_message_format"] = commit_message_format
        if commit_message_template is not None:
            self._values["commit_message_template"] = commit_message_template
        if merge_conditions is not None:
            self._values["merge_conditions"] = merge_conditions
        if merge_method is not None:
            self._values["merge_method"] = merge_method
        if queue_conditions is not None:
            self._values["queue_conditions"] = queue_conditions
        if update_method is not None:
            self._values["update_method"] = update_method

    @builtins.property
    def name(self) -> builtins.str:
        '''(experimental) The name of the queue.

        :stability: experimental
        '''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def commit_message_format(self) -> typing.Optional["MergifyCommitMessageFormat"]:
        '''(experimental) When merging with the merge or squash method, configure the title, body, and trailers of the resulting commit.

        :see: https://docs.mergify.com/workflow/actions/merge/#customizing-the-commit-message
        :stability: experimental
        '''
        result = self._values.get("commit_message_format")
        return typing.cast(typing.Optional["MergifyCommitMessageFormat"], result)

    @builtins.property
    def commit_message_template(self) -> typing.Optional[builtins.str]:
        '''(deprecated) Template to use as the commit message when using the merge or squash merge method.

        :deprecated: Use ``commitMessageFormat`` instead.

        :stability: deprecated
        '''
        result = self._values.get("commit_message_template")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def merge_conditions(
        self,
    ) -> typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]]:
        '''(experimental) The list of conditions to match to get the queued pull request merged.

        This automatically includes the queueConditions.
        In case of speculative merge pull request, the merge conditions are evaluated against the temporary pull request instead of the original one.

        :see: https://docs.mergify.com/conditions/#conditions
        :stability: experimental
        '''
        result = self._values.get("merge_conditions")
        return typing.cast(typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]], result)

    @builtins.property
    def merge_method(self) -> typing.Optional[builtins.str]:
        '''(experimental) Merge method to use.

        Possible values are ``merge``, ``squash``, ``rebase`` or ``fast-forward``.
        ``fast-forward`` is not supported on queues with ``speculative_checks`` > 1, ``batch_size`` > 1, or with ``allow_inplace_checks`` set to false.

        :default: "merge"

        :stability: experimental
        '''
        result = self._values.get("merge_method")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def queue_conditions(
        self,
    ) -> typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]]:
        '''(experimental) The list of conditions that needs to match to queue the pull request.

        :see: https://docs.mergify.com/conditions/#conditions
        :stability: experimental
        '''
        result = self._values.get("queue_conditions")
        return typing.cast(typing.Optional[typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]], result)

    @builtins.property
    def update_method(self) -> typing.Optional[builtins.str]:
        '''(experimental) Method to use to update the pull request with its base branch when the speculative check is done in-place.

        Possible values:

        - ``merge`` to merge the base branch into the pull request.
        - ``rebase`` to rebase the pull request against its base branch.

        Note that the ``rebase`` method has some drawbacks, see Mergify docs for details.

        :default: - ``merge`` for all merge methods except ``fast-forward`` where ``rebase`` is used

        :see: https://docs.mergify.com/actions/queue/#queue-rules
        :stability: experimental
        '''
        result = self._values.get("update_method")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MergifyQueue(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.MergifyRule",
    jsii_struct_bases=[],
    name_mapping={"actions": "actions", "conditions": "conditions", "name": "name"},
)
class MergifyRule:
    def __init__(
        self,
        *,
        actions: typing.Mapping[builtins.str, typing.Any],
        conditions: typing.Sequence[typing.Union[builtins.str, typing.Union["MergifyConditionalOperator", typing.Dict[builtins.str, typing.Any]]]],
        name: builtins.str,
    ) -> None:
        '''
        :param actions: (experimental) A dictionary made of Actions that will be executed on the matching pull requests.
        :param conditions: (experimental) A list of Conditions string that must match against the pull request for the rule to be applied.
        :param name: (experimental) The name of the rule. This is not used by the engine directly, but is used when reporting information about a rule.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__95405391335691b357d88cc73d37d1ee20fceae6cf671811812f639729b5accd)
            check_type(argname="argument actions", value=actions, expected_type=type_hints["actions"])
            check_type(argname="argument conditions", value=conditions, expected_type=type_hints["conditions"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "actions": actions,
            "conditions": conditions,
            "name": name,
        }

    @builtins.property
    def actions(self) -> typing.Mapping[builtins.str, typing.Any]:
        '''(experimental) A dictionary made of Actions that will be executed on the matching pull requests.

        :see: https://docs.mergify.io/actions/#actions
        :stability: experimental
        '''
        result = self._values.get("actions")
        assert result is not None, "Required property 'actions' is missing"
        return typing.cast(typing.Mapping[builtins.str, typing.Any], result)

    @builtins.property
    def conditions(
        self,
    ) -> typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]]:
        '''(experimental) A list of Conditions string that must match against the pull request for the rule to be applied.

        :see: https://docs.mergify.io/conditions/#conditions
        :stability: experimental
        '''
        result = self._values.get("conditions")
        assert result is not None, "Required property 'conditions' is missing"
        return typing.cast(typing.List[typing.Union[builtins.str, "MergifyConditionalOperator"]], result)

    @builtins.property
    def name(self) -> builtins.str:
        '''(experimental) The name of the rule.

        This is not used by the engine directly,
        but is used when reporting information about a rule.

        :stability: experimental
        '''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MergifyRule(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PullRequestBackport(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.PullRequestBackport",
):
    '''
    :stability: experimental
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        *,
        auto_approve_backport: typing.Optional[builtins.bool] = None,
        backport_branch_name_prefix: typing.Optional[builtins.str] = None,
        backport_pr_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        branches: typing.Optional[typing.Sequence[builtins.str]] = None,
        create_with_conflicts: typing.Optional[builtins.bool] = None,
        label_prefix: typing.Optional[builtins.str] = None,
        workflow_name: typing.Optional[builtins.str] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param scope: -
        :param auto_approve_backport: (experimental) Automatically approve backport PRs if the 'auto approve' workflow is available. Default: true
        :param backport_branch_name_prefix: (experimental) The prefix used to name backport branches. Make sure to include a separator at the end like ``/`` or ``_``. Default: "backport/"
        :param backport_pr_labels: (experimental) The labels added to the created backport PR. Default: ["backport"]
        :param branches: (experimental) List of branches that can be a target for backports. Default: - allow backports to all release branches
        :param create_with_conflicts: (experimental) Should this created Backport PRs with conflicts. Conflicts will have to be resolved manually, but a PR is always created. Set to ``false`` to prevent the backport PR from being created if there are conflicts. Default: true
        :param label_prefix: (experimental) The prefix used to detect PRs that should be backported. Default: "backport-to-"
        :param workflow_name: (experimental) The name of the workflow. Default: "backport"
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a321227b5ffc19f1220367db19ad9a6c84aec3e2bf74ba19db5a89f3ee8c9ce4)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
        options = PullRequestBackportOptions(
            auto_approve_backport=auto_approve_backport,
            backport_branch_name_prefix=backport_branch_name_prefix,
            backport_pr_labels=backport_pr_labels,
            branches=branches,
            create_with_conflicts=create_with_conflicts,
            label_prefix=label_prefix,
            workflow_name=workflow_name,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [scope, options])

    @builtins.property
    @jsii.member(jsii_name="file")
    def file(self) -> "_projen_04054675.JsonFile":
        '''
        :stability: experimental
        '''
        return typing.cast("_projen_04054675.JsonFile", jsii.get(self, "file"))

    @builtins.property
    @jsii.member(jsii_name="workflow")
    def workflow(self) -> "GithubWorkflow":
        '''
        :stability: experimental
        '''
        return typing.cast("GithubWorkflow", jsii.get(self, "workflow"))


@jsii.data_type(
    jsii_type="projen.github.PullRequestBackportOptions",
    jsii_struct_bases=[_projen_04054675.RunsOnOptions],
    name_mapping={
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "auto_approve_backport": "autoApproveBackport",
        "backport_branch_name_prefix": "backportBranchNamePrefix",
        "backport_pr_labels": "backportPRLabels",
        "branches": "branches",
        "create_with_conflicts": "createWithConflicts",
        "label_prefix": "labelPrefix",
        "workflow_name": "workflowName",
    },
)
class PullRequestBackportOptions(_projen_04054675.RunsOnOptions):
    def __init__(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_approve_backport: typing.Optional[builtins.bool] = None,
        backport_branch_name_prefix: typing.Optional[builtins.str] = None,
        backport_pr_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        branches: typing.Optional[typing.Sequence[builtins.str]] = None,
        create_with_conflicts: typing.Optional[builtins.bool] = None,
        label_prefix: typing.Optional[builtins.str] = None,
        workflow_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param auto_approve_backport: (experimental) Automatically approve backport PRs if the 'auto approve' workflow is available. Default: true
        :param backport_branch_name_prefix: (experimental) The prefix used to name backport branches. Make sure to include a separator at the end like ``/`` or ``_``. Default: "backport/"
        :param backport_pr_labels: (experimental) The labels added to the created backport PR. Default: ["backport"]
        :param branches: (experimental) List of branches that can be a target for backports. Default: - allow backports to all release branches
        :param create_with_conflicts: (experimental) Should this created Backport PRs with conflicts. Conflicts will have to be resolved manually, but a PR is always created. Set to ``false`` to prevent the backport PR from being created if there are conflicts. Default: true
        :param label_prefix: (experimental) The prefix used to detect PRs that should be backported. Default: "backport-to-"
        :param workflow_name: (experimental) The name of the workflow. Default: "backport"

        :stability: experimental
        '''
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__066696cdba0d516ea035e9580a9e5c79c5a552ca23f78e5291d21811124a2a62)
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument auto_approve_backport", value=auto_approve_backport, expected_type=type_hints["auto_approve_backport"])
            check_type(argname="argument backport_branch_name_prefix", value=backport_branch_name_prefix, expected_type=type_hints["backport_branch_name_prefix"])
            check_type(argname="argument backport_pr_labels", value=backport_pr_labels, expected_type=type_hints["backport_pr_labels"])
            check_type(argname="argument branches", value=branches, expected_type=type_hints["branches"])
            check_type(argname="argument create_with_conflicts", value=create_with_conflicts, expected_type=type_hints["create_with_conflicts"])
            check_type(argname="argument label_prefix", value=label_prefix, expected_type=type_hints["label_prefix"])
            check_type(argname="argument workflow_name", value=workflow_name, expected_type=type_hints["workflow_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if auto_approve_backport is not None:
            self._values["auto_approve_backport"] = auto_approve_backport
        if backport_branch_name_prefix is not None:
            self._values["backport_branch_name_prefix"] = backport_branch_name_prefix
        if backport_pr_labels is not None:
            self._values["backport_pr_labels"] = backport_pr_labels
        if branches is not None:
            self._values["branches"] = branches
        if create_with_conflicts is not None:
            self._values["create_with_conflicts"] = create_with_conflicts
        if label_prefix is not None:
            self._values["label_prefix"] = label_prefix
        if workflow_name is not None:
            self._values["workflow_name"] = workflow_name

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def auto_approve_backport(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Automatically approve backport PRs if the 'auto approve' workflow is available.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("auto_approve_backport")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def backport_branch_name_prefix(self) -> typing.Optional[builtins.str]:
        '''(experimental) The prefix used to name backport branches.

        Make sure to include a separator at the end like ``/`` or ``_``.

        :default: "backport/"

        :stability: experimental
        '''
        result = self._values.get("backport_branch_name_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def backport_pr_labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The labels added to the created backport PR.

        :default: ["backport"]

        :stability: experimental
        '''
        result = self._values.get("backport_pr_labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def branches(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of branches that can be a target for backports.

        :default: - allow backports to all release branches

        :stability: experimental
        '''
        result = self._values.get("branches")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def create_with_conflicts(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Should this created Backport PRs with conflicts.

        Conflicts will have to be resolved manually, but a PR is always created.
        Set to ``false`` to prevent the backport PR from being created if there are conflicts.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("create_with_conflicts")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def label_prefix(self) -> typing.Optional[builtins.str]:
        '''(experimental) The prefix used to detect PRs that should be backported.

        :default: "backport-to-"

        :stability: experimental
        '''
        result = self._values.get("label_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def workflow_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the workflow.

        :default: "backport"

        :stability: experimental
        '''
        result = self._values.get("workflow_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestBackportOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.PullRequestFromPatchOptions",
    jsii_struct_bases=[CreatePullRequestOptions],
    name_mapping={
        "pull_request_description": "pullRequestDescription",
        "pull_request_title": "pullRequestTitle",
        "workflow_name": "workflowName",
        "add_paths": "addPaths",
        "assignees": "assignees",
        "base_branch": "baseBranch",
        "branch_name": "branchName",
        "credentials": "credentials",
        "delete_branch": "deleteBranch",
        "git_identity": "gitIdentity",
        "labels": "labels",
        "signoff": "signoff",
        "step_id": "stepId",
        "step_name": "stepName",
        "patch": "patch",
        "job_name": "jobName",
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
    },
)
class PullRequestFromPatchOptions(CreatePullRequestOptions):
    def __init__(
        self,
        *,
        pull_request_description: builtins.str,
        pull_request_title: builtins.str,
        workflow_name: builtins.str,
        add_paths: typing.Optional[typing.Sequence[builtins.str]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        base_branch: typing.Optional[builtins.str] = None,
        branch_name: typing.Optional[builtins.str] = None,
        credentials: typing.Optional["GithubCredentials"] = None,
        delete_branch: typing.Optional[builtins.bool] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        signoff: typing.Optional[builtins.bool] = None,
        step_id: typing.Optional[builtins.str] = None,
        step_name: typing.Optional[builtins.str] = None,
        patch: typing.Union["PullRequestPatchSource", typing.Dict[builtins.str, typing.Any]],
        job_name: typing.Optional[builtins.str] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param pull_request_description: (experimental) Description added to the pull request. Providence information are automatically added.
        :param pull_request_title: (experimental) The full title used to create the pull request. If PR titles are validated in this repo, the title should comply with the respective rules.
        :param workflow_name: (experimental) The name of the workflow that will create the PR.
        :param add_paths: (experimental) Paths to add to the commit, mapping to the action's ``add-paths`` input. Default: - all paths
        :param assignees: (experimental) Assignees to add on the PR. Default: - no assignees
        :param base_branch: (experimental) Sets the pull request base branch. Default: - The branch checked out in the workflow.
        :param branch_name: (experimental) The pull request branch name. Default: ``github-actions/${options.workflowName}``
        :param credentials: (experimental) The job credentials used to create the pull request. Provided credentials must have permissions to create a pull request on the repository.
        :param delete_branch: (experimental) Whether to delete the pull request branch when the pull request is closed, mapping to the action's ``delete-branch`` input. Default: false
        :param git_identity: (experimental) The git identity used to create the commit. Default: - default GitHub Actions user
        :param labels: (experimental) Labels to apply on the PR. Default: - no labels.
        :param signoff: (experimental) Add Signed-off-by line by the committer at the end of the commit log message. Default: true
        :param step_id: (experimental) The step ID which produces the output which indicates if a patch was created. Default: "create_pr"
        :param step_name: (experimental) The name of the step displayed on GitHub. Default: "Create Pull Request"
        :param patch: (experimental) Information about the patch that is used to create the pull request.
        :param job_name: (experimental) The name of the job displayed on GitHub. Default: "Create Pull Request"
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if isinstance(git_identity, dict):
            git_identity = GitIdentity(**git_identity)
        if isinstance(patch, dict):
            patch = PullRequestPatchSource(**patch)
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c1e5279fc8c18480c3113cc60b389aa13938b2052436bbdcb3069cfe669fa47)
            check_type(argname="argument pull_request_description", value=pull_request_description, expected_type=type_hints["pull_request_description"])
            check_type(argname="argument pull_request_title", value=pull_request_title, expected_type=type_hints["pull_request_title"])
            check_type(argname="argument workflow_name", value=workflow_name, expected_type=type_hints["workflow_name"])
            check_type(argname="argument add_paths", value=add_paths, expected_type=type_hints["add_paths"])
            check_type(argname="argument assignees", value=assignees, expected_type=type_hints["assignees"])
            check_type(argname="argument base_branch", value=base_branch, expected_type=type_hints["base_branch"])
            check_type(argname="argument branch_name", value=branch_name, expected_type=type_hints["branch_name"])
            check_type(argname="argument credentials", value=credentials, expected_type=type_hints["credentials"])
            check_type(argname="argument delete_branch", value=delete_branch, expected_type=type_hints["delete_branch"])
            check_type(argname="argument git_identity", value=git_identity, expected_type=type_hints["git_identity"])
            check_type(argname="argument labels", value=labels, expected_type=type_hints["labels"])
            check_type(argname="argument signoff", value=signoff, expected_type=type_hints["signoff"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
            check_type(argname="argument step_name", value=step_name, expected_type=type_hints["step_name"])
            check_type(argname="argument patch", value=patch, expected_type=type_hints["patch"])
            check_type(argname="argument job_name", value=job_name, expected_type=type_hints["job_name"])
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "pull_request_description": pull_request_description,
            "pull_request_title": pull_request_title,
            "workflow_name": workflow_name,
            "patch": patch,
        }
        if add_paths is not None:
            self._values["add_paths"] = add_paths
        if assignees is not None:
            self._values["assignees"] = assignees
        if base_branch is not None:
            self._values["base_branch"] = base_branch
        if branch_name is not None:
            self._values["branch_name"] = branch_name
        if credentials is not None:
            self._values["credentials"] = credentials
        if delete_branch is not None:
            self._values["delete_branch"] = delete_branch
        if git_identity is not None:
            self._values["git_identity"] = git_identity
        if labels is not None:
            self._values["labels"] = labels
        if signoff is not None:
            self._values["signoff"] = signoff
        if step_id is not None:
            self._values["step_id"] = step_id
        if step_name is not None:
            self._values["step_name"] = step_name
        if job_name is not None:
            self._values["job_name"] = job_name
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group

    @builtins.property
    def pull_request_description(self) -> builtins.str:
        '''(experimental) Description added to the pull request.

        Providence information are automatically added.

        :stability: experimental
        '''
        result = self._values.get("pull_request_description")
        assert result is not None, "Required property 'pull_request_description' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def pull_request_title(self) -> builtins.str:
        '''(experimental) The full title used to create the pull request.

        If PR titles are validated in this repo, the title should comply with the respective rules.

        :stability: experimental
        '''
        result = self._values.get("pull_request_title")
        assert result is not None, "Required property 'pull_request_title' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def workflow_name(self) -> builtins.str:
        '''(experimental) The name of the workflow that will create the PR.

        :stability: experimental
        '''
        result = self._values.get("workflow_name")
        assert result is not None, "Required property 'workflow_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def add_paths(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Paths to add to the commit, mapping to the action's ``add-paths`` input.

        :default: - all paths

        :stability: experimental
        '''
        result = self._values.get("add_paths")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def assignees(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Assignees to add on the PR.

        :default: - no assignees

        :stability: experimental
        '''
        result = self._values.get("assignees")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def base_branch(self) -> typing.Optional[builtins.str]:
        '''(experimental) Sets the pull request base branch.

        :default: - The branch checked out in the workflow.

        :stability: experimental
        '''
        result = self._values.get("base_branch")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def branch_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The pull request branch name.

        :default: ``github-actions/${options.workflowName}``

        :stability: experimental
        '''
        result = self._values.get("branch_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def credentials(self) -> typing.Optional["GithubCredentials"]:
        '''(experimental) The job credentials used to create the pull request.

        Provided credentials must have permissions to create a pull request on the repository.

        :stability: experimental
        '''
        result = self._values.get("credentials")
        return typing.cast(typing.Optional["GithubCredentials"], result)

    @builtins.property
    def delete_branch(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether to delete the pull request branch when the pull request is closed, mapping to the action's ``delete-branch`` input.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("delete_branch")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def git_identity(self) -> typing.Optional["GitIdentity"]:
        '''(experimental) The git identity used to create the commit.

        :default: - default GitHub Actions user

        :stability: experimental
        '''
        result = self._values.get("git_identity")
        return typing.cast(typing.Optional["GitIdentity"], result)

    @builtins.property
    def labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Labels to apply on the PR.

        :default: - no labels.

        :stability: experimental
        '''
        result = self._values.get("labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def signoff(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add Signed-off-by line by the committer at the end of the commit log message.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("signoff")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def step_id(self) -> typing.Optional[builtins.str]:
        '''(experimental) The step ID which produces the output which indicates if a patch was created.

        :default: "create_pr"

        :stability: experimental
        '''
        result = self._values.get("step_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def step_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the step displayed on GitHub.

        :default: "Create Pull Request"

        :stability: experimental
        '''
        result = self._values.get("step_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def patch(self) -> "PullRequestPatchSource":
        '''(experimental) Information about the patch that is used to create the pull request.

        :stability: experimental
        '''
        result = self._values.get("patch")
        assert result is not None, "Required property 'patch' is missing"
        return typing.cast("PullRequestPatchSource", result)

    @builtins.property
    def job_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the job displayed on GitHub.

        :default: "Create Pull Request"

        :stability: experimental
        '''
        result = self._values.get("job_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestFromPatchOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PullRequestLint(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.PullRequestLint",
):
    '''(experimental) Configure validations to run on GitHub pull requests.

    Only generates a file if at least one check is configured.

    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        consolidated_status_check: typing.Optional[builtins.bool] = None,
        contributor_statement: typing.Optional[builtins.str] = None,
        contributor_statement_options: typing.Optional[typing.Union["ContributorStatementOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        semantic_title: typing.Optional[builtins.bool] = None,
        semantic_title_options: typing.Optional[typing.Union["SemanticTitleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        trigger: typing.Optional["PullRequestLintTrigger"] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param github: -
        :param consolidated_status_check: (experimental) Add a job that combines the results of all checks into a single status check. Use this job as the required status check, so it does not need updating when checks are added or removed. Default: true
        :param contributor_statement: (experimental) Require a contributor statement to be included in the PR description. For example confirming that the contribution has been made by the contributor and complies with the project's license. Appends the statement to the end of the Pull Request template. Default: - no contributor statement is required
        :param contributor_statement_options: (experimental) Options for requiring a contributor statement on Pull Requests. Default: - none
        :param semantic_title: (experimental) Validate that pull request titles follow Conventional Commits. Default: true
        :param semantic_title_options: (experimental) Options for validating the conventional commit title linter. Default: - title must start with "feat", "fix", or "chore"
        :param trigger: (experimental) The pull request event that triggers the workflow. Default: PullRequestLintTrigger.PULL_REQUEST_TARGET
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2e947e718bf3d7bd85f25ecd7154aeef36d789ef76012c5d50b8c1a265be7750)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = PullRequestLintOptions(
            consolidated_status_check=consolidated_status_check,
            contributor_statement=contributor_statement,
            contributor_statement_options=contributor_statement_options,
            semantic_title=semantic_title,
            semantic_title_options=semantic_title_options,
            trigger=trigger,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [github, options])

    @jsii.member(jsii_name="addCheck")
    def add_check(
        self,
        id: builtins.str,
        *,
        steps: typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]],
        container: typing.Optional[typing.Union["_workflows_2b7f1587.ContainerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        defaults: typing.Optional[typing.Union["_workflows_2b7f1587.JobDefaults", typing.Dict[builtins.str, typing.Any]]] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        environment: typing.Any = None,
        outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.JobStepOutput", typing.Dict[builtins.str, typing.Any]]]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        services: typing.Optional[typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.ContainerOptions", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        tools: typing.Optional[typing.Union["_workflows_2b7f1587.Tools", typing.Dict[builtins.str, typing.Any]]] = None,
        permissions: typing.Union["_workflows_2b7f1587.JobPermissions", typing.Dict[builtins.str, typing.Any]],
        concurrency: typing.Any = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        needs: typing.Optional[typing.Sequence[builtins.str]] = None,
        strategy: typing.Optional[typing.Union["_workflows_2b7f1587.JobStrategy", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Adds a job to the pull request lint workflow that is part of the consolidated status check.

        The job also runs for merge groups. Skip it there with a job condition, a skipped job counts as passing.

        :param id: The job ID, unique within the workflow.
        :param steps: (experimental) A job contains a sequence of tasks called steps. Steps can run commands, run setup tasks, or run an action in your repository, a public repository, or an action published in a Docker registry. Not all steps run actions, but all actions run as a step. Each step runs in its own process in the runner environment and has access to the workspace and filesystem. Because steps run in their own process, changes to environment variables are not preserved between steps. GitHub provides built-in steps to set up and complete a job.
        :param container: (experimental) A container to run any steps in a job that don't already specify a container. If you have steps that use both script and container actions, the container actions will run as sibling containers on the same network with the same volume mounts.
        :param continue_on_error: (experimental) Prevents a workflow run from failing when a job fails. Set to true to allow a workflow run to pass when this job fails.
        :param defaults: (experimental) A map of default settings that will apply to all steps in the job. You can also set default settings for the entire workflow.
        :param env: (experimental) A map of environment variables that are available to all steps in the job. You can also set environment variables for the entire workflow or an individual step.
        :param environment: (experimental) The environment that the job references. All environment protection rules must pass before a job referencing the environment is sent to a runner.
        :param outputs: (experimental) A map of outputs for a job. Job outputs are available to all downstream jobs that depend on this job.
        :param runs_on: (experimental) The type of machine to run the job on. The machine can be either a GitHub-hosted runner or a self-hosted runner.
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param services: (experimental) Used to host service containers for a job in a workflow. Service containers are useful for creating databases or cache services like Redis. The runner automatically creates a Docker network and manages the life cycle of the service containers.
        :param timeout_minutes: (experimental) The maximum number of minutes to let a job run before GitHub automatically cancels it. Default: 360
        :param tools: (experimental) Tools required for this job. Translates into ``actions/setup-xxx`` steps at the beginning of the job.
        :param permissions: (experimental) You can modify the default permissions granted to the GITHUB_TOKEN, adding or removing access as required, so that you only allow the minimum required access. Use ``{ contents: READ }`` if your job only needs to clone code. This is intentionally a required field since it is required in order to allow workflows to run in GitHub repositories with restricted default access.
        :param concurrency: (experimental) Concurrency ensures that only a single job or workflow using the same concurrency group will run at a time. A concurrency group can be any string or expression. The expression can use any context except for the secrets context.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) The name of the job displayed on GitHub.
        :param needs: (experimental) Identifies any jobs that must complete successfully before this job will run. It can be a string or array of strings. If a job fails, all jobs that need it are skipped unless the jobs use a conditional expression that causes the job to continue.
        :param strategy: (experimental) A strategy creates a build matrix for your jobs. You can define different variations to run each job in.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2985fe88b27bb3f01da82057112df6656e451720943e4efb0e22fe462c046de9)
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        job = _workflows_2b7f1587.Job(
            steps=steps,
            container=container,
            continue_on_error=continue_on_error,
            defaults=defaults,
            env=env,
            environment=environment,
            outputs=outputs,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
            services=services,
            timeout_minutes=timeout_minutes,
            tools=tools,
            permissions=permissions,
            concurrency=concurrency,
            if_=if_,
            name=name,
            needs=needs,
            strategy=strategy,
        )

        return typing.cast(None, jsii.invoke(self, "addCheck", [id, job]))

    @jsii.member(jsii_name="preSynthesize")
    def pre_synthesize(self) -> None:
        '''(experimental) Called before synthesis.

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "preSynthesize", []))


@jsii.data_type(
    jsii_type="projen.github.PullRequestLintOptions",
    jsii_struct_bases=[_projen_04054675.RunsOnOptions],
    name_mapping={
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "consolidated_status_check": "consolidatedStatusCheck",
        "contributor_statement": "contributorStatement",
        "contributor_statement_options": "contributorStatementOptions",
        "semantic_title": "semanticTitle",
        "semantic_title_options": "semanticTitleOptions",
        "trigger": "trigger",
    },
)
class PullRequestLintOptions(_projen_04054675.RunsOnOptions):
    def __init__(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        consolidated_status_check: typing.Optional[builtins.bool] = None,
        contributor_statement: typing.Optional[builtins.str] = None,
        contributor_statement_options: typing.Optional[typing.Union["ContributorStatementOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        semantic_title: typing.Optional[builtins.bool] = None,
        semantic_title_options: typing.Optional[typing.Union["SemanticTitleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        trigger: typing.Optional["PullRequestLintTrigger"] = None,
    ) -> None:
        '''(experimental) Options for PullRequestLint.

        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param consolidated_status_check: (experimental) Add a job that combines the results of all checks into a single status check. Use this job as the required status check, so it does not need updating when checks are added or removed. Default: true
        :param contributor_statement: (experimental) Require a contributor statement to be included in the PR description. For example confirming that the contribution has been made by the contributor and complies with the project's license. Appends the statement to the end of the Pull Request template. Default: - no contributor statement is required
        :param contributor_statement_options: (experimental) Options for requiring a contributor statement on Pull Requests. Default: - none
        :param semantic_title: (experimental) Validate that pull request titles follow Conventional Commits. Default: true
        :param semantic_title_options: (experimental) Options for validating the conventional commit title linter. Default: - title must start with "feat", "fix", or "chore"
        :param trigger: (experimental) The pull request event that triggers the workflow. Default: PullRequestLintTrigger.PULL_REQUEST_TARGET

        :stability: experimental
        '''
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if isinstance(contributor_statement_options, dict):
            contributor_statement_options = ContributorStatementOptions(**contributor_statement_options)
        if isinstance(semantic_title_options, dict):
            semantic_title_options = SemanticTitleOptions(**semantic_title_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__753ecd53f4dea89ebcc13327977e141a051588fef5185d3f14e06f44f6c47a63)
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument consolidated_status_check", value=consolidated_status_check, expected_type=type_hints["consolidated_status_check"])
            check_type(argname="argument contributor_statement", value=contributor_statement, expected_type=type_hints["contributor_statement"])
            check_type(argname="argument contributor_statement_options", value=contributor_statement_options, expected_type=type_hints["contributor_statement_options"])
            check_type(argname="argument semantic_title", value=semantic_title, expected_type=type_hints["semantic_title"])
            check_type(argname="argument semantic_title_options", value=semantic_title_options, expected_type=type_hints["semantic_title_options"])
            check_type(argname="argument trigger", value=trigger, expected_type=type_hints["trigger"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if consolidated_status_check is not None:
            self._values["consolidated_status_check"] = consolidated_status_check
        if contributor_statement is not None:
            self._values["contributor_statement"] = contributor_statement
        if contributor_statement_options is not None:
            self._values["contributor_statement_options"] = contributor_statement_options
        if semantic_title is not None:
            self._values["semantic_title"] = semantic_title
        if semantic_title_options is not None:
            self._values["semantic_title_options"] = semantic_title_options
        if trigger is not None:
            self._values["trigger"] = trigger

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def consolidated_status_check(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a job that combines the results of all checks into a single status check.

        Use this job as the required status check, so it does not need updating when checks are added or removed.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("consolidated_status_check")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def contributor_statement(self) -> typing.Optional[builtins.str]:
        '''(experimental) Require a contributor statement to be included in the PR description.

        For example confirming that the contribution has been made by the contributor and complies with the project's license.

        Appends the statement to the end of the Pull Request template.

        :default: - no contributor statement is required

        :stability: experimental
        '''
        result = self._values.get("contributor_statement")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def contributor_statement_options(
        self,
    ) -> typing.Optional["ContributorStatementOptions"]:
        '''(experimental) Options for requiring a contributor statement on Pull Requests.

        :default: - none

        :stability: experimental
        '''
        result = self._values.get("contributor_statement_options")
        return typing.cast(typing.Optional["ContributorStatementOptions"], result)

    @builtins.property
    def semantic_title(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Validate that pull request titles follow Conventional Commits.

        :default: true

        :see: https://www.conventionalcommits.org/
        :stability: experimental
        '''
        result = self._values.get("semantic_title")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def semantic_title_options(self) -> typing.Optional["SemanticTitleOptions"]:
        '''(experimental) Options for validating the conventional commit title linter.

        :default: - title must start with "feat", "fix", or "chore"

        :stability: experimental
        '''
        result = self._values.get("semantic_title_options")
        return typing.cast(typing.Optional["SemanticTitleOptions"], result)

    @builtins.property
    def trigger(self) -> typing.Optional["PullRequestLintTrigger"]:
        '''(experimental) The pull request event that triggers the workflow.

        :default: PullRequestLintTrigger.PULL_REQUEST_TARGET

        :stability: experimental
        '''
        result = self._values.get("trigger")
        return typing.cast(typing.Optional["PullRequestLintTrigger"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestLintOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.PullRequestLintTrigger")
class PullRequestLintTrigger(enum.Enum):
    '''(experimental) The pull request event that triggers the pull request lint workflow.

    :stability: experimental
    '''

    PULL_REQUEST_TARGET = "PULL_REQUEST_TARGET"
    '''(experimental) Run in the context of the base branch, with access to secrets and a read/write token.

    :stability: experimental
    '''
    PULL_REQUEST = "PULL_REQUEST"
    '''(experimental) Run in the context of the merge commit, with a read-only token for pull requests from forks.

    :stability: experimental
    '''


@jsii.data_type(
    jsii_type="projen.github.PullRequestPatchSource",
    jsii_struct_bases=[CheckoutWithPatchOptions],
    name_mapping={
        "allow_unsafe_pr_checkout": "allowUnsafePrCheckout",
        "fetch_depth": "fetchDepth",
        "lfs": "lfs",
        "path": "path",
        "ref": "ref",
        "repository": "repository",
        "submodules": "submodules",
        "token": "token",
        "patch_file": "patchFile",
        "job_id": "jobId",
        "output_name": "outputName",
    },
)
class PullRequestPatchSource(CheckoutWithPatchOptions):
    def __init__(
        self,
        *,
        allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
        fetch_depth: typing.Optional[jsii.Number] = None,
        lfs: typing.Optional[builtins.bool] = None,
        path: typing.Optional[builtins.str] = None,
        ref: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        submodules: typing.Optional["CheckoutSubmodules"] = None,
        token: typing.Optional[builtins.str] = None,
        patch_file: typing.Optional[builtins.str] = None,
        job_id: builtins.str,
        output_name: builtins.str,
    ) -> None:
        '''
        :param allow_unsafe_pr_checkout: (experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow. Only enable this if the workflow never executes the checked out code. Default: false
        :param fetch_depth: (experimental) Number of commits to fetch. 0 indicates all history for all branches and tags. Default: 1
        :param lfs: (experimental) Whether LFS is enabled for the GitHub repository. Default: false
        :param path: (experimental) Relative path under $GITHUB_WORKSPACE to place the repository. Default: - $GITHUB_WORKSPACE
        :param ref: (experimental) Branch or tag name. Default: - the default branch is implicitly used
        :param repository: (experimental) The repository (owner/repo) to use. Default: - the default repository is implicitly used
        :param submodules: (experimental) Whether to checkout Git submodules. Default: CheckoutSubmodules.DISABLED
        :param token: (experimental) A GitHub token to use when checking out the repository. If the intent is to push changes back to the branch, then you must use a PAT with ``repo`` (and possibly ``workflows``) permissions. Default: - the default GITHUB_TOKEN is implicitly used
        :param patch_file: (experimental) The name of the artifact the patch is stored as. Default: ".repo.patch"
        :param job_id: (experimental) The id of the job that created the patch file.
        :param output_name: (experimental) The name of the output that indicates if a patch has been created.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3c9a28aa8266154d9a36adad571b3695e958b931e79b9eaff4a7dc55e95dec8)
            check_type(argname="argument allow_unsafe_pr_checkout", value=allow_unsafe_pr_checkout, expected_type=type_hints["allow_unsafe_pr_checkout"])
            check_type(argname="argument fetch_depth", value=fetch_depth, expected_type=type_hints["fetch_depth"])
            check_type(argname="argument lfs", value=lfs, expected_type=type_hints["lfs"])
            check_type(argname="argument path", value=path, expected_type=type_hints["path"])
            check_type(argname="argument ref", value=ref, expected_type=type_hints["ref"])
            check_type(argname="argument repository", value=repository, expected_type=type_hints["repository"])
            check_type(argname="argument submodules", value=submodules, expected_type=type_hints["submodules"])
            check_type(argname="argument token", value=token, expected_type=type_hints["token"])
            check_type(argname="argument patch_file", value=patch_file, expected_type=type_hints["patch_file"])
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument output_name", value=output_name, expected_type=type_hints["output_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "job_id": job_id,
            "output_name": output_name,
        }
        if allow_unsafe_pr_checkout is not None:
            self._values["allow_unsafe_pr_checkout"] = allow_unsafe_pr_checkout
        if fetch_depth is not None:
            self._values["fetch_depth"] = fetch_depth
        if lfs is not None:
            self._values["lfs"] = lfs
        if path is not None:
            self._values["path"] = path
        if ref is not None:
            self._values["ref"] = ref
        if repository is not None:
            self._values["repository"] = repository
        if submodules is not None:
            self._values["submodules"] = submodules
        if token is not None:
            self._values["token"] = token
        if patch_file is not None:
            self._values["patch_file"] = patch_file

    @builtins.property
    def allow_unsafe_pr_checkout(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow.

        Only enable this if the workflow never executes the checked out code.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("allow_unsafe_pr_checkout")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def fetch_depth(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Number of commits to fetch.

        0 indicates all history for all branches and tags.

        :default: 1

        :stability: experimental
        '''
        result = self._values.get("fetch_depth")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def lfs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether LFS is enabled for the GitHub repository.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("lfs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def path(self) -> typing.Optional[builtins.str]:
        '''(experimental) Relative path under $GITHUB_WORKSPACE to place the repository.

        :default: - $GITHUB_WORKSPACE

        :stability: experimental
        '''
        result = self._values.get("path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def ref(self) -> typing.Optional[builtins.str]:
        '''(experimental) Branch or tag name.

        :default: - the default branch is implicitly used

        :stability: experimental
        '''
        result = self._values.get("ref")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repository(self) -> typing.Optional[builtins.str]:
        '''(experimental) The repository (owner/repo) to use.

        :default: - the default repository is implicitly used

        :stability: experimental
        '''
        result = self._values.get("repository")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def submodules(self) -> typing.Optional["CheckoutSubmodules"]:
        '''(experimental) Whether to checkout Git submodules.

        :default: CheckoutSubmodules.DISABLED

        :stability: experimental
        '''
        result = self._values.get("submodules")
        return typing.cast(typing.Optional["CheckoutSubmodules"], result)

    @builtins.property
    def token(self) -> typing.Optional[builtins.str]:
        '''(experimental) A GitHub token to use when checking out the repository.

        If the intent is to push changes back to the branch, then you must use a
        PAT with ``repo`` (and possibly ``workflows``) permissions.

        :default: - the default GITHUB_TOKEN is implicitly used

        :stability: experimental
        '''
        result = self._values.get("token")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def patch_file(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the artifact the patch is stored as.

        :default: ".repo.patch"

        :stability: experimental
        '''
        result = self._values.get("patch_file")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def job_id(self) -> builtins.str:
        '''(experimental) The id of the job that created the patch file.

        :stability: experimental
        '''
        result = self._values.get("job_id")
        assert result is not None, "Required property 'job_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def output_name(self) -> builtins.str:
        '''(experimental) The name of the output that indicates if a patch has been created.

        :stability: experimental
        '''
        result = self._values.get("output_name")
        assert result is not None, "Required property 'output_name' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestPatchSource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PullRequestSource(
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.PullRequestSource",
):
    '''(experimental) Describes where a pull request comes from.

    Used to select which pull requests a workflow acts on, e.g. which pull requests are auto-approved.

    :stability: experimental
    '''

    @jsii.member(jsii_name="fromBranch")
    @builtins.classmethod
    def from_branch(
        cls,
        *,
        authors: typing.Optional[typing.Sequence[builtins.str]] = None,
        branch: typing.Optional[builtins.str] = None,
        branch_prefix: typing.Optional[builtins.str] = None,
        target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> "PullRequestSource":
        '''(experimental) Pull requests from a head branch in this repository.

        Anyone who can push to the head branch controls the content of the pull request.
        Protect the matching branches with a ruleset that only allows the intended automation
        to create, update and delete them.

        :param authors: (experimental) The GitHub usernames that may author the pull request. Default: - any author
        :param branch: (experimental) The exact branch the pull request comes from. Default: - use ``branchPrefix``
        :param branch_prefix: (experimental) A prefix the branch the pull request comes from must start with. Make sure to include a separator at the end like ``/`` or ``-``. Default: - use ``branch``
        :param target_branches: (experimental) The branches the pull request may target. Default: - any target branch

        :stability: experimental
        '''
        options = PullRequestSourceBranchOptions(
            authors=authors,
            branch=branch,
            branch_prefix=branch_prefix,
            target_branches=target_branches,
        )

        return typing.cast("PullRequestSource", jsii.sinvoke(cls, "fromBranch", [options]))

    @jsii.member(jsii_name="fromUsers")
    @builtins.classmethod
    def from_users(
        cls,
        *,
        logins: typing.Sequence[builtins.str],
    ) -> "PullRequestSource":
        '''(experimental) Pull requests authored by any of the given users.

        Anyone with access to the credentials of these users can author a matching pull request.

        :param logins: (experimental) The GitHub usernames that may author the pull request.

        :stability: experimental
        '''
        options = PullRequestSourceUsersOptions(logins=logins)

        return typing.cast("PullRequestSource", jsii.sinvoke(cls, "fromUsers", [options]))


@jsii.data_type(
    jsii_type="projen.github.PullRequestSourceBranchOptions",
    jsii_struct_bases=[],
    name_mapping={
        "authors": "authors",
        "branch": "branch",
        "branch_prefix": "branchPrefix",
        "target_branches": "targetBranches",
    },
)
class PullRequestSourceBranchOptions:
    def __init__(
        self,
        *,
        authors: typing.Optional[typing.Sequence[builtins.str]] = None,
        branch: typing.Optional[builtins.str] = None,
        branch_prefix: typing.Optional[builtins.str] = None,
        target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for ``PullRequestSource.fromBranch``.

        :param authors: (experimental) The GitHub usernames that may author the pull request. Default: - any author
        :param branch: (experimental) The exact branch the pull request comes from. Default: - use ``branchPrefix``
        :param branch_prefix: (experimental) A prefix the branch the pull request comes from must start with. Make sure to include a separator at the end like ``/`` or ``-``. Default: - use ``branch``
        :param target_branches: (experimental) The branches the pull request may target. Default: - any target branch

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b67de0d5ae8b51b492cd2741d3a2dfc9d3ec5133ccb4cb7a87412646f5a37d2b)
            check_type(argname="argument authors", value=authors, expected_type=type_hints["authors"])
            check_type(argname="argument branch", value=branch, expected_type=type_hints["branch"])
            check_type(argname="argument branch_prefix", value=branch_prefix, expected_type=type_hints["branch_prefix"])
            check_type(argname="argument target_branches", value=target_branches, expected_type=type_hints["target_branches"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if authors is not None:
            self._values["authors"] = authors
        if branch is not None:
            self._values["branch"] = branch
        if branch_prefix is not None:
            self._values["branch_prefix"] = branch_prefix
        if target_branches is not None:
            self._values["target_branches"] = target_branches

    @builtins.property
    def authors(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The GitHub usernames that may author the pull request.

        :default: - any author

        :stability: experimental
        '''
        result = self._values.get("authors")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def branch(self) -> typing.Optional[builtins.str]:
        '''(experimental) The exact branch the pull request comes from.

        :default: - use ``branchPrefix``

        :stability: experimental
        '''
        result = self._values.get("branch")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def branch_prefix(self) -> typing.Optional[builtins.str]:
        '''(experimental) A prefix the branch the pull request comes from must start with.

        Make sure to include a separator at the end like ``/`` or ``-``.

        :default: - use ``branch``

        :stability: experimental
        '''
        result = self._values.get("branch_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def target_branches(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The branches the pull request may target.

        :default: - any target branch

        :stability: experimental
        '''
        result = self._values.get("target_branches")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestSourceBranchOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.PullRequestSourceUsersOptions",
    jsii_struct_bases=[],
    name_mapping={"logins": "logins"},
)
class PullRequestSourceUsersOptions:
    def __init__(self, *, logins: typing.Sequence[builtins.str]) -> None:
        '''(experimental) Options for ``PullRequestSource.fromUsers``.

        :param logins: (experimental) The GitHub usernames that may author the pull request.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3443a43c9c543f4c82893a14c7526f6c920a05bbae2a6636a905b72071793adc)
            check_type(argname="argument logins", value=logins, expected_type=type_hints["logins"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "logins": logins,
        }

    @builtins.property
    def logins(self) -> typing.List[builtins.str]:
        '''(experimental) The GitHub usernames that may author the pull request.

        :stability: experimental
        '''
        result = self._values.get("logins")
        assert result is not None, "Required property 'logins' is missing"
        return typing.cast(typing.List[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestSourceUsersOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PullRequestTemplate(
    _projen_04054675.TextFile,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.PullRequestTemplate",
):
    '''(experimental) Template for GitHub pull requests.

    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        lines: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param github: -
        :param lines: (experimental) The contents of the template. You can use ``addLine()`` to add additional lines. Default: - a standard default template will be created.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__609f06a532384d8ff817f7118dd1e021a8ee15a4aeb1b785b674a5c885fabc7b)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = PullRequestTemplateOptions(lines=lines)

        jsii.create(self.__class__, self, [github, options])

    @jsii.member(jsii_name="of")
    @builtins.classmethod
    def of(
        cls,
        project: "_projen_04054675.Project",
    ) -> typing.Optional["PullRequestTemplate"]:
        '''(experimental) Returns the ``PullRequestTemplate`` instance associated with a project or ``undefined`` if there is no PullRequestTemplate.

        :param project: The project.

        :return: A PullRequestTemplate

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0af695bcfedd2f6459c1076cb70a8fb3bcc292ca53d672ffe1454877abb97d7)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        return typing.cast(typing.Optional["PullRequestTemplate"], jsii.sinvoke(cls, "of", [project]))


@jsii.data_type(
    jsii_type="projen.github.PullRequestTemplateOptions",
    jsii_struct_bases=[],
    name_mapping={"lines": "lines"},
)
class PullRequestTemplateOptions:
    def __init__(
        self,
        *,
        lines: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for ``PullRequestTemplate``.

        :param lines: (experimental) The contents of the template. You can use ``addLine()`` to add additional lines. Default: - a standard default template will be created.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8786063961cc00764e7c2005db60e7d427b8a81ce2275510888beb4eed1d1c6)
            check_type(argname="argument lines", value=lines, expected_type=type_hints["lines"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if lines is not None:
            self._values["lines"] = lines

    @builtins.property
    def lines(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The contents of the template.

        You can use ``addLine()`` to add additional lines.

        :default: - a standard default template will be created.

        :stability: experimental
        '''
        result = self._values.get("lines")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PullRequestTemplateOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.SemanticTitleOptions",
    jsii_struct_bases=[],
    name_mapping={
        "require_scope": "requireScope",
        "scopes": "scopes",
        "types": "types",
    },
)
class SemanticTitleOptions:
    def __init__(
        self,
        *,
        require_scope: typing.Optional[builtins.bool] = None,
        scopes: typing.Optional[typing.Sequence[builtins.str]] = None,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''(experimental) Options for linting that PR titles follow Conventional Commits.

        :param require_scope: (experimental) Configure that a scope must always be provided. e.g. feat(ui), fix(core) Default: false
        :param scopes: (experimental) Configure which scopes are allowed (newline-delimited). These are regex patterns auto-wrapped in ``^ $``. Default: - all scopes allowed
        :param types: (experimental) Configure a list of commit types that are allowed. Default: ["feat", "fix", "chore"]

        :see: https://www.conventionalcommits.org/
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9d043d0484269cca19493b2d2d5c51f9cfe65a12520148f80ef37f6855457de0)
            check_type(argname="argument require_scope", value=require_scope, expected_type=type_hints["require_scope"])
            check_type(argname="argument scopes", value=scopes, expected_type=type_hints["scopes"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if require_scope is not None:
            self._values["require_scope"] = require_scope
        if scopes is not None:
            self._values["scopes"] = scopes
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def require_scope(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Configure that a scope must always be provided.

        e.g. feat(ui), fix(core)

        :default: false

        :stability: experimental
        '''
        result = self._values.get("require_scope")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def scopes(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Configure which scopes are allowed (newline-delimited).

        These are regex patterns auto-wrapped in ``^ $``.

        :default: - all scopes allowed

        :stability: experimental
        '''
        result = self._values.get("scopes")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Configure a list of commit types that are allowed.

        :default: ["feat", "fix", "chore"]

        :stability: experimental
        '''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SemanticTitleOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.SetupGitIdentityOptions",
    jsii_struct_bases=[_workflows_2b7f1587.JobStepConfiguration],
    name_mapping={
        "env": "env",
        "id": "id",
        "if_": "if",
        "name": "name",
        "shell": "shell",
        "working_directory": "workingDirectory",
        "background": "background",
        "cancel": "cancel",
        "continue_on_error": "continueOnError",
        "parallel": "parallel",
        "timeout_minutes": "timeoutMinutes",
        "wait": "wait",
        "wait_all": "waitAll",
        "git_identity": "gitIdentity",
    },
)
class SetupGitIdentityOptions(_workflows_2b7f1587.JobStepConfiguration):
    def __init__(
        self,
        *,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        git_identity: typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]],
    ) -> None:
        '''
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param git_identity: (experimental) The identity to use.

        :stability: experimental
        '''
        if isinstance(git_identity, dict):
            git_identity = GitIdentity(**git_identity)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b9e40915fe7c519c231c73e9a63dfa1b1dee67586ebf4629165f8556ff27b0e4)
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument if_", value=if_, expected_type=type_hints["if_"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument shell", value=shell, expected_type=type_hints["shell"])
            check_type(argname="argument working_directory", value=working_directory, expected_type=type_hints["working_directory"])
            check_type(argname="argument background", value=background, expected_type=type_hints["background"])
            check_type(argname="argument cancel", value=cancel, expected_type=type_hints["cancel"])
            check_type(argname="argument continue_on_error", value=continue_on_error, expected_type=type_hints["continue_on_error"])
            check_type(argname="argument parallel", value=parallel, expected_type=type_hints["parallel"])
            check_type(argname="argument timeout_minutes", value=timeout_minutes, expected_type=type_hints["timeout_minutes"])
            check_type(argname="argument wait", value=wait, expected_type=type_hints["wait"])
            check_type(argname="argument wait_all", value=wait_all, expected_type=type_hints["wait_all"])
            check_type(argname="argument git_identity", value=git_identity, expected_type=type_hints["git_identity"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "git_identity": git_identity,
        }
        if env is not None:
            self._values["env"] = env
        if id is not None:
            self._values["id"] = id
        if if_ is not None:
            self._values["if_"] = if_
        if name is not None:
            self._values["name"] = name
        if shell is not None:
            self._values["shell"] = shell
        if working_directory is not None:
            self._values["working_directory"] = working_directory
        if background is not None:
            self._values["background"] = background
        if cancel is not None:
            self._values["cancel"] = cancel
        if continue_on_error is not None:
            self._values["continue_on_error"] = continue_on_error
        if parallel is not None:
            self._values["parallel"] = parallel
        if timeout_minutes is not None:
            self._values["timeout_minutes"] = timeout_minutes
        if wait is not None:
            self._values["wait"] = wait
        if wait_all is not None:
            self._values["wait_all"] = wait_all

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Sets environment variables for steps to use in the runner environment.

        You can also set environment variables for the entire workflow or a job.

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def id(self) -> typing.Optional[builtins.str]:
        '''(experimental) A unique identifier for the step.

        You can use the id to reference the
        step in contexts.

        :stability: experimental
        '''
        result = self._values.get("id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def if_(self) -> typing.Optional[builtins.str]:
        '''(experimental) You can use the if conditional to prevent a job from running unless a condition is met.

        You can use any supported context and expression to
        create a conditional.

        :stability: experimental
        '''
        result = self._values.get("if_")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) A name for your step to display on GitHub.

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def shell(self) -> typing.Optional[builtins.str]:
        '''(experimental) Overrides the default shell settings in the runner's operating system and the job's default.

        Refer to GitHub documentation for allowed values.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsshell
        :stability: experimental
        '''
        result = self._values.get("shell")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def working_directory(self) -> typing.Optional[builtins.str]:
        '''(experimental) Specifies a working directory for a step.

        Overrides a job's working directory.

        :stability: experimental
        '''
        result = self._values.get("working_directory")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def background(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish.

        Use for long-running processes, such as
        databases, servers, or monitoring tasks, that need to run alongside other
        steps.

        Synchronize with background steps later using ``wait`` or ``waitAll``, or
        stop them with ``cancel``. Give the step an ``id`` so it can be referenced.

        A maximum of 10 background steps can run concurrently in a single job;
        additional background steps are queued until a slot is free.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsbackground
        :stability: experimental
        '''
        result = self._values.get("background")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def cancel(self) -> typing.Optional[builtins.str]:
        '''(experimental) Gracefully terminates a running background step, referenced by its ``id``.

        The runner sends the step's process a termination signal (SIGTERM) so it
        can clean up, and forcibly stops it (SIGKILL) if it does not exit within
        a short grace period.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepscancel
        :stability: experimental
        '''
        result = self._values.get("cancel")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def continue_on_error(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Prevents a job from failing when a step fails.

        Set to true to allow a job
        to pass when this step fails.

        :stability: experimental
        '''
        result = self._values.get("continue_on_error")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def parallel(self) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing.

        This is shorthand for declaring each step with
        ``background: true`` followed by a ``wait`` step.

        Use this when you have a self-contained group of independent steps that
        can all run at the same time and don't need to be referenced
        individually. Use ``background`` instead when you need finer control, such
        as starting a long-running process that stays up while later steps run.

        Each step in the group is subject to the same 10-step concurrency limit
        as other background steps. Cannot be used inside a composite action.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsparallel
        :stability: experimental
        '''
        result = self._values.get("parallel")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def timeout_minutes(self) -> typing.Optional[jsii.Number]:
        '''(experimental) The maximum number of minutes to run the step before killing the process.

        :stability: experimental
        '''
        result = self._values.get("timeout_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def wait(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for.

        This step performs no work itself; it only blocks until the referenced
        background steps finish. If a referenced background step failed, the
        ``wait`` step fails too.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait
        :stability: experimental
        '''
        result = self._values.get("wait")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def wait_all(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Pauses the job until all active background steps complete.

        Fails if any
        of the background steps it waits on failed, unless ``continueOnError`` is
        set on this step.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait-all
        :stability: experimental
        '''
        result = self._values.get("wait_all")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def git_identity(self) -> "GitIdentity":
        '''(experimental) The identity to use.

        :stability: experimental
        '''
        result = self._values.get("git_identity")
        assert result is not None, "Required property 'git_identity' is missing"
        return typing.cast("GitIdentity", result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SetupGitIdentityOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Stale(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.Stale",
):
    '''(experimental) Warns and then closes issues and PRs that have had no activity for a specified amount of time.

    The default configuration will:

    - Add a "Stale" label to pull requests after 14 days and closed after 2 days
    - Add a "Stale" label to issues after 60 days and closed after 7 days
    - If a comment is added, the label will be removed and timer is restarted.

    :see: https://github.com/actions/stale
    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        issues: typing.Optional[typing.Union["StaleBehavior", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request: typing.Optional[typing.Union["StaleBehavior", typing.Dict[builtins.str, typing.Any]]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param github: -
        :param issues: (experimental) How to handle stale issues. Default: - By default, stale issues with no activity will be marked as stale after 60 days and closed within 7 days.
        :param pull_request: (experimental) How to handle stale pull requests. Default: - By default, pull requests with no activity will be marked as stale after 14 days and closed within 2 days with relevant comments.
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cde7a08a3b4ffe6754e0a55a7717404b9b4693c90412e433734959e936b1a9b8)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = StaleOptions(
            issues=issues,
            pull_request=pull_request,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [github, options])


@jsii.data_type(
    jsii_type="projen.github.StaleBehavior",
    jsii_struct_bases=[],
    name_mapping={
        "close_message": "closeMessage",
        "days_before_close": "daysBeforeClose",
        "days_before_stale": "daysBeforeStale",
        "enabled": "enabled",
        "exempt_labels": "exemptLabels",
        "stale_label": "staleLabel",
        "stale_message": "staleMessage",
    },
)
class StaleBehavior:
    def __init__(
        self,
        *,
        close_message: typing.Optional[builtins.str] = None,
        days_before_close: typing.Optional[jsii.Number] = None,
        days_before_stale: typing.Optional[jsii.Number] = None,
        enabled: typing.Optional[builtins.bool] = None,
        exempt_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        stale_label: typing.Optional[builtins.str] = None,
        stale_message: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Stale behavior.

        :param close_message: (experimental) The comment to add to the issue/PR when it's closed. Default: "Closing this pull request as it hasn't seen activity for a while. Please add a comment
        :param days_before_close: (experimental) Days until the issue/PR is closed after it is marked as "Stale". Set to -1 to disable. Default: -
        :param days_before_stale: (experimental) How many days until the issue or pull request is marked as "Stale". Set to -1 to disable. Default: -
        :param enabled: (experimental) Determines if this behavior is enabled. Same as setting ``daysBeforeStale`` and ``daysBeforeClose`` to ``-1``. Default: true
        :param exempt_labels: (experimental) Label which exempt an issue/PR from becoming stale. Set to ``[]`` to disable. Default: - ["backlog"]
        :param stale_label: (experimental) The label to apply to the issue/PR when it becomes stale. Default: "stale"
        :param stale_message: (experimental) The comment to add to the issue/PR when it becomes stale. Default: "This pull request is now marked as stale because hasn't seen activity for a while. Add a comment or it will be closed soon."

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__14e82ddb43ce0bf58c1e751d8ad775da433271157f06eea21bcdab08f1f837f1)
            check_type(argname="argument close_message", value=close_message, expected_type=type_hints["close_message"])
            check_type(argname="argument days_before_close", value=days_before_close, expected_type=type_hints["days_before_close"])
            check_type(argname="argument days_before_stale", value=days_before_stale, expected_type=type_hints["days_before_stale"])
            check_type(argname="argument enabled", value=enabled, expected_type=type_hints["enabled"])
            check_type(argname="argument exempt_labels", value=exempt_labels, expected_type=type_hints["exempt_labels"])
            check_type(argname="argument stale_label", value=stale_label, expected_type=type_hints["stale_label"])
            check_type(argname="argument stale_message", value=stale_message, expected_type=type_hints["stale_message"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if close_message is not None:
            self._values["close_message"] = close_message
        if days_before_close is not None:
            self._values["days_before_close"] = days_before_close
        if days_before_stale is not None:
            self._values["days_before_stale"] = days_before_stale
        if enabled is not None:
            self._values["enabled"] = enabled
        if exempt_labels is not None:
            self._values["exempt_labels"] = exempt_labels
        if stale_label is not None:
            self._values["stale_label"] = stale_label
        if stale_message is not None:
            self._values["stale_message"] = stale_message

    @builtins.property
    def close_message(self) -> typing.Optional[builtins.str]:
        '''(experimental) The comment to add to the issue/PR when it's closed.

        :default: "Closing this pull request as it hasn't seen activity for a while. Please add a comment

        :stability: experimental
        :mentioning: a maintainer when you are ready to continue."
        '''
        result = self._values.get("close_message")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def days_before_close(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Days until the issue/PR is closed after it is marked as "Stale".

        Set to -1 to disable.

        :default: -

        :stability: experimental
        '''
        result = self._values.get("days_before_close")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def days_before_stale(self) -> typing.Optional[jsii.Number]:
        '''(experimental) How many days until the issue or pull request is marked as "Stale".

        Set to -1 to disable.

        :default: -

        :stability: experimental
        '''
        result = self._values.get("days_before_stale")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def enabled(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Determines if this behavior is enabled.

        Same as setting ``daysBeforeStale`` and ``daysBeforeClose`` to ``-1``.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("enabled")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def exempt_labels(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Label which exempt an issue/PR from becoming stale.

        Set to ``[]`` to disable.

        :default: - ["backlog"]

        :stability: experimental
        '''
        result = self._values.get("exempt_labels")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def stale_label(self) -> typing.Optional[builtins.str]:
        '''(experimental) The label to apply to the issue/PR when it becomes stale.

        :default: "stale"

        :stability: experimental
        '''
        result = self._values.get("stale_label")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def stale_message(self) -> typing.Optional[builtins.str]:
        '''(experimental) The comment to add to the issue/PR when it becomes stale.

        :default: "This pull request is now marked as stale because hasn't seen activity for a while. Add a comment or it will be closed soon."

        :stability: experimental
        '''
        result = self._values.get("stale_message")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "StaleBehavior(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.StaleOptions",
    jsii_struct_bases=[_projen_04054675.RunsOnOptions],
    name_mapping={
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "issues": "issues",
        "pull_request": "pullRequest",
    },
)
class StaleOptions(_projen_04054675.RunsOnOptions):
    def __init__(
        self,
        *,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        issues: typing.Optional[typing.Union["StaleBehavior", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request: typing.Optional[typing.Union["StaleBehavior", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Options for ``Stale``.

        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param issues: (experimental) How to handle stale issues. Default: - By default, stale issues with no activity will be marked as stale after 60 days and closed within 7 days.
        :param pull_request: (experimental) How to handle stale pull requests. Default: - By default, pull requests with no activity will be marked as stale after 14 days and closed within 2 days with relevant comments.

        :stability: experimental
        '''
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if isinstance(issues, dict):
            issues = StaleBehavior(**issues)
        if isinstance(pull_request, dict):
            pull_request = StaleBehavior(**pull_request)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3522ab5e4c43b16a792a120a46122600785f2af070bebc9421e03d5a3d80e371)
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument issues", value=issues, expected_type=type_hints["issues"])
            check_type(argname="argument pull_request", value=pull_request, expected_type=type_hints["pull_request"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if issues is not None:
            self._values["issues"] = issues
        if pull_request is not None:
            self._values["pull_request"] = pull_request

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def issues(self) -> typing.Optional["StaleBehavior"]:
        '''(experimental) How to handle stale issues.

        :default:

        - By default, stale issues with no activity will be marked as
        stale after 60 days and closed within 7 days.

        :stability: experimental
        '''
        result = self._values.get("issues")
        return typing.cast(typing.Optional["StaleBehavior"], result)

    @builtins.property
    def pull_request(self) -> typing.Optional["StaleBehavior"]:
        '''(experimental) How to handle stale pull requests.

        :default:

        - By default, pull requests with no activity will be marked as
        stale after 14 days and closed within 2 days with relevant comments.

        :stability: experimental
        '''
        result = self._values.get("pull_request")
        return typing.cast(typing.Optional["StaleBehavior"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "StaleOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class TaskWorkflow(
    GithubWorkflow,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.TaskWorkflow",
):
    '''(experimental) A GitHub workflow for common build tasks within a project.

    :stability: experimental
    '''

    def __init__(
        self,
        github: "GitHub",
        *,
        name: builtins.str,
        task: "_projen_04054675.Task",
        job_id: typing.Optional[builtins.str] = None,
        triggers: typing.Optional[typing.Union["_workflows_2b7f1587.Triggers", typing.Dict[builtins.str, typing.Any]]] = None,
        permissions: typing.Union["_workflows_2b7f1587.JobPermissions", typing.Dict[builtins.str, typing.Any]],
        artifacts_directory: typing.Optional[builtins.str] = None,
        checkout_submodules: typing.Optional["CheckoutSubmodules"] = None,
        checkout_with: typing.Optional[typing.Union["CheckoutWith", typing.Dict[builtins.str, typing.Any]]] = None,
        condition: typing.Optional[builtins.str] = None,
        container: typing.Optional[typing.Union["_workflows_2b7f1587.ContainerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        download_lfs: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        environment: typing.Optional[builtins.str] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        job_defaults: typing.Optional[typing.Union["_workflows_2b7f1587.JobDefaults", typing.Dict[builtins.str, typing.Any]]] = None,
        outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.JobStepOutput", typing.Dict[builtins.str, typing.Any]]]] = None,
        post_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param github: -
        :param name: (experimental) The workflow name.
        :param task: (experimental) The main task to be executed.
        :param job_id: (experimental) The primary job id. Default: "build"
        :param triggers: (experimental) The triggers for the workflow. Default: - by default workflows can only be triggered by manually.
        :param permissions: (experimental) Permissions for the build job.
        :param artifacts_directory: (experimental) A directory name which contains artifacts to be uploaded (e.g. ``dist``). If this is set, the contents of this directory will be uploaded as an artifact at the end of the workflow run, even if other steps fail. Default: - not set
        :param checkout_submodules: (experimental) Whether to checkout Git submodules. Default: - Use the setting on the corresponding GitHub project
        :param checkout_with: (experimental) Override for the ``with`` property of the source code checkout step. Default: - not set
        :param condition: (experimental) Adds an 'if' condition to the workflow.
        :param container: Default: - default image
        :param download_lfs: (experimental) Whether to download files from Git LFS for this workflow. Default: - Use the setting on the corresponding GitHub project
        :param env: (experimental) Workflow environment variables. Default: {}
        :param environment: (experimental) The GitHub Actions environment used for the job. Default: - no environment used
        :param git_identity: (experimental) The git identity to use in this workflow. Default: - default GitHub Actions user
        :param job_defaults: (experimental) Default settings for all steps in the TaskWorkflow Job.
        :param outputs: (experimental) Mapping of job output names to values/expressions. Default: {}
        :param post_build_steps: (experimental) Actions to run after the main build step. Default: - not set
        :param pre_build_steps: (experimental) Steps to run before the main build step. Default: - not set
        :param pre_checkout_steps: (experimental) Initial steps to run before the source code checkout. Default: - not set
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d4fb3030e96a87b921aa6bfb0d4ccf7a90d4c2affbcb8eeca2d5a24c057601c)
            check_type(argname="argument github", value=github, expected_type=type_hints["github"])
        options = TaskWorkflowOptions(
            name=name,
            task=task,
            job_id=job_id,
            triggers=triggers,
            permissions=permissions,
            artifacts_directory=artifacts_directory,
            checkout_submodules=checkout_submodules,
            checkout_with=checkout_with,
            condition=condition,
            container=container,
            download_lfs=download_lfs,
            env=env,
            environment=environment,
            git_identity=git_identity,
            job_defaults=job_defaults,
            outputs=outputs,
            post_build_steps=post_build_steps,
            pre_build_steps=pre_build_steps,
            pre_checkout_steps=pre_checkout_steps,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [github, options])

    @builtins.property
    @jsii.member(jsii_name="jobId")
    def job_id(self) -> builtins.str:
        '''
        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "jobId"))

    @builtins.property
    @jsii.member(jsii_name="artifactsDirectory")
    def artifacts_directory(self) -> typing.Optional[builtins.str]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "artifactsDirectory"))


class TaskWorkflowJob(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.TaskWorkflowJob",
):
    '''(experimental) The primary or initial job of a TaskWorkflow.

    :stability: experimental
    :implements: Job
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        task: "_projen_04054675.Task",
        *,
        permissions: typing.Union["_workflows_2b7f1587.JobPermissions", typing.Dict[builtins.str, typing.Any]],
        artifacts_directory: typing.Optional[builtins.str] = None,
        checkout_submodules: typing.Optional["CheckoutSubmodules"] = None,
        checkout_with: typing.Optional[typing.Union["CheckoutWith", typing.Dict[builtins.str, typing.Any]]] = None,
        condition: typing.Optional[builtins.str] = None,
        container: typing.Optional[typing.Union["_workflows_2b7f1587.ContainerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        download_lfs: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        environment: typing.Optional[builtins.str] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        job_defaults: typing.Optional[typing.Union["_workflows_2b7f1587.JobDefaults", typing.Dict[builtins.str, typing.Any]]] = None,
        outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.JobStepOutput", typing.Dict[builtins.str, typing.Any]]]] = None,
        post_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param scope: should be part of the project the Task belongs to.
        :param task: the main task that is run as part of this job.
        :param permissions: (experimental) Permissions for the build job.
        :param artifacts_directory: (experimental) A directory name which contains artifacts to be uploaded (e.g. ``dist``). If this is set, the contents of this directory will be uploaded as an artifact at the end of the workflow run, even if other steps fail. Default: - not set
        :param checkout_submodules: (experimental) Whether to checkout Git submodules. Default: - Use the setting on the corresponding GitHub project
        :param checkout_with: (experimental) Override for the ``with`` property of the source code checkout step. Default: - not set
        :param condition: (experimental) Adds an 'if' condition to the workflow.
        :param container: Default: - default image
        :param download_lfs: (experimental) Whether to download files from Git LFS for this workflow. Default: - Use the setting on the corresponding GitHub project
        :param env: (experimental) Workflow environment variables. Default: {}
        :param environment: (experimental) The GitHub Actions environment used for the job. Default: - no environment used
        :param git_identity: (experimental) The git identity to use in this workflow. Default: - default GitHub Actions user
        :param job_defaults: (experimental) Default settings for all steps in the TaskWorkflow Job.
        :param outputs: (experimental) Mapping of job output names to values/expressions. Default: {}
        :param post_build_steps: (experimental) Actions to run after the main build step. Default: - not set
        :param pre_build_steps: (experimental) Steps to run before the main build step. Default: - not set
        :param pre_checkout_steps: (experimental) Initial steps to run before the source code checkout. Default: - not set
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e35b96aa7e4fe84c59cac8c7e3f4c146c780c7b09807f610b1aaf727c130a02)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument task", value=task, expected_type=type_hints["task"])
        options = TaskWorkflowJobOptions(
            permissions=permissions,
            artifacts_directory=artifacts_directory,
            checkout_submodules=checkout_submodules,
            checkout_with=checkout_with,
            condition=condition,
            container=container,
            download_lfs=download_lfs,
            env=env,
            environment=environment,
            git_identity=git_identity,
            job_defaults=job_defaults,
            outputs=outputs,
            post_build_steps=post_build_steps,
            pre_build_steps=pre_build_steps,
            pre_checkout_steps=pre_checkout_steps,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
        )

        jsii.create(self.__class__, self, [scope, task, options])

    @builtins.property
    @jsii.member(jsii_name="permissions")
    def permissions(self) -> "_workflows_2b7f1587.JobPermissions":
        '''
        :stability: experimental
        '''
        return typing.cast("_workflows_2b7f1587.JobPermissions", jsii.get(self, "permissions"))

    @builtins.property
    @jsii.member(jsii_name="steps")
    def steps(self) -> typing.List["_workflows_2b7f1587.JobStep"]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.List["_workflows_2b7f1587.JobStep"], jsii.get(self, "steps"))

    @builtins.property
    @jsii.member(jsii_name="concurrency")
    def concurrency(self) -> typing.Any:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Any, jsii.get(self, "concurrency"))

    @builtins.property
    @jsii.member(jsii_name="container")
    def container(self) -> typing.Optional["_workflows_2b7f1587.ContainerOptions"]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional["_workflows_2b7f1587.ContainerOptions"], jsii.get(self, "container"))

    @builtins.property
    @jsii.member(jsii_name="continueOnError")
    def continue_on_error(self) -> typing.Optional[builtins.bool]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.bool], jsii.get(self, "continueOnError"))

    @builtins.property
    @jsii.member(jsii_name="defaults")
    def defaults(self) -> typing.Optional["_workflows_2b7f1587.JobDefaults"]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional["_workflows_2b7f1587.JobDefaults"], jsii.get(self, "defaults"))

    @builtins.property
    @jsii.member(jsii_name="env")
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "env"))

    @builtins.property
    @jsii.member(jsii_name="environment")
    def environment(self) -> typing.Optional[builtins.str]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "environment"))

    @builtins.property
    @jsii.member(jsii_name="if")
    def if_(self) -> typing.Optional[builtins.str]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "if"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> typing.Optional[builtins.str]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "name"))

    @builtins.property
    @jsii.member(jsii_name="needs")
    def needs(self) -> typing.Optional[typing.List[builtins.str]]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "needs"))

    @builtins.property
    @jsii.member(jsii_name="outputs")
    def outputs(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.JobStepOutput"]]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.JobStepOutput"]], jsii.get(self, "outputs"))

    @builtins.property
    @jsii.member(jsii_name="runsOn")
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "runsOn"))

    @builtins.property
    @jsii.member(jsii_name="runsOnGroup")
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], jsii.get(self, "runsOnGroup"))

    @builtins.property
    @jsii.member(jsii_name="services")
    def services(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.ContainerOptions"]]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.ContainerOptions"]], jsii.get(self, "services"))

    @builtins.property
    @jsii.member(jsii_name="strategy")
    def strategy(self) -> typing.Optional["_workflows_2b7f1587.JobStrategy"]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional["_workflows_2b7f1587.JobStrategy"], jsii.get(self, "strategy"))

    @builtins.property
    @jsii.member(jsii_name="timeoutMinutes")
    def timeout_minutes(self) -> typing.Optional[jsii.Number]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "timeoutMinutes"))

    @builtins.property
    @jsii.member(jsii_name="tools")
    def tools(self) -> typing.Optional["_workflows_2b7f1587.Tools"]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.Optional["_workflows_2b7f1587.Tools"], jsii.get(self, "tools"))


@jsii.data_type(
    jsii_type="projen.github.TaskWorkflowJobOptions",
    jsii_struct_bases=[],
    name_mapping={
        "permissions": "permissions",
        "artifacts_directory": "artifactsDirectory",
        "checkout_submodules": "checkoutSubmodules",
        "checkout_with": "checkoutWith",
        "condition": "condition",
        "container": "container",
        "download_lfs": "downloadLfs",
        "env": "env",
        "environment": "environment",
        "git_identity": "gitIdentity",
        "job_defaults": "jobDefaults",
        "outputs": "outputs",
        "post_build_steps": "postBuildSteps",
        "pre_build_steps": "preBuildSteps",
        "pre_checkout_steps": "preCheckoutSteps",
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
    },
)
class TaskWorkflowJobOptions:
    def __init__(
        self,
        *,
        permissions: typing.Union["_workflows_2b7f1587.JobPermissions", typing.Dict[builtins.str, typing.Any]],
        artifacts_directory: typing.Optional[builtins.str] = None,
        checkout_submodules: typing.Optional["CheckoutSubmodules"] = None,
        checkout_with: typing.Optional[typing.Union["CheckoutWith", typing.Dict[builtins.str, typing.Any]]] = None,
        condition: typing.Optional[builtins.str] = None,
        container: typing.Optional[typing.Union["_workflows_2b7f1587.ContainerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        download_lfs: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        environment: typing.Optional[builtins.str] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        job_defaults: typing.Optional[typing.Union["_workflows_2b7f1587.JobDefaults", typing.Dict[builtins.str, typing.Any]]] = None,
        outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.JobStepOutput", typing.Dict[builtins.str, typing.Any]]]] = None,
        post_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Options to create the Job associated with a TaskWorkflow.

        :param permissions: (experimental) Permissions for the build job.
        :param artifacts_directory: (experimental) A directory name which contains artifacts to be uploaded (e.g. ``dist``). If this is set, the contents of this directory will be uploaded as an artifact at the end of the workflow run, even if other steps fail. Default: - not set
        :param checkout_submodules: (experimental) Whether to checkout Git submodules. Default: - Use the setting on the corresponding GitHub project
        :param checkout_with: (experimental) Override for the ``with`` property of the source code checkout step. Default: - not set
        :param condition: (experimental) Adds an 'if' condition to the workflow.
        :param container: Default: - default image
        :param download_lfs: (experimental) Whether to download files from Git LFS for this workflow. Default: - Use the setting on the corresponding GitHub project
        :param env: (experimental) Workflow environment variables. Default: {}
        :param environment: (experimental) The GitHub Actions environment used for the job. Default: - no environment used
        :param git_identity: (experimental) The git identity to use in this workflow. Default: - default GitHub Actions user
        :param job_defaults: (experimental) Default settings for all steps in the TaskWorkflow Job.
        :param outputs: (experimental) Mapping of job output names to values/expressions. Default: {}
        :param post_build_steps: (experimental) Actions to run after the main build step. Default: - not set
        :param pre_build_steps: (experimental) Steps to run before the main build step. Default: - not set
        :param pre_checkout_steps: (experimental) Initial steps to run before the source code checkout. Default: - not set
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.

        :stability: experimental
        '''
        if isinstance(permissions, dict):
            permissions = _workflows_2b7f1587.JobPermissions(**permissions)
        if isinstance(checkout_with, dict):
            checkout_with = CheckoutWith(**checkout_with)
        if isinstance(container, dict):
            container = _workflows_2b7f1587.ContainerOptions(**container)
        if isinstance(git_identity, dict):
            git_identity = GitIdentity(**git_identity)
        if isinstance(job_defaults, dict):
            job_defaults = _workflows_2b7f1587.JobDefaults(**job_defaults)
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f2039f9f0120fa5bcc0261afed5aa5fd2be59874413018ee781d5e75221c30c)
            check_type(argname="argument permissions", value=permissions, expected_type=type_hints["permissions"])
            check_type(argname="argument artifacts_directory", value=artifacts_directory, expected_type=type_hints["artifacts_directory"])
            check_type(argname="argument checkout_submodules", value=checkout_submodules, expected_type=type_hints["checkout_submodules"])
            check_type(argname="argument checkout_with", value=checkout_with, expected_type=type_hints["checkout_with"])
            check_type(argname="argument condition", value=condition, expected_type=type_hints["condition"])
            check_type(argname="argument container", value=container, expected_type=type_hints["container"])
            check_type(argname="argument download_lfs", value=download_lfs, expected_type=type_hints["download_lfs"])
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument git_identity", value=git_identity, expected_type=type_hints["git_identity"])
            check_type(argname="argument job_defaults", value=job_defaults, expected_type=type_hints["job_defaults"])
            check_type(argname="argument outputs", value=outputs, expected_type=type_hints["outputs"])
            check_type(argname="argument post_build_steps", value=post_build_steps, expected_type=type_hints["post_build_steps"])
            check_type(argname="argument pre_build_steps", value=pre_build_steps, expected_type=type_hints["pre_build_steps"])
            check_type(argname="argument pre_checkout_steps", value=pre_checkout_steps, expected_type=type_hints["pre_checkout_steps"])
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "permissions": permissions,
        }
        if artifacts_directory is not None:
            self._values["artifacts_directory"] = artifacts_directory
        if checkout_submodules is not None:
            self._values["checkout_submodules"] = checkout_submodules
        if checkout_with is not None:
            self._values["checkout_with"] = checkout_with
        if condition is not None:
            self._values["condition"] = condition
        if container is not None:
            self._values["container"] = container
        if download_lfs is not None:
            self._values["download_lfs"] = download_lfs
        if env is not None:
            self._values["env"] = env
        if environment is not None:
            self._values["environment"] = environment
        if git_identity is not None:
            self._values["git_identity"] = git_identity
        if job_defaults is not None:
            self._values["job_defaults"] = job_defaults
        if outputs is not None:
            self._values["outputs"] = outputs
        if post_build_steps is not None:
            self._values["post_build_steps"] = post_build_steps
        if pre_build_steps is not None:
            self._values["pre_build_steps"] = pre_build_steps
        if pre_checkout_steps is not None:
            self._values["pre_checkout_steps"] = pre_checkout_steps
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group

    @builtins.property
    def permissions(self) -> "_workflows_2b7f1587.JobPermissions":
        '''(experimental) Permissions for the build job.

        :stability: experimental
        '''
        result = self._values.get("permissions")
        assert result is not None, "Required property 'permissions' is missing"
        return typing.cast("_workflows_2b7f1587.JobPermissions", result)

    @builtins.property
    def artifacts_directory(self) -> typing.Optional[builtins.str]:
        '''(experimental) A directory name which contains artifacts to be uploaded (e.g. ``dist``). If this is set, the contents of this directory will be uploaded as an artifact at the end of the workflow run, even if other steps fail.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("artifacts_directory")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def checkout_submodules(self) -> typing.Optional["CheckoutSubmodules"]:
        '''(experimental) Whether to checkout Git submodules.

        :default: - Use the setting on the corresponding GitHub project

        :stability: experimental
        '''
        result = self._values.get("checkout_submodules")
        return typing.cast(typing.Optional["CheckoutSubmodules"], result)

    @builtins.property
    def checkout_with(self) -> typing.Optional["CheckoutWith"]:
        '''(experimental) Override for the ``with`` property of the source code checkout step.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("checkout_with")
        return typing.cast(typing.Optional["CheckoutWith"], result)

    @builtins.property
    def condition(self) -> typing.Optional[builtins.str]:
        '''(experimental) Adds an 'if' condition to the workflow.

        :stability: experimental
        '''
        result = self._values.get("condition")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def container(self) -> typing.Optional["_workflows_2b7f1587.ContainerOptions"]:
        '''
        :default: - default image

        :stability: experimental
        '''
        result = self._values.get("container")
        return typing.cast(typing.Optional["_workflows_2b7f1587.ContainerOptions"], result)

    @builtins.property
    def download_lfs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether to download files from Git LFS for this workflow.

        :default: - Use the setting on the corresponding GitHub project

        :stability: experimental
        '''
        result = self._values.get("download_lfs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Workflow environment variables.

        :default: {}

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def environment(self) -> typing.Optional[builtins.str]:
        '''(experimental) The GitHub Actions environment used for the job.

        :default: - no environment used

        :stability: experimental
        '''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def git_identity(self) -> typing.Optional["GitIdentity"]:
        '''(experimental) The git identity to use in this workflow.

        :default: - default GitHub Actions user

        :stability: experimental
        '''
        result = self._values.get("git_identity")
        return typing.cast(typing.Optional["GitIdentity"], result)

    @builtins.property
    def job_defaults(self) -> typing.Optional["_workflows_2b7f1587.JobDefaults"]:
        '''(experimental) Default settings for all steps in the TaskWorkflow Job.

        :stability: experimental
        '''
        result = self._values.get("job_defaults")
        return typing.cast(typing.Optional["_workflows_2b7f1587.JobDefaults"], result)

    @builtins.property
    def outputs(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.JobStepOutput"]]:
        '''(experimental) Mapping of job output names to values/expressions.

        :default: {}

        :stability: experimental
        '''
        result = self._values.get("outputs")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.JobStepOutput"]], result)

    @builtins.property
    def post_build_steps(
        self,
    ) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Actions to run after the main build step.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("post_build_steps")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def pre_build_steps(
        self,
    ) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Steps to run before the main build step.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("pre_build_steps")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def pre_checkout_steps(
        self,
    ) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Initial steps to run before the source code checkout.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("pre_checkout_steps")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "TaskWorkflowJobOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.TaskWorkflowOptions",
    jsii_struct_bases=[TaskWorkflowJobOptions],
    name_mapping={
        "permissions": "permissions",
        "artifacts_directory": "artifactsDirectory",
        "checkout_submodules": "checkoutSubmodules",
        "checkout_with": "checkoutWith",
        "condition": "condition",
        "container": "container",
        "download_lfs": "downloadLfs",
        "env": "env",
        "environment": "environment",
        "git_identity": "gitIdentity",
        "job_defaults": "jobDefaults",
        "outputs": "outputs",
        "post_build_steps": "postBuildSteps",
        "pre_build_steps": "preBuildSteps",
        "pre_checkout_steps": "preCheckoutSteps",
        "runs_on": "runsOn",
        "runs_on_group": "runsOnGroup",
        "name": "name",
        "task": "task",
        "job_id": "jobId",
        "triggers": "triggers",
    },
)
class TaskWorkflowOptions(TaskWorkflowJobOptions):
    def __init__(
        self,
        *,
        permissions: typing.Union["_workflows_2b7f1587.JobPermissions", typing.Dict[builtins.str, typing.Any]],
        artifacts_directory: typing.Optional[builtins.str] = None,
        checkout_submodules: typing.Optional["CheckoutSubmodules"] = None,
        checkout_with: typing.Optional[typing.Union["CheckoutWith", typing.Dict[builtins.str, typing.Any]]] = None,
        condition: typing.Optional[builtins.str] = None,
        container: typing.Optional[typing.Union["_workflows_2b7f1587.ContainerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        download_lfs: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        environment: typing.Optional[builtins.str] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        job_defaults: typing.Optional[typing.Union["_workflows_2b7f1587.JobDefaults", typing.Dict[builtins.str, typing.Any]]] = None,
        outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union["_workflows_2b7f1587.JobStepOutput", typing.Dict[builtins.str, typing.Any]]]] = None,
        post_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_build_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        name: builtins.str,
        task: "_projen_04054675.Task",
        job_id: typing.Optional[builtins.str] = None,
        triggers: typing.Optional[typing.Union["_workflows_2b7f1587.Triggers", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Options to create a TaskWorkflow.

        :param permissions: (experimental) Permissions for the build job.
        :param artifacts_directory: (experimental) A directory name which contains artifacts to be uploaded (e.g. ``dist``). If this is set, the contents of this directory will be uploaded as an artifact at the end of the workflow run, even if other steps fail. Default: - not set
        :param checkout_submodules: (experimental) Whether to checkout Git submodules. Default: - Use the setting on the corresponding GitHub project
        :param checkout_with: (experimental) Override for the ``with`` property of the source code checkout step. Default: - not set
        :param condition: (experimental) Adds an 'if' condition to the workflow.
        :param container: Default: - default image
        :param download_lfs: (experimental) Whether to download files from Git LFS for this workflow. Default: - Use the setting on the corresponding GitHub project
        :param env: (experimental) Workflow environment variables. Default: {}
        :param environment: (experimental) The GitHub Actions environment used for the job. Default: - no environment used
        :param git_identity: (experimental) The git identity to use in this workflow. Default: - default GitHub Actions user
        :param job_defaults: (experimental) Default settings for all steps in the TaskWorkflow Job.
        :param outputs: (experimental) Mapping of job output names to values/expressions. Default: {}
        :param post_build_steps: (experimental) Actions to run after the main build step. Default: - not set
        :param pre_build_steps: (experimental) Steps to run before the main build step. Default: - not set
        :param pre_checkout_steps: (experimental) Initial steps to run before the source code checkout. Default: - not set
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param name: (experimental) The workflow name.
        :param task: (experimental) The main task to be executed.
        :param job_id: (experimental) The primary job id. Default: "build"
        :param triggers: (experimental) The triggers for the workflow. Default: - by default workflows can only be triggered by manually.

        :stability: experimental
        '''
        if isinstance(permissions, dict):
            permissions = _workflows_2b7f1587.JobPermissions(**permissions)
        if isinstance(checkout_with, dict):
            checkout_with = CheckoutWith(**checkout_with)
        if isinstance(container, dict):
            container = _workflows_2b7f1587.ContainerOptions(**container)
        if isinstance(git_identity, dict):
            git_identity = GitIdentity(**git_identity)
        if isinstance(job_defaults, dict):
            job_defaults = _workflows_2b7f1587.JobDefaults(**job_defaults)
        if isinstance(runs_on_group, dict):
            runs_on_group = _projen_04054675.GroupRunnerOptions(**runs_on_group)
        if isinstance(triggers, dict):
            triggers = _workflows_2b7f1587.Triggers(**triggers)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__15e1c594f5876baf2e105789fcb541bcb5e71cea5ad4320fb67052a9ce6946a8)
            check_type(argname="argument permissions", value=permissions, expected_type=type_hints["permissions"])
            check_type(argname="argument artifacts_directory", value=artifacts_directory, expected_type=type_hints["artifacts_directory"])
            check_type(argname="argument checkout_submodules", value=checkout_submodules, expected_type=type_hints["checkout_submodules"])
            check_type(argname="argument checkout_with", value=checkout_with, expected_type=type_hints["checkout_with"])
            check_type(argname="argument condition", value=condition, expected_type=type_hints["condition"])
            check_type(argname="argument container", value=container, expected_type=type_hints["container"])
            check_type(argname="argument download_lfs", value=download_lfs, expected_type=type_hints["download_lfs"])
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument git_identity", value=git_identity, expected_type=type_hints["git_identity"])
            check_type(argname="argument job_defaults", value=job_defaults, expected_type=type_hints["job_defaults"])
            check_type(argname="argument outputs", value=outputs, expected_type=type_hints["outputs"])
            check_type(argname="argument post_build_steps", value=post_build_steps, expected_type=type_hints["post_build_steps"])
            check_type(argname="argument pre_build_steps", value=pre_build_steps, expected_type=type_hints["pre_build_steps"])
            check_type(argname="argument pre_checkout_steps", value=pre_checkout_steps, expected_type=type_hints["pre_checkout_steps"])
            check_type(argname="argument runs_on", value=runs_on, expected_type=type_hints["runs_on"])
            check_type(argname="argument runs_on_group", value=runs_on_group, expected_type=type_hints["runs_on_group"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument task", value=task, expected_type=type_hints["task"])
            check_type(argname="argument job_id", value=job_id, expected_type=type_hints["job_id"])
            check_type(argname="argument triggers", value=triggers, expected_type=type_hints["triggers"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "permissions": permissions,
            "name": name,
            "task": task,
        }
        if artifacts_directory is not None:
            self._values["artifacts_directory"] = artifacts_directory
        if checkout_submodules is not None:
            self._values["checkout_submodules"] = checkout_submodules
        if checkout_with is not None:
            self._values["checkout_with"] = checkout_with
        if condition is not None:
            self._values["condition"] = condition
        if container is not None:
            self._values["container"] = container
        if download_lfs is not None:
            self._values["download_lfs"] = download_lfs
        if env is not None:
            self._values["env"] = env
        if environment is not None:
            self._values["environment"] = environment
        if git_identity is not None:
            self._values["git_identity"] = git_identity
        if job_defaults is not None:
            self._values["job_defaults"] = job_defaults
        if outputs is not None:
            self._values["outputs"] = outputs
        if post_build_steps is not None:
            self._values["post_build_steps"] = post_build_steps
        if pre_build_steps is not None:
            self._values["pre_build_steps"] = pre_build_steps
        if pre_checkout_steps is not None:
            self._values["pre_checkout_steps"] = pre_checkout_steps
        if runs_on is not None:
            self._values["runs_on"] = runs_on
        if runs_on_group is not None:
            self._values["runs_on_group"] = runs_on_group
        if job_id is not None:
            self._values["job_id"] = job_id
        if triggers is not None:
            self._values["triggers"] = triggers

    @builtins.property
    def permissions(self) -> "_workflows_2b7f1587.JobPermissions":
        '''(experimental) Permissions for the build job.

        :stability: experimental
        '''
        result = self._values.get("permissions")
        assert result is not None, "Required property 'permissions' is missing"
        return typing.cast("_workflows_2b7f1587.JobPermissions", result)

    @builtins.property
    def artifacts_directory(self) -> typing.Optional[builtins.str]:
        '''(experimental) A directory name which contains artifacts to be uploaded (e.g. ``dist``). If this is set, the contents of this directory will be uploaded as an artifact at the end of the workflow run, even if other steps fail.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("artifacts_directory")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def checkout_submodules(self) -> typing.Optional["CheckoutSubmodules"]:
        '''(experimental) Whether to checkout Git submodules.

        :default: - Use the setting on the corresponding GitHub project

        :stability: experimental
        '''
        result = self._values.get("checkout_submodules")
        return typing.cast(typing.Optional["CheckoutSubmodules"], result)

    @builtins.property
    def checkout_with(self) -> typing.Optional["CheckoutWith"]:
        '''(experimental) Override for the ``with`` property of the source code checkout step.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("checkout_with")
        return typing.cast(typing.Optional["CheckoutWith"], result)

    @builtins.property
    def condition(self) -> typing.Optional[builtins.str]:
        '''(experimental) Adds an 'if' condition to the workflow.

        :stability: experimental
        '''
        result = self._values.get("condition")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def container(self) -> typing.Optional["_workflows_2b7f1587.ContainerOptions"]:
        '''
        :default: - default image

        :stability: experimental
        '''
        result = self._values.get("container")
        return typing.cast(typing.Optional["_workflows_2b7f1587.ContainerOptions"], result)

    @builtins.property
    def download_lfs(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether to download files from Git LFS for this workflow.

        :default: - Use the setting on the corresponding GitHub project

        :stability: experimental
        '''
        result = self._values.get("download_lfs")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Workflow environment variables.

        :default: {}

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def environment(self) -> typing.Optional[builtins.str]:
        '''(experimental) The GitHub Actions environment used for the job.

        :default: - no environment used

        :stability: experimental
        '''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def git_identity(self) -> typing.Optional["GitIdentity"]:
        '''(experimental) The git identity to use in this workflow.

        :default: - default GitHub Actions user

        :stability: experimental
        '''
        result = self._values.get("git_identity")
        return typing.cast(typing.Optional["GitIdentity"], result)

    @builtins.property
    def job_defaults(self) -> typing.Optional["_workflows_2b7f1587.JobDefaults"]:
        '''(experimental) Default settings for all steps in the TaskWorkflow Job.

        :stability: experimental
        '''
        result = self._values.get("job_defaults")
        return typing.cast(typing.Optional["_workflows_2b7f1587.JobDefaults"], result)

    @builtins.property
    def outputs(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.JobStepOutput"]]:
        '''(experimental) Mapping of job output names to values/expressions.

        :default: {}

        :stability: experimental
        '''
        result = self._values.get("outputs")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, "_workflows_2b7f1587.JobStepOutput"]], result)

    @builtins.property
    def post_build_steps(
        self,
    ) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Actions to run after the main build step.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("post_build_steps")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def pre_build_steps(
        self,
    ) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Steps to run before the main build step.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("pre_build_steps")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def pre_checkout_steps(
        self,
    ) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Initial steps to run before the source code checkout.

        :default: - not set

        :stability: experimental
        '''
        result = self._values.get("pre_checkout_steps")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def runs_on(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Github Runner selection labels.

        :default: ["ubuntu-latest"]

        :stability: experimental
        :description: Defines a target Runner by labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def runs_on_group(self) -> typing.Optional["_projen_04054675.GroupRunnerOptions"]:
        '''(experimental) Github Runner Group selection options.

        :stability: experimental
        :description: Defines a target Runner Group by name and/or labels
        :throws: {Error} if both ``runsOn`` and ``runsOnGroup`` are specified
        '''
        result = self._values.get("runs_on_group")
        return typing.cast(typing.Optional["_projen_04054675.GroupRunnerOptions"], result)

    @builtins.property
    def name(self) -> builtins.str:
        '''(experimental) The workflow name.

        :stability: experimental
        '''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def task(self) -> "_projen_04054675.Task":
        '''(experimental) The main task to be executed.

        :stability: experimental
        '''
        result = self._values.get("task")
        assert result is not None, "Required property 'task' is missing"
        return typing.cast("_projen_04054675.Task", result)

    @builtins.property
    def job_id(self) -> typing.Optional[builtins.str]:
        '''(experimental) The primary job id.

        :default: "build"

        :stability: experimental
        '''
        result = self._values.get("job_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def triggers(self) -> typing.Optional["_workflows_2b7f1587.Triggers"]:
        '''(experimental) The triggers for the workflow.

        :default: - by default workflows can only be triggered by manually.

        :stability: experimental
        '''
        result = self._values.get("triggers")
        return typing.cast(typing.Optional["_workflows_2b7f1587.Triggers"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "TaskWorkflowOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.UploadArtifactOptions",
    jsii_struct_bases=[_workflows_2b7f1587.JobStepConfiguration],
    name_mapping={
        "env": "env",
        "id": "id",
        "if_": "if",
        "name": "name",
        "shell": "shell",
        "working_directory": "workingDirectory",
        "background": "background",
        "cancel": "cancel",
        "continue_on_error": "continueOnError",
        "parallel": "parallel",
        "timeout_minutes": "timeoutMinutes",
        "wait": "wait",
        "wait_all": "waitAll",
        "with_": "with",
    },
)
class UploadArtifactOptions(_workflows_2b7f1587.JobStepConfiguration):
    def __init__(
        self,
        *,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        with_: typing.Union["UploadArtifactWith", typing.Dict[builtins.str, typing.Any]],
    ) -> None:
        '''
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param with_: (experimental) Options for ``upload-artifact``.

        :stability: experimental
        '''
        if isinstance(with_, dict):
            with_ = UploadArtifactWith(**with_)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__76a6b70b748b84dc156557f2c93bcd7ad0f6ba6fe077270e3f296f69c7430295)
            check_type(argname="argument env", value=env, expected_type=type_hints["env"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument if_", value=if_, expected_type=type_hints["if_"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument shell", value=shell, expected_type=type_hints["shell"])
            check_type(argname="argument working_directory", value=working_directory, expected_type=type_hints["working_directory"])
            check_type(argname="argument background", value=background, expected_type=type_hints["background"])
            check_type(argname="argument cancel", value=cancel, expected_type=type_hints["cancel"])
            check_type(argname="argument continue_on_error", value=continue_on_error, expected_type=type_hints["continue_on_error"])
            check_type(argname="argument parallel", value=parallel, expected_type=type_hints["parallel"])
            check_type(argname="argument timeout_minutes", value=timeout_minutes, expected_type=type_hints["timeout_minutes"])
            check_type(argname="argument wait", value=wait, expected_type=type_hints["wait"])
            check_type(argname="argument wait_all", value=wait_all, expected_type=type_hints["wait_all"])
            check_type(argname="argument with_", value=with_, expected_type=type_hints["with_"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "with_": with_,
        }
        if env is not None:
            self._values["env"] = env
        if id is not None:
            self._values["id"] = id
        if if_ is not None:
            self._values["if_"] = if_
        if name is not None:
            self._values["name"] = name
        if shell is not None:
            self._values["shell"] = shell
        if working_directory is not None:
            self._values["working_directory"] = working_directory
        if background is not None:
            self._values["background"] = background
        if cancel is not None:
            self._values["cancel"] = cancel
        if continue_on_error is not None:
            self._values["continue_on_error"] = continue_on_error
        if parallel is not None:
            self._values["parallel"] = parallel
        if timeout_minutes is not None:
            self._values["timeout_minutes"] = timeout_minutes
        if wait is not None:
            self._values["wait"] = wait
        if wait_all is not None:
            self._values["wait_all"] = wait_all

    @builtins.property
    def env(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Sets environment variables for steps to use in the runner environment.

        You can also set environment variables for the entire workflow or a job.

        :stability: experimental
        '''
        result = self._values.get("env")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def id(self) -> typing.Optional[builtins.str]:
        '''(experimental) A unique identifier for the step.

        You can use the id to reference the
        step in contexts.

        :stability: experimental
        '''
        result = self._values.get("id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def if_(self) -> typing.Optional[builtins.str]:
        '''(experimental) You can use the if conditional to prevent a job from running unless a condition is met.

        You can use any supported context and expression to
        create a conditional.

        :stability: experimental
        '''
        result = self._values.get("if_")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) A name for your step to display on GitHub.

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def shell(self) -> typing.Optional[builtins.str]:
        '''(experimental) Overrides the default shell settings in the runner's operating system and the job's default.

        Refer to GitHub documentation for allowed values.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsshell
        :stability: experimental
        '''
        result = self._values.get("shell")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def working_directory(self) -> typing.Optional[builtins.str]:
        '''(experimental) Specifies a working directory for a step.

        Overrides a job's working directory.

        :stability: experimental
        '''
        result = self._values.get("working_directory")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def background(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish.

        Use for long-running processes, such as
        databases, servers, or monitoring tasks, that need to run alongside other
        steps.

        Synchronize with background steps later using ``wait`` or ``waitAll``, or
        stop them with ``cancel``. Give the step an ``id`` so it can be referenced.

        A maximum of 10 background steps can run concurrently in a single job;
        additional background steps are queued until a slot is free.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsbackground
        :stability: experimental
        '''
        result = self._values.get("background")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def cancel(self) -> typing.Optional[builtins.str]:
        '''(experimental) Gracefully terminates a running background step, referenced by its ``id``.

        The runner sends the step's process a termination signal (SIGTERM) so it
        can clean up, and forcibly stops it (SIGKILL) if it does not exit within
        a short grace period.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepscancel
        :stability: experimental
        '''
        result = self._values.get("cancel")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def continue_on_error(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Prevents a job from failing when a step fails.

        Set to true to allow a job
        to pass when this step fails.

        :stability: experimental
        '''
        result = self._values.get("continue_on_error")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def parallel(self) -> typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]]:
        '''(experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing.

        This is shorthand for declaring each step with
        ``background: true`` followed by a ``wait`` step.

        Use this when you have a self-contained group of independent steps that
        can all run at the same time and don't need to be referenced
        individually. Use ``background`` instead when you need finer control, such
        as starting a long-running process that stays up while later steps run.

        Each step in the group is subject to the same 10-step concurrency limit
        as other background steps. Cannot be used inside a composite action.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepsparallel
        :stability: experimental
        '''
        result = self._values.get("parallel")
        return typing.cast(typing.Optional[typing.List["_workflows_2b7f1587.JobStep"]], result)

    @builtins.property
    def timeout_minutes(self) -> typing.Optional[jsii.Number]:
        '''(experimental) The maximum number of minutes to run the step before killing the process.

        :stability: experimental
        '''
        result = self._values.get("timeout_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def wait(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for.

        This step performs no work itself; it only blocks until the referenced
        background steps finish. If a referenced background step failed, the
        ``wait`` step fails too.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait
        :stability: experimental
        '''
        result = self._values.get("wait")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def wait_all(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Pauses the job until all active background steps complete.

        Fails if any
        of the background steps it waits on failed, unless ``continueOnError`` is
        set on this step.

        :see: https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#jobsjob_idstepswait-all
        :stability: experimental
        '''
        result = self._values.get("wait_all")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def with_(self) -> "UploadArtifactWith":
        '''(experimental) Options for ``upload-artifact``.

        :stability: experimental
        '''
        result = self._values.get("with_")
        assert result is not None, "Required property 'with_' is missing"
        return typing.cast("UploadArtifactWith", result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "UploadArtifactOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.UploadArtifactWith",
    jsii_struct_bases=[],
    name_mapping={
        "path": "path",
        "compression_level": "compressionLevel",
        "if_no_files_found": "ifNoFilesFound",
        "include_hidden_files": "includeHiddenFiles",
        "name": "name",
        "overwrite": "overwrite",
        "retention_days": "retentionDays",
    },
)
class UploadArtifactWith:
    def __init__(
        self,
        *,
        path: builtins.str,
        compression_level: typing.Optional[jsii.Number] = None,
        if_no_files_found: typing.Optional[builtins.str] = None,
        include_hidden_files: typing.Optional[builtins.bool] = None,
        name: typing.Optional[builtins.str] = None,
        overwrite: typing.Optional[builtins.bool] = None,
        retention_days: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param path: (experimental) A file, directory or wildcard pattern that describes what to upload.
        :param compression_level: (experimental) The level of compression for Zlib to be applied to the artifact archive. The value can range from 0 to 9. For large files that are not easily compressed, a value of 0 is recommended for significantly faster uploads. Default: 6
        :param if_no_files_found: (experimental) The desired behavior if no files are found using the provided path. Available Options: warn: Output a warning but do not fail the action error: Fail the action with an error message ignore: Do not output any warnings or errors, the action does not fail Default: "warn"
        :param include_hidden_files: (experimental) Whether to include hidden files in the provided path in the artifact. The file contents of any hidden files in the path should be validated before enabled this to avoid uploading sensitive information. Default: false
        :param name: (experimental) Name of the artifact to upload. Default: "artifact"
        :param overwrite: (experimental) Whether action should overwrite an existing artifact with the same name (should one exist). Introduced in v4 and represents a breaking change from the behavior of the v3 action. To maintain backwards compatibility with existing, this should be set the ``true`` (the default). Default: true
        :param retention_days: (experimental) Duration after which artifact will expire in days. 0 means using default repository retention. Minimum 1 day. Maximum 90 days unless changed from the repository settings page. Default: - The default repository retention

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ffa4e677bfd1bdf4c5e45f5ff5e0b2a238422bb1e8bf6bcf6bbbf0ff20e00005)
            check_type(argname="argument path", value=path, expected_type=type_hints["path"])
            check_type(argname="argument compression_level", value=compression_level, expected_type=type_hints["compression_level"])
            check_type(argname="argument if_no_files_found", value=if_no_files_found, expected_type=type_hints["if_no_files_found"])
            check_type(argname="argument include_hidden_files", value=include_hidden_files, expected_type=type_hints["include_hidden_files"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument overwrite", value=overwrite, expected_type=type_hints["overwrite"])
            check_type(argname="argument retention_days", value=retention_days, expected_type=type_hints["retention_days"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "path": path,
        }
        if compression_level is not None:
            self._values["compression_level"] = compression_level
        if if_no_files_found is not None:
            self._values["if_no_files_found"] = if_no_files_found
        if include_hidden_files is not None:
            self._values["include_hidden_files"] = include_hidden_files
        if name is not None:
            self._values["name"] = name
        if overwrite is not None:
            self._values["overwrite"] = overwrite
        if retention_days is not None:
            self._values["retention_days"] = retention_days

    @builtins.property
    def path(self) -> builtins.str:
        '''(experimental) A file, directory or wildcard pattern that describes what to upload.

        :stability: experimental
        '''
        result = self._values.get("path")
        assert result is not None, "Required property 'path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def compression_level(self) -> typing.Optional[jsii.Number]:
        '''(experimental) The level of compression for Zlib to be applied to the artifact archive.

        The value can range from 0 to 9.
        For large files that are not easily compressed, a value of 0 is recommended for significantly faster uploads.

        :default: 6

        :stability: experimental
        '''
        result = self._values.get("compression_level")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def if_no_files_found(self) -> typing.Optional[builtins.str]:
        '''(experimental) The desired behavior if no files are found using the provided path.

        Available Options:
        warn: Output a warning but do not fail the action
        error: Fail the action with an error message
        ignore: Do not output any warnings or errors, the action does not fail

        :default: "warn"

        :stability: experimental
        '''
        result = self._values.get("if_no_files_found")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def include_hidden_files(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether to include hidden files in the provided path in the artifact.

        The file contents of any hidden files in the path should be validated before enabled this to avoid uploading sensitive information.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("include_hidden_files")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the artifact to upload.

        :default: "artifact"

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def overwrite(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether action should overwrite an existing artifact with the same name (should one exist).

        Introduced in v4 and represents a breaking change from the behavior of the v3 action.
        To maintain backwards compatibility with existing, this should be set the ``true`` (the default).

        :default: true

        :stability: experimental
        '''
        result = self._values.get("overwrite")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def retention_days(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Duration after which artifact will expire in days. 0 means using default repository retention.

        Minimum 1 day.
        Maximum 90 days unless changed from the repository settings page.

        :default: - The default repository retention

        :stability: experimental
        '''
        result = self._values.get("retention_days")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "UploadArtifactWith(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.github.UploadGitPatchOptions",
    jsii_struct_bases=[],
    name_mapping={
        "output_name": "outputName",
        "step_id": "stepId",
        "mutation_error": "mutationError",
        "patch_file": "patchFile",
        "step_name": "stepName",
    },
)
class UploadGitPatchOptions:
    def __init__(
        self,
        *,
        output_name: builtins.str,
        step_id: builtins.str,
        mutation_error: typing.Optional[builtins.str] = None,
        patch_file: typing.Optional[builtins.str] = None,
        step_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for ``uploadGitPatch``.

        :param output_name: (experimental) The name of the output to emit. It will be set to ``true`` if there was a diff.
        :param step_id: (experimental) The step ID which produces the output which indicates if a patch was created.
        :param mutation_error: (experimental) Fail if a mutation was found and print this error message. Default: - do not fail upon mutation
        :param patch_file: (experimental) The name of the artifact the patch is stored as. Default: ".repo.patch"
        :param step_name: (experimental) The name of the step. Default: "Find mutations"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__44834a10372a9e24aeb2cd31c9103944ca6f9b5f985d1986a7fcf267c04e9498)
            check_type(argname="argument output_name", value=output_name, expected_type=type_hints["output_name"])
            check_type(argname="argument step_id", value=step_id, expected_type=type_hints["step_id"])
            check_type(argname="argument mutation_error", value=mutation_error, expected_type=type_hints["mutation_error"])
            check_type(argname="argument patch_file", value=patch_file, expected_type=type_hints["patch_file"])
            check_type(argname="argument step_name", value=step_name, expected_type=type_hints["step_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "output_name": output_name,
            "step_id": step_id,
        }
        if mutation_error is not None:
            self._values["mutation_error"] = mutation_error
        if patch_file is not None:
            self._values["patch_file"] = patch_file
        if step_name is not None:
            self._values["step_name"] = step_name

    @builtins.property
    def output_name(self) -> builtins.str:
        '''(experimental) The name of the output to emit.

        It will be set to ``true`` if there was a diff.

        :stability: experimental
        '''
        result = self._values.get("output_name")
        assert result is not None, "Required property 'output_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def step_id(self) -> builtins.str:
        '''(experimental) The step ID which produces the output which indicates if a patch was created.

        :stability: experimental
        '''
        result = self._values.get("step_id")
        assert result is not None, "Required property 'step_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def mutation_error(self) -> typing.Optional[builtins.str]:
        '''(experimental) Fail if a mutation was found and print this error message.

        :default: - do not fail upon mutation

        :stability: experimental
        '''
        result = self._values.get("mutation_error")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def patch_file(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the artifact the patch is stored as.

        :default: ".repo.patch"

        :stability: experimental
        '''
        result = self._values.get("patch_file")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def step_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the step.

        :default: "Find mutations"

        :stability: experimental
        '''
        result = self._values.get("step_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "UploadGitPatchOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.github.VersioningStrategy")
class VersioningStrategy(enum.Enum):
    '''(experimental) The strategy to use when edits manifest and lock files.

    :stability: experimental
    '''

    LOCKFILE_ONLY = "LOCKFILE_ONLY"
    '''(experimental) Only create pull requests to update lockfiles updates.

    Ignore any new
    versions that would require package manifest changes.

    :stability: experimental
    '''
    AUTO = "AUTO"
    '''(experimental) - For apps, the version requirements are increased.

    - For libraries, the range of versions is widened.

    :stability: experimental
    '''
    WIDEN = "WIDEN"
    '''(experimental) Relax the version requirement to include both the new and old version, when possible.

    :stability: experimental
    '''
    INCREASE = "INCREASE"
    '''(experimental) Always increase the version requirement to match the new version.

    :stability: experimental
    '''
    INCREASE_IF_NECESSARY = "INCREASE_IF_NECESSARY"
    '''(experimental) Increase the version requirement only when required by the new version.

    :stability: experimental
    '''


class WorkflowActions(
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.github.WorkflowActions",
):
    '''(experimental) A set of utility functions for creating GitHub actions in workflows.

    :stability: experimental
    '''

    def __init__(self) -> None:
        '''
        :stability: experimental
        '''
        jsii.create(self.__class__, self, [])

    @jsii.member(jsii_name="checkoutWithPatch")
    @builtins.classmethod
    def checkout_with_patch(
        cls,
        *,
        patch_file: typing.Optional[builtins.str] = None,
        allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
        fetch_depth: typing.Optional[jsii.Number] = None,
        lfs: typing.Optional[builtins.bool] = None,
        path: typing.Optional[builtins.str] = None,
        ref: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        submodules: typing.Optional["CheckoutSubmodules"] = None,
        token: typing.Optional[builtins.str] = None,
    ) -> typing.List["_workflows_2b7f1587.JobStep"]:
        '''(experimental) Checks out a repository and applies a git patch that was created using ``uploadGitPatch``.

        :param patch_file: (experimental) The name of the artifact the patch is stored as. Default: ".repo.patch"
        :param allow_unsafe_pr_checkout: (experimental) Allow checking out code from a fork pull request in a ``workflow_run`` workflow. Only enable this if the workflow never executes the checked out code. Default: false
        :param fetch_depth: (experimental) Number of commits to fetch. 0 indicates all history for all branches and tags. Default: 1
        :param lfs: (experimental) Whether LFS is enabled for the GitHub repository. Default: false
        :param path: (experimental) Relative path under $GITHUB_WORKSPACE to place the repository. Default: - $GITHUB_WORKSPACE
        :param ref: (experimental) Branch or tag name. Default: - the default branch is implicitly used
        :param repository: (experimental) The repository (owner/repo) to use. Default: - the default repository is implicitly used
        :param submodules: (experimental) Whether to checkout Git submodules. Default: CheckoutSubmodules.DISABLED
        :param token: (experimental) A GitHub token to use when checking out the repository. If the intent is to push changes back to the branch, then you must use a PAT with ``repo`` (and possibly ``workflows``) permissions. Default: - the default GITHUB_TOKEN is implicitly used

        :return: Job steps

        :stability: experimental
        '''
        options = CheckoutWithPatchOptions(
            patch_file=patch_file,
            allow_unsafe_pr_checkout=allow_unsafe_pr_checkout,
            fetch_depth=fetch_depth,
            lfs=lfs,
            path=path,
            ref=ref,
            repository=repository,
            submodules=submodules,
            token=token,
        )

        return typing.cast(typing.List["_workflows_2b7f1587.JobStep"], jsii.sinvoke(cls, "checkoutWithPatch", [options]))

    @jsii.member(jsii_name="createPullRequest")
    @builtins.classmethod
    def create_pull_request(
        cls,
        *,
        pull_request_description: builtins.str,
        pull_request_title: builtins.str,
        workflow_name: builtins.str,
        add_paths: typing.Optional[typing.Sequence[builtins.str]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        base_branch: typing.Optional[builtins.str] = None,
        branch_name: typing.Optional[builtins.str] = None,
        credentials: typing.Optional["GithubCredentials"] = None,
        delete_branch: typing.Optional[builtins.bool] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        signoff: typing.Optional[builtins.bool] = None,
        step_id: typing.Optional[builtins.str] = None,
        step_name: typing.Optional[builtins.str] = None,
    ) -> typing.List["_workflows_2b7f1587.JobStep"]:
        '''(experimental) A step that creates a pull request based on the current repo state.

        :param pull_request_description: (experimental) Description added to the pull request. Providence information are automatically added.
        :param pull_request_title: (experimental) The full title used to create the pull request. If PR titles are validated in this repo, the title should comply with the respective rules.
        :param workflow_name: (experimental) The name of the workflow that will create the PR.
        :param add_paths: (experimental) Paths to add to the commit, mapping to the action's ``add-paths`` input. Default: - all paths
        :param assignees: (experimental) Assignees to add on the PR. Default: - no assignees
        :param base_branch: (experimental) Sets the pull request base branch. Default: - The branch checked out in the workflow.
        :param branch_name: (experimental) The pull request branch name. Default: ``github-actions/${options.workflowName}``
        :param credentials: (experimental) The job credentials used to create the pull request. Provided credentials must have permissions to create a pull request on the repository.
        :param delete_branch: (experimental) Whether to delete the pull request branch when the pull request is closed, mapping to the action's ``delete-branch`` input. Default: false
        :param git_identity: (experimental) The git identity used to create the commit. Default: - default GitHub Actions user
        :param labels: (experimental) Labels to apply on the PR. Default: - no labels.
        :param signoff: (experimental) Add Signed-off-by line by the committer at the end of the commit log message. Default: true
        :param step_id: (experimental) The step ID which produces the output which indicates if a patch was created. Default: "create_pr"
        :param step_name: (experimental) The name of the step displayed on GitHub. Default: "Create Pull Request"

        :return: Job steps

        :stability: experimental
        '''
        options = CreatePullRequestOptions(
            pull_request_description=pull_request_description,
            pull_request_title=pull_request_title,
            workflow_name=workflow_name,
            add_paths=add_paths,
            assignees=assignees,
            base_branch=base_branch,
            branch_name=branch_name,
            credentials=credentials,
            delete_branch=delete_branch,
            git_identity=git_identity,
            labels=labels,
            signoff=signoff,
            step_id=step_id,
            step_name=step_name,
        )

        return typing.cast(typing.List["_workflows_2b7f1587.JobStep"], jsii.sinvoke(cls, "createPullRequest", [options]))

    @jsii.member(jsii_name="uploadGitPatch")
    @builtins.classmethod
    def upload_git_patch(
        cls,
        *,
        output_name: builtins.str,
        step_id: builtins.str,
        mutation_error: typing.Optional[builtins.str] = None,
        patch_file: typing.Optional[builtins.str] = None,
        step_name: typing.Optional[builtins.str] = None,
    ) -> typing.List["_workflows_2b7f1587.JobStep"]:
        '''(experimental) Creates a .patch file from the current git diff and uploads it as an artifact. Use ``checkoutWithPatch`` to download and apply in another job.

        If a patch was uploaded, the action can optionally fail the job.

        :param output_name: (experimental) The name of the output to emit. It will be set to ``true`` if there was a diff.
        :param step_id: (experimental) The step ID which produces the output which indicates if a patch was created.
        :param mutation_error: (experimental) Fail if a mutation was found and print this error message. Default: - do not fail upon mutation
        :param patch_file: (experimental) The name of the artifact the patch is stored as. Default: ".repo.patch"
        :param step_name: (experimental) The name of the step. Default: "Find mutations"

        :return: Job steps

        :stability: experimental
        '''
        options = UploadGitPatchOptions(
            output_name=output_name,
            step_id=step_id,
            mutation_error=mutation_error,
            patch_file=patch_file,
            step_name=step_name,
        )

        return typing.cast(typing.List["_workflows_2b7f1587.JobStep"], jsii.sinvoke(cls, "uploadGitPatch", [options]))


class WorkflowJobs(metaclass=jsii.JSIIMeta, jsii_type="projen.github.WorkflowJobs"):
    '''(experimental) A set of utility functions for creating jobs in GitHub Workflows.

    :stability: experimental
    '''

    def __init__(self) -> None:
        '''
        :stability: experimental
        '''
        jsii.create(self.__class__, self, [])

    @jsii.member(jsii_name="pullRequestFromPatch")
    @builtins.classmethod
    def pull_request_from_patch(
        cls,
        *,
        patch: typing.Union["PullRequestPatchSource", typing.Dict[builtins.str, typing.Any]],
        job_name: typing.Optional[builtins.str] = None,
        runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
        runs_on_group: typing.Optional[typing.Union["_projen_04054675.GroupRunnerOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pull_request_description: builtins.str,
        pull_request_title: builtins.str,
        workflow_name: builtins.str,
        add_paths: typing.Optional[typing.Sequence[builtins.str]] = None,
        assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
        base_branch: typing.Optional[builtins.str] = None,
        branch_name: typing.Optional[builtins.str] = None,
        credentials: typing.Optional["GithubCredentials"] = None,
        delete_branch: typing.Optional[builtins.bool] = None,
        git_identity: typing.Optional[typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]]] = None,
        labels: typing.Optional[typing.Sequence[builtins.str]] = None,
        signoff: typing.Optional[builtins.bool] = None,
        step_id: typing.Optional[builtins.str] = None,
        step_name: typing.Optional[builtins.str] = None,
    ) -> "_workflows_2b7f1587.Job":
        '''(experimental) Creates a pull request with the changes of a patch file.

        :param patch: (experimental) Information about the patch that is used to create the pull request.
        :param job_name: (experimental) The name of the job displayed on GitHub. Default: "Create Pull Request"
        :param runs_on: (experimental) Github Runner selection labels. Default: ["ubuntu-latest"]
        :param runs_on_group: (experimental) Github Runner Group selection options.
        :param pull_request_description: (experimental) Description added to the pull request. Providence information are automatically added.
        :param pull_request_title: (experimental) The full title used to create the pull request. If PR titles are validated in this repo, the title should comply with the respective rules.
        :param workflow_name: (experimental) The name of the workflow that will create the PR.
        :param add_paths: (experimental) Paths to add to the commit, mapping to the action's ``add-paths`` input. Default: - all paths
        :param assignees: (experimental) Assignees to add on the PR. Default: - no assignees
        :param base_branch: (experimental) Sets the pull request base branch. Default: - The branch checked out in the workflow.
        :param branch_name: (experimental) The pull request branch name. Default: ``github-actions/${options.workflowName}``
        :param credentials: (experimental) The job credentials used to create the pull request. Provided credentials must have permissions to create a pull request on the repository.
        :param delete_branch: (experimental) Whether to delete the pull request branch when the pull request is closed, mapping to the action's ``delete-branch`` input. Default: false
        :param git_identity: (experimental) The git identity used to create the commit. Default: - default GitHub Actions user
        :param labels: (experimental) Labels to apply on the PR. Default: - no labels.
        :param signoff: (experimental) Add Signed-off-by line by the committer at the end of the commit log message. Default: true
        :param step_id: (experimental) The step ID which produces the output which indicates if a patch was created. Default: "create_pr"
        :param step_name: (experimental) The name of the step displayed on GitHub. Default: "Create Pull Request"

        :return: Job

        :stability: experimental
        '''
        options = PullRequestFromPatchOptions(
            patch=patch,
            job_name=job_name,
            runs_on=runs_on,
            runs_on_group=runs_on_group,
            pull_request_description=pull_request_description,
            pull_request_title=pull_request_title,
            workflow_name=workflow_name,
            add_paths=add_paths,
            assignees=assignees,
            base_branch=base_branch,
            branch_name=branch_name,
            credentials=credentials,
            delete_branch=delete_branch,
            git_identity=git_identity,
            labels=labels,
            signoff=signoff,
            step_id=step_id,
            step_name=step_name,
        )

        return typing.cast("_workflows_2b7f1587.Job", jsii.sinvoke(cls, "pullRequestFromPatch", [options]))


class WorkflowSteps(metaclass=jsii.JSIIMeta, jsii_type="projen.github.WorkflowSteps"):
    '''(experimental) A collection of very commonly used, individual, GitHub Workflow Job steps.

    :stability: experimental
    '''

    def __init__(self) -> None:
        '''
        :stability: experimental
        '''
        jsii.create(self.__class__, self, [])

    @jsii.member(jsii_name="checkout")
    @builtins.classmethod
    def checkout(
        cls,
        *,
        with_: typing.Optional[typing.Union["CheckoutWith", typing.Dict[builtins.str, typing.Any]]] = None,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> "_workflows_2b7f1587.JobStep":
        '''(experimental) Checks out a repository.

        :param with_: (experimental) Options for ``checkout``.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :return: A JobStep that checks out a repository

        :stability: experimental
        '''
        options = CheckoutOptions(
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast("_workflows_2b7f1587.JobStep", jsii.sinvoke(cls, "checkout", [options]))

    @jsii.member(jsii_name="downloadArtifact")
    @builtins.classmethod
    def download_artifact(
        cls,
        *,
        with_: typing.Union["DownloadArtifactWith", typing.Dict[builtins.str, typing.Any]],
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> "_workflows_2b7f1587.JobStep":
        '''(experimental) Downloads an artifact.

        :param with_: (experimental) Options for ``download-artifact``.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :return: A JobStep that downloads an artifact

        :stability: experimental
        '''
        options = DownloadArtifactOptions(
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast("_workflows_2b7f1587.JobStep", jsii.sinvoke(cls, "downloadArtifact", [options]))

    @jsii.member(jsii_name="setupGitIdentity")
    @builtins.classmethod
    def setup_git_identity(
        cls,
        *,
        git_identity: typing.Union["GitIdentity", typing.Dict[builtins.str, typing.Any]],
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> "_workflows_2b7f1587.JobStep":
        '''(experimental) Configures the git identity (user name and email).

        :param git_identity: (experimental) The identity to use.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :return: Job step that configures the provided git identity

        :stability: experimental
        '''
        options = SetupGitIdentityOptions(
            git_identity=git_identity,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast("_workflows_2b7f1587.JobStep", jsii.sinvoke(cls, "setupGitIdentity", [options]))

    @jsii.member(jsii_name="tagExists")
    @builtins.classmethod
    def tag_exists(
        cls,
        tag: builtins.str,
        *,
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> "_workflows_2b7f1587.JobStep":
        '''(experimental) Checks if a tag exists.

        Requires a checkout step to have been run before this step with "fetch-depth" set to "0".

        Outputs:

        - ``exists``: A string value of 'true' or 'false' indicating if the tag exists.

        :param tag: The tag to check. You may use valid bash code instead of a literal string in this field.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :return: Job step that checks if the provided tag exists

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__696566a4c593a7173649d5eeaadb52edb8460487e95d469374dc3c01f621dc72)
            check_type(argname="argument tag", value=tag, expected_type=type_hints["tag"])
        options = _workflows_2b7f1587.JobStepConfiguration(
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast("_workflows_2b7f1587.JobStep", jsii.sinvoke(cls, "tagExists", [tag, options]))

    @jsii.member(jsii_name="uploadArtifact")
    @builtins.classmethod
    def upload_artifact(
        cls,
        *,
        with_: typing.Union["UploadArtifactWith", typing.Dict[builtins.str, typing.Any]],
        background: typing.Optional[builtins.bool] = None,
        cancel: typing.Optional[builtins.str] = None,
        continue_on_error: typing.Optional[builtins.bool] = None,
        parallel: typing.Optional[typing.Sequence[typing.Union["_workflows_2b7f1587.JobStep", typing.Dict[builtins.str, typing.Any]]]] = None,
        timeout_minutes: typing.Optional[jsii.Number] = None,
        wait: typing.Optional[typing.Sequence[builtins.str]] = None,
        wait_all: typing.Optional[builtins.bool] = None,
        env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        id: typing.Optional[builtins.str] = None,
        if_: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        shell: typing.Optional[builtins.str] = None,
        working_directory: typing.Optional[builtins.str] = None,
    ) -> "_workflows_2b7f1587.JobStep":
        '''(experimental) Uploads an artifact.

        :param with_: (experimental) Options for ``upload-artifact``.
        :param background: (experimental) Runs a step asynchronously so the job continues to the next step without waiting for it to finish. Use for long-running processes, such as databases, servers, or monitoring tasks, that need to run alongside other steps. Synchronize with background steps later using ``wait`` or ``waitAll``, or stop them with ``cancel``. Give the step an ``id`` so it can be referenced. A maximum of 10 background steps can run concurrently in a single job; additional background steps are queued until a slot is free.
        :param cancel: (experimental) Gracefully terminates a running background step, referenced by its ``id``. The runner sends the step's process a termination signal (SIGTERM) so it can clean up, and forcibly stops it (SIGKILL) if it does not exit within a short grace period.
        :param continue_on_error: (experimental) Prevents a job from failing when a step fails. Set to true to allow a job to pass when this step fails.
        :param parallel: (experimental) Runs a group of steps concurrently, then waits for all of them to finish before continuing. This is shorthand for declaring each step with ``background: true`` followed by a ``wait`` step. Use this when you have a self-contained group of independent steps that can all run at the same time and don't need to be referenced individually. Use ``background`` instead when you need finer control, such as starting a long-running process that stays up while later steps run. Each step in the group is subject to the same 10-step concurrency limit as other background steps. Cannot be used inside a composite action.
        :param timeout_minutes: (experimental) The maximum number of minutes to run the step before killing the process.
        :param wait: (experimental) Pauses the job until one or more background steps complete. Provide the ``id``s of the background steps to wait for. This step performs no work itself; it only blocks until the referenced background steps finish. If a referenced background step failed, the ``wait`` step fails too.
        :param wait_all: (experimental) Pauses the job until all active background steps complete. Fails if any of the background steps it waits on failed, unless ``continueOnError`` is set on this step.
        :param env: (experimental) Sets environment variables for steps to use in the runner environment. You can also set environment variables for the entire workflow or a job.
        :param id: (experimental) A unique identifier for the step. You can use the id to reference the step in contexts.
        :param if_: (experimental) You can use the if conditional to prevent a job from running unless a condition is met. You can use any supported context and expression to create a conditional.
        :param name: (experimental) A name for your step to display on GitHub.
        :param shell: (experimental) Overrides the default shell settings in the runner's operating system and the job's default. Refer to GitHub documentation for allowed values.
        :param working_directory: (experimental) Specifies a working directory for a step. Overrides a job's working directory.

        :return: A JobStep that uploads an artifact

        :stability: experimental
        '''
        options = UploadArtifactOptions(
            with_=with_,
            background=background,
            cancel=cancel,
            continue_on_error=continue_on_error,
            parallel=parallel,
            timeout_minutes=timeout_minutes,
            wait=wait,
            wait_all=wait_all,
            env=env,
            id=id,
            if_=if_,
            name=name,
            shell=shell,
            working_directory=working_directory,
        )

        return typing.cast("_workflows_2b7f1587.JobStep", jsii.sinvoke(cls, "uploadArtifact", [options]))


__all__ = [
    "ActionRefs",
    "AutoApprove",
    "AutoApproveOptions",
    "AutoMerge",
    "AutoMergeOptions",
    "AutoQueue",
    "AutoQueueOptions",
    "CheckoutOptions",
    "CheckoutSubmodules",
    "CheckoutWith",
    "CheckoutWithPatchOptions",
    "ConcurrencyOptions",
    "ContributorStatementOptions",
    "CreatePullRequestOptions",
    "Dependabot",
    "DependabotAllow",
    "DependabotCooldown",
    "DependabotGroup",
    "DependabotGroupAppliesTo",
    "DependabotGroupDependencyType",
    "DependabotGroupUpdateType",
    "DependabotIgnore",
    "DependabotOptions",
    "DependabotRegistry",
    "DependabotRegistryType",
    "DependabotScheduleInterval",
    "DependencyReview",
    "DependencyReviewOptions",
    "DownloadArtifactOptions",
    "DownloadArtifactWith",
    "GitHub",
    "GitHubActionsProvider",
    "GitHubOptions",
    "GitHubProject",
    "GitHubProjectOptions",
    "GitIdentity",
    "GithubCredentials",
    "GithubCredentialsAppOptions",
    "GithubCredentialsPersonalAccessTokenOptions",
    "GithubWorkflow",
    "GithubWorkflowOptions",
    "IAddConditionsLater",
    "Kodiak",
    "KodiakApproveOptions",
    "KodiakAutomergeDependencies",
    "KodiakDependencyVersion",
    "KodiakMergeMessageOptions",
    "KodiakMergeOptions",
    "KodiakMessageBody",
    "KodiakMessageBodyType",
    "KodiakMessageTitle",
    "KodiakOptions",
    "KodiakUpdateOptions",
    "MergeMethod",
    "MergeQueue",
    "MergeQueueOptions",
    "Mergify",
    "MergifyCommitMessageFormat",
    "MergifyConditionalOperator",
    "MergifyOptions",
    "MergifyQueue",
    "MergifyRule",
    "PullRequestBackport",
    "PullRequestBackportOptions",
    "PullRequestFromPatchOptions",
    "PullRequestLint",
    "PullRequestLintOptions",
    "PullRequestLintTrigger",
    "PullRequestPatchSource",
    "PullRequestSource",
    "PullRequestSourceBranchOptions",
    "PullRequestSourceUsersOptions",
    "PullRequestTemplate",
    "PullRequestTemplateOptions",
    "SemanticTitleOptions",
    "SetupGitIdentityOptions",
    "Stale",
    "StaleBehavior",
    "StaleOptions",
    "TaskWorkflow",
    "TaskWorkflowJob",
    "TaskWorkflowJobOptions",
    "TaskWorkflowOptions",
    "UploadArtifactOptions",
    "UploadArtifactWith",
    "UploadGitPatchOptions",
    "VersioningStrategy",
    "WorkflowActions",
    "WorkflowJobs",
    "WorkflowSteps",
    "workflows",
]

# Type-checking-only imports for static analyzers (pyright/mypy).
# At runtime TYPE_CHECKING is False, preserving lazy loading.
if typing.TYPE_CHECKING:
    pass
    from . import workflows as workflows

publication.publish()

_SUBMODULES = {
    "workflows",
}

def __getattr__(name: str) -> object:
    if name in _SUBMODULES:
        mod = _importlib.import_module(f".{name}", __name__)
        globals()[name] = mod
        return mod
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

def __dir__() -> "list[str]":
    return [*__all__, *_SUBMODULES]

import sys as _sys
setattr(_sys.modules[__name__], "__getattr__", __getattr__)
setattr(_sys.modules[__name__], "__dir__", __dir__)

def _typecheckingstub__b9950225018303493365be2cb651e0d7d64a1e6439bed8efe63e4e98ab101e8a(
    github: GitHub,
    *,
    allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    credentials: typing.Optional[GithubCredentials] = None,
    label: typing.Optional[builtins.str] = None,
    secret: typing.Optional[builtins.str] = None,
    sources: typing.Optional[typing.Sequence[PullRequestSource]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b8023d0b7156c8eb2a1e3a8a12621b907db983d764ee63436bcf0af586b5f70(
    source: PullRequestSource,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f9c4613bc56be10f461d808c77225c1917fcd25ebccedbc39aa410ff163ca51(
    *,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    credentials: typing.Optional[GithubCredentials] = None,
    label: typing.Optional[builtins.str] = None,
    secret: typing.Optional[builtins.str] = None,
    sources: typing.Optional[typing.Sequence[PullRequestSource]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a125392ca9d07df0a091430c42a2b3667d34352f1988581c1a676ea6b97b23ee(
    github: GitHub,
    *,
    approved_reviews: typing.Optional[jsii.Number] = None,
    blocking_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    queue_name: typing.Optional[builtins.str] = None,
    rule_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7fc6f0a71e209ec5af66ae78f6e33286352ce740d2b4f5322d49235524925962(
    *conditions: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d31a0b1fd99df9d992f0152c47af38a540e5f5ced1936de9b0aa46f305ec5355(
    later: IAddConditionsLater,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a8ab02e50aae05e5a55d4a4adc4369d19ed7205ed83b7ca13d32b3d6250e676a(
    *,
    approved_reviews: typing.Optional[jsii.Number] = None,
    blocking_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    queue_name: typing.Optional[builtins.str] = None,
    rule_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d1a61bf6b1de263219ae71fb7c610ca1482abce41103e188b62ebe38e0314b58(
    scope: _constructs_77d1e7e8.IConstruct,
    *,
    allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    merge_method: typing.Optional[MergeMethod] = None,
    projen_credentials: typing.Optional[GithubCredentials] = None,
    target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f138097d225158d553505a4839bf1c114c4a0e41bc55b7d24234176015382a5d(
    *,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    allowed_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    merge_method: typing.Optional[MergeMethod] = None,
    projen_credentials: typing.Optional[GithubCredentials] = None,
    target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a17b4445d77135e079ad1d957d41f1a5ade398e6b6ba84b471b26b6adab221ac(
    *,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    with_: typing.Optional[typing.Union[CheckoutWith, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__57379070911f0df36ef38a23c138780de73f270c4e64ea8e6b7f4f128eb8ac6a(
    *,
    allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
    fetch_depth: typing.Optional[jsii.Number] = None,
    lfs: typing.Optional[builtins.bool] = None,
    path: typing.Optional[builtins.str] = None,
    ref: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    submodules: typing.Optional[CheckoutSubmodules] = None,
    token: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c7405ea05e49b1f743e00dc103618fbd659c979bbec234492b8928ed6cf37e9b(
    *,
    allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
    fetch_depth: typing.Optional[jsii.Number] = None,
    lfs: typing.Optional[builtins.bool] = None,
    path: typing.Optional[builtins.str] = None,
    ref: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    submodules: typing.Optional[CheckoutSubmodules] = None,
    token: typing.Optional[builtins.str] = None,
    patch_file: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c4114f6f3330f94beb00dba1183281a663b31179a714c1f1412277b784153015(
    *,
    cancel_in_progress: typing.Optional[builtins.bool] = None,
    group: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4bf4a36aad325b457168493fe21f1efbc534c83e8685d03341390fcbf3d1c0bc(
    *,
    exempt_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    exempt_users: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__42dbc4c6e52abbc74605066eb4f3323d0948617836847a6b99285ed9034e48d7(
    *,
    pull_request_description: builtins.str,
    pull_request_title: builtins.str,
    workflow_name: builtins.str,
    add_paths: typing.Optional[typing.Sequence[builtins.str]] = None,
    assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
    base_branch: typing.Optional[builtins.str] = None,
    branch_name: typing.Optional[builtins.str] = None,
    credentials: typing.Optional[GithubCredentials] = None,
    delete_branch: typing.Optional[builtins.bool] = None,
    git_identity: typing.Optional[typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]]] = None,
    labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    signoff: typing.Optional[builtins.bool] = None,
    step_id: typing.Optional[builtins.str] = None,
    step_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2caae883697ce14c090e89c8fd0dbbab7e7c0f31d6d4d66311f05a6793bd9e92(
    github: GitHub,
    *,
    allow: typing.Optional[typing.Sequence[typing.Union[DependabotAllow, typing.Dict[builtins.str, typing.Any]]]] = None,
    assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
    cooldown: typing.Optional[typing.Union[DependabotCooldown, typing.Dict[builtins.str, typing.Any]]] = None,
    groups: typing.Optional[typing.Mapping[builtins.str, typing.Union[DependabotGroup, typing.Dict[builtins.str, typing.Any]]]] = None,
    ignore: typing.Optional[typing.Sequence[typing.Union[DependabotIgnore, typing.Dict[builtins.str, typing.Any]]]] = None,
    ignore_projen: typing.Optional[builtins.bool] = None,
    labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    open_pull_requests_limit: typing.Optional[jsii.Number] = None,
    registries: typing.Optional[typing.Mapping[builtins.str, typing.Union[DependabotRegistry, typing.Dict[builtins.str, typing.Any]]]] = None,
    reviewers: typing.Optional[typing.Sequence[builtins.str]] = None,
    schedule_interval: typing.Optional[DependabotScheduleInterval] = None,
    target_branch: typing.Optional[builtins.str] = None,
    versioning_strategy: typing.Optional[VersioningStrategy] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f6be8925f643f55a433390fc13649104d3b8fc8654622add1c5222d49b92a79(
    dependency_name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7691a54ace72067f7bae441e5ddeb589e23479b335d208490ece30b03e170d02(
    dependency_name: builtins.str,
    *versions: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__95f7e72bd3f0d0b83df633a27522aaab6cab1baeaf4b90de44beff99283e2be2(
    *,
    dependency_name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__668dcc7d83ed6999074523659402b5e391317ab3cfed4e3e1e323aa22ea1c3cf(
    *,
    default_days: typing.Optional[jsii.Number] = None,
    exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
    include: typing.Optional[typing.Sequence[builtins.str]] = None,
    semver_major_days: typing.Optional[jsii.Number] = None,
    semver_minor_days: typing.Optional[jsii.Number] = None,
    semver_patch_days: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97650f1e1a170d34a5bd50211445090d04d890ec494749c1eb3f5a1fabbec7d4(
    *,
    patterns: typing.Sequence[builtins.str],
    applies_to: typing.Optional[DependabotGroupAppliesTo] = None,
    dependency_type: typing.Optional[DependabotGroupDependencyType] = None,
    exclude_patterns: typing.Optional[typing.Sequence[builtins.str]] = None,
    update_types: typing.Optional[typing.Sequence[DependabotGroupUpdateType]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e56f402ddf44883464ec12efeaccc97a7e042d533028c01db1fcda57dd3859c8(
    *,
    dependency_name: builtins.str,
    versions: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d0078e67a79ce21c460b876a72b4fbd4a358306502062bdf9bdb13085805a3f2(
    *,
    allow: typing.Optional[typing.Sequence[typing.Union[DependabotAllow, typing.Dict[builtins.str, typing.Any]]]] = None,
    assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
    cooldown: typing.Optional[typing.Union[DependabotCooldown, typing.Dict[builtins.str, typing.Any]]] = None,
    groups: typing.Optional[typing.Mapping[builtins.str, typing.Union[DependabotGroup, typing.Dict[builtins.str, typing.Any]]]] = None,
    ignore: typing.Optional[typing.Sequence[typing.Union[DependabotIgnore, typing.Dict[builtins.str, typing.Any]]]] = None,
    ignore_projen: typing.Optional[builtins.bool] = None,
    labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    open_pull_requests_limit: typing.Optional[jsii.Number] = None,
    registries: typing.Optional[typing.Mapping[builtins.str, typing.Union[DependabotRegistry, typing.Dict[builtins.str, typing.Any]]]] = None,
    reviewers: typing.Optional[typing.Sequence[builtins.str]] = None,
    schedule_interval: typing.Optional[DependabotScheduleInterval] = None,
    target_branch: typing.Optional[builtins.str] = None,
    versioning_strategy: typing.Optional[VersioningStrategy] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__71dcef0810bce091e26ea45c125fc125b6b541331dd4f1fa62466d1f52b108d4(
    *,
    type: DependabotRegistryType,
    url: builtins.str,
    key: typing.Optional[builtins.str] = None,
    organization: typing.Optional[builtins.str] = None,
    password: typing.Optional[builtins.str] = None,
    replaces_base: typing.Optional[builtins.bool] = None,
    token: typing.Optional[builtins.str] = None,
    username: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d1a93740635d98ed2858c12bde3e4024184432c48c6ca7bd06ba503c1d3dabf(
    github: GitHub,
    *,
    allow_ghsas: typing.Optional[typing.Sequence[builtins.str]] = None,
    allow_licenses: typing.Optional[typing.Sequence[builtins.str]] = None,
    comment_summary_in_pr: typing.Optional[builtins.str] = None,
    config_file: typing.Optional[builtins.str] = None,
    deny_packages: typing.Optional[typing.Sequence[builtins.str]] = None,
    fail_on_scopes: typing.Optional[typing.Sequence[builtins.str]] = None,
    fail_on_severity: typing.Optional[builtins.str] = None,
    license_check: typing.Optional[builtins.bool] = None,
    show_open_ssf_scorecard: typing.Optional[builtins.bool] = None,
    vulnerability_check: typing.Optional[builtins.bool] = None,
    warn_only: typing.Optional[builtins.bool] = None,
    warn_on_open_ssf_scorecard_level: typing.Optional[jsii.Number] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e65ca485637cc926ed0db9d01876f7212e4f08726ceed0e5ffec8be73e88bdcb(
    *,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    allow_ghsas: typing.Optional[typing.Sequence[builtins.str]] = None,
    allow_licenses: typing.Optional[typing.Sequence[builtins.str]] = None,
    comment_summary_in_pr: typing.Optional[builtins.str] = None,
    config_file: typing.Optional[builtins.str] = None,
    deny_packages: typing.Optional[typing.Sequence[builtins.str]] = None,
    fail_on_scopes: typing.Optional[typing.Sequence[builtins.str]] = None,
    fail_on_severity: typing.Optional[builtins.str] = None,
    license_check: typing.Optional[builtins.bool] = None,
    show_open_ssf_scorecard: typing.Optional[builtins.bool] = None,
    vulnerability_check: typing.Optional[builtins.bool] = None,
    warn_only: typing.Optional[builtins.bool] = None,
    warn_on_open_ssf_scorecard_level: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c7f153d5c1001fcb119385a05448ea85e212f46cc420d578734261b8353a641b(
    *,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    with_: typing.Union[DownloadArtifactWith, typing.Dict[builtins.str, typing.Any]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e5008f68a85d8490ecf62a54f413b82cc795d9a14d3bc8eabcc2720f31de50c(
    *,
    artifact_ids: typing.Optional[typing.Sequence[builtins.str]] = None,
    merge_multiple: typing.Optional[builtins.bool] = None,
    name: typing.Optional[builtins.str] = None,
    path: typing.Optional[builtins.str] = None,
    pattern: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    run_id: typing.Optional[builtins.str] = None,
    token: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__65db11e8703472c7fa4e013294c649e43b7f8634b29ca11be71b46d8c549c4d1(
    project: _projen_04054675.Project,
    *,
    checkout_submodules: typing.Optional[CheckoutSubmodules] = None,
    dependency_review: typing.Optional[builtins.bool] = None,
    dependency_review_options: typing.Optional[typing.Union[DependencyReviewOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    download_lfs: typing.Optional[builtins.bool] = None,
    kodiak: typing.Optional[builtins.bool] = None,
    kodiak_options: typing.Optional[typing.Union[KodiakOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    merge_queue: typing.Optional[builtins.bool] = None,
    merge_queue_options: typing.Optional[typing.Union[MergeQueueOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    mergify: typing.Optional[builtins.bool] = None,
    mergify_options: typing.Optional[typing.Union[MergifyOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    projen_credentials: typing.Optional[GithubCredentials] = None,
    pull_request_backport: typing.Optional[builtins.bool] = None,
    pull_request_backport_options: typing.Optional[typing.Union[PullRequestBackportOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    pull_request_lint: typing.Optional[builtins.bool] = None,
    pull_request_lint_options: typing.Optional[typing.Union[PullRequestLintOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    workflow_runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    workflow_runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    workflows: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f1f9f6e10bd4208bf86fd269c2d9b1be37bfe497219300efebf37a151efc972e(
    project: _projen_04054675.Project,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4837ecd412981af090d26642873c81c7ca7b69a5c2079c390fb0d3d7168522ff(
    *content: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79e4dc466f25fa1bf920982b1e4d0a98ce7f5ac928835c4607e7f8879a2e1d06(
    name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f821cd3bc9db1cb000e2f440c05596f751009b48915d68cabe70e35b8d76b9b(
    name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__24cff0cda4c3df59446abb56b6381699178c88cc41a2184a819684d64a6d343c(
    action: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__20166ac47381861e1a45b550a5e9646380c52a927fca9ebf00ec36dab0f295ed(
    action: builtins.str,
    override: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c22e66f011c96f13a6f4e5b07bb676bf98b477678e968ee61f79ee107a7d2bd7(
    *,
    checkout_submodules: typing.Optional[CheckoutSubmodules] = None,
    dependency_review: typing.Optional[builtins.bool] = None,
    dependency_review_options: typing.Optional[typing.Union[DependencyReviewOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    download_lfs: typing.Optional[builtins.bool] = None,
    kodiak: typing.Optional[builtins.bool] = None,
    kodiak_options: typing.Optional[typing.Union[KodiakOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    merge_queue: typing.Optional[builtins.bool] = None,
    merge_queue_options: typing.Optional[typing.Union[MergeQueueOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    mergify: typing.Optional[builtins.bool] = None,
    mergify_options: typing.Optional[typing.Union[MergifyOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    projen_credentials: typing.Optional[GithubCredentials] = None,
    pull_request_backport: typing.Optional[builtins.bool] = None,
    pull_request_backport_options: typing.Optional[typing.Union[PullRequestBackportOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    pull_request_lint: typing.Optional[builtins.bool] = None,
    pull_request_lint_options: typing.Optional[typing.Union[PullRequestLintOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    workflow_runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    workflow_runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    workflows: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d5a31d0302f973c0cd7ab51b14219e96872615cf2769150b28c23b8bb3a09fc(
    glob: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e987504475149e2e7d9b25ee3320e9bdd8afa45a0da64af7b3a153489524cd70(
    *,
    name: builtins.str,
    commit_generated: typing.Optional[builtins.bool] = None,
    git_ignore_options: typing.Optional[typing.Union[_projen_04054675.IgnoreFileOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    git_options: typing.Optional[typing.Union[_projen_04054675.GitOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    logging: typing.Optional[typing.Union[_projen_04054675.LoggerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    outdir: typing.Optional[builtins.str] = None,
    parent: typing.Optional[_projen_04054675.Project] = None,
    project_tree: typing.Optional[builtins.bool] = None,
    projen_command: typing.Optional[builtins.str] = None,
    projenrc_json: typing.Optional[builtins.bool] = None,
    projenrc_json_options: typing.Optional[typing.Union[_projen_04054675.ProjenrcJsonOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    renovatebot: typing.Optional[builtins.bool] = None,
    renovatebot_options: typing.Optional[typing.Union[_projen_04054675.RenovatebotOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    auto_approve_options: typing.Optional[typing.Union[AutoApproveOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    auto_merge: typing.Optional[builtins.bool] = None,
    auto_merge_options: typing.Optional[typing.Union[AutoMergeOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    clobber: typing.Optional[builtins.bool] = None,
    dev_container: typing.Optional[builtins.bool] = None,
    github: typing.Optional[builtins.bool] = None,
    github_options: typing.Optional[typing.Union[GitHubOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    gitpod: typing.Optional[builtins.bool] = None,
    projen_credentials: typing.Optional[GithubCredentials] = None,
    readme: typing.Optional[typing.Union[_projen_04054675.SampleReadmeProps, typing.Dict[builtins.str, typing.Any]]] = None,
    stale: typing.Optional[builtins.bool] = None,
    stale_options: typing.Optional[typing.Union[StaleOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    vscode: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9975d58a3cca9992aa51d0da1572c207d374c146dec0474fc911a56739c487e(
    *,
    email: builtins.str,
    name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cfe552d6288d1f706792afe5f041e666db050b8d0d3bb7062899a3bdefe652a8(
    *,
    app_id_secret: typing.Optional[builtins.str] = None,
    client_id_secret: typing.Optional[builtins.str] = None,
    environment: typing.Optional[builtins.str] = None,
    owner: typing.Optional[builtins.str] = None,
    permissions: typing.Optional[typing.Union[_workflows_2b7f1587.AppPermissions, typing.Dict[builtins.str, typing.Any]]] = None,
    private_key_secret: typing.Optional[builtins.str] = None,
    repositories: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e78a929d8dcc77b9b129a8219f48eb2caa427b99d226997aadfbbccaaa8bbc1(
    *,
    environment: typing.Optional[builtins.str] = None,
    secret: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca4f375b4fda039fc4fb5b2f4ad26a9d1695085d170d2d76e6d720c7cc22d02a(
    github: GitHub,
    name: builtins.str,
    *,
    concurrency_options: typing.Optional[typing.Union[ConcurrencyOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    file_name: typing.Optional[builtins.str] = None,
    force: typing.Optional[builtins.bool] = None,
    limit_concurrency: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41cabee474513917adfff8f9da118269944812886b749e97c9b0d6a0c6b27c68(
    id: builtins.str,
    job: typing.Union[typing.Union[_workflows_2b7f1587.Job, typing.Dict[builtins.str, typing.Any]], typing.Union[_workflows_2b7f1587.JobCallingReusableWorkflow, typing.Dict[builtins.str, typing.Any]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__35b214ee606f61696719b92d704439e37a0a249e846714952fe087dd08b962c4(
    jobs: typing.Mapping[builtins.str, typing.Union[typing.Union[_workflows_2b7f1587.Job, typing.Dict[builtins.str, typing.Any]], typing.Union[_workflows_2b7f1587.JobCallingReusableWorkflow, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2c1da253367f5ac8878af3a7061301a73b14e7ddab7d0bf125b384473df4b84(
    job_id: builtins.str,
    *,
    run: typing.Optional[builtins.str] = None,
    uses: typing.Optional[builtins.str] = None,
    with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f6eb2f09bb8f2d945c8f2826934c657ba552c34bd0514dcd4dfea5bae7172af5(
    id: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__98ca96efd0e35c2a249c17c816c681f0586cde5056d99e7abf2fe2fbd6b65649(
    job_id: builtins.str,
    step_id: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ad17047f6d44720906e0616128e61d58d605c2541a07f1f200dbf28e2c0a6b66(
    job_id: builtins.str,
    reference_step_id: builtins.str,
    *,
    run: typing.Optional[builtins.str] = None,
    uses: typing.Optional[builtins.str] = None,
    with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a72fad6a72387bf7e8273ac5cdaf456177096c97bb4ca95c845eebd5b4f2d4d8(
    job_id: builtins.str,
    reference_step_id: builtins.str,
    *,
    run: typing.Optional[builtins.str] = None,
    uses: typing.Optional[builtins.str] = None,
    with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6129b91aa6568d6255d3afc17889aca4acec2c8f8e39ca1a835d0b052a76ad24(
    job_id: builtins.str,
    step_id: builtins.str,
    *,
    run: typing.Optional[builtins.str] = None,
    uses: typing.Optional[builtins.str] = None,
    with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d6238e02d0487983eac268e7d911b4e6700414a64c33fafe83136f926e10e255(
    id: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fabaeab4a16e99bd6827b8ca47f7de5c9162cb4b06d574177a36e7bd6f29e62c(
    job_id: builtins.str,
    step_id: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__594bb401fd1b92fb9e008e53dc73d7d77e660fe98c491aecc6996fffee383bb1(
    job_id: builtins.str,
    step_id: builtins.str,
    *,
    run: typing.Optional[builtins.str] = None,
    uses: typing.Optional[builtins.str] = None,
    with_: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f94d2f725bca7bfcc9d04d8f1edba76829d02bb3d36b41c2102d987f4124a5e0(
    id: builtins.str,
    job: typing.Union[typing.Union[_workflows_2b7f1587.Job, typing.Dict[builtins.str, typing.Any]], typing.Union[_workflows_2b7f1587.JobCallingReusableWorkflow, typing.Dict[builtins.str, typing.Any]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e001ff456c44e6bf864c623b78e14cf21c2f18b1311c5a89b0ac92606e46d94f(
    jobs: typing.Mapping[builtins.str, typing.Union[typing.Union[_workflows_2b7f1587.Job, typing.Dict[builtins.str, typing.Any]], typing.Union[_workflows_2b7f1587.JobCallingReusableWorkflow, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a6273080200c7722c9774364ee8460bccd3337cd48edc420530ca75f7c2974d9(
    value: typing.Optional[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c779b00d3df0cff3a9570cc6ed35339952399a898d5854423c3329b55bf736ec(
    *,
    concurrency_options: typing.Optional[typing.Union[ConcurrencyOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    file_name: typing.Optional[builtins.str] = None,
    force: typing.Optional[builtins.bool] = None,
    limit_concurrency: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__124682c2424d4a9aecce040b1b7953a31df2389614d2e0b0b0f2d450139c9eb0(
    github: GitHub,
    *,
    approve: typing.Optional[typing.Union[KodiakApproveOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    disable_bot_label: typing.Optional[builtins.str] = None,
    merge: typing.Optional[typing.Union[KodiakMergeOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    update: typing.Optional[typing.Union[KodiakUpdateOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    version: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a30dc63db3298de34b6ddcbf598e058937d6a9ca5cc526e51069a00a4959df1a(
    *,
    auto_approve_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    auto_approve_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d38315a0edc7ed32ba90e972998b5620721a41f86df6e6e2ea1addcd59a6218(
    *,
    usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    versions: typing.Optional[typing.Sequence[KodiakDependencyVersion]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8730cafbb5af94c87d4cb4c717429efebac9b1a4ed66f97be163179e9431bfc0(
    *,
    body: typing.Optional[KodiakMessageBody] = None,
    body_type: typing.Optional[KodiakMessageBodyType] = None,
    cut_body_after: typing.Optional[builtins.str] = None,
    cut_body_and_text: typing.Optional[builtins.bool] = None,
    cut_body_before: typing.Optional[builtins.str] = None,
    include_coauthors: typing.Optional[builtins.bool] = None,
    include_pr_number: typing.Optional[builtins.bool] = None,
    include_pull_request_author: typing.Optional[builtins.bool] = None,
    include_pull_request_url: typing.Optional[builtins.bool] = None,
    strip_html_comments: typing.Optional[builtins.bool] = None,
    title: typing.Optional[KodiakMessageTitle] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7232e0af7ecb8c371be6944dc0dd7c2b6d072637e017f8c883458b6867029aac(
    *,
    automerge_dependencies: typing.Optional[typing.Union[KodiakAutomergeDependencies, typing.Dict[builtins.str, typing.Any]]] = None,
    automerge_label: typing.Optional[builtins.str] = None,
    blocking_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    blocking_title_regex: typing.Optional[builtins.str] = None,
    block_on_neutral_required_check_runs: typing.Optional[builtins.bool] = None,
    delete_branch_on_merge: typing.Optional[builtins.bool] = None,
    do_not_merge: typing.Optional[builtins.bool] = None,
    dont_wait_on_status_checks: typing.Optional[typing.Sequence[builtins.str]] = None,
    message: typing.Optional[typing.Union[KodiakMergeMessageOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    method: typing.Optional[MergeMethod] = None,
    notify_on_conflict: typing.Optional[builtins.bool] = None,
    optimistic_updates: typing.Optional[builtins.bool] = None,
    prioritize_ready_to_merge: typing.Optional[builtins.bool] = None,
    priority_merge_label: typing.Optional[builtins.str] = None,
    require_automerge_label: typing.Optional[builtins.bool] = None,
    show_missing_automerge_label_message: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8c3f8494d6e4102e99560bcc6da888269a4807c102745887604b904cb6f9585(
    *,
    approve: typing.Optional[typing.Union[KodiakApproveOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    disable_bot_label: typing.Optional[builtins.str] = None,
    merge: typing.Optional[typing.Union[KodiakMergeOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    update: typing.Optional[typing.Union[KodiakUpdateOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    version: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__47e2262cac055d11fc244929b7256d2f235f9d3bf84aa401626156051ed297f8(
    *,
    always: typing.Optional[builtins.bool] = None,
    autoupdate_label: typing.Optional[builtins.str] = None,
    ignored_usernames: typing.Optional[typing.Sequence[builtins.str]] = None,
    require_automerge_label: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d0860f4805d4f3404f9b940157e555ab934aaea8c3deecc2681f63f23129dc7(
    scope: _constructs_77d1e7e8.IConstruct,
    *,
    auto_queue: typing.Optional[builtins.bool] = None,
    auto_queue_options: typing.Optional[typing.Union[AutoQueueOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ed41b74ffbee4fd52a12674b58bd68e113a707d7c3dec6e1ecb7f9647debbc3(
    *,
    auto_queue: typing.Optional[builtins.bool] = None,
    auto_queue_options: typing.Optional[typing.Union[AutoQueueOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__98cefc8f23feb67fa3f26fe0afa2490919ec4c7078182e46e92ccd4220389a8c(
    github: GitHub,
    *,
    queues: typing.Optional[typing.Sequence[typing.Union[MergifyQueue, typing.Dict[builtins.str, typing.Any]]]] = None,
    rules: typing.Optional[typing.Sequence[typing.Union[MergifyRule, typing.Dict[builtins.str, typing.Any]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eaf974c9c38a82c453776b75290a6fc12b4b52de3d470c8f3be0c61bbcd29942(
    *,
    body: typing.Optional[builtins.str] = None,
    title: typing.Optional[builtins.str] = None,
    trailers: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c18537aa65489dcd3a6af1268daa4ec994e84f0720a3e846460acbcbf8e1474d(
    *,
    and_: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union[MergifyConditionalOperator, typing.Dict[builtins.str, typing.Any]]]]] = None,
    or_: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union[MergifyConditionalOperator, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__527734fcd5357c536553ff5f47fe5062b93958305a451f587c870879e4f2c441(
    *,
    queues: typing.Optional[typing.Sequence[typing.Union[MergifyQueue, typing.Dict[builtins.str, typing.Any]]]] = None,
    rules: typing.Optional[typing.Sequence[typing.Union[MergifyRule, typing.Dict[builtins.str, typing.Any]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0471efd0a49bc64e556512e765a1df23d4a975f26cb6de765579b4173907f467(
    *,
    name: builtins.str,
    commit_message_format: typing.Optional[typing.Union[MergifyCommitMessageFormat, typing.Dict[builtins.str, typing.Any]]] = None,
    commit_message_template: typing.Optional[builtins.str] = None,
    merge_conditions: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union[MergifyConditionalOperator, typing.Dict[builtins.str, typing.Any]]]]] = None,
    merge_method: typing.Optional[builtins.str] = None,
    queue_conditions: typing.Optional[typing.Sequence[typing.Union[builtins.str, typing.Union[MergifyConditionalOperator, typing.Dict[builtins.str, typing.Any]]]]] = None,
    update_method: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__95405391335691b357d88cc73d37d1ee20fceae6cf671811812f639729b5accd(
    *,
    actions: typing.Mapping[builtins.str, typing.Any],
    conditions: typing.Sequence[typing.Union[builtins.str, typing.Union[MergifyConditionalOperator, typing.Dict[builtins.str, typing.Any]]]],
    name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a321227b5ffc19f1220367db19ad9a6c84aec3e2bf74ba19db5a89f3ee8c9ce4(
    scope: _constructs_77d1e7e8.IConstruct,
    *,
    auto_approve_backport: typing.Optional[builtins.bool] = None,
    backport_branch_name_prefix: typing.Optional[builtins.str] = None,
    backport_pr_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    create_with_conflicts: typing.Optional[builtins.bool] = None,
    label_prefix: typing.Optional[builtins.str] = None,
    workflow_name: typing.Optional[builtins.str] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__066696cdba0d516ea035e9580a9e5c79c5a552ca23f78e5291d21811124a2a62(
    *,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    auto_approve_backport: typing.Optional[builtins.bool] = None,
    backport_branch_name_prefix: typing.Optional[builtins.str] = None,
    backport_pr_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    branches: typing.Optional[typing.Sequence[builtins.str]] = None,
    create_with_conflicts: typing.Optional[builtins.bool] = None,
    label_prefix: typing.Optional[builtins.str] = None,
    workflow_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c1e5279fc8c18480c3113cc60b389aa13938b2052436bbdcb3069cfe669fa47(
    *,
    pull_request_description: builtins.str,
    pull_request_title: builtins.str,
    workflow_name: builtins.str,
    add_paths: typing.Optional[typing.Sequence[builtins.str]] = None,
    assignees: typing.Optional[typing.Sequence[builtins.str]] = None,
    base_branch: typing.Optional[builtins.str] = None,
    branch_name: typing.Optional[builtins.str] = None,
    credentials: typing.Optional[GithubCredentials] = None,
    delete_branch: typing.Optional[builtins.bool] = None,
    git_identity: typing.Optional[typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]]] = None,
    labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    signoff: typing.Optional[builtins.bool] = None,
    step_id: typing.Optional[builtins.str] = None,
    step_name: typing.Optional[builtins.str] = None,
    patch: typing.Union[PullRequestPatchSource, typing.Dict[builtins.str, typing.Any]],
    job_name: typing.Optional[builtins.str] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2e947e718bf3d7bd85f25ecd7154aeef36d789ef76012c5d50b8c1a265be7750(
    github: GitHub,
    *,
    consolidated_status_check: typing.Optional[builtins.bool] = None,
    contributor_statement: typing.Optional[builtins.str] = None,
    contributor_statement_options: typing.Optional[typing.Union[ContributorStatementOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    semantic_title: typing.Optional[builtins.bool] = None,
    semantic_title_options: typing.Optional[typing.Union[SemanticTitleOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    trigger: typing.Optional[PullRequestLintTrigger] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2985fe88b27bb3f01da82057112df6656e451720943e4efb0e22fe462c046de9(
    id: builtins.str,
    *,
    steps: typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]],
    container: typing.Optional[typing.Union[_workflows_2b7f1587.ContainerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    defaults: typing.Optional[typing.Union[_workflows_2b7f1587.JobDefaults, typing.Dict[builtins.str, typing.Any]]] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    environment: typing.Any = None,
    outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union[_workflows_2b7f1587.JobStepOutput, typing.Dict[builtins.str, typing.Any]]]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    services: typing.Optional[typing.Mapping[builtins.str, typing.Union[_workflows_2b7f1587.ContainerOptions, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    tools: typing.Optional[typing.Union[_workflows_2b7f1587.Tools, typing.Dict[builtins.str, typing.Any]]] = None,
    permissions: typing.Union[_workflows_2b7f1587.JobPermissions, typing.Dict[builtins.str, typing.Any]],
    concurrency: typing.Any = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    needs: typing.Optional[typing.Sequence[builtins.str]] = None,
    strategy: typing.Optional[typing.Union[_workflows_2b7f1587.JobStrategy, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__753ecd53f4dea89ebcc13327977e141a051588fef5185d3f14e06f44f6c47a63(
    *,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    consolidated_status_check: typing.Optional[builtins.bool] = None,
    contributor_statement: typing.Optional[builtins.str] = None,
    contributor_statement_options: typing.Optional[typing.Union[ContributorStatementOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    semantic_title: typing.Optional[builtins.bool] = None,
    semantic_title_options: typing.Optional[typing.Union[SemanticTitleOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    trigger: typing.Optional[PullRequestLintTrigger] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3c9a28aa8266154d9a36adad571b3695e958b931e79b9eaff4a7dc55e95dec8(
    *,
    allow_unsafe_pr_checkout: typing.Optional[builtins.bool] = None,
    fetch_depth: typing.Optional[jsii.Number] = None,
    lfs: typing.Optional[builtins.bool] = None,
    path: typing.Optional[builtins.str] = None,
    ref: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    submodules: typing.Optional[CheckoutSubmodules] = None,
    token: typing.Optional[builtins.str] = None,
    patch_file: typing.Optional[builtins.str] = None,
    job_id: builtins.str,
    output_name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b67de0d5ae8b51b492cd2741d3a2dfc9d3ec5133ccb4cb7a87412646f5a37d2b(
    *,
    authors: typing.Optional[typing.Sequence[builtins.str]] = None,
    branch: typing.Optional[builtins.str] = None,
    branch_prefix: typing.Optional[builtins.str] = None,
    target_branches: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3443a43c9c543f4c82893a14c7526f6c920a05bbae2a6636a905b72071793adc(
    *,
    logins: typing.Sequence[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__609f06a532384d8ff817f7118dd1e021a8ee15a4aeb1b785b674a5c885fabc7b(
    github: GitHub,
    *,
    lines: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0af695bcfedd2f6459c1076cb70a8fb3bcc292ca53d672ffe1454877abb97d7(
    project: _projen_04054675.Project,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8786063961cc00764e7c2005db60e7d427b8a81ce2275510888beb4eed1d1c6(
    *,
    lines: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9d043d0484269cca19493b2d2d5c51f9cfe65a12520148f80ef37f6855457de0(
    *,
    require_scope: typing.Optional[builtins.bool] = None,
    scopes: typing.Optional[typing.Sequence[builtins.str]] = None,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b9e40915fe7c519c231c73e9a63dfa1b1dee67586ebf4629165f8556ff27b0e4(
    *,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    git_identity: typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cde7a08a3b4ffe6754e0a55a7717404b9b4693c90412e433734959e936b1a9b8(
    github: GitHub,
    *,
    issues: typing.Optional[typing.Union[StaleBehavior, typing.Dict[builtins.str, typing.Any]]] = None,
    pull_request: typing.Optional[typing.Union[StaleBehavior, typing.Dict[builtins.str, typing.Any]]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14e82ddb43ce0bf58c1e751d8ad775da433271157f06eea21bcdab08f1f837f1(
    *,
    close_message: typing.Optional[builtins.str] = None,
    days_before_close: typing.Optional[jsii.Number] = None,
    days_before_stale: typing.Optional[jsii.Number] = None,
    enabled: typing.Optional[builtins.bool] = None,
    exempt_labels: typing.Optional[typing.Sequence[builtins.str]] = None,
    stale_label: typing.Optional[builtins.str] = None,
    stale_message: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3522ab5e4c43b16a792a120a46122600785f2af070bebc9421e03d5a3d80e371(
    *,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    issues: typing.Optional[typing.Union[StaleBehavior, typing.Dict[builtins.str, typing.Any]]] = None,
    pull_request: typing.Optional[typing.Union[StaleBehavior, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d4fb3030e96a87b921aa6bfb0d4ccf7a90d4c2affbcb8eeca2d5a24c057601c(
    github: GitHub,
    *,
    name: builtins.str,
    task: _projen_04054675.Task,
    job_id: typing.Optional[builtins.str] = None,
    triggers: typing.Optional[typing.Union[_workflows_2b7f1587.Triggers, typing.Dict[builtins.str, typing.Any]]] = None,
    permissions: typing.Union[_workflows_2b7f1587.JobPermissions, typing.Dict[builtins.str, typing.Any]],
    artifacts_directory: typing.Optional[builtins.str] = None,
    checkout_submodules: typing.Optional[CheckoutSubmodules] = None,
    checkout_with: typing.Optional[typing.Union[CheckoutWith, typing.Dict[builtins.str, typing.Any]]] = None,
    condition: typing.Optional[builtins.str] = None,
    container: typing.Optional[typing.Union[_workflows_2b7f1587.ContainerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    download_lfs: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    environment: typing.Optional[builtins.str] = None,
    git_identity: typing.Optional[typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]]] = None,
    job_defaults: typing.Optional[typing.Union[_workflows_2b7f1587.JobDefaults, typing.Dict[builtins.str, typing.Any]]] = None,
    outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union[_workflows_2b7f1587.JobStepOutput, typing.Dict[builtins.str, typing.Any]]]] = None,
    post_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e35b96aa7e4fe84c59cac8c7e3f4c146c780c7b09807f610b1aaf727c130a02(
    scope: _constructs_77d1e7e8.IConstruct,
    task: _projen_04054675.Task,
    *,
    permissions: typing.Union[_workflows_2b7f1587.JobPermissions, typing.Dict[builtins.str, typing.Any]],
    artifacts_directory: typing.Optional[builtins.str] = None,
    checkout_submodules: typing.Optional[CheckoutSubmodules] = None,
    checkout_with: typing.Optional[typing.Union[CheckoutWith, typing.Dict[builtins.str, typing.Any]]] = None,
    condition: typing.Optional[builtins.str] = None,
    container: typing.Optional[typing.Union[_workflows_2b7f1587.ContainerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    download_lfs: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    environment: typing.Optional[builtins.str] = None,
    git_identity: typing.Optional[typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]]] = None,
    job_defaults: typing.Optional[typing.Union[_workflows_2b7f1587.JobDefaults, typing.Dict[builtins.str, typing.Any]]] = None,
    outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union[_workflows_2b7f1587.JobStepOutput, typing.Dict[builtins.str, typing.Any]]]] = None,
    post_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f2039f9f0120fa5bcc0261afed5aa5fd2be59874413018ee781d5e75221c30c(
    *,
    permissions: typing.Union[_workflows_2b7f1587.JobPermissions, typing.Dict[builtins.str, typing.Any]],
    artifacts_directory: typing.Optional[builtins.str] = None,
    checkout_submodules: typing.Optional[CheckoutSubmodules] = None,
    checkout_with: typing.Optional[typing.Union[CheckoutWith, typing.Dict[builtins.str, typing.Any]]] = None,
    condition: typing.Optional[builtins.str] = None,
    container: typing.Optional[typing.Union[_workflows_2b7f1587.ContainerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    download_lfs: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    environment: typing.Optional[builtins.str] = None,
    git_identity: typing.Optional[typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]]] = None,
    job_defaults: typing.Optional[typing.Union[_workflows_2b7f1587.JobDefaults, typing.Dict[builtins.str, typing.Any]]] = None,
    outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union[_workflows_2b7f1587.JobStepOutput, typing.Dict[builtins.str, typing.Any]]]] = None,
    post_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__15e1c594f5876baf2e105789fcb541bcb5e71cea5ad4320fb67052a9ce6946a8(
    *,
    permissions: typing.Union[_workflows_2b7f1587.JobPermissions, typing.Dict[builtins.str, typing.Any]],
    artifacts_directory: typing.Optional[builtins.str] = None,
    checkout_submodules: typing.Optional[CheckoutSubmodules] = None,
    checkout_with: typing.Optional[typing.Union[CheckoutWith, typing.Dict[builtins.str, typing.Any]]] = None,
    condition: typing.Optional[builtins.str] = None,
    container: typing.Optional[typing.Union[_workflows_2b7f1587.ContainerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    download_lfs: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    environment: typing.Optional[builtins.str] = None,
    git_identity: typing.Optional[typing.Union[GitIdentity, typing.Dict[builtins.str, typing.Any]]] = None,
    job_defaults: typing.Optional[typing.Union[_workflows_2b7f1587.JobDefaults, typing.Dict[builtins.str, typing.Any]]] = None,
    outputs: typing.Optional[typing.Mapping[builtins.str, typing.Union[_workflows_2b7f1587.JobStepOutput, typing.Dict[builtins.str, typing.Any]]]] = None,
    post_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_build_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    pre_checkout_steps: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    runs_on: typing.Optional[typing.Sequence[builtins.str]] = None,
    runs_on_group: typing.Optional[typing.Union[_projen_04054675.GroupRunnerOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    name: builtins.str,
    task: _projen_04054675.Task,
    job_id: typing.Optional[builtins.str] = None,
    triggers: typing.Optional[typing.Union[_workflows_2b7f1587.Triggers, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76a6b70b748b84dc156557f2c93bcd7ad0f6ba6fe077270e3f296f69c7430295(
    *,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    with_: typing.Union[UploadArtifactWith, typing.Dict[builtins.str, typing.Any]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ffa4e677bfd1bdf4c5e45f5ff5e0b2a238422bb1e8bf6bcf6bbbf0ff20e00005(
    *,
    path: builtins.str,
    compression_level: typing.Optional[jsii.Number] = None,
    if_no_files_found: typing.Optional[builtins.str] = None,
    include_hidden_files: typing.Optional[builtins.bool] = None,
    name: typing.Optional[builtins.str] = None,
    overwrite: typing.Optional[builtins.bool] = None,
    retention_days: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__44834a10372a9e24aeb2cd31c9103944ca6f9b5f985d1986a7fcf267c04e9498(
    *,
    output_name: builtins.str,
    step_id: builtins.str,
    mutation_error: typing.Optional[builtins.str] = None,
    patch_file: typing.Optional[builtins.str] = None,
    step_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__696566a4c593a7173649d5eeaadb52edb8460487e95d469374dc3c01f621dc72(
    tag: builtins.str,
    *,
    background: typing.Optional[builtins.bool] = None,
    cancel: typing.Optional[builtins.str] = None,
    continue_on_error: typing.Optional[builtins.bool] = None,
    parallel: typing.Optional[typing.Sequence[typing.Union[_workflows_2b7f1587.JobStep, typing.Dict[builtins.str, typing.Any]]]] = None,
    timeout_minutes: typing.Optional[jsii.Number] = None,
    wait: typing.Optional[typing.Sequence[builtins.str]] = None,
    wait_all: typing.Optional[builtins.bool] = None,
    env: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    id: typing.Optional[builtins.str] = None,
    if_: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    shell: typing.Optional[builtins.str] = None,
    working_directory: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

for cls in [IAddConditionsLater]:
    typing.cast(typing.Any, cls).__protocol_attrs__ = typing.cast(typing.Any, cls).__protocol_attrs__ - set(['__jsii_proxy_class__', '__jsii_type__'])
