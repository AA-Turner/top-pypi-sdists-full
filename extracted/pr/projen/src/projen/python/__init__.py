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
    import projen.github as _github_c49f935d
    import projen.javascript as _javascript_eb5dbe11
    import projen.python.uv_config as _uv_config_6a231145
    import projen.typescript as _typescript_7a66cf84
else:

    _constructs_77d1e7e8 = _LazyImport("constructs")
    _github_c49f935d = _LazyImport("projen.github")
    _javascript_eb5dbe11 = _LazyImport("projen.javascript")
    _projen_04054675 = _LazyImport("projen")
    _typescript_7a66cf84 = _LazyImport("projen.typescript")
    _uv_config_6a231145 = _LazyImport("projen.python.uv_config")


@jsii.data_type(
    jsii_type="projen.python.BuildSystem",
    jsii_struct_bases=[],
    name_mapping={
        "requires": "requires",
        "backend_path": "backendPath",
        "build_backend": "buildBackend",
    },
)
class BuildSystem:
    def __init__(
        self,
        *,
        requires: typing.Sequence[builtins.str],
        backend_path: typing.Optional[typing.Sequence[builtins.str]] = None,
        build_backend: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Declares any Python level dependencies that must be installed in order to run the project’s build system successfully.

        :param requires: (experimental) List of strings following the version specifier specification, representing dependencies required to execute the build system.
        :param backend_path: (experimental) list of directories to prepend to ``sys.path`` when loading the build backend, relative to project root.
        :param build_backend: (experimental) String is formatted following the same ``module:object`` syntax as a ``setuptools`` entry point. It’s also legal to leave out the ``:object`` part.

        :stability: experimental
        :schema: BuildSystem
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e9da99c32d038945aadcf71f5eefe5c42c4d7218b8a2d3e62f288c5a8081f35f)
            check_type(argname="argument requires", value=requires, expected_type=type_hints["requires"])
            check_type(argname="argument backend_path", value=backend_path, expected_type=type_hints["backend_path"])
            check_type(argname="argument build_backend", value=build_backend, expected_type=type_hints["build_backend"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "requires": requires,
        }
        if backend_path is not None:
            self._values["backend_path"] = backend_path
        if build_backend is not None:
            self._values["build_backend"] = build_backend

    @builtins.property
    def requires(self) -> typing.List[builtins.str]:
        '''(experimental) List of strings following the version specifier specification, representing dependencies required to execute the build system.

        :stability: experimental
        :schema: BuildSystem#requires
        '''
        result = self._values.get("requires")
        assert result is not None, "Required property 'requires' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def backend_path(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) list of directories to prepend to ``sys.path`` when loading the build backend, relative to project root.

        :stability: experimental
        :schema: BuildSystem#backend-path
        '''
        result = self._values.get("backend_path")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def build_backend(self) -> typing.Optional[builtins.str]:
        '''(experimental) String is formatted following the same ``module:object`` syntax as a ``setuptools`` entry point.

        It’s also legal to leave out the ``:object`` part.

        :stability: experimental
        :schema: BuildSystem#build-backend
        '''
        result = self._values.get("build_backend")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BuildSystem(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.interface(jsii_type="projen.python.IPackageProvider")
class IPackageProvider(typing_extensions.Protocol):
    '''
    :stability: experimental
    '''

    @builtins.property
    @jsii.member(jsii_name="packages")
    def packages(self) -> typing.List["_projen_04054675.Dependency"]:
        '''(experimental) An array of packages (may be dynamically generated).

        :stability: experimental
        '''
        ...


class _IPackageProviderProxy:
    '''
    :stability: experimental
    '''

    __jsii_type__: typing.ClassVar[str] = "projen.python.IPackageProvider"

    @builtins.property
    @jsii.member(jsii_name="packages")
    def packages(self) -> typing.List["_projen_04054675.Dependency"]:
        '''(experimental) An array of packages (may be dynamically generated).

        :stability: experimental
        '''
        return typing.cast(typing.List["_projen_04054675.Dependency"], jsii.get(self, "packages"))

# Adding a "__jsii_proxy_class__(): typing.Type" function to the interface
typing.cast(typing.Any, IPackageProvider).__jsii_proxy_class__ = lambda : _IPackageProviderProxy


@jsii.interface(jsii_type="projen.python.IPythonDeps")
class IPythonDeps(typing_extensions.Protocol):
    '''
    :stability: experimental
    '''

    @builtins.property
    @jsii.member(jsii_name="installCiTask")
    def install_ci_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that installs and updates dependencies.

        :stability: experimental
        '''
        ...

    @jsii.member(jsii_name="addDependency")
    def add_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a runtime dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        ...

    @jsii.member(jsii_name="addDevDependency")
    def add_dev_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a dev dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        ...

    @jsii.member(jsii_name="installDependencies")
    def install_dependencies(self) -> None:
        '''(experimental) Installs dependencies (called during post-synthesis).

        :stability: experimental
        '''
        ...


class _IPythonDepsProxy:
    '''
    :stability: experimental
    '''

    __jsii_type__: typing.ClassVar[str] = "projen.python.IPythonDeps"

    @builtins.property
    @jsii.member(jsii_name="installCiTask")
    def install_ci_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that installs and updates dependencies.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "installCiTask"))

    @jsii.member(jsii_name="addDependency")
    def add_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a runtime dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__19b787f4d5b675eaec41431c3ba2e6ceb259e8bb95072e76cd0d5e8c357712bf)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDependency", [spec]))

    @jsii.member(jsii_name="addDevDependency")
    def add_dev_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a dev dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__18f78139d5d8654e761211f750e1484c6d50446550d577751bc8cc05fe876b6f)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDevDependency", [spec]))

    @jsii.member(jsii_name="installDependencies")
    def install_dependencies(self) -> None:
        '''(experimental) Installs dependencies (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "installDependencies", []))

# Adding a "__jsii_proxy_class__(): typing.Type" function to the interface
typing.cast(typing.Any, IPythonDeps).__jsii_proxy_class__ = lambda : _IPythonDepsProxy


@jsii.interface(jsii_type="projen.python.IPythonEnv")
class IPythonEnv(typing_extensions.Protocol):
    '''
    :stability: experimental
    '''

    @jsii.member(jsii_name="setupEnvironment")
    def setup_environment(self) -> None:
        '''(experimental) Initializes the virtual environment if it doesn't exist (called during post-synthesis).

        :stability: experimental
        '''
        ...


class _IPythonEnvProxy:
    '''
    :stability: experimental
    '''

    __jsii_type__: typing.ClassVar[str] = "projen.python.IPythonEnv"

    @jsii.member(jsii_name="setupEnvironment")
    def setup_environment(self) -> None:
        '''(experimental) Initializes the virtual environment if it doesn't exist (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "setupEnvironment", []))

# Adding a "__jsii_proxy_class__(): typing.Type" function to the interface
typing.cast(typing.Any, IPythonEnv).__jsii_proxy_class__ = lambda : _IPythonEnvProxy


@jsii.interface(jsii_type="projen.python.IPythonPackaging")
class IPythonPackaging(typing_extensions.Protocol):
    '''
    :stability: experimental
    '''

    @builtins.property
    @jsii.member(jsii_name="publishTask")
    def publish_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that uploads the package to a package repository.

        :stability: experimental
        '''
        ...


class _IPythonPackagingProxy:
    '''
    :stability: experimental
    '''

    __jsii_type__: typing.ClassVar[str] = "projen.python.IPythonPackaging"

    @builtins.property
    @jsii.member(jsii_name="publishTask")
    def publish_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that uploads the package to a package repository.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTask"))

# Adding a "__jsii_proxy_class__(): typing.Type" function to the interface
typing.cast(typing.Any, IPythonPackaging).__jsii_proxy_class__ = lambda : _IPythonPackagingProxy


@jsii.implements(IPythonDeps)
class Pip(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Pip",
):
    '''(experimental) Manages dependencies using a requirements.txt file and the pip CLI tool.

    :stability: experimental
    '''

    def __init__(self, project: "_projen_04054675.Project") -> None:
        '''
        :param project: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__55771f94c59d078712217b1e5458179674981bf7ae2fbbec3e2aea1eb4fbde8d)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        _options = PipOptions()

        jsii.create(self.__class__, self, [project, _options])

    @jsii.member(jsii_name="addDependency")
    def add_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a runtime dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bc6bd8ccd0987502c4ce2dbbc538871186f9c4b430cb31d9a8e6a87a6475d57b)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDependency", [spec]))

    @jsii.member(jsii_name="addDevDependency")
    def add_dev_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a dev dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__07f54078c02a927b611cbaccc8f11852eba16fed33a71f89e09ad72055af3df4)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDevDependency", [spec]))

    @jsii.member(jsii_name="installDependencies")
    def install_dependencies(self) -> None:
        '''(experimental) Installs dependencies (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "installDependencies", []))

    @builtins.property
    @jsii.member(jsii_name="installCiTask")
    def install_ci_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that installs and updates dependencies.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "installCiTask"))


@jsii.data_type(
    jsii_type="projen.python.PipOptions",
    jsii_struct_bases=[],
    name_mapping={},
)
class PipOptions:
    def __init__(self) -> None:
        '''(experimental) Options for pip.

        :stability: experimental
        '''
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PipOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.implements(IPythonDeps, IPythonEnv, IPythonPackaging)
class Poetry(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Poetry",
):
    '''(experimental) Manage project dependencies, virtual environments, and packaging through the poetry CLI tool.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project: -
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f89c074241aa542e5f366ea84bd8e5e2e9da8150d15e44f4ae6c715237a7ab5)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = PoetryOptions(
            author_email=author_email,
            author_name=author_name,
            version=version,
            classifiers=classifiers,
            description=description,
            homepage=homepage,
            license=license,
            package_name=package_name,
            poetry_options=poetry_options,
            setup_config=setup_config,
            uv_options=uv_options,
            python_exec=python_exec,
        )

        jsii.create(self.__class__, self, [project, options])

    @jsii.member(jsii_name="addDependency")
    def add_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a runtime dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__519c3a7d5408063bf51b1d01b18115062cc8b54023e15ff405560adbee68be02)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDependency", [spec]))

    @jsii.member(jsii_name="addDevDependency")
    def add_dev_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a dev dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5eed5b0b32c136cc537ac5c8208e73e035698914697eda882cc3e72204b55267)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDevDependency", [spec]))

    @jsii.member(jsii_name="installDependencies")
    def install_dependencies(self) -> None:
        '''(experimental) Installs dependencies (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "installDependencies", []))

    @jsii.member(jsii_name="setupEnvironment")
    def setup_environment(self) -> None:
        '''(experimental) Initializes the virtual environment if it doesn't exist (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "setupEnvironment", []))

    @builtins.property
    @jsii.member(jsii_name="installCiTask")
    def install_ci_task(self) -> "_projen_04054675.Task":
        '''(experimental) Task for installing dependencies according to the existing lockfile.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "installCiTask"))

    @builtins.property
    @jsii.member(jsii_name="installTask")
    def install_task(self) -> "_projen_04054675.Task":
        '''(experimental) Task for updating the lockfile and installing project dependencies.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "installTask"))

    @builtins.property
    @jsii.member(jsii_name="publishTask")
    def publish_task(self) -> "_projen_04054675.Task":
        '''(experimental) Task for publishing the package to a package repository.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTask"))

    @builtins.property
    @jsii.member(jsii_name="publishTestTask")
    def publish_test_task(self) -> "_projen_04054675.Task":
        '''(experimental) Task for publishing the package to the Test PyPI repository for testing purposes.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTestTask"))


class PoetryPyproject(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.PoetryPyproject",
):
    '''(experimental) Represents configuration of a pyproject.toml file for a Poetry project.

    :see: https://python-poetry.org/docs/pyproject/
    :stability: experimental
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        *,
        dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        dev_dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        authors: typing.Optional[typing.Sequence[builtins.str]] = None,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        documentation: typing.Optional[builtins.str] = None,
        exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
        extras: typing.Optional[typing.Mapping[builtins.str, typing.Sequence[builtins.str]]] = None,
        homepage: typing.Optional[builtins.str] = None,
        include: typing.Optional[typing.Sequence[builtins.str]] = None,
        keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
        license: typing.Optional[builtins.str] = None,
        maintainers: typing.Optional[typing.Sequence[builtins.str]] = None,
        name: typing.Optional[builtins.str] = None,
        package_mode: typing.Optional[builtins.bool] = None,
        packages: typing.Optional[typing.Sequence[typing.Any]] = None,
        plugins: typing.Any = None,
        readme: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        scripts: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        source: typing.Optional[typing.Sequence[typing.Any]] = None,
        urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param scope: -
        :param dependencies: (experimental) A list of dependencies for the project. The python version for which your package is compatible is also required.
        :param dev_dependencies: (experimental) A list of development dependencies for the project.
        :param authors: (experimental) The authors of the package. Must be in the form "name "
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package (required).
        :param documentation: (experimental) A URL to the documentation of the project.
        :param exclude: (experimental) A list of patterns that will be excluded in the final package. If a VCS is being used for a package, the exclude field will be seeded with the VCS’ ignore settings (.gitignore for git for example).
        :param extras: (experimental) Package extras.
        :param homepage: (experimental) A URL to the website of the project.
        :param include: (experimental) A list of patterns that will be included in the final package.
        :param keywords: (experimental) A list of keywords (max: 5) that the package is related to.
        :param license: (experimental) License of this package as an SPDX identifier. If the project is proprietary and does not use a specific license, you can set this value as "Proprietary".
        :param maintainers: (experimental) the maintainers of the package. Must be in the form "name "
        :param name: (experimental) Name of the package (required).
        :param package_mode: (experimental) Package mode (optional). Default: true
        :param packages: (experimental) A list of packages and modules to include in the final distribution.
        :param plugins: (experimental) Plugins. Must be specified as a table.
        :param readme: (experimental) The name of the readme file of the package.
        :param repository: (experimental) A URL to the repository of the project.
        :param scripts: (experimental) The scripts or executables that will be installed when installing the package.
        :param source: (experimental) Source registries from which packages are retrieved.
        :param urls: (experimental) Project custom URLs, in addition to homepage, repository and documentation. E.g. "Bug Tracker"
        :param version: (experimental) Version of the package (required).

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a59b8e6934c492000192079edad9aaf1327a40b3bdba4192b78814ddbbfa98a)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
        options = PoetryPyprojectOptions(
            dependencies=dependencies,
            dev_dependencies=dev_dependencies,
            authors=authors,
            classifiers=classifiers,
            description=description,
            documentation=documentation,
            exclude=exclude,
            extras=extras,
            homepage=homepage,
            include=include,
            keywords=keywords,
            license=license,
            maintainers=maintainers,
            name=name,
            package_mode=package_mode,
            packages=packages,
            plugins=plugins,
            readme=readme,
            repository=repository,
            scripts=scripts,
            source=source,
            urls=urls,
            version=version,
        )

        jsii.create(self.__class__, self, [scope, options])

    @builtins.property
    @jsii.member(jsii_name="file")
    def file(self) -> "PyprojectTomlFile":
        '''
        :stability: experimental
        '''
        return typing.cast("PyprojectTomlFile", jsii.get(self, "file"))


@jsii.data_type(
    jsii_type="projen.python.PoetryPyprojectOptionsWithoutDeps",
    jsii_struct_bases=[],
    name_mapping={
        "authors": "authors",
        "classifiers": "classifiers",
        "description": "description",
        "documentation": "documentation",
        "exclude": "exclude",
        "extras": "extras",
        "homepage": "homepage",
        "include": "include",
        "keywords": "keywords",
        "license": "license",
        "maintainers": "maintainers",
        "name": "name",
        "package_mode": "packageMode",
        "packages": "packages",
        "plugins": "plugins",
        "readme": "readme",
        "repository": "repository",
        "scripts": "scripts",
        "source": "source",
        "urls": "urls",
        "version": "version",
    },
)
class PoetryPyprojectOptionsWithoutDeps:
    def __init__(
        self,
        *,
        authors: typing.Optional[typing.Sequence[builtins.str]] = None,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        documentation: typing.Optional[builtins.str] = None,
        exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
        extras: typing.Optional[typing.Mapping[builtins.str, typing.Sequence[builtins.str]]] = None,
        homepage: typing.Optional[builtins.str] = None,
        include: typing.Optional[typing.Sequence[builtins.str]] = None,
        keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
        license: typing.Optional[builtins.str] = None,
        maintainers: typing.Optional[typing.Sequence[builtins.str]] = None,
        name: typing.Optional[builtins.str] = None,
        package_mode: typing.Optional[builtins.bool] = None,
        packages: typing.Optional[typing.Sequence[typing.Any]] = None,
        plugins: typing.Any = None,
        readme: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        scripts: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        source: typing.Optional[typing.Sequence[typing.Any]] = None,
        urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Poetry-specific options.

        :param authors: (experimental) The authors of the package. Must be in the form "name "
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package (required).
        :param documentation: (experimental) A URL to the documentation of the project.
        :param exclude: (experimental) A list of patterns that will be excluded in the final package. If a VCS is being used for a package, the exclude field will be seeded with the VCS’ ignore settings (.gitignore for git for example).
        :param extras: (experimental) Package extras.
        :param homepage: (experimental) A URL to the website of the project.
        :param include: (experimental) A list of patterns that will be included in the final package.
        :param keywords: (experimental) A list of keywords (max: 5) that the package is related to.
        :param license: (experimental) License of this package as an SPDX identifier. If the project is proprietary and does not use a specific license, you can set this value as "Proprietary".
        :param maintainers: (experimental) the maintainers of the package. Must be in the form "name "
        :param name: (experimental) Name of the package (required).
        :param package_mode: (experimental) Package mode (optional). Default: true
        :param packages: (experimental) A list of packages and modules to include in the final distribution.
        :param plugins: (experimental) Plugins. Must be specified as a table.
        :param readme: (experimental) The name of the readme file of the package.
        :param repository: (experimental) A URL to the repository of the project.
        :param scripts: (experimental) The scripts or executables that will be installed when installing the package.
        :param source: (experimental) Source registries from which packages are retrieved.
        :param urls: (experimental) Project custom URLs, in addition to homepage, repository and documentation. E.g. "Bug Tracker"
        :param version: (experimental) Version of the package (required).

        :see: https://python-poetry.org/docs/pyproject/
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eb1217212a32e72c78081b42cb386e25f582240ca4f8a652cbb237b3ce367fb7)
            check_type(argname="argument authors", value=authors, expected_type=type_hints["authors"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument documentation", value=documentation, expected_type=type_hints["documentation"])
            check_type(argname="argument exclude", value=exclude, expected_type=type_hints["exclude"])
            check_type(argname="argument extras", value=extras, expected_type=type_hints["extras"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument include", value=include, expected_type=type_hints["include"])
            check_type(argname="argument keywords", value=keywords, expected_type=type_hints["keywords"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument maintainers", value=maintainers, expected_type=type_hints["maintainers"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument package_mode", value=package_mode, expected_type=type_hints["package_mode"])
            check_type(argname="argument packages", value=packages, expected_type=type_hints["packages"])
            check_type(argname="argument plugins", value=plugins, expected_type=type_hints["plugins"])
            check_type(argname="argument readme", value=readme, expected_type=type_hints["readme"])
            check_type(argname="argument repository", value=repository, expected_type=type_hints["repository"])
            check_type(argname="argument scripts", value=scripts, expected_type=type_hints["scripts"])
            check_type(argname="argument source", value=source, expected_type=type_hints["source"])
            check_type(argname="argument urls", value=urls, expected_type=type_hints["urls"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if authors is not None:
            self._values["authors"] = authors
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if documentation is not None:
            self._values["documentation"] = documentation
        if exclude is not None:
            self._values["exclude"] = exclude
        if extras is not None:
            self._values["extras"] = extras
        if homepage is not None:
            self._values["homepage"] = homepage
        if include is not None:
            self._values["include"] = include
        if keywords is not None:
            self._values["keywords"] = keywords
        if license is not None:
            self._values["license"] = license
        if maintainers is not None:
            self._values["maintainers"] = maintainers
        if name is not None:
            self._values["name"] = name
        if package_mode is not None:
            self._values["package_mode"] = package_mode
        if packages is not None:
            self._values["packages"] = packages
        if plugins is not None:
            self._values["plugins"] = plugins
        if readme is not None:
            self._values["readme"] = readme
        if repository is not None:
            self._values["repository"] = repository
        if scripts is not None:
            self._values["scripts"] = scripts
        if source is not None:
            self._values["source"] = source
        if urls is not None:
            self._values["urls"] = urls
        if version is not None:
            self._values["version"] = version

    @builtins.property
    def authors(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The authors of the package.

        Must be in the form "name "

        :stability: experimental
        '''
        result = self._values.get("authors")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short description of the package (required).

        :stability: experimental
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def documentation(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the documentation of the project.

        :stability: experimental
        '''
        result = self._values.get("documentation")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def exclude(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of patterns that will be excluded in the final package.

        If a VCS is being used for a package, the exclude field will be seeded with
        the VCS’ ignore settings (.gitignore for git for example).

        :stability: experimental
        '''
        result = self._values.get("exclude")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def extras(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, typing.List[builtins.str]]]:
        '''(experimental) Package extras.

        :stability: experimental
        '''
        result = self._values.get("extras")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.List[builtins.str]]], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the website of the project.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def include(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of patterns that will be included in the final package.

        :stability: experimental
        '''
        result = self._values.get("include")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def keywords(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of keywords (max: 5) that the package is related to.

        :stability: experimental
        '''
        result = self._values.get("keywords")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) License of this package as an SPDX identifier.

        If the project is proprietary and does not use a specific license, you
        can set this value as "Proprietary".

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def maintainers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) the maintainers of the package.

        Must be in the form "name "

        :stability: experimental
        '''
        result = self._values.get("maintainers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the package (required).

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def package_mode(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Package mode (optional).

        :default: true

        :see: https://python-poetry.org/docs/pyproject/#package-mode
        :stability: experimental

        Example::

            false
        '''
        result = self._values.get("package_mode")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def packages(self) -> typing.Optional[typing.List[typing.Any]]:
        '''(experimental) A list of packages and modules to include in the final distribution.

        :stability: experimental
        '''
        result = self._values.get("packages")
        return typing.cast(typing.Optional[typing.List[typing.Any]], result)

    @builtins.property
    def plugins(self) -> typing.Any:
        '''(experimental) Plugins.

        Must be specified as a table.

        :see: https://toml.io/en/v1.0.0#table
        :stability: experimental
        '''
        result = self._values.get("plugins")
        return typing.cast(typing.Any, result)

    @builtins.property
    def readme(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the readme file of the package.

        :stability: experimental
        '''
        result = self._values.get("readme")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repository(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the repository of the project.

        :stability: experimental
        '''
        result = self._values.get("repository")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def scripts(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) The scripts or executables that will be installed when installing the package.

        :stability: experimental
        '''
        result = self._values.get("scripts")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def source(self) -> typing.Optional[typing.List[typing.Any]]:
        '''(experimental) Source registries from which packages are retrieved.

        :stability: experimental
        '''
        result = self._values.get("source")
        return typing.cast(typing.Optional[typing.List[typing.Any]], result)

    @builtins.property
    def urls(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Project custom URLs, in addition to homepage, repository and documentation.

        E.g. "Bug Tracker"

        :stability: experimental
        '''
        result = self._values.get("urls")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def version(self) -> typing.Optional[builtins.str]:
        '''(experimental) Version of the package (required).

        :stability: experimental
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PoetryPyprojectOptionsWithoutDeps(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.python.ProjectAuthor",
    jsii_struct_bases=[],
    name_mapping={"email": "email", "name": "name"},
)
class ProjectAuthor:
    def __init__(
        self,
        *,
        email: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param email: 
        :param name: 

        :stability: experimental
        :schema: projectAuthor
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c75ee0fa1f03d64ef2f4f70177834504f849664100250bdf991680eba3b01d4e)
            check_type(argname="argument email", value=email, expected_type=type_hints["email"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if email is not None:
            self._values["email"] = email
        if name is not None:
            self._values["name"] = name

    @builtins.property
    def email(self) -> typing.Optional[builtins.str]:
        '''
        :stability: experimental
        :schema: projectAuthor#email
        '''
        result = self._values.get("email")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''
        :stability: experimental
        :schema: projectAuthor#name
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "ProjectAuthor(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Projenrc(
    _projen_04054675.ProjenrcFile,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Projenrc",
):
    '''(experimental) Allows writing projenrc files in python.

    This will install ``projen`` as a Python dependency and will add a
    ``synth`` task which will run ``.projenrc.py``.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        filename: typing.Optional[builtins.str] = None,
        projen_version: typing.Optional[builtins.str] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project: -
        :param filename: (experimental) The name of the projenrc file. Default: ".projenrc.py"
        :param projen_version: (experimental) The projen version to use. Default: - current version
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd796c2ffac4ce790fd379f22162cb352a7e6e5fcca10c21249e16c756967555)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = ProjenrcOptions(
            filename=filename, projen_version=projen_version, python_exec=python_exec
        )

        jsii.create(self.__class__, self, [project, options])

    @jsii.member(jsii_name="projectCreation")
    def project_creation(
        self,
        *,
        args: typing.Mapping[builtins.str, typing.Any],
        comments: "_projen_04054675.InitProjectOptionHints",
        fqn: builtins.str,
        post: builtins.bool,
        synth: builtins.bool,
        type: typing.Union["_projen_04054675.ProjectType", typing.Dict[builtins.str, typing.Any]],
    ) -> None:
        '''(experimental) Called once, right after ``synthesize()``, only when the project is created for the first time.

        It does not run on later ``projen`` invocations. It only fires for ``projen new`` (or ``Projects.createProject``).
        Use it for deterministic, one-off file generation. Order across components is not guaranteed.

        :param args: (experimental) Initial arguments passed to ``projen new``.
        :param comments: (experimental) Include commented out options. Does not apply to projenrc.json files. Default: InitProjectOptionHints.FEATURED
        :param fqn: (experimental) The JSII FQN of the project type.
        :param post: (experimental) Whether ``projen new`` should run post-synthesis steps (e.g. package manager install). Default: true
        :param synth: (experimental) Whether ``projen new`` should call ``project.synth()`` after construction. Default: true
        :param type: (experimental) Project metadata.

        :stability: experimental
        '''
        init_project = _projen_04054675.InitProject(
            args=args, comments=comments, fqn=fqn, post=post, synth=synth, type=type
        )

        return typing.cast(None, jsii.invoke(self, "projectCreation", [init_project]))

    @builtins.property
    @jsii.member(jsii_name="filePath")
    def file_path(self) -> builtins.str:
        '''(experimental) The name of the projenrc file.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "filePath"))

    @builtins.property
    @jsii.member(jsii_name="pythonExec")
    def python_exec(self) -> builtins.str:
        '''(experimental) Path to the python executable to use.

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "pythonExec"))


@jsii.data_type(
    jsii_type="projen.python.ProjenrcOptions",
    jsii_struct_bases=[],
    name_mapping={
        "filename": "filename",
        "projen_version": "projenVersion",
        "python_exec": "pythonExec",
    },
)
class ProjenrcOptions:
    def __init__(
        self,
        *,
        filename: typing.Optional[builtins.str] = None,
        projen_version: typing.Optional[builtins.str] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for ``Projenrc``.

        :param filename: (experimental) The name of the projenrc file. Default: ".projenrc.py"
        :param projen_version: (experimental) The projen version to use. Default: - current version
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b016d0638a2d569458bc60c6c0631e67606ffba250b97da0a8bb994346743eb)
            check_type(argname="argument filename", value=filename, expected_type=type_hints["filename"])
            check_type(argname="argument projen_version", value=projen_version, expected_type=type_hints["projen_version"])
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if filename is not None:
            self._values["filename"] = filename
        if projen_version is not None:
            self._values["projen_version"] = projen_version
        if python_exec is not None:
            self._values["python_exec"] = python_exec

    @builtins.property
    def filename(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the projenrc file.

        :default: ".projenrc.py"

        :stability: experimental
        '''
        result = self._values.get("filename")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def projen_version(self) -> typing.Optional[builtins.str]:
        '''(experimental) The projen version to use.

        :default: - current version

        :stability: experimental
        '''
        result = self._values.get("projen_version")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "ProjenrcOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.python.PyprojectToml",
    jsii_struct_bases=[],
    name_mapping={
        "build_system": "buildSystem",
        "dependency_groups": "dependencyGroups",
        "project": "project",
        "tool": "tool",
    },
)
class PyprojectToml:
    def __init__(
        self,
        *,
        build_system: typing.Optional[typing.Union["BuildSystem", typing.Dict[builtins.str, typing.Any]]] = None,
        dependency_groups: typing.Any = None,
        project: typing.Optional[typing.Union["PyprojectTomlProject", typing.Dict[builtins.str, typing.Any]]] = None,
        tool: typing.Optional[typing.Union["PyprojectTomlTool", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param build_system: 
        :param dependency_groups: (experimental) Named groups of dependencies, similar to ``requirements.txt`` files, which launchers, IDEs, and other tools can find and identify by name. Each item in ``[dependency-groups]`` is defined as mapping of group name to list of `dependency specifiers <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_.
        :param project: (experimental) There are three kinds of metadata: *static*, *dynamic*, and *partially dynamic*. - Static metadata is listed in the ``[project]`` table directly and cannot be specified or changed by a tool. - Dynamic metadata key names are listed inside the ``dynamic`` key and represents metadata that a tool will later provide. - Partially dynamic metadata is specified in the ``[project]`` table as a list or table, and also listed in ``dynamic``, allowing the build backend to add entries but not modify or remove existing ones.
        :param tool: (experimental) Every tool that is used by the project can have users specify configuration data as long as they use a sub-table within ``[tool]``. Generally a project can use the subtable ``tool.$NAME`` if, and only if, they own the entry for ``$NAME`` in the Cheeseshop/PyPI.

        :stability: experimental
        :schema: PyprojectToml
        '''
        if isinstance(build_system, dict):
            build_system = BuildSystem(**build_system)
        if isinstance(project, dict):
            project = PyprojectTomlProject(**project)
        if isinstance(tool, dict):
            tool = PyprojectTomlTool(**tool)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1fc10fe84bb8f10fcd95137adbc465ef44fa0a114d64da3b25bdc76d9324fe3)
            check_type(argname="argument build_system", value=build_system, expected_type=type_hints["build_system"])
            check_type(argname="argument dependency_groups", value=dependency_groups, expected_type=type_hints["dependency_groups"])
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
            check_type(argname="argument tool", value=tool, expected_type=type_hints["tool"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if build_system is not None:
            self._values["build_system"] = build_system
        if dependency_groups is not None:
            self._values["dependency_groups"] = dependency_groups
        if project is not None:
            self._values["project"] = project
        if tool is not None:
            self._values["tool"] = tool

    @builtins.property
    def build_system(self) -> typing.Optional["BuildSystem"]:
        '''
        :stability: experimental
        :schema: PyprojectToml#build-system
        '''
        result = self._values.get("build_system")
        return typing.cast(typing.Optional["BuildSystem"], result)

    @builtins.property
    def dependency_groups(self) -> typing.Any:
        '''(experimental) Named groups of dependencies, similar to ``requirements.txt`` files, which launchers, IDEs, and other tools can find and identify by name. Each item in ``[dependency-groups]`` is defined as mapping of group name to list of `dependency specifiers <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_.

        :stability: experimental
        :schema: PyprojectToml#dependency-groups
        '''
        result = self._values.get("dependency_groups")
        return typing.cast(typing.Any, result)

    @builtins.property
    def project(self) -> typing.Optional["PyprojectTomlProject"]:
        '''(experimental) There are three kinds of metadata: *static*, *dynamic*, and *partially dynamic*.

        - Static metadata is listed in the ``[project]`` table directly and cannot be specified or changed by a tool.
        - Dynamic metadata key names are listed inside the ``dynamic`` key and represents metadata that a tool will later provide.
        - Partially dynamic metadata is specified in the ``[project]`` table as a list or table, and also listed in ``dynamic``, allowing the build backend to add entries but not modify or remove existing ones.

        :stability: experimental
        :schema: PyprojectToml#project
        '''
        result = self._values.get("project")
        return typing.cast(typing.Optional["PyprojectTomlProject"], result)

    @builtins.property
    def tool(self) -> typing.Optional["PyprojectTomlTool"]:
        '''(experimental) Every tool that is used by the project can have users specify configuration data as long as they use a sub-table within ``[tool]``.

        Generally a project can use the subtable ``tool.$NAME`` if, and only if, they own the entry for ``$NAME`` in the Cheeseshop/PyPI.

        :stability: experimental
        :schema: PyprojectToml#tool
        '''
        result = self._values.get("tool")
        return typing.cast(typing.Optional["PyprojectTomlTool"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PyprojectToml(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PyprojectTomlFile(
    _projen_04054675.TomlFile,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.PyprojectTomlFile",
):
    '''(experimental) Represents configuration of a pyproject.toml file.

    :see: https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
    :stability: experimental
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        *,
        build_system: typing.Optional[typing.Union["BuildSystem", typing.Dict[builtins.str, typing.Any]]] = None,
        dependency_groups: typing.Any = None,
        project: typing.Optional[typing.Union["PyprojectTomlProject", typing.Dict[builtins.str, typing.Any]]] = None,
        tool: typing.Optional[typing.Union["PyprojectTomlTool", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param scope: -
        :param build_system: 
        :param dependency_groups: (experimental) Named groups of dependencies, similar to ``requirements.txt`` files, which launchers, IDEs, and other tools can find and identify by name. Each item in ``[dependency-groups]`` is defined as mapping of group name to list of `dependency specifiers <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_.
        :param project: (experimental) There are three kinds of metadata: *static*, *dynamic*, and *partially dynamic*. - Static metadata is listed in the ``[project]`` table directly and cannot be specified or changed by a tool. - Dynamic metadata key names are listed inside the ``dynamic`` key and represents metadata that a tool will later provide. - Partially dynamic metadata is specified in the ``[project]`` table as a list or table, and also listed in ``dynamic``, allowing the build backend to add entries but not modify or remove existing ones.
        :param tool: (experimental) Every tool that is used by the project can have users specify configuration data as long as they use a sub-table within ``[tool]``. Generally a project can use the subtable ``tool.$NAME`` if, and only if, they own the entry for ``$NAME`` in the Cheeseshop/PyPI.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d9e7cb471169a85cb7809c67deb7b7e20dde1ce20a6a49f8357e0726c13b0040)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
        config = PyprojectToml(
            build_system=build_system,
            dependency_groups=dependency_groups,
            project=project,
            tool=tool,
        )

        jsii.create(self.__class__, self, [scope, config])

    @jsii.member(jsii_name="synthesizeContent")
    def _synthesize_content(
        self,
        resolver: "_projen_04054675.IResolver",
    ) -> typing.Optional[builtins.str]:
        '''(experimental) Implemented by derived classes and returns the contents of the file to emit.

        :param resolver: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c653bb340110f30f664421242162e21f98489f495f8991c5180052f98429065)
            check_type(argname="argument resolver", value=resolver, expected_type=type_hints["resolver"])
        return typing.cast(typing.Optional[builtins.str], jsii.invoke(self, "synthesizeContent", [resolver]))


@jsii.data_type(
    jsii_type="projen.python.PyprojectTomlProject",
    jsii_struct_bases=[],
    name_mapping={
        "name": "name",
        "authors": "authors",
        "classifiers": "classifiers",
        "dependencies": "dependencies",
        "description": "description",
        "dynamic": "dynamic",
        "entry_points": "entryPoints",
        "gui_scripts": "guiScripts",
        "import_names": "importNames",
        "import_namespaces": "importNamespaces",
        "keywords": "keywords",
        "license": "license",
        "license_files": "licenseFiles",
        "maintainers": "maintainers",
        "optional_dependencies": "optionalDependencies",
        "readme": "readme",
        "requires_python": "requiresPython",
        "scripts": "scripts",
        "urls": "urls",
        "version": "version",
    },
)
class PyprojectTomlProject:
    def __init__(
        self,
        *,
        name: builtins.str,
        authors: typing.Optional[typing.Sequence[typing.Union["ProjectAuthor", typing.Dict[builtins.str, typing.Any]]]] = None,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        dependencies: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        dynamic: typing.Optional[typing.Sequence["PyprojectTomlProjectDynamic"]] = None,
        entry_points: typing.Any = None,
        gui_scripts: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        import_names: typing.Optional[typing.Sequence[builtins.str]] = None,
        import_namespaces: typing.Optional[typing.Sequence[builtins.str]] = None,
        keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
        license: typing.Any = None,
        license_files: typing.Optional[typing.Sequence[builtins.str]] = None,
        maintainers: typing.Optional[typing.Sequence[typing.Union["ProjectAuthor", typing.Dict[builtins.str, typing.Any]]]] = None,
        optional_dependencies: typing.Any = None,
        readme: typing.Any = None,
        requires_python: typing.Optional[builtins.str] = None,
        scripts: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) There are three kinds of metadata: *static*, *dynamic*, and *partially dynamic*.

        - Static metadata is listed in the ``[project]`` table directly and cannot be specified or changed by a tool.
        - Dynamic metadata key names are listed inside the ``dynamic`` key and represents metadata that a tool will later provide.
        - Partially dynamic metadata is specified in the ``[project]`` table as a list or table, and also listed in ``dynamic``, allowing the build backend to add entries but not modify or remove existing ones.

        :param name: (experimental) Valid name consists only of ASCII letters and numbers, period, underscore and hyphen. It must start and end with a letter or number.
        :param authors: (experimental) People or organizations considered as 'authors' of the project. Each author is a table with ``name`` key, ``email`` key, or both.
        :param classifiers: (experimental) List of `Trove classifiers <https://pypi.org/classifiers/>`_ that describe the project. PyPI use the classifiers to categorize projects.
        :param dependencies: (experimental) An array of `dependency specifier <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_ strings, each representing a mandatory dependent package of the project.
        :param description: (experimental) Summary description of the project in one line. Tools may not accept multiple lines.
        :param dynamic: (experimental) Specifies which keys are intentionally unspecified under ``[project]`` table so build backend can/will provide such metadata dynamically. Each key must be listed only once. It is an error to both list a key in ``dynamic`` and use the key directly in ``[project]`` unless the key is a list or table with arbitrary entries (PEP 808), in which case the build backend may extend it. One of the most common usage is ``version``, which allows build backend to retrieve project version from source code or version control system instead of hardcoding it in ``pyproject.toml``.
        :param entry_points: (experimental) Extra `entry point groups <https://packaging.python.org/en/latest/specifications/entry-points/>`_ that allow applications to load plugins. For example, Pygments (a syntax highlighting tool) can use additional styles from separately installed packages through ``[project.entry-points."pygments.styles"]``. Each key is the name of the entry-point group, and each value is a table of entry points.
        :param gui_scripts: (experimental) Table of `entry points <https://packaging.python.org/en/latest/specifications/entry-points/>`_ that allows package installers to create a GUI wrapper for. Each key is the name of the script to be created, and each value is the function or object to all, in form of either ``importable.module`` or ``importable.module:object.attr``. Windows platform treats ``gui_scripts`` specially in that they are wrapped in a GUI executable, so they can be started without a console, but cannot use standard streams unless application code redirects them.
        :param import_names: (experimental) An array of strings specifying the import names that the project exclusively provides when installed.
        :param import_namespaces: (experimental) An array of strings specifying the import names that the project provides when installed, but not exclusively.
        :param keywords: (experimental) List of keywords or tags that describe the project. They could be used by search engines to categorize the project.
        :param license: (experimental) A string containing a valid `SPDX license expression <https://spdx.github.io/spdx-spec/v2.2.2/SPDX-license-expressions/>`_ (recommended), or a table with either: - ``file`` key specifying a relative path to a license file (deprecated per PEP 639), or - ``text`` key containing full license content (deprecated per PEP 639).
        :param license_files: (experimental) Relative paths or globs to paths of license files. Can be an empty list.
        :param maintainers: (experimental) People or organizations considered as 'maintainers' of the project. Each maintainer is a table with ``name`` key, ``email`` key, or both.
        :param optional_dependencies: (experimental) Each entry is a key/value pair, with the key specifying `extra feature name <https://packaging.python.org/en/latest/specifications/core-metadata/#provides-extra-multiple-use>`_ (such as ``socks`` in ``requests[socks]``), and value is an array of `dependency specifier <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_ strings.
        :param readme: (experimental) Value can be a relative path to text / markdown (``.md`` suffix) / reStructuredText (``.rst`` suffix) readme file, or a table with either: - ``file`` key containing path of aforementioned readme file, or - ``text`` key containing the full readme text embedded inside ``pyproject.toml``.
        :param requires_python: (experimental) Specifies the Python version(s) that the distribution is compatible with. Must be in the format specified in `Version specifiers <https://packaging.python.org/en/latest/specifications/version-specifiers/>`_.
        :param scripts: (experimental) Table of `entry points <https://packaging.python.org/en/latest/specifications/entry-points/>`_ that allows package installers to create a command-line wrapper for. Each key is the name of the script to be created, and each value is the function or object to all, in form of either ``importable.module`` or ``importable.module:object.attr``. Windows platform treats ``console_scripts`` specially in that they are wrapped in a console executable, so they are attached to a console and can use ``sys.stdin``, ``sys.stdout`` and ``sys.stderr`` for I/O.
        :param urls: (experimental) Table consisting one or multiple ``label: URL`` pairs. Common indexes like PyPI uses `well-known Project URLs <https://packaging.python.org/en/latest/specifications/well-known-project-urls/#well-known-labels>`_ when presenting project pages.
        :param version: (experimental) Version of the project, as defined in the `Version specifier specification <https://packaging.python.org/en/latest/specifications/version-specifiers/>`_, and preferably `already normalized <https://packaging.python.org/en/latest/specifications/version-specifiers/#normalization>`_.

        :stability: experimental
        :schema: PyprojectTomlProject
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8e342a1a2af5016dbe0f8461f2a5c512da049f10c5dfb936ea942878407c985)
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument authors", value=authors, expected_type=type_hints["authors"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument dependencies", value=dependencies, expected_type=type_hints["dependencies"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument dynamic", value=dynamic, expected_type=type_hints["dynamic"])
            check_type(argname="argument entry_points", value=entry_points, expected_type=type_hints["entry_points"])
            check_type(argname="argument gui_scripts", value=gui_scripts, expected_type=type_hints["gui_scripts"])
            check_type(argname="argument import_names", value=import_names, expected_type=type_hints["import_names"])
            check_type(argname="argument import_namespaces", value=import_namespaces, expected_type=type_hints["import_namespaces"])
            check_type(argname="argument keywords", value=keywords, expected_type=type_hints["keywords"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument license_files", value=license_files, expected_type=type_hints["license_files"])
            check_type(argname="argument maintainers", value=maintainers, expected_type=type_hints["maintainers"])
            check_type(argname="argument optional_dependencies", value=optional_dependencies, expected_type=type_hints["optional_dependencies"])
            check_type(argname="argument readme", value=readme, expected_type=type_hints["readme"])
            check_type(argname="argument requires_python", value=requires_python, expected_type=type_hints["requires_python"])
            check_type(argname="argument scripts", value=scripts, expected_type=type_hints["scripts"])
            check_type(argname="argument urls", value=urls, expected_type=type_hints["urls"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
        }
        if authors is not None:
            self._values["authors"] = authors
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if dependencies is not None:
            self._values["dependencies"] = dependencies
        if description is not None:
            self._values["description"] = description
        if dynamic is not None:
            self._values["dynamic"] = dynamic
        if entry_points is not None:
            self._values["entry_points"] = entry_points
        if gui_scripts is not None:
            self._values["gui_scripts"] = gui_scripts
        if import_names is not None:
            self._values["import_names"] = import_names
        if import_namespaces is not None:
            self._values["import_namespaces"] = import_namespaces
        if keywords is not None:
            self._values["keywords"] = keywords
        if license is not None:
            self._values["license"] = license
        if license_files is not None:
            self._values["license_files"] = license_files
        if maintainers is not None:
            self._values["maintainers"] = maintainers
        if optional_dependencies is not None:
            self._values["optional_dependencies"] = optional_dependencies
        if readme is not None:
            self._values["readme"] = readme
        if requires_python is not None:
            self._values["requires_python"] = requires_python
        if scripts is not None:
            self._values["scripts"] = scripts
        if urls is not None:
            self._values["urls"] = urls
        if version is not None:
            self._values["version"] = version

    @builtins.property
    def name(self) -> builtins.str:
        '''(experimental) Valid name consists only of ASCII letters and numbers, period, underscore and hyphen.

        It must start and end with a letter or number.

        :stability: experimental
        :schema: PyprojectTomlProject#name
        '''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def authors(self) -> typing.Optional[typing.List["ProjectAuthor"]]:
        '''(experimental) People or organizations considered as 'authors' of the project.

        Each author is a table with ``name`` key, ``email`` key, or both.

        :stability: experimental
        :schema: PyprojectTomlProject#authors
        '''
        result = self._values.get("authors")
        return typing.cast(typing.Optional[typing.List["ProjectAuthor"]], result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of `Trove classifiers <https://pypi.org/classifiers/>`_ that describe the project. PyPI use the classifiers to categorize projects.

        :stability: experimental
        :schema: PyprojectTomlProject#classifiers
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def dependencies(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) An array of `dependency specifier <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_ strings, each representing a mandatory dependent package of the project.

        :stability: experimental
        :schema: PyprojectTomlProject#dependencies
        '''
        result = self._values.get("dependencies")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) Summary description of the project in one line.

        Tools may not accept multiple lines.

        :stability: experimental
        :schema: PyprojectTomlProject#description
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def dynamic(self) -> typing.Optional[typing.List["PyprojectTomlProjectDynamic"]]:
        '''(experimental) Specifies which keys are intentionally unspecified under ``[project]`` table so build backend can/will provide such metadata dynamically.

        Each key must be listed only once. It is an error to both list a key in ``dynamic`` and use the key directly in ``[project]`` unless the key is a list or table with arbitrary entries (PEP 808), in which case the build backend may extend it.
        One of the most common usage is ``version``, which allows build backend to retrieve project version from source code or version control system instead of hardcoding it in ``pyproject.toml``.

        :stability: experimental
        :schema: PyprojectTomlProject#dynamic
        '''
        result = self._values.get("dynamic")
        return typing.cast(typing.Optional[typing.List["PyprojectTomlProjectDynamic"]], result)

    @builtins.property
    def entry_points(self) -> typing.Any:
        '''(experimental) Extra `entry point groups <https://packaging.python.org/en/latest/specifications/entry-points/>`_ that allow applications to load plugins. For example, Pygments (a syntax highlighting tool) can use additional styles from separately installed packages through ``[project.entry-points."pygments.styles"]``. Each key is the name of the entry-point group, and each value is a table of entry points.

        :stability: experimental
        :schema: PyprojectTomlProject#entry-points
        '''
        result = self._values.get("entry_points")
        return typing.cast(typing.Any, result)

    @builtins.property
    def gui_scripts(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Table of `entry points <https://packaging.python.org/en/latest/specifications/entry-points/>`_ that allows package installers to create a GUI wrapper for. Each key is the name of the script to be created, and each value is the function or object to all, in form of either ``importable.module`` or ``importable.module:object.attr``. Windows platform treats ``gui_scripts`` specially in that they are wrapped in a GUI executable, so they can be started without a console, but cannot use standard streams unless application code redirects them.

        :stability: experimental
        :schema: PyprojectTomlProject#gui-scripts
        '''
        result = self._values.get("gui_scripts")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def import_names(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) An array of strings specifying the import names that the project exclusively provides when installed.

        :stability: experimental
        :schema: PyprojectTomlProject#import-names
        '''
        result = self._values.get("import_names")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def import_namespaces(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) An array of strings specifying the import names that the project provides when installed, but not exclusively.

        :stability: experimental
        :schema: PyprojectTomlProject#import-namespaces
        '''
        result = self._values.get("import_namespaces")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def keywords(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of keywords or tags that describe the project.

        They could be used by search engines to categorize the project.

        :stability: experimental
        :schema: PyprojectTomlProject#keywords
        '''
        result = self._values.get("keywords")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def license(self) -> typing.Any:
        '''(experimental) A string containing a valid `SPDX license expression <https://spdx.github.io/spdx-spec/v2.2.2/SPDX-license-expressions/>`_ (recommended), or a table with either: - ``file`` key specifying a relative path to a license file (deprecated per PEP 639), or - ``text`` key containing full license content (deprecated per PEP 639).

        :stability: experimental
        :schema: PyprojectTomlProject#license
        '''
        result = self._values.get("license")
        return typing.cast(typing.Any, result)

    @builtins.property
    def license_files(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) Relative paths or globs to paths of license files.

        Can be an empty list.

        :stability: experimental
        :schema: PyprojectTomlProject#license-files
        '''
        result = self._values.get("license_files")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def maintainers(self) -> typing.Optional[typing.List["ProjectAuthor"]]:
        '''(experimental) People or organizations considered as 'maintainers' of the project.

        Each maintainer is a table with ``name`` key, ``email`` key, or both.

        :stability: experimental
        :schema: PyprojectTomlProject#maintainers
        '''
        result = self._values.get("maintainers")
        return typing.cast(typing.Optional[typing.List["ProjectAuthor"]], result)

    @builtins.property
    def optional_dependencies(self) -> typing.Any:
        '''(experimental) Each entry is a key/value pair, with the key specifying `extra feature name <https://packaging.python.org/en/latest/specifications/core-metadata/#provides-extra-multiple-use>`_ (such as ``socks`` in ``requests[socks]``), and value is an array of `dependency specifier <https://packaging.python.org/en/latest/specifications/dependency-specifiers/>`_ strings.

        :stability: experimental
        :schema: PyprojectTomlProject#optional-dependencies
        '''
        result = self._values.get("optional_dependencies")
        return typing.cast(typing.Any, result)

    @builtins.property
    def readme(self) -> typing.Any:
        '''(experimental) Value can be a relative path to text / markdown (``.md`` suffix) / reStructuredText (``.rst`` suffix) readme file, or a table with either: - ``file`` key containing path of aforementioned readme file, or - ``text`` key containing the full readme text embedded inside ``pyproject.toml``.

        :stability: experimental
        :schema: PyprojectTomlProject#readme
        '''
        result = self._values.get("readme")
        return typing.cast(typing.Any, result)

    @builtins.property
    def requires_python(self) -> typing.Optional[builtins.str]:
        '''(experimental) Specifies the Python version(s) that the distribution is compatible with.

        Must be in the format specified in `Version specifiers <https://packaging.python.org/en/latest/specifications/version-specifiers/>`_.

        :stability: experimental
        :schema: PyprojectTomlProject#requires-python
        '''
        result = self._values.get("requires_python")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def scripts(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Table of `entry points <https://packaging.python.org/en/latest/specifications/entry-points/>`_ that allows package installers to create a command-line wrapper for. Each key is the name of the script to be created, and each value is the function or object to all, in form of either ``importable.module`` or ``importable.module:object.attr``. Windows platform treats ``console_scripts`` specially in that they are wrapped in a console executable, so they are attached to a console and can use ``sys.stdin``, ``sys.stdout`` and ``sys.stderr`` for I/O.

        :stability: experimental
        :schema: PyprojectTomlProject#scripts
        '''
        result = self._values.get("scripts")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def urls(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Table consisting one or multiple ``label: URL`` pairs.

        Common indexes like PyPI uses `well-known Project URLs <https://packaging.python.org/en/latest/specifications/well-known-project-urls/#well-known-labels>`_ when presenting project pages.

        :stability: experimental
        :schema: PyprojectTomlProject#urls
        '''
        result = self._values.get("urls")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def version(self) -> typing.Optional[builtins.str]:
        '''(experimental) Version of the project, as defined in the `Version specifier specification <https://packaging.python.org/en/latest/specifications/version-specifiers/>`_, and preferably `already normalized <https://packaging.python.org/en/latest/specifications/version-specifiers/#normalization>`_.

        :stability: experimental
        :schema: PyprojectTomlProject#version
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PyprojectTomlProject(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.enum(jsii_type="projen.python.PyprojectTomlProjectDynamic")
class PyprojectTomlProjectDynamic(enum.Enum):
    '''
    :stability: experimental
    :schema: PyprojectTomlProjectDynamic
    '''

    VERSION = "VERSION"
    '''(experimental) version.

    :stability: experimental
    '''
    DESCRIPTION = "DESCRIPTION"
    '''(experimental) description.

    :stability: experimental
    '''
    README = "README"
    '''(experimental) readme.

    :stability: experimental
    '''
    REQUIRES_HYPHEN_PYTHON = "REQUIRES_HYPHEN_PYTHON"
    '''(experimental) requires-python.

    :stability: experimental
    '''
    LICENSE = "LICENSE"
    '''(experimental) license.

    :stability: experimental
    '''
    LICENSE_HYPHEN_FILES = "LICENSE_HYPHEN_FILES"
    '''(experimental) license-files.

    :stability: experimental
    '''
    AUTHORS = "AUTHORS"
    '''(experimental) authors.

    :stability: experimental
    '''
    MAINTAINERS = "MAINTAINERS"
    '''(experimental) maintainers.

    :stability: experimental
    '''
    KEYWORDS = "KEYWORDS"
    '''(experimental) keywords.

    :stability: experimental
    '''
    CLASSIFIERS = "CLASSIFIERS"
    '''(experimental) classifiers.

    :stability: experimental
    '''
    URLS = "URLS"
    '''(experimental) urls.

    :stability: experimental
    '''
    SCRIPTS = "SCRIPTS"
    '''(experimental) scripts.

    :stability: experimental
    '''
    GUI_HYPHEN_SCRIPTS = "GUI_HYPHEN_SCRIPTS"
    '''(experimental) gui-scripts.

    :stability: experimental
    '''
    ENTRY_HYPHEN_POINTS = "ENTRY_HYPHEN_POINTS"
    '''(experimental) entry-points.

    :stability: experimental
    '''
    DEPENDENCIES = "DEPENDENCIES"
    '''(experimental) dependencies.

    :stability: experimental
    '''
    OPTIONAL_HYPHEN_DEPENDENCIES = "OPTIONAL_HYPHEN_DEPENDENCIES"
    '''(experimental) optional-dependencies.

    :stability: experimental
    '''
    IMPORT_HYPHEN_NAMES = "IMPORT_HYPHEN_NAMES"
    '''(experimental) import-names.

    :stability: experimental
    '''
    IMPORT_HYPHEN_NAMESPACES = "IMPORT_HYPHEN_NAMESPACES"
    '''(experimental) import-namespaces.

    :stability: experimental
    '''


@jsii.data_type(
    jsii_type="projen.python.PyprojectTomlTool",
    jsii_struct_bases=[],
    name_mapping={
        "black": "black",
        "cibuildwheel": "cibuildwheel",
        "complexipy": "complexipy",
        "coverage": "coverage",
        "dfc": "dfc",
        "docstring_format_checker": "docstringFormatChecker",
        "fastapi": "fastapi",
        "flake8": "flake8",
        "flit": "flit",
        "hatch": "hatch",
        "inwards": "inwards",
        "isort": "isort",
        "maturin": "maturin",
        "mypy": "mypy",
        "pdm": "pdm",
        "pixi": "pixi",
        "poe": "poe",
        "poetry": "poetry",
        "poetry_dynamic_versioning": "poetryDynamicVersioning",
        "pylint": "pylint",
        "pyright": "pyright",
        "pytest": "pytest",
        "quikrun": "quikrun",
        "repo_review": "repoReview",
        "ruff": "ruff",
        "scheduled": "scheduled",
        "scikit_build": "scikitBuild",
        "semantic_release": "semanticRelease",
        "setuptools": "setuptools",
        "setuptools_scm": "setuptoolsScm",
        "simplint": "simplint",
        "taskipy": "taskipy",
        "tombi": "tombi",
        "tox": "tox",
        "ty": "ty",
        "uv": "uv",
        "workers": "workers",
    },
)
class PyprojectTomlTool:
    def __init__(
        self,
        *,
        black: typing.Any = None,
        cibuildwheel: typing.Any = None,
        complexipy: typing.Any = None,
        coverage: typing.Any = None,
        dfc: typing.Any = None,
        docstring_format_checker: typing.Any = None,
        fastapi: typing.Any = None,
        flake8: typing.Any = None,
        flit: typing.Any = None,
        hatch: typing.Any = None,
        inwards: typing.Any = None,
        isort: typing.Any = None,
        maturin: typing.Any = None,
        mypy: typing.Any = None,
        pdm: typing.Any = None,
        pixi: typing.Any = None,
        poe: typing.Any = None,
        poetry: typing.Any = None,
        poetry_dynamic_versioning: typing.Any = None,
        pylint: typing.Any = None,
        pyright: typing.Any = None,
        pytest: typing.Any = None,
        quikrun: typing.Any = None,
        repo_review: typing.Any = None,
        ruff: typing.Any = None,
        scheduled: typing.Any = None,
        scikit_build: typing.Any = None,
        semantic_release: typing.Any = None,
        setuptools: typing.Any = None,
        setuptools_scm: typing.Any = None,
        simplint: typing.Any = None,
        taskipy: typing.Any = None,
        tombi: typing.Any = None,
        tox: typing.Any = None,
        ty: typing.Any = None,
        uv: typing.Any = None,
        workers: typing.Any = None,
    ) -> None:
        '''(experimental) Every tool that is used by the project can have users specify configuration data as long as they use a sub-table within ``[tool]``.

        Generally a project can use the subtable ``tool.$NAME`` if, and only if, they own the entry for ``$NAME`` in the Cheeseshop/PyPI.

        :param black: (experimental) The uncompromising Python code formatter.
        :param cibuildwheel: (experimental) Build Python wheels for all platforms.
        :param complexipy: (experimental) Measures how hard Python code is for humans to understand.
        :param coverage: 
        :param dfc: (experimental) A CLI tool to check and validate Python docstring formatting and completeness.
        :param docstring_format_checker: (experimental) A CLI tool to check and validate Python docstring formatting and completeness.
        :param fastapi: (experimental) FastAPI web framework configuration.
        :param flake8: 
        :param flit: (experimental) Simple packaging tool for pure Python modules and packages.
        :param hatch: (experimental) Modern, extensible Python project management.
        :param inwards: (experimental) Architecture linter for Python: layers, bounded contexts and package shapes. https://sircypkowskyy.github.io/inwards/guides/configuration/
        :param isort: (experimental) A Python utility to sort imports.
        :param maturin: (experimental) Build and publish crates with pyo3, cffi and uniffi bindings as well as rust binaries as python packages.
        :param mypy: (experimental) Optional static typing for Python.
        :param pdm: (experimental) A modern Python package manager with PEP 621 support.
        :param pixi: (experimental) A package manager and task runner.
        :param poe: (experimental) A task runner that works well with ``pyproject.toml`` files.
        :param poetry: (experimental) Python dependency management and packaging made easy.
        :param poetry_dynamic_versioning: (experimental) Dynamic versioning plugin for Poetry, based on VCS tags.
        :param pylint: 
        :param pyright: (experimental) Static type checker for Python.
        :param pytest: (experimental) Standardized automated testing of Python packages.
        :param quikrun: (experimental) A CLI tool to run code files instantly without typing complex commands in terminal.
        :param repo_review: (experimental) Review a repository for best practices.
        :param ruff: (experimental) An extremely fast Python linter and formatter, written in Rust.
        :param scheduled: (experimental) Scheduled jobs in Python's ``pyproject.toml``. This is a specification for declaring recurring scheduled jobs in Python projects, in ``pyproject.toml``. It defines how jobs are declared and how providers would run them. It does not provide a specific implementation for running scheduled jobs, because that is provider specific. For example, a file at ``app/jobs.py`` could define:: def clean_files(): print("Running cleanup...") You could define a scheduled job to run that function once per day with:: [tool.scheduled.clean-files] every = "day" entrypoint = "app.jobs:clean_files"
        :param scikit_build: (experimental) Improved build system generator for Python C/C++/Fortran extensions.
        :param semantic_release: (experimental) Automatic semantic versioning, changelog generation and publishing for Python projects.
        :param setuptools: (experimental) Easily download, build, install, upgrade, and uninstall Python packages.
        :param setuptools_scm: (experimental) Manage Python package versions using SCM (e.g. Git).
        :param simplint: (experimental) Ruff companion linter with extra checks that make Python easier to read and review.
        :param taskipy: (experimental) The complementary task runner for python.
        :param tombi: (experimental) Tombi is a toolkit for TOML; providing a formatter/linter and language server
        :param tox: (experimental) Standardized automated testing of Python packages.
        :param ty: (experimental) An extremely fast Python type checker, written in Rust.
        :param uv: (experimental) An extremely fast Python package installer and resolver, written in Rust.
        :param workers: (experimental) **Workers** lets you define your project's background programs in one place: the ``pyproject.toml`` file. These programs are called **workers**. They keep running to do work, like sending emails or processing files. A **provider** is a service or tool that runs your application. Providers can support this format to read your configuration and start your workers. Each worker needs a name and a **command** to run:: [tool.workers.my-background-worker] command = "python -m app.worker" [tool.workers.my-tasks-worker] command = "celery -A app.celery worker" [tool.workers.some-important-reports] command = "sheppy work" You choose the worker names: ``my-background-worker``, ``my-tasks-worker``, and ``some-important-reports`` in this example. The provider runs each worker's command in a separate process.

        :stability: experimental
        :schema: PyprojectTomlTool
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bc2ba765e25294b713eef60bd54f79fe7e8b12bdfb44298beec4d108cc84cf15)
            check_type(argname="argument black", value=black, expected_type=type_hints["black"])
            check_type(argname="argument cibuildwheel", value=cibuildwheel, expected_type=type_hints["cibuildwheel"])
            check_type(argname="argument complexipy", value=complexipy, expected_type=type_hints["complexipy"])
            check_type(argname="argument coverage", value=coverage, expected_type=type_hints["coverage"])
            check_type(argname="argument dfc", value=dfc, expected_type=type_hints["dfc"])
            check_type(argname="argument docstring_format_checker", value=docstring_format_checker, expected_type=type_hints["docstring_format_checker"])
            check_type(argname="argument fastapi", value=fastapi, expected_type=type_hints["fastapi"])
            check_type(argname="argument flake8", value=flake8, expected_type=type_hints["flake8"])
            check_type(argname="argument flit", value=flit, expected_type=type_hints["flit"])
            check_type(argname="argument hatch", value=hatch, expected_type=type_hints["hatch"])
            check_type(argname="argument inwards", value=inwards, expected_type=type_hints["inwards"])
            check_type(argname="argument isort", value=isort, expected_type=type_hints["isort"])
            check_type(argname="argument maturin", value=maturin, expected_type=type_hints["maturin"])
            check_type(argname="argument mypy", value=mypy, expected_type=type_hints["mypy"])
            check_type(argname="argument pdm", value=pdm, expected_type=type_hints["pdm"])
            check_type(argname="argument pixi", value=pixi, expected_type=type_hints["pixi"])
            check_type(argname="argument poe", value=poe, expected_type=type_hints["poe"])
            check_type(argname="argument poetry", value=poetry, expected_type=type_hints["poetry"])
            check_type(argname="argument poetry_dynamic_versioning", value=poetry_dynamic_versioning, expected_type=type_hints["poetry_dynamic_versioning"])
            check_type(argname="argument pylint", value=pylint, expected_type=type_hints["pylint"])
            check_type(argname="argument pyright", value=pyright, expected_type=type_hints["pyright"])
            check_type(argname="argument pytest", value=pytest, expected_type=type_hints["pytest"])
            check_type(argname="argument quikrun", value=quikrun, expected_type=type_hints["quikrun"])
            check_type(argname="argument repo_review", value=repo_review, expected_type=type_hints["repo_review"])
            check_type(argname="argument ruff", value=ruff, expected_type=type_hints["ruff"])
            check_type(argname="argument scheduled", value=scheduled, expected_type=type_hints["scheduled"])
            check_type(argname="argument scikit_build", value=scikit_build, expected_type=type_hints["scikit_build"])
            check_type(argname="argument semantic_release", value=semantic_release, expected_type=type_hints["semantic_release"])
            check_type(argname="argument setuptools", value=setuptools, expected_type=type_hints["setuptools"])
            check_type(argname="argument setuptools_scm", value=setuptools_scm, expected_type=type_hints["setuptools_scm"])
            check_type(argname="argument simplint", value=simplint, expected_type=type_hints["simplint"])
            check_type(argname="argument taskipy", value=taskipy, expected_type=type_hints["taskipy"])
            check_type(argname="argument tombi", value=tombi, expected_type=type_hints["tombi"])
            check_type(argname="argument tox", value=tox, expected_type=type_hints["tox"])
            check_type(argname="argument ty", value=ty, expected_type=type_hints["ty"])
            check_type(argname="argument uv", value=uv, expected_type=type_hints["uv"])
            check_type(argname="argument workers", value=workers, expected_type=type_hints["workers"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if black is not None:
            self._values["black"] = black
        if cibuildwheel is not None:
            self._values["cibuildwheel"] = cibuildwheel
        if complexipy is not None:
            self._values["complexipy"] = complexipy
        if coverage is not None:
            self._values["coverage"] = coverage
        if dfc is not None:
            self._values["dfc"] = dfc
        if docstring_format_checker is not None:
            self._values["docstring_format_checker"] = docstring_format_checker
        if fastapi is not None:
            self._values["fastapi"] = fastapi
        if flake8 is not None:
            self._values["flake8"] = flake8
        if flit is not None:
            self._values["flit"] = flit
        if hatch is not None:
            self._values["hatch"] = hatch
        if inwards is not None:
            self._values["inwards"] = inwards
        if isort is not None:
            self._values["isort"] = isort
        if maturin is not None:
            self._values["maturin"] = maturin
        if mypy is not None:
            self._values["mypy"] = mypy
        if pdm is not None:
            self._values["pdm"] = pdm
        if pixi is not None:
            self._values["pixi"] = pixi
        if poe is not None:
            self._values["poe"] = poe
        if poetry is not None:
            self._values["poetry"] = poetry
        if poetry_dynamic_versioning is not None:
            self._values["poetry_dynamic_versioning"] = poetry_dynamic_versioning
        if pylint is not None:
            self._values["pylint"] = pylint
        if pyright is not None:
            self._values["pyright"] = pyright
        if pytest is not None:
            self._values["pytest"] = pytest
        if quikrun is not None:
            self._values["quikrun"] = quikrun
        if repo_review is not None:
            self._values["repo_review"] = repo_review
        if ruff is not None:
            self._values["ruff"] = ruff
        if scheduled is not None:
            self._values["scheduled"] = scheduled
        if scikit_build is not None:
            self._values["scikit_build"] = scikit_build
        if semantic_release is not None:
            self._values["semantic_release"] = semantic_release
        if setuptools is not None:
            self._values["setuptools"] = setuptools
        if setuptools_scm is not None:
            self._values["setuptools_scm"] = setuptools_scm
        if simplint is not None:
            self._values["simplint"] = simplint
        if taskipy is not None:
            self._values["taskipy"] = taskipy
        if tombi is not None:
            self._values["tombi"] = tombi
        if tox is not None:
            self._values["tox"] = tox
        if ty is not None:
            self._values["ty"] = ty
        if uv is not None:
            self._values["uv"] = uv
        if workers is not None:
            self._values["workers"] = workers

    @builtins.property
    def black(self) -> typing.Any:
        '''(experimental) The uncompromising Python code formatter.

        :stability: experimental
        :schema: PyprojectTomlTool#black
        '''
        result = self._values.get("black")
        return typing.cast(typing.Any, result)

    @builtins.property
    def cibuildwheel(self) -> typing.Any:
        '''(experimental) Build Python wheels for all platforms.

        :stability: experimental
        :schema: PyprojectTomlTool#cibuildwheel
        '''
        result = self._values.get("cibuildwheel")
        return typing.cast(typing.Any, result)

    @builtins.property
    def complexipy(self) -> typing.Any:
        '''(experimental) Measures how hard Python code is for humans to understand.

        :stability: experimental
        :schema: PyprojectTomlTool#complexipy
        '''
        result = self._values.get("complexipy")
        return typing.cast(typing.Any, result)

    @builtins.property
    def coverage(self) -> typing.Any:
        '''
        :stability: experimental
        :schema: PyprojectTomlTool#coverage
        '''
        result = self._values.get("coverage")
        return typing.cast(typing.Any, result)

    @builtins.property
    def dfc(self) -> typing.Any:
        '''(experimental) A CLI tool to check and validate Python docstring formatting and completeness.

        :stability: experimental
        :schema: PyprojectTomlTool#dfc
        '''
        result = self._values.get("dfc")
        return typing.cast(typing.Any, result)

    @builtins.property
    def docstring_format_checker(self) -> typing.Any:
        '''(experimental) A CLI tool to check and validate Python docstring formatting and completeness.

        :stability: experimental
        :schema: PyprojectTomlTool#docstring-format-checker
        '''
        result = self._values.get("docstring_format_checker")
        return typing.cast(typing.Any, result)

    @builtins.property
    def fastapi(self) -> typing.Any:
        '''(experimental) FastAPI web framework configuration.

        :stability: experimental
        :schema: PyprojectTomlTool#fastapi
        '''
        result = self._values.get("fastapi")
        return typing.cast(typing.Any, result)

    @builtins.property
    def flake8(self) -> typing.Any:
        '''
        :stability: experimental
        :schema: PyprojectTomlTool#flake8
        '''
        result = self._values.get("flake8")
        return typing.cast(typing.Any, result)

    @builtins.property
    def flit(self) -> typing.Any:
        '''(experimental) Simple packaging tool for pure Python modules and packages.

        :stability: experimental
        :schema: PyprojectTomlTool#flit
        '''
        result = self._values.get("flit")
        return typing.cast(typing.Any, result)

    @builtins.property
    def hatch(self) -> typing.Any:
        '''(experimental) Modern, extensible Python project management.

        :stability: experimental
        :schema: PyprojectTomlTool#hatch
        '''
        result = self._values.get("hatch")
        return typing.cast(typing.Any, result)

    @builtins.property
    def inwards(self) -> typing.Any:
        '''(experimental) Architecture linter for Python: layers, bounded contexts and package shapes.

        https://sircypkowskyy.github.io/inwards/guides/configuration/

        :stability: experimental
        :schema: PyprojectTomlTool#inwards
        '''
        result = self._values.get("inwards")
        return typing.cast(typing.Any, result)

    @builtins.property
    def isort(self) -> typing.Any:
        '''(experimental) A Python utility to sort imports.

        :stability: experimental
        :schema: PyprojectTomlTool#isort
        '''
        result = self._values.get("isort")
        return typing.cast(typing.Any, result)

    @builtins.property
    def maturin(self) -> typing.Any:
        '''(experimental) Build and publish crates with pyo3, cffi and uniffi bindings as well as rust binaries as python packages.

        :stability: experimental
        :schema: PyprojectTomlTool#maturin
        '''
        result = self._values.get("maturin")
        return typing.cast(typing.Any, result)

    @builtins.property
    def mypy(self) -> typing.Any:
        '''(experimental) Optional static typing for Python.

        :stability: experimental
        :schema: PyprojectTomlTool#mypy
        '''
        result = self._values.get("mypy")
        return typing.cast(typing.Any, result)

    @builtins.property
    def pdm(self) -> typing.Any:
        '''(experimental) A modern Python package manager with PEP 621 support.

        :stability: experimental
        :schema: PyprojectTomlTool#pdm
        '''
        result = self._values.get("pdm")
        return typing.cast(typing.Any, result)

    @builtins.property
    def pixi(self) -> typing.Any:
        '''(experimental) A package manager and task runner.

        :stability: experimental
        :schema: PyprojectTomlTool#pixi
        '''
        result = self._values.get("pixi")
        return typing.cast(typing.Any, result)

    @builtins.property
    def poe(self) -> typing.Any:
        '''(experimental) A task runner that works well with ``pyproject.toml`` files.

        :stability: experimental
        :schema: PyprojectTomlTool#poe
        '''
        result = self._values.get("poe")
        return typing.cast(typing.Any, result)

    @builtins.property
    def poetry(self) -> typing.Any:
        '''(experimental) Python dependency management and packaging made easy.

        :stability: experimental
        :schema: PyprojectTomlTool#poetry
        '''
        result = self._values.get("poetry")
        return typing.cast(typing.Any, result)

    @builtins.property
    def poetry_dynamic_versioning(self) -> typing.Any:
        '''(experimental) Dynamic versioning plugin for Poetry, based on VCS tags.

        :stability: experimental
        :schema: PyprojectTomlTool#poetry-dynamic-versioning
        '''
        result = self._values.get("poetry_dynamic_versioning")
        return typing.cast(typing.Any, result)

    @builtins.property
    def pylint(self) -> typing.Any:
        '''
        :stability: experimental
        :schema: PyprojectTomlTool#pylint
        '''
        result = self._values.get("pylint")
        return typing.cast(typing.Any, result)

    @builtins.property
    def pyright(self) -> typing.Any:
        '''(experimental) Static type checker for Python.

        :stability: experimental
        :schema: PyprojectTomlTool#pyright
        '''
        result = self._values.get("pyright")
        return typing.cast(typing.Any, result)

    @builtins.property
    def pytest(self) -> typing.Any:
        '''(experimental) Standardized automated testing of Python packages.

        :stability: experimental
        :schema: PyprojectTomlTool#pytest
        '''
        result = self._values.get("pytest")
        return typing.cast(typing.Any, result)

    @builtins.property
    def quikrun(self) -> typing.Any:
        '''(experimental) A CLI tool to run code files instantly without typing complex commands in terminal.

        :stability: experimental
        :schema: PyprojectTomlTool#quikrun
        '''
        result = self._values.get("quikrun")
        return typing.cast(typing.Any, result)

    @builtins.property
    def repo_review(self) -> typing.Any:
        '''(experimental) Review a repository for best practices.

        :stability: experimental
        :schema: PyprojectTomlTool#repo-review
        '''
        result = self._values.get("repo_review")
        return typing.cast(typing.Any, result)

    @builtins.property
    def ruff(self) -> typing.Any:
        '''(experimental) An extremely fast Python linter and formatter, written in Rust.

        :stability: experimental
        :schema: PyprojectTomlTool#ruff
        '''
        result = self._values.get("ruff")
        return typing.cast(typing.Any, result)

    @builtins.property
    def scheduled(self) -> typing.Any:
        '''(experimental) Scheduled jobs in Python's ``pyproject.toml``.

        This is a specification for declaring recurring scheduled jobs in Python projects, in ``pyproject.toml``.

        It defines how jobs are declared and how providers would run them.

        It does not provide a specific implementation for running scheduled jobs, because that is provider specific.

        For example, a file at ``app/jobs.py`` could define::

           def clean_files():
           print("Running cleanup...")

        You could define a scheduled job to run that function once per day with::

           [tool.scheduled.clean-files]
           every = "day"
           entrypoint = "app.jobs:clean_files"

        :stability: experimental
        :schema: PyprojectTomlTool#scheduled
        '''
        result = self._values.get("scheduled")
        return typing.cast(typing.Any, result)

    @builtins.property
    def scikit_build(self) -> typing.Any:
        '''(experimental) Improved build system generator for Python C/C++/Fortran extensions.

        :stability: experimental
        :schema: PyprojectTomlTool#scikit-build
        '''
        result = self._values.get("scikit_build")
        return typing.cast(typing.Any, result)

    @builtins.property
    def semantic_release(self) -> typing.Any:
        '''(experimental) Automatic semantic versioning, changelog generation and publishing for Python projects.

        :stability: experimental
        :schema: PyprojectTomlTool#semantic_release
        '''
        result = self._values.get("semantic_release")
        return typing.cast(typing.Any, result)

    @builtins.property
    def setuptools(self) -> typing.Any:
        '''(experimental) Easily download, build, install, upgrade, and uninstall Python packages.

        :stability: experimental
        :schema: PyprojectTomlTool#setuptools
        '''
        result = self._values.get("setuptools")
        return typing.cast(typing.Any, result)

    @builtins.property
    def setuptools_scm(self) -> typing.Any:
        '''(experimental) Manage Python package versions using SCM (e.g. Git).

        :stability: experimental
        :schema: PyprojectTomlTool#setuptools_scm
        '''
        result = self._values.get("setuptools_scm")
        return typing.cast(typing.Any, result)

    @builtins.property
    def simplint(self) -> typing.Any:
        '''(experimental) Ruff companion linter with extra checks that make Python easier to read and review.

        :stability: experimental
        :schema: PyprojectTomlTool#simplint
        '''
        result = self._values.get("simplint")
        return typing.cast(typing.Any, result)

    @builtins.property
    def taskipy(self) -> typing.Any:
        '''(experimental) The complementary task runner for python.

        :stability: experimental
        :schema: PyprojectTomlTool#taskipy
        '''
        result = self._values.get("taskipy")
        return typing.cast(typing.Any, result)

    @builtins.property
    def tombi(self) -> typing.Any:
        '''(experimental) Tombi is a toolkit for TOML;

        providing a formatter/linter and language server

        :stability: experimental
        :schema: PyprojectTomlTool#tombi
        '''
        result = self._values.get("tombi")
        return typing.cast(typing.Any, result)

    @builtins.property
    def tox(self) -> typing.Any:
        '''(experimental) Standardized automated testing of Python packages.

        :stability: experimental
        :schema: PyprojectTomlTool#tox
        '''
        result = self._values.get("tox")
        return typing.cast(typing.Any, result)

    @builtins.property
    def ty(self) -> typing.Any:
        '''(experimental) An extremely fast Python type checker, written in Rust.

        :stability: experimental
        :schema: PyprojectTomlTool#ty
        '''
        result = self._values.get("ty")
        return typing.cast(typing.Any, result)

    @builtins.property
    def uv(self) -> typing.Any:
        '''(experimental) An extremely fast Python package installer and resolver, written in Rust.

        :stability: experimental
        :schema: PyprojectTomlTool#uv
        '''
        result = self._values.get("uv")
        return typing.cast(typing.Any, result)

    @builtins.property
    def workers(self) -> typing.Any:
        '''(experimental) **Workers** lets you define your project's background programs in one place: the ``pyproject.toml`` file.

        These programs are called **workers**. They keep running to do work, like sending emails or processing files.

        A **provider** is a service or tool that runs your application. Providers can support this format to read your configuration and start your workers.

        Each worker needs a name and a **command** to run::

           [tool.workers.my-background-worker]
           command = "python -m app.worker"

           [tool.workers.my-tasks-worker]
           command = "celery -A app.celery worker"

           [tool.workers.some-important-reports]
           command = "sheppy work"

        You choose the worker names: ``my-background-worker``, ``my-tasks-worker``, and ``some-important-reports`` in this example.

        The provider runs each worker's command in a separate process.

        :stability: experimental
        :schema: PyprojectTomlTool#workers
        '''
        result = self._values.get("workers")
        return typing.cast(typing.Any, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PyprojectTomlTool(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Pytest(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Pytest",
):
    '''
    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        max_failures: typing.Optional[jsii.Number] = None,
        test_match: typing.Optional[typing.Sequence[builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project: -
        :param max_failures: (experimental) Stop the testing process after the first N failures.
        :param test_match: (experimental) List of paths to test files or directories. Useful when all project tests are in a known location to speed up test collection and to avoid picking up undesired tests by accident. Leave empty to discover all test_*.py or *_test.py files, per Pytest default. Glob patterns are supported, including ``**`` for recursive matching. The entries form pytest's ``testpaths`` setting, which is parsed like a shell word list, so a path containing spaces has to be quoted: ``["'my tests'"]``. Default: []
        :param version: (experimental) Pytest version. Default: "8.3.5"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce0d8c554f8b4609921caa32636cdf3f53ff29d779d94c8c46d6322903608390)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = PytestOptions(
            max_failures=max_failures, test_match=test_match, version=version
        )

        jsii.create(self.__class__, self, [project, options])

    @builtins.property
    @jsii.member(jsii_name="testMatch")
    def test_match(self) -> typing.List[builtins.str]:
        '''
        :stability: experimental
        '''
        return typing.cast(typing.List[builtins.str], jsii.get(self, "testMatch"))


@jsii.data_type(
    jsii_type="projen.python.PytestOptions",
    jsii_struct_bases=[],
    name_mapping={
        "max_failures": "maxFailures",
        "test_match": "testMatch",
        "version": "version",
    },
)
class PytestOptions:
    def __init__(
        self,
        *,
        max_failures: typing.Optional[jsii.Number] = None,
        test_match: typing.Optional[typing.Sequence[builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param max_failures: (experimental) Stop the testing process after the first N failures.
        :param test_match: (experimental) List of paths to test files or directories. Useful when all project tests are in a known location to speed up test collection and to avoid picking up undesired tests by accident. Leave empty to discover all test_*.py or *_test.py files, per Pytest default. Glob patterns are supported, including ``**`` for recursive matching. The entries form pytest's ``testpaths`` setting, which is parsed like a shell word list, so a path containing spaces has to be quoted: ``["'my tests'"]``. Default: []
        :param version: (experimental) Pytest version. Default: "8.3.5"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4be1ab17806d0a3326c1d1b9ba1180daed1458dcbff7d77f34e7381dd37165f7)
            check_type(argname="argument max_failures", value=max_failures, expected_type=type_hints["max_failures"])
            check_type(argname="argument test_match", value=test_match, expected_type=type_hints["test_match"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if max_failures is not None:
            self._values["max_failures"] = max_failures
        if test_match is not None:
            self._values["test_match"] = test_match
        if version is not None:
            self._values["version"] = version

    @builtins.property
    def max_failures(self) -> typing.Optional[jsii.Number]:
        '''(experimental) Stop the testing process after the first N failures.

        :stability: experimental
        '''
        result = self._values.get("max_failures")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def test_match(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of paths to test files or directories.

        Useful when all project tests are in a known location to speed up
        test collection and to avoid picking up undesired tests by accident.

        Leave empty to discover all test_*.py or *_test.py files, per Pytest default.
        Glob patterns are supported, including ``**`` for recursive matching.

        The entries form pytest's ``testpaths`` setting, which is parsed like a shell
        word list, so a path containing spaces has to be quoted: ``["'my tests'"]``.

        :default: []

        :stability: experimental

        Example::

            ["tests/unit", "tests/qa"]
        '''
        result = self._values.get("test_match")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def version(self) -> typing.Optional[builtins.str]:
        '''(experimental) Pytest version.

        :default: "8.3.5"

        :stability: experimental
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PytestOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PytestSample(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.PytestSample",
):
    '''(experimental) Python test code sample.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        module_name: builtins.str,
        testdir: builtins.str,
    ) -> None:
        '''
        :param project: -
        :param module_name: (experimental) Name of the python package as used in imports and filenames.
        :param testdir: (experimental) Test directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f906cb8312da613b5dac7c5b6dd5f8891604f7db731a9229768f798e6394360)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = PytestSampleOptions(module_name=module_name, testdir=testdir)

        jsii.create(self.__class__, self, [project, options])


@jsii.data_type(
    jsii_type="projen.python.PytestSampleOptions",
    jsii_struct_bases=[],
    name_mapping={"module_name": "moduleName", "testdir": "testdir"},
)
class PytestSampleOptions:
    def __init__(self, *, module_name: builtins.str, testdir: builtins.str) -> None:
        '''(experimental) Options for python test code sample.

        :param module_name: (experimental) Name of the python package as used in imports and filenames.
        :param testdir: (experimental) Test directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9b5cfbd23e5eff6fb71d7178234cc3a49b80cef2a1ed3e2ea3f3f214250a2735)
            check_type(argname="argument module_name", value=module_name, expected_type=type_hints["module_name"])
            check_type(argname="argument testdir", value=testdir, expected_type=type_hints["testdir"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "module_name": module_name,
            "testdir": testdir,
        }

    @builtins.property
    def module_name(self) -> builtins.str:
        '''(experimental) Name of the python package as used in imports and filenames.

        :stability: experimental
        '''
        result = self._values.get("module_name")
        assert result is not None, "Required property 'module_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def testdir(self) -> builtins.str:
        '''(experimental) Test directory.

        :stability: experimental
        '''
        result = self._values.get("testdir")
        assert result is not None, "Required property 'testdir' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PytestSampleOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.python.PythonExecutableOptions",
    jsii_struct_bases=[],
    name_mapping={"python_exec": "pythonExec"},
)
class PythonExecutableOptions:
    def __init__(self, *, python_exec: typing.Optional[builtins.str] = None) -> None:
        '''
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2e52d39265c79dce55d02ecbca3fd41f5ed02feea62ba37e574f0706e33d0fa1)
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if python_exec is not None:
            self._values["python_exec"] = python_exec

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PythonExecutableOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.python.PythonPackagingOptions",
    jsii_struct_bases=[],
    name_mapping={
        "author_email": "authorEmail",
        "author_name": "authorName",
        "version": "version",
        "classifiers": "classifiers",
        "description": "description",
        "homepage": "homepage",
        "license": "license",
        "package_name": "packageName",
        "poetry_options": "poetryOptions",
        "setup_config": "setupConfig",
        "uv_options": "uvOptions",
    },
)
class PythonPackagingOptions:
    def __init__(
        self,
        *,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.

        :stability: experimental
        '''
        if isinstance(poetry_options, dict):
            poetry_options = PoetryPyprojectOptionsWithoutDeps(**poetry_options)
        if isinstance(uv_options, dict):
            uv_options = UvOptions(**uv_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8103f3b830f25b7a5e774ec261700198b120623a2bd5b4934a1fd82d8b48fb8a)
            check_type(argname="argument author_email", value=author_email, expected_type=type_hints["author_email"])
            check_type(argname="argument author_name", value=author_name, expected_type=type_hints["author_name"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument package_name", value=package_name, expected_type=type_hints["package_name"])
            check_type(argname="argument poetry_options", value=poetry_options, expected_type=type_hints["poetry_options"])
            check_type(argname="argument setup_config", value=setup_config, expected_type=type_hints["setup_config"])
            check_type(argname="argument uv_options", value=uv_options, expected_type=type_hints["uv_options"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "author_email": author_email,
            "author_name": author_name,
            "version": version,
        }
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if homepage is not None:
            self._values["homepage"] = homepage
        if license is not None:
            self._values["license"] = license
        if package_name is not None:
            self._values["package_name"] = package_name
        if poetry_options is not None:
            self._values["poetry_options"] = poetry_options
        if setup_config is not None:
            self._values["setup_config"] = setup_config
        if uv_options is not None:
            self._values["uv_options"] = uv_options

    @builtins.property
    def author_email(self) -> builtins.str:
        '''(experimental) Author's e-mail.

        :default: $GIT_USER_EMAIL

        :stability: experimental
        '''
        result = self._values.get("author_email")
        assert result is not None, "Required property 'author_email' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def author_name(self) -> builtins.str:
        '''(experimental) Author's name.

        :default: $GIT_USER_NAME

        :stability: experimental
        '''
        result = self._values.get("author_name")
        assert result is not None, "Required property 'author_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def version(self) -> builtins.str:
        '''(experimental) Version of the package.

        :default: "0.1.0"

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("version")
        assert result is not None, "Required property 'version' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short description of the package.

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the website of the project.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) License of this package as an SPDX identifier.

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def package_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Package name.

        :stability: experimental
        '''
        result = self._values.get("package_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def poetry_options(self) -> typing.Optional["PoetryPyprojectOptionsWithoutDeps"]:
        '''(experimental) Additional options to set for poetry if using poetry.

        :stability: experimental
        '''
        result = self._values.get("poetry_options")
        return typing.cast(typing.Optional["PoetryPyprojectOptionsWithoutDeps"], result)

    @builtins.property
    def setup_config(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) Additional fields to pass in the setup() function if using setuptools.

        :stability: experimental
        '''
        result = self._values.get("setup_config")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def uv_options(self) -> typing.Optional["UvOptions"]:
        '''(experimental) Additional options to set for uv if using uv.

        :stability: experimental
        '''
        result = self._values.get("uv_options")
        return typing.cast(typing.Optional["UvOptions"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PythonPackagingOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PythonProject(
    _github_c49f935d.GitHubProject,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.PythonProject",
):
    '''(experimental) Python project.

    :stability: experimental
    :pjid: python
    '''

    def __init__(
        self,
        *,
        module_name: builtins.str,
        deps: typing.Optional[typing.Sequence[builtins.str]] = None,
        dev_deps: typing.Optional[typing.Sequence[builtins.str]] = None,
        pip: typing.Optional[builtins.bool] = None,
        poetry: typing.Optional[builtins.bool] = None,
        projenrc_js: typing.Optional[builtins.bool] = None,
        projenrc_js_options: typing.Optional[typing.Union["_javascript_eb5dbe11.ProjenrcOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        projenrc_python: typing.Optional[builtins.bool] = None,
        projenrc_python_options: typing.Optional[typing.Union["ProjenrcOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        projenrc_ts: typing.Optional[builtins.bool] = None,
        projenrc_ts_options: typing.Optional[typing.Union["_typescript_7a66cf84.ProjenrcTsOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pytest: typing.Optional[builtins.bool] = None,
        pytest_options: typing.Optional[typing.Union["PytestOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        sample: typing.Optional[builtins.bool] = None,
        sample_testdir: typing.Optional[builtins.str] = None,
        setuptools: typing.Optional[builtins.bool] = None,
        uv: typing.Optional[builtins.bool] = None,
        venv: typing.Optional[builtins.bool] = None,
        venv_options: typing.Optional[typing.Union["VenvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_approve_options: typing.Optional[typing.Union["_github_c49f935d.AutoApproveOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_merge: typing.Optional[builtins.bool] = None,
        auto_merge_options: typing.Optional[typing.Union["_github_c49f935d.AutoMergeOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        clobber: typing.Optional[builtins.bool] = None,
        dev_container: typing.Optional[builtins.bool] = None,
        github: typing.Optional[builtins.bool] = None,
        github_options: typing.Optional[typing.Union["_github_c49f935d.GitHubOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        gitpod: typing.Optional[builtins.bool] = None,
        projen_credentials: typing.Optional["_github_c49f935d.GithubCredentials"] = None,
        readme: typing.Optional[typing.Union["_projen_04054675.SampleReadmeProps", typing.Dict[builtins.str, typing.Any]]] = None,
        stale: typing.Optional[builtins.bool] = None,
        stale_options: typing.Optional[typing.Union["_github_c49f935d.StaleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        vscode: typing.Optional[builtins.bool] = None,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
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
        :param module_name: (experimental) Name of the python package as used in imports and filenames. Must only consist of alphanumeric characters and underscores. Default: $PYTHON_MODULE_NAME
        :param deps: (experimental) List of runtime dependencies for this project. Dependencies use the format: ``<module>@<semver>`` Additional dependencies can be added via ``project.addDependency()``. Default: []
        :param dev_deps: (experimental) List of dev dependencies for this project. Dependencies use the format: ``<module>@<semver>`` Additional dependencies can be added via ``project.addDevDependency()``. Default: []
        :param pip: (experimental) Use pip with a requirements.txt file to track project dependencies. Default: - true, unless poetry is true, then false
        :param poetry: (experimental) Use poetry to manage your project dependencies, virtual environment, and (optional) packaging/publishing. This feature is incompatible with pip, setuptools, or venv. If you set this option to ``true``, then pip, setuptools, and venv must be set to ``false``. Default: false
        :param projenrc_js: (experimental) Use projenrc in javascript. This will install ``projen`` as a JavaScript dependency and add a ``synth`` task which will run ``.projenrc.js``. Default: false
        :param projenrc_js_options: (experimental) Options related to projenrc in JavaScript. Default: - default options
        :param projenrc_python: (experimental) Use projenrc in Python. This will install ``projen`` as a Python dependency and add a ``synth`` task which will run ``.projenrc.py``. Default: true
        :param projenrc_python_options: (experimental) Options related to projenrc in python. Default: - default options
        :param projenrc_ts: (experimental) Use projenrc in TypeScript. This will create a tsconfig file (default: ``tsconfig.projen.json``) and use a typescript runner in the default task to parse the project source files. Default: false
        :param projenrc_ts_options: (experimental) Options related to projenrc in TypeScript. Default: - default options
        :param pytest: (experimental) Include pytest tests. Default: true
        :param pytest_options: (experimental) pytest options. Default: - defaults
        :param sample: (experimental) Include sample code and test if the relevant directories don't exist. Default: true
        :param sample_testdir: (experimental) Location of sample tests. Typically the same directory where project tests will be located. Default: "tests"
        :param setuptools: (experimental) Use setuptools with a setup.py script for packaging and publishing. Default: - true, unless poetry is true, then false
        :param uv: (experimental) Use uv to manage your project dependencies, virtual environment, and (optional) packaging/publishing. Default: false
        :param venv: (experimental) Use venv to manage a virtual environment for installing dependencies inside. Default: - true, unless poetry is true, then false
        :param venv_options: (experimental) Venv options. Default: - defaults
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
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"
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

        :stability: experimental
        '''
        options = PythonProjectOptions(
            module_name=module_name,
            deps=deps,
            dev_deps=dev_deps,
            pip=pip,
            poetry=poetry,
            projenrc_js=projenrc_js,
            projenrc_js_options=projenrc_js_options,
            projenrc_python=projenrc_python,
            projenrc_python_options=projenrc_python_options,
            projenrc_ts=projenrc_ts,
            projenrc_ts_options=projenrc_ts_options,
            pytest=pytest,
            pytest_options=pytest_options,
            sample=sample,
            sample_testdir=sample_testdir,
            setuptools=setuptools,
            uv=uv,
            venv=venv,
            venv_options=venv_options,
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
            author_email=author_email,
            author_name=author_name,
            version=version,
            classifiers=classifiers,
            description=description,
            homepage=homepage,
            license=license,
            package_name=package_name,
            poetry_options=poetry_options,
            setup_config=setup_config,
            uv_options=uv_options,
            python_exec=python_exec,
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

    @jsii.member(jsii_name="addDependency")
    def add_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a runtime dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a5ee2a55fcd2f05c58ed239d24778a97a2b596e77b30827e01f8317271c640f)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDependency", [spec]))

    @jsii.member(jsii_name="addDevDependency")
    def add_dev_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a dev dependency.

        :param spec: Format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9bf6346493f3e97c3520eabbc98ddadd2df44eb356611961df9963df24f53dd)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDevDependency", [spec]))

    @jsii.member(jsii_name="postSynthesize")
    def post_synthesize(self) -> None:
        '''(experimental) Called after all components are synthesized.

        Order is *not* guaranteed.

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "postSynthesize", []))

    @builtins.property
    @jsii.member(jsii_name="depsManager")
    def deps_manager(self) -> "IPythonDeps":
        '''(experimental) API for managing dependencies.

        :stability: experimental
        '''
        return typing.cast("IPythonDeps", jsii.get(self, "depsManager"))

    @builtins.property
    @jsii.member(jsii_name="envManager")
    def env_manager(self) -> "IPythonEnv":
        '''(experimental) API for managing the Python runtime environment.

        :stability: experimental
        '''
        return typing.cast("IPythonEnv", jsii.get(self, "envManager"))

    @builtins.property
    @jsii.member(jsii_name="moduleName")
    def module_name(self) -> builtins.str:
        '''(experimental) Python module name (the project name, with any hyphens or periods replaced with underscores).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "moduleName"))

    @builtins.property
    @jsii.member(jsii_name="sampleTestdir")
    def sample_testdir(self) -> builtins.str:
        '''(experimental) Directory where sample tests are located.

        :default: "tests"

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "sampleTestdir"))

    @builtins.property
    @jsii.member(jsii_name="version")
    def version(self) -> builtins.str:
        '''(experimental) Version of the package for distribution (should follow semver).

        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "version"))

    @builtins.property
    @jsii.member(jsii_name="packagingManager")
    def packaging_manager(self) -> typing.Optional["IPythonPackaging"]:
        '''(experimental) API for managing packaging the project as a library.

        Only applies when the ``projectType`` is LIB.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["IPythonPackaging"], jsii.get(self, "packagingManager"))

    @builtins.property
    @jsii.member(jsii_name="pytest")
    def pytest(self) -> typing.Optional["Pytest"]:
        '''(experimental) Pytest component.

        :stability: experimental
        '''
        return typing.cast(typing.Optional["Pytest"], jsii.get(self, "pytest"))

    @pytest.setter
    def pytest(self, value: typing.Optional["Pytest"]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cabdb593e4357c0da03ac92882cb152b8d7fd4429738682c7081bc2132bad82b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "pytest", value)


@jsii.data_type(
    jsii_type="projen.python.PythonProjectOptions",
    jsii_struct_bases=[
        _github_c49f935d.GitHubProjectOptions,
        PythonPackagingOptions,
        PythonExecutableOptions,
    ],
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
        "author_email": "authorEmail",
        "author_name": "authorName",
        "version": "version",
        "classifiers": "classifiers",
        "description": "description",
        "homepage": "homepage",
        "license": "license",
        "package_name": "packageName",
        "poetry_options": "poetryOptions",
        "setup_config": "setupConfig",
        "uv_options": "uvOptions",
        "python_exec": "pythonExec",
        "module_name": "moduleName",
        "deps": "deps",
        "dev_deps": "devDeps",
        "pip": "pip",
        "poetry": "poetry",
        "projenrc_js": "projenrcJs",
        "projenrc_js_options": "projenrcJsOptions",
        "projenrc_python": "projenrcPython",
        "projenrc_python_options": "projenrcPythonOptions",
        "projenrc_ts": "projenrcTs",
        "projenrc_ts_options": "projenrcTsOptions",
        "pytest": "pytest",
        "pytest_options": "pytestOptions",
        "sample": "sample",
        "sample_testdir": "sampleTestdir",
        "setuptools": "setuptools",
        "uv": "uv",
        "venv": "venv",
        "venv_options": "venvOptions",
    },
)
class PythonProjectOptions(
    _github_c49f935d.GitHubProjectOptions,
    PythonPackagingOptions,
    PythonExecutableOptions,
):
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
        auto_approve_options: typing.Optional[typing.Union["_github_c49f935d.AutoApproveOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        auto_merge: typing.Optional[builtins.bool] = None,
        auto_merge_options: typing.Optional[typing.Union["_github_c49f935d.AutoMergeOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        clobber: typing.Optional[builtins.bool] = None,
        dev_container: typing.Optional[builtins.bool] = None,
        github: typing.Optional[builtins.bool] = None,
        github_options: typing.Optional[typing.Union["_github_c49f935d.GitHubOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        gitpod: typing.Optional[builtins.bool] = None,
        projen_credentials: typing.Optional["_github_c49f935d.GithubCredentials"] = None,
        readme: typing.Optional[typing.Union["_projen_04054675.SampleReadmeProps", typing.Dict[builtins.str, typing.Any]]] = None,
        stale: typing.Optional[builtins.bool] = None,
        stale_options: typing.Optional[typing.Union["_github_c49f935d.StaleOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        vscode: typing.Optional[builtins.bool] = None,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
        module_name: builtins.str,
        deps: typing.Optional[typing.Sequence[builtins.str]] = None,
        dev_deps: typing.Optional[typing.Sequence[builtins.str]] = None,
        pip: typing.Optional[builtins.bool] = None,
        poetry: typing.Optional[builtins.bool] = None,
        projenrc_js: typing.Optional[builtins.bool] = None,
        projenrc_js_options: typing.Optional[typing.Union["_javascript_eb5dbe11.ProjenrcOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        projenrc_python: typing.Optional[builtins.bool] = None,
        projenrc_python_options: typing.Optional[typing.Union["ProjenrcOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        projenrc_ts: typing.Optional[builtins.bool] = None,
        projenrc_ts_options: typing.Optional[typing.Union["_typescript_7a66cf84.ProjenrcTsOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        pytest: typing.Optional[builtins.bool] = None,
        pytest_options: typing.Optional[typing.Union["PytestOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        sample: typing.Optional[builtins.bool] = None,
        sample_testdir: typing.Optional[builtins.str] = None,
        setuptools: typing.Optional[builtins.bool] = None,
        uv: typing.Optional[builtins.bool] = None,
        venv: typing.Optional[builtins.bool] = None,
        venv_options: typing.Optional[typing.Union["VenvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Options for ``PythonProject``.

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
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"
        :param module_name: (experimental) Name of the python package as used in imports and filenames. Must only consist of alphanumeric characters and underscores. Default: $PYTHON_MODULE_NAME
        :param deps: (experimental) List of runtime dependencies for this project. Dependencies use the format: ``<module>@<semver>`` Additional dependencies can be added via ``project.addDependency()``. Default: []
        :param dev_deps: (experimental) List of dev dependencies for this project. Dependencies use the format: ``<module>@<semver>`` Additional dependencies can be added via ``project.addDevDependency()``. Default: []
        :param pip: (experimental) Use pip with a requirements.txt file to track project dependencies. Default: - true, unless poetry is true, then false
        :param poetry: (experimental) Use poetry to manage your project dependencies, virtual environment, and (optional) packaging/publishing. This feature is incompatible with pip, setuptools, or venv. If you set this option to ``true``, then pip, setuptools, and venv must be set to ``false``. Default: false
        :param projenrc_js: (experimental) Use projenrc in javascript. This will install ``projen`` as a JavaScript dependency and add a ``synth`` task which will run ``.projenrc.js``. Default: false
        :param projenrc_js_options: (experimental) Options related to projenrc in JavaScript. Default: - default options
        :param projenrc_python: (experimental) Use projenrc in Python. This will install ``projen`` as a Python dependency and add a ``synth`` task which will run ``.projenrc.py``. Default: true
        :param projenrc_python_options: (experimental) Options related to projenrc in python. Default: - default options
        :param projenrc_ts: (experimental) Use projenrc in TypeScript. This will create a tsconfig file (default: ``tsconfig.projen.json``) and use a typescript runner in the default task to parse the project source files. Default: false
        :param projenrc_ts_options: (experimental) Options related to projenrc in TypeScript. Default: - default options
        :param pytest: (experimental) Include pytest tests. Default: true
        :param pytest_options: (experimental) pytest options. Default: - defaults
        :param sample: (experimental) Include sample code and test if the relevant directories don't exist. Default: true
        :param sample_testdir: (experimental) Location of sample tests. Typically the same directory where project tests will be located. Default: "tests"
        :param setuptools: (experimental) Use setuptools with a setup.py script for packaging and publishing. Default: - true, unless poetry is true, then false
        :param uv: (experimental) Use uv to manage your project dependencies, virtual environment, and (optional) packaging/publishing. Default: false
        :param venv: (experimental) Use venv to manage a virtual environment for installing dependencies inside. Default: - true, unless poetry is true, then false
        :param venv_options: (experimental) Venv options. Default: - defaults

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
            auto_approve_options = _github_c49f935d.AutoApproveOptions(**auto_approve_options)
        if isinstance(auto_merge_options, dict):
            auto_merge_options = _github_c49f935d.AutoMergeOptions(**auto_merge_options)
        if isinstance(github_options, dict):
            github_options = _github_c49f935d.GitHubOptions(**github_options)
        if isinstance(readme, dict):
            readme = _projen_04054675.SampleReadmeProps(**readme)
        if isinstance(stale_options, dict):
            stale_options = _github_c49f935d.StaleOptions(**stale_options)
        if isinstance(poetry_options, dict):
            poetry_options = PoetryPyprojectOptionsWithoutDeps(**poetry_options)
        if isinstance(uv_options, dict):
            uv_options = UvOptions(**uv_options)
        if isinstance(projenrc_js_options, dict):
            projenrc_js_options = _javascript_eb5dbe11.ProjenrcOptions(**projenrc_js_options)
        if isinstance(projenrc_python_options, dict):
            projenrc_python_options = ProjenrcOptions(**projenrc_python_options)
        if isinstance(projenrc_ts_options, dict):
            projenrc_ts_options = _typescript_7a66cf84.ProjenrcTsOptions(**projenrc_ts_options)
        if isinstance(pytest_options, dict):
            pytest_options = PytestOptions(**pytest_options)
        if isinstance(venv_options, dict):
            venv_options = VenvOptions(**venv_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b659222a1357930d78c896c62a88d02f0761b15a41c74e5e00700ccfe61b8712)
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
            check_type(argname="argument author_email", value=author_email, expected_type=type_hints["author_email"])
            check_type(argname="argument author_name", value=author_name, expected_type=type_hints["author_name"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument package_name", value=package_name, expected_type=type_hints["package_name"])
            check_type(argname="argument poetry_options", value=poetry_options, expected_type=type_hints["poetry_options"])
            check_type(argname="argument setup_config", value=setup_config, expected_type=type_hints["setup_config"])
            check_type(argname="argument uv_options", value=uv_options, expected_type=type_hints["uv_options"])
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
            check_type(argname="argument module_name", value=module_name, expected_type=type_hints["module_name"])
            check_type(argname="argument deps", value=deps, expected_type=type_hints["deps"])
            check_type(argname="argument dev_deps", value=dev_deps, expected_type=type_hints["dev_deps"])
            check_type(argname="argument pip", value=pip, expected_type=type_hints["pip"])
            check_type(argname="argument poetry", value=poetry, expected_type=type_hints["poetry"])
            check_type(argname="argument projenrc_js", value=projenrc_js, expected_type=type_hints["projenrc_js"])
            check_type(argname="argument projenrc_js_options", value=projenrc_js_options, expected_type=type_hints["projenrc_js_options"])
            check_type(argname="argument projenrc_python", value=projenrc_python, expected_type=type_hints["projenrc_python"])
            check_type(argname="argument projenrc_python_options", value=projenrc_python_options, expected_type=type_hints["projenrc_python_options"])
            check_type(argname="argument projenrc_ts", value=projenrc_ts, expected_type=type_hints["projenrc_ts"])
            check_type(argname="argument projenrc_ts_options", value=projenrc_ts_options, expected_type=type_hints["projenrc_ts_options"])
            check_type(argname="argument pytest", value=pytest, expected_type=type_hints["pytest"])
            check_type(argname="argument pytest_options", value=pytest_options, expected_type=type_hints["pytest_options"])
            check_type(argname="argument sample", value=sample, expected_type=type_hints["sample"])
            check_type(argname="argument sample_testdir", value=sample_testdir, expected_type=type_hints["sample_testdir"])
            check_type(argname="argument setuptools", value=setuptools, expected_type=type_hints["setuptools"])
            check_type(argname="argument uv", value=uv, expected_type=type_hints["uv"])
            check_type(argname="argument venv", value=venv, expected_type=type_hints["venv"])
            check_type(argname="argument venv_options", value=venv_options, expected_type=type_hints["venv_options"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
            "author_email": author_email,
            "author_name": author_name,
            "version": version,
            "module_name": module_name,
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
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if homepage is not None:
            self._values["homepage"] = homepage
        if license is not None:
            self._values["license"] = license
        if package_name is not None:
            self._values["package_name"] = package_name
        if poetry_options is not None:
            self._values["poetry_options"] = poetry_options
        if setup_config is not None:
            self._values["setup_config"] = setup_config
        if uv_options is not None:
            self._values["uv_options"] = uv_options
        if python_exec is not None:
            self._values["python_exec"] = python_exec
        if deps is not None:
            self._values["deps"] = deps
        if dev_deps is not None:
            self._values["dev_deps"] = dev_deps
        if pip is not None:
            self._values["pip"] = pip
        if poetry is not None:
            self._values["poetry"] = poetry
        if projenrc_js is not None:
            self._values["projenrc_js"] = projenrc_js
        if projenrc_js_options is not None:
            self._values["projenrc_js_options"] = projenrc_js_options
        if projenrc_python is not None:
            self._values["projenrc_python"] = projenrc_python
        if projenrc_python_options is not None:
            self._values["projenrc_python_options"] = projenrc_python_options
        if projenrc_ts is not None:
            self._values["projenrc_ts"] = projenrc_ts
        if projenrc_ts_options is not None:
            self._values["projenrc_ts_options"] = projenrc_ts_options
        if pytest is not None:
            self._values["pytest"] = pytest
        if pytest_options is not None:
            self._values["pytest_options"] = pytest_options
        if sample is not None:
            self._values["sample"] = sample
        if sample_testdir is not None:
            self._values["sample_testdir"] = sample_testdir
        if setuptools is not None:
            self._values["setuptools"] = setuptools
        if uv is not None:
            self._values["uv"] = uv
        if venv is not None:
            self._values["venv"] = venv
        if venv_options is not None:
            self._values["venv_options"] = venv_options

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
    def auto_approve_options(
        self,
    ) -> typing.Optional["_github_c49f935d.AutoApproveOptions"]:
        '''(experimental) Enable and configure the 'auto approve' workflow.

        :default: - auto approve is disabled

        :stability: experimental
        '''
        result = self._values.get("auto_approve_options")
        return typing.cast(typing.Optional["_github_c49f935d.AutoApproveOptions"], result)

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
    def auto_merge_options(
        self,
    ) -> typing.Optional["_github_c49f935d.AutoMergeOptions"]:
        '''(experimental) Configure options for automatic merging on GitHub.

        Has no effect if
        ``github.mergify`` or ``autoMerge`` is set to false.

        :default: - see defaults in ``AutoMergeOptions``

        :stability: experimental
        '''
        result = self._values.get("auto_merge_options")
        return typing.cast(typing.Optional["_github_c49f935d.AutoMergeOptions"], result)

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
    def github_options(self) -> typing.Optional["_github_c49f935d.GitHubOptions"]:
        '''(experimental) Options for GitHub integration.

        :default: - see GitHubOptions

        :stability: experimental
        '''
        result = self._values.get("github_options")
        return typing.cast(typing.Optional["_github_c49f935d.GitHubOptions"], result)

    @builtins.property
    def gitpod(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Add a Gitpod development environment.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("gitpod")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projen_credentials(
        self,
    ) -> typing.Optional["_github_c49f935d.GithubCredentials"]:
        '''(experimental) Choose a method of providing GitHub API access for projen workflows.

        :default: - use a personal access token named PROJEN_GITHUB_TOKEN

        :stability: experimental
        '''
        result = self._values.get("projen_credentials")
        return typing.cast(typing.Optional["_github_c49f935d.GithubCredentials"], result)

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
    def stale_options(self) -> typing.Optional["_github_c49f935d.StaleOptions"]:
        '''(experimental) Auto-close stale issues and pull requests.

        To disable set ``stale`` to ``false``.

        :default: - see defaults in ``StaleOptions``

        :stability: experimental
        '''
        result = self._values.get("stale_options")
        return typing.cast(typing.Optional["_github_c49f935d.StaleOptions"], result)

    @builtins.property
    def vscode(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Enable VSCode integration.

        Enabled by default for root projects. Disabled for non-root projects.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("vscode")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def author_email(self) -> builtins.str:
        '''(experimental) Author's e-mail.

        :default: $GIT_USER_EMAIL

        :stability: experimental
        '''
        result = self._values.get("author_email")
        assert result is not None, "Required property 'author_email' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def author_name(self) -> builtins.str:
        '''(experimental) Author's name.

        :default: $GIT_USER_NAME

        :stability: experimental
        '''
        result = self._values.get("author_name")
        assert result is not None, "Required property 'author_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def version(self) -> builtins.str:
        '''(experimental) Version of the package.

        :default: "0.1.0"

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("version")
        assert result is not None, "Required property 'version' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short description of the package.

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the website of the project.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) License of this package as an SPDX identifier.

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def package_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Package name.

        :stability: experimental
        '''
        result = self._values.get("package_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def poetry_options(self) -> typing.Optional["PoetryPyprojectOptionsWithoutDeps"]:
        '''(experimental) Additional options to set for poetry if using poetry.

        :stability: experimental
        '''
        result = self._values.get("poetry_options")
        return typing.cast(typing.Optional["PoetryPyprojectOptionsWithoutDeps"], result)

    @builtins.property
    def setup_config(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) Additional fields to pass in the setup() function if using setuptools.

        :stability: experimental
        '''
        result = self._values.get("setup_config")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def uv_options(self) -> typing.Optional["UvOptions"]:
        '''(experimental) Additional options to set for uv if using uv.

        :stability: experimental
        '''
        result = self._values.get("uv_options")
        return typing.cast(typing.Optional["UvOptions"], result)

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def module_name(self) -> builtins.str:
        '''(experimental) Name of the python package as used in imports and filenames.

        Must only consist of alphanumeric characters and underscores.

        :default: $PYTHON_MODULE_NAME

        :stability: experimental
        '''
        result = self._values.get("module_name")
        assert result is not None, "Required property 'module_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def deps(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of runtime dependencies for this project.

        Dependencies use the format: ``<module>@<semver>``

        Additional dependencies can be added via ``project.addDependency()``.

        :default: []

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("deps")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def dev_deps(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of dev dependencies for this project.

        Dependencies use the format: ``<module>@<semver>``

        Additional dependencies can be added via ``project.addDevDependency()``.

        :default: []

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("dev_deps")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def pip(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use pip with a requirements.txt file to track project dependencies.

        :default: - true, unless poetry is true, then false

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("pip")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def poetry(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use poetry to manage your project dependencies, virtual environment, and (optional) packaging/publishing.

        This feature is incompatible with pip, setuptools, or venv.
        If you set this option to ``true``, then pip, setuptools, and venv must be set to ``false``.

        :default: false

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("poetry")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projenrc_js(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use projenrc in javascript.

        This will install ``projen`` as a JavaScript dependency and add a ``synth``
        task which will run ``.projenrc.js``.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("projenrc_js")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projenrc_js_options(
        self,
    ) -> typing.Optional["_javascript_eb5dbe11.ProjenrcOptions"]:
        '''(experimental) Options related to projenrc in JavaScript.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("projenrc_js_options")
        return typing.cast(typing.Optional["_javascript_eb5dbe11.ProjenrcOptions"], result)

    @builtins.property
    def projenrc_python(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use projenrc in Python.

        This will install ``projen`` as a Python dependency and add a ``synth``
        task which will run ``.projenrc.py``.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("projenrc_python")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projenrc_python_options(self) -> typing.Optional["ProjenrcOptions"]:
        '''(experimental) Options related to projenrc in python.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("projenrc_python_options")
        return typing.cast(typing.Optional["ProjenrcOptions"], result)

    @builtins.property
    def projenrc_ts(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use projenrc in TypeScript.

        This will create a tsconfig file (default: ``tsconfig.projen.json``)
        and use a typescript runner in the default task to parse the project source files.

        :default: false

        :stability: experimental
        '''
        result = self._values.get("projenrc_ts")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def projenrc_ts_options(
        self,
    ) -> typing.Optional["_typescript_7a66cf84.ProjenrcTsOptions"]:
        '''(experimental) Options related to projenrc in TypeScript.

        :default: - default options

        :stability: experimental
        '''
        result = self._values.get("projenrc_ts_options")
        return typing.cast(typing.Optional["_typescript_7a66cf84.ProjenrcTsOptions"], result)

    @builtins.property
    def pytest(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Include pytest tests.

        :default: true

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("pytest")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def pytest_options(self) -> typing.Optional["PytestOptions"]:
        '''(experimental) pytest options.

        :default: - defaults

        :stability: experimental
        '''
        result = self._values.get("pytest_options")
        return typing.cast(typing.Optional["PytestOptions"], result)

    @builtins.property
    def sample(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Include sample code and test if the relevant directories don't exist.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("sample")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def sample_testdir(self) -> typing.Optional[builtins.str]:
        '''(experimental) Location of sample tests.

        Typically the same directory where project tests will be located.

        :default: "tests"

        :stability: experimental
        '''
        result = self._values.get("sample_testdir")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def setuptools(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use setuptools with a setup.py script for packaging and publishing.

        :default: - true, unless poetry is true, then false

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("setuptools")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def uv(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use uv to manage your project dependencies, virtual environment, and (optional) packaging/publishing.

        :default: false

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("uv")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def venv(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Use venv to manage a virtual environment for installing dependencies inside.

        :default: - true, unless poetry is true, then false

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("venv")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def venv_options(self) -> typing.Optional["VenvOptions"]:
        '''(experimental) Venv options.

        :default: - defaults

        :stability: experimental
        '''
        result = self._values.get("venv_options")
        return typing.cast(typing.Optional["VenvOptions"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PythonProjectOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class PythonSample(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.PythonSample",
):
    '''(experimental) Python code sample.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        dir: builtins.str,
    ) -> None:
        '''
        :param project: -
        :param dir: (experimental) Sample code directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3bcdd275f2ce46000aaf25f2a3e647162493fad064bba3c202171993eac3113)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = PythonSampleOptions(dir=dir)

        jsii.create(self.__class__, self, [project, options])


@jsii.data_type(
    jsii_type="projen.python.PythonSampleOptions",
    jsii_struct_bases=[],
    name_mapping={"dir": "dir"},
)
class PythonSampleOptions:
    def __init__(self, *, dir: builtins.str) -> None:
        '''(experimental) Options for python sample code.

        :param dir: (experimental) Sample code directory.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56dd4236187397714b5033201402e20292f5d94e1adb1da8f9b8b1498d0219d3)
            check_type(argname="argument dir", value=dir, expected_type=type_hints["dir"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "dir": dir,
        }

    @builtins.property
    def dir(self) -> builtins.str:
        '''(experimental) Sample code directory.

        :stability: experimental
        '''
        result = self._values.get("dir")
        assert result is not None, "Required property 'dir' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PythonSampleOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class RequirementsFile(
    _projen_04054675.FileBase,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.RequirementsFile",
):
    '''(experimental) Specifies a list of packages to be installed using pip.

    :see: https://pip.pypa.io/en/stable/reference/pip_install/#requirements-file-format
    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        file_path: builtins.str,
        *,
        package_provider: typing.Optional["IPackageProvider"] = None,
    ) -> None:
        '''
        :param project: -
        :param file_path: -
        :param package_provider: (experimental) Provide a list of packages that can be dynamically updated.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__067090383052aa74d2668f8a92939d92a387c3f7500e777be0f1ee0c120c65cf)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
            check_type(argname="argument file_path", value=file_path, expected_type=type_hints["file_path"])
        options = RequirementsFileOptions(package_provider=package_provider)

        jsii.create(self.__class__, self, [project, file_path, options])

    @jsii.member(jsii_name="addPackages")
    def add_packages(self, *packages: builtins.str) -> None:
        '''(experimental) Adds the specified packages provided in semver format.

        Comment lines (start with ``#``) are ignored.

        :param packages: Package version in format ``<module>@<semver>``.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a128026dd4d42385bb9003347f88e458bd169cd8d7f7bc55661e6aa6718d0f54)
            check_type(argname="argument packages", value=packages, expected_type=typing.Tuple[type_hints["packages"], ...]) # pyright: ignore [reportGeneralTypeIssues]
        return typing.cast(None, jsii.invoke(self, "addPackages", [*packages]))

    @jsii.member(jsii_name="synthesizeContent")
    def _synthesize_content(
        self,
        resolver: "_projen_04054675.IResolver",
    ) -> typing.Optional[builtins.str]:
        '''(experimental) Implemented by derived classes and returns the contents of the file to emit.

        :param resolver: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c7dd615518f2d339b32c81b441685913dc14e59488172225a49caf6f6272803)
            check_type(argname="argument resolver", value=resolver, expected_type=type_hints["resolver"])
        return typing.cast(typing.Optional[builtins.str], jsii.invoke(self, "synthesizeContent", [resolver]))


@jsii.data_type(
    jsii_type="projen.python.RequirementsFileOptions",
    jsii_struct_bases=[],
    name_mapping={"package_provider": "packageProvider"},
)
class RequirementsFileOptions:
    def __init__(
        self,
        *,
        package_provider: typing.Optional["IPackageProvider"] = None,
    ) -> None:
        '''
        :param package_provider: (experimental) Provide a list of packages that can be dynamically updated.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__58e6bc9ea3bbd35a2cd3a406c70d46e549de59b62bb9dae45ddc293d4519b88e)
            check_type(argname="argument package_provider", value=package_provider, expected_type=type_hints["package_provider"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if package_provider is not None:
            self._values["package_provider"] = package_provider

    @builtins.property
    def package_provider(self) -> typing.Optional["IPackageProvider"]:
        '''(experimental) Provide a list of packages that can be dynamically updated.

        :stability: experimental
        '''
        result = self._values.get("package_provider")
        return typing.cast(typing.Optional["IPackageProvider"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "RequirementsFileOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SetupPy(
    _projen_04054675.FileBase,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.SetupPy",
):
    '''(experimental) Python packaging script where package metadata can be placed.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        additional_options: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        author_email: typing.Optional[builtins.str] = None,
        author_name: typing.Optional[builtins.str] = None,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        packages: typing.Optional[typing.Sequence[builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project: -
        :param additional_options: (experimental) Escape hatch to allow any value.
        :param author_email: (experimental) Author's e-mail.
        :param author_name: (experimental) Author's name.
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short project description.
        :param homepage: (experimental) Package's Homepage / Website.
        :param license: (experimental) The project license.
        :param name: (experimental) Name of the package.
        :param packages: (experimental) List of submodules to be packaged.
        :param version: (experimental) Manually specify package version.

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e959984ddf11978e5e74218bdca4f1d228232167175b58a9366486a216409fcc)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = SetupPyOptions(
            additional_options=additional_options,
            author_email=author_email,
            author_name=author_name,
            classifiers=classifiers,
            description=description,
            homepage=homepage,
            license=license,
            name=name,
            packages=packages,
            version=version,
        )

        jsii.create(self.__class__, self, [project, options])

    @jsii.member(jsii_name="synthesizeContent")
    def _synthesize_content(
        self,
        resolver: "_projen_04054675.IResolver",
    ) -> typing.Optional[builtins.str]:
        '''(experimental) Implemented by derived classes and returns the contents of the file to emit.

        :param resolver: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__03f6f2e53b0cab029d8119404377455c0d5f7009dcb023ec2a61c9971a63dd66)
            check_type(argname="argument resolver", value=resolver, expected_type=type_hints["resolver"])
        return typing.cast(typing.Optional[builtins.str], jsii.invoke(self, "synthesizeContent", [resolver]))


@jsii.data_type(
    jsii_type="projen.python.SetupPyOptions",
    jsii_struct_bases=[],
    name_mapping={
        "additional_options": "additionalOptions",
        "author_email": "authorEmail",
        "author_name": "authorName",
        "classifiers": "classifiers",
        "description": "description",
        "homepage": "homepage",
        "license": "license",
        "name": "name",
        "packages": "packages",
        "version": "version",
    },
)
class SetupPyOptions:
    def __init__(
        self,
        *,
        additional_options: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        author_email: typing.Optional[builtins.str] = None,
        author_name: typing.Optional[builtins.str] = None,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        name: typing.Optional[builtins.str] = None,
        packages: typing.Optional[typing.Sequence[builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Fields to pass in the setup() function of setup.py.

        :param additional_options: (experimental) Escape hatch to allow any value.
        :param author_email: (experimental) Author's e-mail.
        :param author_name: (experimental) Author's name.
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short project description.
        :param homepage: (experimental) Package's Homepage / Website.
        :param license: (experimental) The project license.
        :param name: (experimental) Name of the package.
        :param packages: (experimental) List of submodules to be packaged.
        :param version: (experimental) Manually specify package version.

        :see: https://docs.python.org/3/distutils/setupscript.html
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__700c5016a6ce3777c3e559d9aafbc5c5f727d957945e00ab0719c6759fe4b9a8)
            check_type(argname="argument additional_options", value=additional_options, expected_type=type_hints["additional_options"])
            check_type(argname="argument author_email", value=author_email, expected_type=type_hints["author_email"])
            check_type(argname="argument author_name", value=author_name, expected_type=type_hints["author_name"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument packages", value=packages, expected_type=type_hints["packages"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if additional_options is not None:
            self._values["additional_options"] = additional_options
        if author_email is not None:
            self._values["author_email"] = author_email
        if author_name is not None:
            self._values["author_name"] = author_name
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if homepage is not None:
            self._values["homepage"] = homepage
        if license is not None:
            self._values["license"] = license
        if name is not None:
            self._values["name"] = name
        if packages is not None:
            self._values["packages"] = packages
        if version is not None:
            self._values["version"] = version

    @builtins.property
    def additional_options(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) Escape hatch to allow any value.

        :stability: experimental
        '''
        result = self._values.get("additional_options")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def author_email(self) -> typing.Optional[builtins.str]:
        '''(experimental) Author's e-mail.

        :stability: experimental
        '''
        result = self._values.get("author_email")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def author_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Author's name.

        :stability: experimental
        '''
        result = self._values.get("author_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short project description.

        :stability: experimental
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) Package's Homepage / Website.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) The project license.

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the package.

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def packages(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) List of submodules to be packaged.

        :stability: experimental
        '''
        result = self._values.get("packages")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def version(self) -> typing.Optional[builtins.str]:
        '''(experimental) Manually specify package version.

        :stability: experimental
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SetupPyOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.implements(IPythonPackaging)
class Setuptools(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Setuptools",
):
    '''(experimental) Manages packaging through setuptools with a setup.py script.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project: -
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__990ed4ecaa4edf7848fc5144b71682e590ee9d8b8da5b2facfae58711091a20d)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = SetuptoolsOptions(
            author_email=author_email,
            author_name=author_name,
            version=version,
            classifiers=classifiers,
            description=description,
            homepage=homepage,
            license=license,
            package_name=package_name,
            poetry_options=poetry_options,
            setup_config=setup_config,
            uv_options=uv_options,
            python_exec=python_exec,
        )

        jsii.create(self.__class__, self, [project, options])

    @builtins.property
    @jsii.member(jsii_name="publishTask")
    def publish_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that uploads the package to a package repository.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTask"))

    @builtins.property
    @jsii.member(jsii_name="publishTestTask")
    def publish_test_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that uploads the package to the Test PyPI repository.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTestTask"))


@jsii.data_type(
    jsii_type="projen.python.SetuptoolsOptions",
    jsii_struct_bases=[PythonPackagingOptions, PythonExecutableOptions],
    name_mapping={
        "author_email": "authorEmail",
        "author_name": "authorName",
        "version": "version",
        "classifiers": "classifiers",
        "description": "description",
        "homepage": "homepage",
        "license": "license",
        "package_name": "packageName",
        "poetry_options": "poetryOptions",
        "setup_config": "setupConfig",
        "uv_options": "uvOptions",
        "python_exec": "pythonExec",
    },
)
class SetuptoolsOptions(PythonPackagingOptions, PythonExecutableOptions):
    def __init__(
        self,
        *,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if isinstance(poetry_options, dict):
            poetry_options = PoetryPyprojectOptionsWithoutDeps(**poetry_options)
        if isinstance(uv_options, dict):
            uv_options = UvOptions(**uv_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__efb76fcc4729646986081d64b0050704d856d4acab1092db7f22a97d767ca944)
            check_type(argname="argument author_email", value=author_email, expected_type=type_hints["author_email"])
            check_type(argname="argument author_name", value=author_name, expected_type=type_hints["author_name"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument package_name", value=package_name, expected_type=type_hints["package_name"])
            check_type(argname="argument poetry_options", value=poetry_options, expected_type=type_hints["poetry_options"])
            check_type(argname="argument setup_config", value=setup_config, expected_type=type_hints["setup_config"])
            check_type(argname="argument uv_options", value=uv_options, expected_type=type_hints["uv_options"])
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "author_email": author_email,
            "author_name": author_name,
            "version": version,
        }
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if homepage is not None:
            self._values["homepage"] = homepage
        if license is not None:
            self._values["license"] = license
        if package_name is not None:
            self._values["package_name"] = package_name
        if poetry_options is not None:
            self._values["poetry_options"] = poetry_options
        if setup_config is not None:
            self._values["setup_config"] = setup_config
        if uv_options is not None:
            self._values["uv_options"] = uv_options
        if python_exec is not None:
            self._values["python_exec"] = python_exec

    @builtins.property
    def author_email(self) -> builtins.str:
        '''(experimental) Author's e-mail.

        :default: $GIT_USER_EMAIL

        :stability: experimental
        '''
        result = self._values.get("author_email")
        assert result is not None, "Required property 'author_email' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def author_name(self) -> builtins.str:
        '''(experimental) Author's name.

        :default: $GIT_USER_NAME

        :stability: experimental
        '''
        result = self._values.get("author_name")
        assert result is not None, "Required property 'author_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def version(self) -> builtins.str:
        '''(experimental) Version of the package.

        :default: "0.1.0"

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("version")
        assert result is not None, "Required property 'version' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short description of the package.

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the website of the project.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) License of this package as an SPDX identifier.

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def package_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Package name.

        :stability: experimental
        '''
        result = self._values.get("package_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def poetry_options(self) -> typing.Optional["PoetryPyprojectOptionsWithoutDeps"]:
        '''(experimental) Additional options to set for poetry if using poetry.

        :stability: experimental
        '''
        result = self._values.get("poetry_options")
        return typing.cast(typing.Optional["PoetryPyprojectOptionsWithoutDeps"], result)

    @builtins.property
    def setup_config(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) Additional fields to pass in the setup() function if using setuptools.

        :stability: experimental
        '''
        result = self._values.get("setup_config")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def uv_options(self) -> typing.Optional["UvOptions"]:
        '''(experimental) Additional options to set for uv if using uv.

        :stability: experimental
        '''
        result = self._values.get("uv_options")
        return typing.cast(typing.Optional["UvOptions"], result)

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SetuptoolsOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.implements(IPythonDeps, IPythonEnv, IPythonPackaging)
class Uv(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Uv",
):
    '''(experimental) Manage project dependencies, virtual environments, and packaging through uv.

    :stability: experimental
    '''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.IConstruct",
        *,
        build_system: typing.Optional[typing.Union["BuildSystem", typing.Dict[builtins.str, typing.Any]]] = None,
        project: typing.Optional[typing.Union["PyprojectTomlProject", typing.Dict[builtins.str, typing.Any]]] = None,
        uv: typing.Optional[typing.Union["_uv_config_6a231145.UvConfiguration", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param scope: -
        :param build_system: (experimental) Declares any Python level dependencies that must be installed in order to run the project’s build system successfully. Default: - no build system
        :param project: (experimental) The project's basic metadata configuration.
        :param uv: (experimental) The configuration and metadata for uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c6af3eeebf702d4696ff95e3dd9f7765abd1bead0231202b6c3d96e210ebae53)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
        options = UvOptions(
            build_system=build_system, project=project, uv=uv, python_exec=python_exec
        )

        jsii.create(self.__class__, self, [scope, options])

    @jsii.member(jsii_name="addDependency")
    def add_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a runtime dependency.

        :param spec: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cfefccda3fbe1ff1c577b203b8a3bbfc01f7f1d4af0e6ac2d49593339709bd0c)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDependency", [spec]))

    @jsii.member(jsii_name="addDevDependency")
    def add_dev_dependency(self, spec: builtins.str) -> None:
        '''(experimental) Adds a dev dependency.

        :param spec: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__476e06a93af3d873cd3d5aa2eb681ec297066fbb9e27bac268fb38df7b1fe327)
            check_type(argname="argument spec", value=spec, expected_type=type_hints["spec"])
        return typing.cast(None, jsii.invoke(self, "addDevDependency", [spec]))

    @jsii.member(jsii_name="installDependencies")
    def install_dependencies(self) -> None:
        '''(experimental) Installs dependencies (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "installDependencies", []))

    @jsii.member(jsii_name="setupEnvironment")
    def setup_environment(self) -> None:
        '''(experimental) Initializes the virtual environment if it doesn't exist (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "setupEnvironment", []))

    @builtins.property
    @jsii.member(jsii_name="file")
    def file(self) -> "PyprojectTomlFile":
        '''(experimental) The ``pyproject.toml`` file.

        :stability: experimental
        '''
        return typing.cast("PyprojectTomlFile", jsii.get(self, "file"))

    @builtins.property
    @jsii.member(jsii_name="installCiTask")
    def install_ci_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that installs and updates dependencies.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "installCiTask"))

    @builtins.property
    @jsii.member(jsii_name="installTask")
    def install_task(self) -> "_projen_04054675.Task":
        '''
        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "installTask"))

    @builtins.property
    @jsii.member(jsii_name="publishTask")
    def publish_task(self) -> "_projen_04054675.Task":
        '''(experimental) A task that uploads the package to a package repository.

        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTask"))

    @builtins.property
    @jsii.member(jsii_name="publishTestTask")
    def publish_test_task(self) -> "_projen_04054675.Task":
        '''
        :stability: experimental
        '''
        return typing.cast("_projen_04054675.Task", jsii.get(self, "publishTestTask"))


@jsii.data_type(
    jsii_type="projen.python.UvOptions",
    jsii_struct_bases=[PythonExecutableOptions],
    name_mapping={
        "python_exec": "pythonExec",
        "build_system": "buildSystem",
        "project": "project",
        "uv": "uv",
    },
)
class UvOptions(PythonExecutableOptions):
    def __init__(
        self,
        *,
        python_exec: typing.Optional[builtins.str] = None,
        build_system: typing.Optional[typing.Union["BuildSystem", typing.Dict[builtins.str, typing.Any]]] = None,
        project: typing.Optional[typing.Union["PyprojectTomlProject", typing.Dict[builtins.str, typing.Any]]] = None,
        uv: typing.Optional[typing.Union["_uv_config_6a231145.UvConfiguration", typing.Dict[builtins.str, typing.Any]]] = None,
    ) -> None:
        '''(experimental) Options for UV project.

        :param python_exec: (experimental) Path to the python executable to use. Default: "python"
        :param build_system: (experimental) Declares any Python level dependencies that must be installed in order to run the project’s build system successfully. Default: - no build system
        :param project: (experimental) The project's basic metadata configuration.
        :param uv: (experimental) The configuration and metadata for uv.

        :stability: experimental
        '''
        if isinstance(build_system, dict):
            build_system = BuildSystem(**build_system)
        if isinstance(project, dict):
            project = PyprojectTomlProject(**project)
        if isinstance(uv, dict):
            uv = _uv_config_6a231145.UvConfiguration(**uv)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7160d30dca474dc5d88b1ee88cb680c95003b72e43b0c36e6476ea71df3e39bc)
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
            check_type(argname="argument build_system", value=build_system, expected_type=type_hints["build_system"])
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
            check_type(argname="argument uv", value=uv, expected_type=type_hints["uv"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if python_exec is not None:
            self._values["python_exec"] = python_exec
        if build_system is not None:
            self._values["build_system"] = build_system
        if project is not None:
            self._values["project"] = project
        if uv is not None:
            self._values["uv"] = uv

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def build_system(self) -> typing.Optional["BuildSystem"]:
        '''(experimental) Declares any Python level dependencies that must be installed in order to run the project’s build system successfully.

        :default: - no build system

        :stability: experimental
        '''
        result = self._values.get("build_system")
        return typing.cast(typing.Optional["BuildSystem"], result)

    @builtins.property
    def project(self) -> typing.Optional["PyprojectTomlProject"]:
        '''(experimental) The project's basic metadata configuration.

        :stability: experimental
        '''
        result = self._values.get("project")
        return typing.cast(typing.Optional["PyprojectTomlProject"], result)

    @builtins.property
    def uv(self) -> typing.Optional["_uv_config_6a231145.UvConfiguration"]:
        '''(experimental) The configuration and metadata for uv.

        :stability: experimental
        '''
        result = self._values.get("uv")
        return typing.cast(typing.Optional["_uv_config_6a231145.UvConfiguration"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "UvOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.implements(IPythonEnv)
class Venv(
    _projen_04054675.Component,
    metaclass=jsii.JSIIMeta,
    jsii_type="projen.python.Venv",
):
    '''(experimental) Manages a virtual environment through the Python venv module.

    :stability: experimental
    '''

    def __init__(
        self,
        project: "_projen_04054675.Project",
        *,
        envdir: typing.Optional[builtins.str] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project: -
        :param envdir: (experimental) Name of directory to store the environment in. Default: ".env"
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b6ca42e19c95fdbb85e49328df4ac0dad237aa7b6f072c08d159cd38acff3b7e)
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
        options = VenvOptions(envdir=envdir, python_exec=python_exec)

        jsii.create(self.__class__, self, [project, options])

    @jsii.member(jsii_name="setupEnvironment")
    def setup_environment(self) -> None:
        '''(experimental) Initializes the virtual environment if it doesn't exist (called during post-synthesis).

        :stability: experimental
        '''
        return typing.cast(None, jsii.invoke(self, "setupEnvironment", []))


@jsii.data_type(
    jsii_type="projen.python.VenvOptions",
    jsii_struct_bases=[],
    name_mapping={"envdir": "envdir", "python_exec": "pythonExec"},
)
class VenvOptions:
    def __init__(
        self,
        *,
        envdir: typing.Optional[builtins.str] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''(experimental) Options for venv.

        :param envdir: (experimental) Name of directory to store the environment in. Default: ".env"
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__218deeb17b656c9665618fe6dfdb5879bef84a744475d201b9d2535331bbbb8c)
            check_type(argname="argument envdir", value=envdir, expected_type=type_hints["envdir"])
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if envdir is not None:
            self._values["envdir"] = envdir
        if python_exec is not None:
            self._values["python_exec"] = python_exec

    @builtins.property
    def envdir(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of directory to store the environment in.

        :default: ".env"

        :stability: experimental
        '''
        result = self._values.get("envdir")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "VenvOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.python.PoetryOptions",
    jsii_struct_bases=[PythonPackagingOptions, PythonExecutableOptions],
    name_mapping={
        "author_email": "authorEmail",
        "author_name": "authorName",
        "version": "version",
        "classifiers": "classifiers",
        "description": "description",
        "homepage": "homepage",
        "license": "license",
        "package_name": "packageName",
        "poetry_options": "poetryOptions",
        "setup_config": "setupConfig",
        "uv_options": "uvOptions",
        "python_exec": "pythonExec",
    },
)
class PoetryOptions(PythonPackagingOptions, PythonExecutableOptions):
    def __init__(
        self,
        *,
        author_email: builtins.str,
        author_name: builtins.str,
        version: builtins.str,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        homepage: typing.Optional[builtins.str] = None,
        license: typing.Optional[builtins.str] = None,
        package_name: typing.Optional[builtins.str] = None,
        poetry_options: typing.Optional[typing.Union["PoetryPyprojectOptionsWithoutDeps", typing.Dict[builtins.str, typing.Any]]] = None,
        setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        uv_options: typing.Optional[typing.Union["UvOptions", typing.Dict[builtins.str, typing.Any]]] = None,
        python_exec: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param author_email: (experimental) Author's e-mail. Default: $GIT_USER_EMAIL
        :param author_name: (experimental) Author's name. Default: $GIT_USER_NAME
        :param version: (experimental) Version of the package. Default: "0.1.0"
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package.
        :param homepage: (experimental) A URL to the website of the project.
        :param license: (experimental) License of this package as an SPDX identifier.
        :param package_name: (experimental) Package name.
        :param poetry_options: (experimental) Additional options to set for poetry if using poetry.
        :param setup_config: (experimental) Additional fields to pass in the setup() function if using setuptools.
        :param uv_options: (experimental) Additional options to set for uv if using uv.
        :param python_exec: (experimental) Path to the python executable to use. Default: "python"

        :stability: experimental
        '''
        if isinstance(poetry_options, dict):
            poetry_options = PoetryPyprojectOptionsWithoutDeps(**poetry_options)
        if isinstance(uv_options, dict):
            uv_options = UvOptions(**uv_options)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ffb2a68f24fc1fda645188af9796f00c5dd2cfddf0c67e4d824be027c0c1f1a8)
            check_type(argname="argument author_email", value=author_email, expected_type=type_hints["author_email"])
            check_type(argname="argument author_name", value=author_name, expected_type=type_hints["author_name"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument package_name", value=package_name, expected_type=type_hints["package_name"])
            check_type(argname="argument poetry_options", value=poetry_options, expected_type=type_hints["poetry_options"])
            check_type(argname="argument setup_config", value=setup_config, expected_type=type_hints["setup_config"])
            check_type(argname="argument uv_options", value=uv_options, expected_type=type_hints["uv_options"])
            check_type(argname="argument python_exec", value=python_exec, expected_type=type_hints["python_exec"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "author_email": author_email,
            "author_name": author_name,
            "version": version,
        }
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if homepage is not None:
            self._values["homepage"] = homepage
        if license is not None:
            self._values["license"] = license
        if package_name is not None:
            self._values["package_name"] = package_name
        if poetry_options is not None:
            self._values["poetry_options"] = poetry_options
        if setup_config is not None:
            self._values["setup_config"] = setup_config
        if uv_options is not None:
            self._values["uv_options"] = uv_options
        if python_exec is not None:
            self._values["python_exec"] = python_exec

    @builtins.property
    def author_email(self) -> builtins.str:
        '''(experimental) Author's e-mail.

        :default: $GIT_USER_EMAIL

        :stability: experimental
        '''
        result = self._values.get("author_email")
        assert result is not None, "Required property 'author_email' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def author_name(self) -> builtins.str:
        '''(experimental) Author's name.

        :default: $GIT_USER_NAME

        :stability: experimental
        '''
        result = self._values.get("author_name")
        assert result is not None, "Required property 'author_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def version(self) -> builtins.str:
        '''(experimental) Version of the package.

        :default: "0.1.0"

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("version")
        assert result is not None, "Required property 'version' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short description of the package.

        :stability: experimental
        :featured: true
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the website of the project.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) License of this package as an SPDX identifier.

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def package_name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Package name.

        :stability: experimental
        '''
        result = self._values.get("package_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def poetry_options(self) -> typing.Optional["PoetryPyprojectOptionsWithoutDeps"]:
        '''(experimental) Additional options to set for poetry if using poetry.

        :stability: experimental
        '''
        result = self._values.get("poetry_options")
        return typing.cast(typing.Optional["PoetryPyprojectOptionsWithoutDeps"], result)

    @builtins.property
    def setup_config(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) Additional fields to pass in the setup() function if using setuptools.

        :stability: experimental
        '''
        result = self._values.get("setup_config")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def uv_options(self) -> typing.Optional["UvOptions"]:
        '''(experimental) Additional options to set for uv if using uv.

        :stability: experimental
        '''
        result = self._values.get("uv_options")
        return typing.cast(typing.Optional["UvOptions"], result)

    @builtins.property
    def python_exec(self) -> typing.Optional[builtins.str]:
        '''(experimental) Path to the python executable to use.

        :default: "python"

        :stability: experimental
        '''
        result = self._values.get("python_exec")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PoetryOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="projen.python.PoetryPyprojectOptions",
    jsii_struct_bases=[PoetryPyprojectOptionsWithoutDeps],
    name_mapping={
        "authors": "authors",
        "classifiers": "classifiers",
        "description": "description",
        "documentation": "documentation",
        "exclude": "exclude",
        "extras": "extras",
        "homepage": "homepage",
        "include": "include",
        "keywords": "keywords",
        "license": "license",
        "maintainers": "maintainers",
        "name": "name",
        "package_mode": "packageMode",
        "packages": "packages",
        "plugins": "plugins",
        "readme": "readme",
        "repository": "repository",
        "scripts": "scripts",
        "source": "source",
        "urls": "urls",
        "version": "version",
        "dependencies": "dependencies",
        "dev_dependencies": "devDependencies",
    },
)
class PoetryPyprojectOptions(PoetryPyprojectOptionsWithoutDeps):
    def __init__(
        self,
        *,
        authors: typing.Optional[typing.Sequence[builtins.str]] = None,
        classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
        description: typing.Optional[builtins.str] = None,
        documentation: typing.Optional[builtins.str] = None,
        exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
        extras: typing.Optional[typing.Mapping[builtins.str, typing.Sequence[builtins.str]]] = None,
        homepage: typing.Optional[builtins.str] = None,
        include: typing.Optional[typing.Sequence[builtins.str]] = None,
        keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
        license: typing.Optional[builtins.str] = None,
        maintainers: typing.Optional[typing.Sequence[builtins.str]] = None,
        name: typing.Optional[builtins.str] = None,
        package_mode: typing.Optional[builtins.bool] = None,
        packages: typing.Optional[typing.Sequence[typing.Any]] = None,
        plugins: typing.Any = None,
        readme: typing.Optional[builtins.str] = None,
        repository: typing.Optional[builtins.str] = None,
        scripts: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        source: typing.Optional[typing.Sequence[typing.Any]] = None,
        urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        version: typing.Optional[builtins.str] = None,
        dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
        dev_dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    ) -> None:
        '''(experimental) Poetry-specific options.

        :param authors: (experimental) The authors of the package. Must be in the form "name "
        :param classifiers: (experimental) A list of PyPI trove classifiers that describe the project.
        :param description: (experimental) A short description of the package (required).
        :param documentation: (experimental) A URL to the documentation of the project.
        :param exclude: (experimental) A list of patterns that will be excluded in the final package. If a VCS is being used for a package, the exclude field will be seeded with the VCS’ ignore settings (.gitignore for git for example).
        :param extras: (experimental) Package extras.
        :param homepage: (experimental) A URL to the website of the project.
        :param include: (experimental) A list of patterns that will be included in the final package.
        :param keywords: (experimental) A list of keywords (max: 5) that the package is related to.
        :param license: (experimental) License of this package as an SPDX identifier. If the project is proprietary and does not use a specific license, you can set this value as "Proprietary".
        :param maintainers: (experimental) the maintainers of the package. Must be in the form "name "
        :param name: (experimental) Name of the package (required).
        :param package_mode: (experimental) Package mode (optional). Default: true
        :param packages: (experimental) A list of packages and modules to include in the final distribution.
        :param plugins: (experimental) Plugins. Must be specified as a table.
        :param readme: (experimental) The name of the readme file of the package.
        :param repository: (experimental) A URL to the repository of the project.
        :param scripts: (experimental) The scripts or executables that will be installed when installing the package.
        :param source: (experimental) Source registries from which packages are retrieved.
        :param urls: (experimental) Project custom URLs, in addition to homepage, repository and documentation. E.g. "Bug Tracker"
        :param version: (experimental) Version of the package (required).
        :param dependencies: (experimental) A list of dependencies for the project. The python version for which your package is compatible is also required.
        :param dev_dependencies: (experimental) A list of development dependencies for the project.

        :see: https://python-poetry.org/docs/pyproject/
        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__58d69e7441cb3bc0f904d3072147d8851b799f65424aafad7c14abead9db6f22)
            check_type(argname="argument authors", value=authors, expected_type=type_hints["authors"])
            check_type(argname="argument classifiers", value=classifiers, expected_type=type_hints["classifiers"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument documentation", value=documentation, expected_type=type_hints["documentation"])
            check_type(argname="argument exclude", value=exclude, expected_type=type_hints["exclude"])
            check_type(argname="argument extras", value=extras, expected_type=type_hints["extras"])
            check_type(argname="argument homepage", value=homepage, expected_type=type_hints["homepage"])
            check_type(argname="argument include", value=include, expected_type=type_hints["include"])
            check_type(argname="argument keywords", value=keywords, expected_type=type_hints["keywords"])
            check_type(argname="argument license", value=license, expected_type=type_hints["license"])
            check_type(argname="argument maintainers", value=maintainers, expected_type=type_hints["maintainers"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument package_mode", value=package_mode, expected_type=type_hints["package_mode"])
            check_type(argname="argument packages", value=packages, expected_type=type_hints["packages"])
            check_type(argname="argument plugins", value=plugins, expected_type=type_hints["plugins"])
            check_type(argname="argument readme", value=readme, expected_type=type_hints["readme"])
            check_type(argname="argument repository", value=repository, expected_type=type_hints["repository"])
            check_type(argname="argument scripts", value=scripts, expected_type=type_hints["scripts"])
            check_type(argname="argument source", value=source, expected_type=type_hints["source"])
            check_type(argname="argument urls", value=urls, expected_type=type_hints["urls"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
            check_type(argname="argument dependencies", value=dependencies, expected_type=type_hints["dependencies"])
            check_type(argname="argument dev_dependencies", value=dev_dependencies, expected_type=type_hints["dev_dependencies"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if authors is not None:
            self._values["authors"] = authors
        if classifiers is not None:
            self._values["classifiers"] = classifiers
        if description is not None:
            self._values["description"] = description
        if documentation is not None:
            self._values["documentation"] = documentation
        if exclude is not None:
            self._values["exclude"] = exclude
        if extras is not None:
            self._values["extras"] = extras
        if homepage is not None:
            self._values["homepage"] = homepage
        if include is not None:
            self._values["include"] = include
        if keywords is not None:
            self._values["keywords"] = keywords
        if license is not None:
            self._values["license"] = license
        if maintainers is not None:
            self._values["maintainers"] = maintainers
        if name is not None:
            self._values["name"] = name
        if package_mode is not None:
            self._values["package_mode"] = package_mode
        if packages is not None:
            self._values["packages"] = packages
        if plugins is not None:
            self._values["plugins"] = plugins
        if readme is not None:
            self._values["readme"] = readme
        if repository is not None:
            self._values["repository"] = repository
        if scripts is not None:
            self._values["scripts"] = scripts
        if source is not None:
            self._values["source"] = source
        if urls is not None:
            self._values["urls"] = urls
        if version is not None:
            self._values["version"] = version
        if dependencies is not None:
            self._values["dependencies"] = dependencies
        if dev_dependencies is not None:
            self._values["dev_dependencies"] = dev_dependencies

    @builtins.property
    def authors(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) The authors of the package.

        Must be in the form "name "

        :stability: experimental
        '''
        result = self._values.get("authors")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def classifiers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of PyPI trove classifiers that describe the project.

        :see: https://pypi.org/classifiers/
        :stability: experimental
        '''
        result = self._values.get("classifiers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''(experimental) A short description of the package (required).

        :stability: experimental
        '''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def documentation(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the documentation of the project.

        :stability: experimental
        '''
        result = self._values.get("documentation")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def exclude(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of patterns that will be excluded in the final package.

        If a VCS is being used for a package, the exclude field will be seeded with
        the VCS’ ignore settings (.gitignore for git for example).

        :stability: experimental
        '''
        result = self._values.get("exclude")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def extras(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, typing.List[builtins.str]]]:
        '''(experimental) Package extras.

        :stability: experimental
        '''
        result = self._values.get("extras")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.List[builtins.str]]], result)

    @builtins.property
    def homepage(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the website of the project.

        :stability: experimental
        '''
        result = self._values.get("homepage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def include(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of patterns that will be included in the final package.

        :stability: experimental
        '''
        result = self._values.get("include")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def keywords(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) A list of keywords (max: 5) that the package is related to.

        :stability: experimental
        '''
        result = self._values.get("keywords")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def license(self) -> typing.Optional[builtins.str]:
        '''(experimental) License of this package as an SPDX identifier.

        If the project is proprietary and does not use a specific license, you
        can set this value as "Proprietary".

        :stability: experimental
        '''
        result = self._values.get("license")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def maintainers(self) -> typing.Optional[typing.List[builtins.str]]:
        '''(experimental) the maintainers of the package.

        Must be in the form "name "

        :stability: experimental
        '''
        result = self._values.get("maintainers")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''(experimental) Name of the package (required).

        :stability: experimental
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def package_mode(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Package mode (optional).

        :default: true

        :see: https://python-poetry.org/docs/pyproject/#package-mode
        :stability: experimental

        Example::

            false
        '''
        result = self._values.get("package_mode")
        return typing.cast(typing.Optional[builtins.bool], result)

    @builtins.property
    def packages(self) -> typing.Optional[typing.List[typing.Any]]:
        '''(experimental) A list of packages and modules to include in the final distribution.

        :stability: experimental
        '''
        result = self._values.get("packages")
        return typing.cast(typing.Optional[typing.List[typing.Any]], result)

    @builtins.property
    def plugins(self) -> typing.Any:
        '''(experimental) Plugins.

        Must be specified as a table.

        :see: https://toml.io/en/v1.0.0#table
        :stability: experimental
        '''
        result = self._values.get("plugins")
        return typing.cast(typing.Any, result)

    @builtins.property
    def readme(self) -> typing.Optional[builtins.str]:
        '''(experimental) The name of the readme file of the package.

        :stability: experimental
        '''
        result = self._values.get("readme")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def repository(self) -> typing.Optional[builtins.str]:
        '''(experimental) A URL to the repository of the project.

        :stability: experimental
        '''
        result = self._values.get("repository")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def scripts(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) The scripts or executables that will be installed when installing the package.

        :stability: experimental
        '''
        result = self._values.get("scripts")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def source(self) -> typing.Optional[typing.List[typing.Any]]:
        '''(experimental) Source registries from which packages are retrieved.

        :stability: experimental
        '''
        result = self._values.get("source")
        return typing.cast(typing.Optional[typing.List[typing.Any]], result)

    @builtins.property
    def urls(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''(experimental) Project custom URLs, in addition to homepage, repository and documentation.

        E.g. "Bug Tracker"

        :stability: experimental
        '''
        result = self._values.get("urls")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def version(self) -> typing.Optional[builtins.str]:
        '''(experimental) Version of the package (required).

        :stability: experimental
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def dependencies(self) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) A list of dependencies for the project.

        The python version for which your package is compatible is also required.

        :stability: experimental

        Example::

            { requests: "^2.13.0" }
        '''
        result = self._values.get("dependencies")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    @builtins.property
    def dev_dependencies(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, typing.Any]]:
        '''(experimental) A list of development dependencies for the project.

        :stability: experimental

        Example::

            { requests: "^2.13.0" }
        '''
        result = self._values.get("dev_dependencies")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, typing.Any]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "PoetryPyprojectOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


__all__ = [
    "BuildSystem",
    "IPackageProvider",
    "IPythonDeps",
    "IPythonEnv",
    "IPythonPackaging",
    "Pip",
    "PipOptions",
    "Poetry",
    "PoetryOptions",
    "PoetryPyproject",
    "PoetryPyprojectOptions",
    "PoetryPyprojectOptionsWithoutDeps",
    "ProjectAuthor",
    "Projenrc",
    "ProjenrcOptions",
    "PyprojectToml",
    "PyprojectTomlFile",
    "PyprojectTomlProject",
    "PyprojectTomlProjectDynamic",
    "PyprojectTomlTool",
    "Pytest",
    "PytestOptions",
    "PytestSample",
    "PytestSampleOptions",
    "PythonExecutableOptions",
    "PythonPackagingOptions",
    "PythonProject",
    "PythonProjectOptions",
    "PythonSample",
    "PythonSampleOptions",
    "RequirementsFile",
    "RequirementsFileOptions",
    "SetupPy",
    "SetupPyOptions",
    "Setuptools",
    "SetuptoolsOptions",
    "Uv",
    "UvOptions",
    "Venv",
    "VenvOptions",
    "uv_config",
]

# Type-checking-only imports for static analyzers (pyright/mypy).
# At runtime TYPE_CHECKING is False, preserving lazy loading.
if typing.TYPE_CHECKING:
    pass
    from . import uv_config as uv_config

publication.publish()

_SUBMODULES = {
    "uv_config",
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

def _typecheckingstub__e9da99c32d038945aadcf71f5eefe5c42c4d7218b8a2d3e62f288c5a8081f35f(
    *,
    requires: typing.Sequence[builtins.str],
    backend_path: typing.Optional[typing.Sequence[builtins.str]] = None,
    build_backend: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19b787f4d5b675eaec41431c3ba2e6ceb259e8bb95072e76cd0d5e8c357712bf(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__18f78139d5d8654e761211f750e1484c6d50446550d577751bc8cc05fe876b6f(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55771f94c59d078712217b1e5458179674981bf7ae2fbbec3e2aea1eb4fbde8d(
    project: _projen_04054675.Project,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc6bd8ccd0987502c4ce2dbbc538871186f9c4b430cb31d9a8e6a87a6475d57b(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__07f54078c02a927b611cbaccc8f11852eba16fed33a71f89e09ad72055af3df4(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f89c074241aa542e5f366ea84bd8e5e2e9da8150d15e44f4ae6c715237a7ab5(
    project: _projen_04054675.Project,
    *,
    author_email: builtins.str,
    author_name: builtins.str,
    version: builtins.str,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    package_name: typing.Optional[builtins.str] = None,
    poetry_options: typing.Optional[typing.Union[PoetryPyprojectOptionsWithoutDeps, typing.Dict[builtins.str, typing.Any]]] = None,
    setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    uv_options: typing.Optional[typing.Union[UvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__519c3a7d5408063bf51b1d01b18115062cc8b54023e15ff405560adbee68be02(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5eed5b0b32c136cc537ac5c8208e73e035698914697eda882cc3e72204b55267(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a59b8e6934c492000192079edad9aaf1327a40b3bdba4192b78814ddbbfa98a(
    scope: _constructs_77d1e7e8.IConstruct,
    *,
    dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    dev_dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    authors: typing.Optional[typing.Sequence[builtins.str]] = None,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    documentation: typing.Optional[builtins.str] = None,
    exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
    extras: typing.Optional[typing.Mapping[builtins.str, typing.Sequence[builtins.str]]] = None,
    homepage: typing.Optional[builtins.str] = None,
    include: typing.Optional[typing.Sequence[builtins.str]] = None,
    keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
    license: typing.Optional[builtins.str] = None,
    maintainers: typing.Optional[typing.Sequence[builtins.str]] = None,
    name: typing.Optional[builtins.str] = None,
    package_mode: typing.Optional[builtins.bool] = None,
    packages: typing.Optional[typing.Sequence[typing.Any]] = None,
    plugins: typing.Any = None,
    readme: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    scripts: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    source: typing.Optional[typing.Sequence[typing.Any]] = None,
    urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb1217212a32e72c78081b42cb386e25f582240ca4f8a652cbb237b3ce367fb7(
    *,
    authors: typing.Optional[typing.Sequence[builtins.str]] = None,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    documentation: typing.Optional[builtins.str] = None,
    exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
    extras: typing.Optional[typing.Mapping[builtins.str, typing.Sequence[builtins.str]]] = None,
    homepage: typing.Optional[builtins.str] = None,
    include: typing.Optional[typing.Sequence[builtins.str]] = None,
    keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
    license: typing.Optional[builtins.str] = None,
    maintainers: typing.Optional[typing.Sequence[builtins.str]] = None,
    name: typing.Optional[builtins.str] = None,
    package_mode: typing.Optional[builtins.bool] = None,
    packages: typing.Optional[typing.Sequence[typing.Any]] = None,
    plugins: typing.Any = None,
    readme: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    scripts: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    source: typing.Optional[typing.Sequence[typing.Any]] = None,
    urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c75ee0fa1f03d64ef2f4f70177834504f849664100250bdf991680eba3b01d4e(
    *,
    email: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd796c2ffac4ce790fd379f22162cb352a7e6e5fcca10c21249e16c756967555(
    project: _projen_04054675.Project,
    *,
    filename: typing.Optional[builtins.str] = None,
    projen_version: typing.Optional[builtins.str] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b016d0638a2d569458bc60c6c0631e67606ffba250b97da0a8bb994346743eb(
    *,
    filename: typing.Optional[builtins.str] = None,
    projen_version: typing.Optional[builtins.str] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1fc10fe84bb8f10fcd95137adbc465ef44fa0a114d64da3b25bdc76d9324fe3(
    *,
    build_system: typing.Optional[typing.Union[BuildSystem, typing.Dict[builtins.str, typing.Any]]] = None,
    dependency_groups: typing.Any = None,
    project: typing.Optional[typing.Union[PyprojectTomlProject, typing.Dict[builtins.str, typing.Any]]] = None,
    tool: typing.Optional[typing.Union[PyprojectTomlTool, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9e7cb471169a85cb7809c67deb7b7e20dde1ce20a6a49f8357e0726c13b0040(
    scope: _constructs_77d1e7e8.IConstruct,
    *,
    build_system: typing.Optional[typing.Union[BuildSystem, typing.Dict[builtins.str, typing.Any]]] = None,
    dependency_groups: typing.Any = None,
    project: typing.Optional[typing.Union[PyprojectTomlProject, typing.Dict[builtins.str, typing.Any]]] = None,
    tool: typing.Optional[typing.Union[PyprojectTomlTool, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c653bb340110f30f664421242162e21f98489f495f8991c5180052f98429065(
    resolver: _projen_04054675.IResolver,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8e342a1a2af5016dbe0f8461f2a5c512da049f10c5dfb936ea942878407c985(
    *,
    name: builtins.str,
    authors: typing.Optional[typing.Sequence[typing.Union[ProjectAuthor, typing.Dict[builtins.str, typing.Any]]]] = None,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    dependencies: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    dynamic: typing.Optional[typing.Sequence[PyprojectTomlProjectDynamic]] = None,
    entry_points: typing.Any = None,
    gui_scripts: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    import_names: typing.Optional[typing.Sequence[builtins.str]] = None,
    import_namespaces: typing.Optional[typing.Sequence[builtins.str]] = None,
    keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
    license: typing.Any = None,
    license_files: typing.Optional[typing.Sequence[builtins.str]] = None,
    maintainers: typing.Optional[typing.Sequence[typing.Union[ProjectAuthor, typing.Dict[builtins.str, typing.Any]]]] = None,
    optional_dependencies: typing.Any = None,
    readme: typing.Any = None,
    requires_python: typing.Optional[builtins.str] = None,
    scripts: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc2ba765e25294b713eef60bd54f79fe7e8b12bdfb44298beec4d108cc84cf15(
    *,
    black: typing.Any = None,
    cibuildwheel: typing.Any = None,
    complexipy: typing.Any = None,
    coverage: typing.Any = None,
    dfc: typing.Any = None,
    docstring_format_checker: typing.Any = None,
    fastapi: typing.Any = None,
    flake8: typing.Any = None,
    flit: typing.Any = None,
    hatch: typing.Any = None,
    inwards: typing.Any = None,
    isort: typing.Any = None,
    maturin: typing.Any = None,
    mypy: typing.Any = None,
    pdm: typing.Any = None,
    pixi: typing.Any = None,
    poe: typing.Any = None,
    poetry: typing.Any = None,
    poetry_dynamic_versioning: typing.Any = None,
    pylint: typing.Any = None,
    pyright: typing.Any = None,
    pytest: typing.Any = None,
    quikrun: typing.Any = None,
    repo_review: typing.Any = None,
    ruff: typing.Any = None,
    scheduled: typing.Any = None,
    scikit_build: typing.Any = None,
    semantic_release: typing.Any = None,
    setuptools: typing.Any = None,
    setuptools_scm: typing.Any = None,
    simplint: typing.Any = None,
    taskipy: typing.Any = None,
    tombi: typing.Any = None,
    tox: typing.Any = None,
    ty: typing.Any = None,
    uv: typing.Any = None,
    workers: typing.Any = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce0d8c554f8b4609921caa32636cdf3f53ff29d779d94c8c46d6322903608390(
    project: _projen_04054675.Project,
    *,
    max_failures: typing.Optional[jsii.Number] = None,
    test_match: typing.Optional[typing.Sequence[builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4be1ab17806d0a3326c1d1b9ba1180daed1458dcbff7d77f34e7381dd37165f7(
    *,
    max_failures: typing.Optional[jsii.Number] = None,
    test_match: typing.Optional[typing.Sequence[builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f906cb8312da613b5dac7c5b6dd5f8891604f7db731a9229768f798e6394360(
    project: _projen_04054675.Project,
    *,
    module_name: builtins.str,
    testdir: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9b5cfbd23e5eff6fb71d7178234cc3a49b80cef2a1ed3e2ea3f3f214250a2735(
    *,
    module_name: builtins.str,
    testdir: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2e52d39265c79dce55d02ecbca3fd41f5ed02feea62ba37e574f0706e33d0fa1(
    *,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8103f3b830f25b7a5e774ec261700198b120623a2bd5b4934a1fd82d8b48fb8a(
    *,
    author_email: builtins.str,
    author_name: builtins.str,
    version: builtins.str,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    package_name: typing.Optional[builtins.str] = None,
    poetry_options: typing.Optional[typing.Union[PoetryPyprojectOptionsWithoutDeps, typing.Dict[builtins.str, typing.Any]]] = None,
    setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    uv_options: typing.Optional[typing.Union[UvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a5ee2a55fcd2f05c58ed239d24778a97a2b596e77b30827e01f8317271c640f(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9bf6346493f3e97c3520eabbc98ddadd2df44eb356611961df9963df24f53dd(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cabdb593e4357c0da03ac92882cb152b8d7fd4429738682c7081bc2132bad82b(
    value: typing.Optional[Pytest],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b659222a1357930d78c896c62a88d02f0761b15a41c74e5e00700ccfe61b8712(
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
    auto_approve_options: typing.Optional[typing.Union[_github_c49f935d.AutoApproveOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    auto_merge: typing.Optional[builtins.bool] = None,
    auto_merge_options: typing.Optional[typing.Union[_github_c49f935d.AutoMergeOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    clobber: typing.Optional[builtins.bool] = None,
    dev_container: typing.Optional[builtins.bool] = None,
    github: typing.Optional[builtins.bool] = None,
    github_options: typing.Optional[typing.Union[_github_c49f935d.GitHubOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    gitpod: typing.Optional[builtins.bool] = None,
    projen_credentials: typing.Optional[_github_c49f935d.GithubCredentials] = None,
    readme: typing.Optional[typing.Union[_projen_04054675.SampleReadmeProps, typing.Dict[builtins.str, typing.Any]]] = None,
    stale: typing.Optional[builtins.bool] = None,
    stale_options: typing.Optional[typing.Union[_github_c49f935d.StaleOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    vscode: typing.Optional[builtins.bool] = None,
    author_email: builtins.str,
    author_name: builtins.str,
    version: builtins.str,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    package_name: typing.Optional[builtins.str] = None,
    poetry_options: typing.Optional[typing.Union[PoetryPyprojectOptionsWithoutDeps, typing.Dict[builtins.str, typing.Any]]] = None,
    setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    uv_options: typing.Optional[typing.Union[UvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    python_exec: typing.Optional[builtins.str] = None,
    module_name: builtins.str,
    deps: typing.Optional[typing.Sequence[builtins.str]] = None,
    dev_deps: typing.Optional[typing.Sequence[builtins.str]] = None,
    pip: typing.Optional[builtins.bool] = None,
    poetry: typing.Optional[builtins.bool] = None,
    projenrc_js: typing.Optional[builtins.bool] = None,
    projenrc_js_options: typing.Optional[typing.Union[_javascript_eb5dbe11.ProjenrcOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    projenrc_python: typing.Optional[builtins.bool] = None,
    projenrc_python_options: typing.Optional[typing.Union[ProjenrcOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    projenrc_ts: typing.Optional[builtins.bool] = None,
    projenrc_ts_options: typing.Optional[typing.Union[_typescript_7a66cf84.ProjenrcTsOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    pytest: typing.Optional[builtins.bool] = None,
    pytest_options: typing.Optional[typing.Union[PytestOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    sample: typing.Optional[builtins.bool] = None,
    sample_testdir: typing.Optional[builtins.str] = None,
    setuptools: typing.Optional[builtins.bool] = None,
    uv: typing.Optional[builtins.bool] = None,
    venv: typing.Optional[builtins.bool] = None,
    venv_options: typing.Optional[typing.Union[VenvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3bcdd275f2ce46000aaf25f2a3e647162493fad064bba3c202171993eac3113(
    project: _projen_04054675.Project,
    *,
    dir: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56dd4236187397714b5033201402e20292f5d94e1adb1da8f9b8b1498d0219d3(
    *,
    dir: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__067090383052aa74d2668f8a92939d92a387c3f7500e777be0f1ee0c120c65cf(
    project: _projen_04054675.Project,
    file_path: builtins.str,
    *,
    package_provider: typing.Optional[IPackageProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a128026dd4d42385bb9003347f88e458bd169cd8d7f7bc55661e6aa6718d0f54(
    *packages: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c7dd615518f2d339b32c81b441685913dc14e59488172225a49caf6f6272803(
    resolver: _projen_04054675.IResolver,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__58e6bc9ea3bbd35a2cd3a406c70d46e549de59b62bb9dae45ddc293d4519b88e(
    *,
    package_provider: typing.Optional[IPackageProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e959984ddf11978e5e74218bdca4f1d228232167175b58a9366486a216409fcc(
    project: _projen_04054675.Project,
    *,
    additional_options: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    author_email: typing.Optional[builtins.str] = None,
    author_name: typing.Optional[builtins.str] = None,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    packages: typing.Optional[typing.Sequence[builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__03f6f2e53b0cab029d8119404377455c0d5f7009dcb023ec2a61c9971a63dd66(
    resolver: _projen_04054675.IResolver,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__700c5016a6ce3777c3e559d9aafbc5c5f727d957945e00ab0719c6759fe4b9a8(
    *,
    additional_options: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    author_email: typing.Optional[builtins.str] = None,
    author_name: typing.Optional[builtins.str] = None,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    name: typing.Optional[builtins.str] = None,
    packages: typing.Optional[typing.Sequence[builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__990ed4ecaa4edf7848fc5144b71682e590ee9d8b8da5b2facfae58711091a20d(
    project: _projen_04054675.Project,
    *,
    author_email: builtins.str,
    author_name: builtins.str,
    version: builtins.str,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    package_name: typing.Optional[builtins.str] = None,
    poetry_options: typing.Optional[typing.Union[PoetryPyprojectOptionsWithoutDeps, typing.Dict[builtins.str, typing.Any]]] = None,
    setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    uv_options: typing.Optional[typing.Union[UvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__efb76fcc4729646986081d64b0050704d856d4acab1092db7f22a97d767ca944(
    *,
    author_email: builtins.str,
    author_name: builtins.str,
    version: builtins.str,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    package_name: typing.Optional[builtins.str] = None,
    poetry_options: typing.Optional[typing.Union[PoetryPyprojectOptionsWithoutDeps, typing.Dict[builtins.str, typing.Any]]] = None,
    setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    uv_options: typing.Optional[typing.Union[UvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c6af3eeebf702d4696ff95e3dd9f7765abd1bead0231202b6c3d96e210ebae53(
    scope: _constructs_77d1e7e8.IConstruct,
    *,
    build_system: typing.Optional[typing.Union[BuildSystem, typing.Dict[builtins.str, typing.Any]]] = None,
    project: typing.Optional[typing.Union[PyprojectTomlProject, typing.Dict[builtins.str, typing.Any]]] = None,
    uv: typing.Optional[typing.Union[_uv_config_6a231145.UvConfiguration, typing.Dict[builtins.str, typing.Any]]] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cfefccda3fbe1ff1c577b203b8a3bbfc01f7f1d4af0e6ac2d49593339709bd0c(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__476e06a93af3d873cd3d5aa2eb681ec297066fbb9e27bac268fb38df7b1fe327(
    spec: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7160d30dca474dc5d88b1ee88cb680c95003b72e43b0c36e6476ea71df3e39bc(
    *,
    python_exec: typing.Optional[builtins.str] = None,
    build_system: typing.Optional[typing.Union[BuildSystem, typing.Dict[builtins.str, typing.Any]]] = None,
    project: typing.Optional[typing.Union[PyprojectTomlProject, typing.Dict[builtins.str, typing.Any]]] = None,
    uv: typing.Optional[typing.Union[_uv_config_6a231145.UvConfiguration, typing.Dict[builtins.str, typing.Any]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b6ca42e19c95fdbb85e49328df4ac0dad237aa7b6f072c08d159cd38acff3b7e(
    project: _projen_04054675.Project,
    *,
    envdir: typing.Optional[builtins.str] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__218deeb17b656c9665618fe6dfdb5879bef84a744475d201b9d2535331bbbb8c(
    *,
    envdir: typing.Optional[builtins.str] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ffb2a68f24fc1fda645188af9796f00c5dd2cfddf0c67e4d824be027c0c1f1a8(
    *,
    author_email: builtins.str,
    author_name: builtins.str,
    version: builtins.str,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    homepage: typing.Optional[builtins.str] = None,
    license: typing.Optional[builtins.str] = None,
    package_name: typing.Optional[builtins.str] = None,
    poetry_options: typing.Optional[typing.Union[PoetryPyprojectOptionsWithoutDeps, typing.Dict[builtins.str, typing.Any]]] = None,
    setup_config: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    uv_options: typing.Optional[typing.Union[UvOptions, typing.Dict[builtins.str, typing.Any]]] = None,
    python_exec: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__58d69e7441cb3bc0f904d3072147d8851b799f65424aafad7c14abead9db6f22(
    *,
    authors: typing.Optional[typing.Sequence[builtins.str]] = None,
    classifiers: typing.Optional[typing.Sequence[builtins.str]] = None,
    description: typing.Optional[builtins.str] = None,
    documentation: typing.Optional[builtins.str] = None,
    exclude: typing.Optional[typing.Sequence[builtins.str]] = None,
    extras: typing.Optional[typing.Mapping[builtins.str, typing.Sequence[builtins.str]]] = None,
    homepage: typing.Optional[builtins.str] = None,
    include: typing.Optional[typing.Sequence[builtins.str]] = None,
    keywords: typing.Optional[typing.Sequence[builtins.str]] = None,
    license: typing.Optional[builtins.str] = None,
    maintainers: typing.Optional[typing.Sequence[builtins.str]] = None,
    name: typing.Optional[builtins.str] = None,
    package_mode: typing.Optional[builtins.bool] = None,
    packages: typing.Optional[typing.Sequence[typing.Any]] = None,
    plugins: typing.Any = None,
    readme: typing.Optional[builtins.str] = None,
    repository: typing.Optional[builtins.str] = None,
    scripts: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    source: typing.Optional[typing.Sequence[typing.Any]] = None,
    urls: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    version: typing.Optional[builtins.str] = None,
    dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
    dev_dependencies: typing.Optional[typing.Mapping[builtins.str, typing.Any]] = None,
) -> None:
    """Type checking stubs"""
    pass

for cls in [IPackageProvider, IPythonDeps, IPythonEnv, IPythonPackaging]:
    typing.cast(typing.Any, cls).__protocol_attrs__ = typing.cast(typing.Any, cls).__protocol_attrs__ - set(['__jsii_proxy_class__', '__jsii_type__'])
