# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
from __future__ import annotations

import contextlib
import functools
import inspect
import os
import sys
from collections import OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MethodType, ModuleType
from typing import Literal, get_args

from contrast.agent import scope
from contrast.agent.policy import patch_manager
from contrast.utils.decorators import fail_quietly
from contrast.utils.distributions import (
    LightDistribution,
    distribution_from_module,
    normalize_dist_name,
)
from contrast.utils.object_utils import get_name
from contrast.utils.stdlib_modules import is_stdlib_module
from contrast.utils.string_utils import ensure_string
from contrast_vendor import structlog as logging
from contrast_vendor import wrapt
from contrast_vendor.wrapt import importer as wrapt_importer

logger = logging.getLogger("contrast")


def add_watermark(func):
    """
    Adds a "secret" attribute to patched function for debugging purposes.

    Do not rely on the existence of this attribute in agent source code.
    """
    with contextlib.suppress(Exception):
        func.__contrast__ = True
    return func


def wrap_and_watermark(orig_func, wrapper):
    # NOTE: adding a watermark here doesn't make a ton of sense anymore since
    # 1. The function wrapper always has a __wrapped__ attribute, which is a good watermark itself
    # 2. We can't apply the watermark to the wrapped function because in that
    # case it actually gets applied to the underlying object (which we don't want).
    return wrapt.function_wrapper(add_watermark(wrapper))(orig_func)


def pack_self(instance: object | None, args: tuple) -> tuple:
    """Combines the instance and args into a single tuple. If instance is None, returns args."""
    return args if instance is None else (instance,) + args


def get_arg(args, kwargs, idx, kw=None, default=None):
    if kw and kw in kwargs:
        return kwargs[kw]

    if len(args) <= idx:
        return default

    return args[idx]


def set_arg(
    value: object, args, kwargs, idx, kw=None
) -> tuple[tuple, dict[str, object]]:
    """
    Set the value in the args or kwargs at the given index or keyword.

    If a value is not present in args or kwargs, it will be added as a kwarg.
    """
    if (kw and kw in kwargs) or idx >= len(args):
        kwargs[kw] = value
    else:
        mut_args = list(args)
        mut_args[idx] = value
        args = tuple(mut_args)
    return args, kwargs


def build_and_apply_patch(
    owner,
    attr_name,
    patch_builder,
    builder_args=None,
    owner_name=None,
    force=False,
):
    """
    Builds new patch using given builder and applies it to specified patch location

    :param owner: Module or class where patch will be applied
    :param loc_name: Fully specified name of module or class where patch will apply
    :param attr_name: Name of the method that is being patched/replaced
    :param patch_builder: Callback function used to build new patch
    :param builder_args: A tuple of positional args to be passed to `patch_builder`

    The `patch_builder` function must take at least two arguments:
        1. A pointer to the original function
        2. The patch policy associated with this patch (may be `None`)
    The `patch_builder` may accept additional positional arguments that are passed to
    this function as a tuple via `builder_args`.

    The `patch_builder` function must return a function that matches the argument
    signature of the original function. The returned function must call the original
    function and return the result.

    Not all patches will have policy. Some patch locations are used solely to apply
    proxies or do library analysis, and so no policy exists for those locations.
    Callers can indicate this by passing "" or None for `loc_name`, in which case no
    patch policy will be retrieved.
    """
    original_func = getattr(owner, attr_name)

    # In most cases, we don't want to patch a function that has already been patched.
    # Sometimes we do, though, so we have a `force` flag to allow it.
    # An examples of when we might want to force a patch is applying automatic
    # CommonMiddlewarePatch with route coverage patches.
    if patch_manager.is_patched(original_func) and not force:
        return

    from contrast.agent.policy import registry

    loc_name = owner_name if owner_name is not None else get_name(owner)

    patch_policy = (
        registry.get_policy_by_name(f"{loc_name}.{attr_name}") if loc_name else None
    )

    patch = patch_builder(original_func, patch_policy, *(builder_args or ()))
    add_watermark(patch)

    patch_manager.patch(owner, attr_name, patch)

    func = patch_manager.as_func(getattr(owner, attr_name))
    if hasattr(func, "__name__") and not isinstance(func, wrapt.BaseObjectProxy):
        func.__name__ = ensure_string(attr_name)


def is_contrast_module(module_name: str) -> bool:
    return module_name.split(".", maxsplit=1)[0] in (
        "contrast",
        "contrast_vendor",
        "contrast_rewriter",
    )


# NOTE: ranges are inclusive on both ends
THIRD_PARTY_SUPPORTED_VERSIONS = {
    "aiohttp": ((3, 8), (3, 10)),
    "aiohttp_session": ((2, 0), (2, 12)),
    # anthropic 0.4.0 is the first minor release with Stainless.
    "anthropic": ((0, 4), (2, 14)),
    "ariadne": ((0, 26), (1, 1)),
    "beaker": ((1, 0), (1, 13)),
    "botocore": ((1, 0), (1, 44)),  # boto3
    "bottle": ((0, 13), (0, 13)),
    "bottle_session": ((1, 0), (1, 0)),
    "cgi": ((2, 6), (2, 6)),
    "Crypto": ((3,), (4,)),  # pycryptodome
    "Cryptodome": ((3,), (3,)),  # pycryptodomex
    "django": (
        (4, 2),
        (6, 1),
    ),  # official Django minimum support is 3.2, but the official DRF minimum version uses Django 2.2
    "dynaconf": ((3, 0), (3, 3)),
    "enumfields": ((2, 0), (2, 1)),  # django-enumfields
    "fastapi": ((0, 100), (0, 165)),
    "flask": ((2, 2), (3, 1)),
    "genshi": ((0, 7), (0, 7)),
    "google-genai": ((1, 0), (3, 6)),
    "graphene": ((3, 4), (3, 4)),
    # gunicorn patches are used for fork safety. It's probably better to always try to
    # apply patches (even to potentially unsupported versions)
    "gunicorn": ((20,), (100,)),
    "httpx": ((0,), (0,)),
    "httpx2": ((2,), (2,)),
    "jinja2": ((2, 10), (3, 1)),  # min version required by our min version of flask
    "loguru": ((0, 7), (0, 8)),
    "lxml": ((4, 1), (6, 2)),
    "markupsafe": ((1, 0), (3, 0)),
    "mod_wsgi": ((4, 1), (5, 0)),
    "mysql": ((8, 0), (9, 7)),  # mysql-connector-python
    "openai": ((2, 0), (3, 60)),
    "pymysql": ((1, 0), (1, 2)),
    "psycopg2": ((2, 0), (2, 9)),
    "pymongo": ((4, 0), (4, 8)),
    "pyramid": ((2, 0), (2, 1)),
    "_pytest": (
        (0,),
        (100,),
    ),  # this is only used for our own unit tests, so we can make it broad.
    "quart": ((0, 19), (0, 20)),
    "requests": ((2, 4), (2, 34)),
    "rest_framework": ((3, 12), (3,)),  # drf
    "simplejson": ((3, 17), (4, 3)),
    "sqlalchemy": ((1,), (2,)),
    "starlette": (
        (0, 27),
        (1, 10),
    ),  # fastapi==0.100.0 requires starlette==0.27
    "urllib3": ((1, 25), (2, 8)),
    "strands": ((1, 21), (1, 64)),
    "webob": ((1, 8), (1, 9)),
    "werkzeug": ((1, 0), (3, 1)),  # flask==1.1.* resolved to Werkzeug==1.0.1
    "yaml": ((5, 1), (6, 0)),  # PyYAML
}
_IMPORTANT_FRAMEWORKS = frozenset(
    {
        # aiohttp purposely omitted
        "bottle",
        "django",
        "djangorestframework",
        "fastapi",
        "flask",
        "pyramid",
        "quart",
        "starlette",
        "strands-agents",
    }
)


def _is_important_framework(dist_meta: LightDistribution) -> bool:
    return normalize_dist_name(dist_meta.name) in _IMPORTANT_FRAMEWORKS


ModulePatcher = Callable[[ModuleType], None]


def register_module_patcher(
    patcher: ModulePatcher, module_name: str, dist_package_name: str | None = None
):
    """
    Register a patcher that will be called with the module object when the named module is imported.

    If the named module has already been imported, the patcher is called immediately.
    """
    if (
        not is_stdlib_module(module_name)
        and not is_contrast_module(module_name)
        and not is_versioned_patch(patcher)
    ):
        if dist_package_name is None:
            # Default common case where dist_package_name is the top-level module name.
            dist_package_name = module_name.split(".", maxsplit=1)[0]
        if constraint := THIRD_PARTY_SUPPORTED_VERSIONS.get(dist_package_name):
            patcher = versioned_patch(*constraint)(patcher)
        else:
            raise ValueError(
                f"Patch for non-stdlib module {module_name} must have a version_constraint"
            )

    # Post-import hooks can be triggered from within the import hook's
    # pop_contrast_scope, so they must explicitly enter contrast scope themselves.
    wrapt.register_post_import_hook(
        scope.contrast_scope()(patcher),
        module_name,
    )


def unregister_module_patcher(module_name: str):
    """
    Unregister a patcher that was registered with `register_module_patcher`.
    """
    with wrapt_importer._post_import_hooks_lock:
        wrapt_importer._post_import_hooks.pop(module_name, None)


def is_versioned_patch(patch: object) -> bool:
    return hasattr(patch, "__version_constraint__")


class UnsupportedVersion(Exception):
    pass


PatchStrategy = Literal["all", "compatible", "supported"]
FRAMEWORK_PATCH_STRATEGY: PatchStrategy = "compatible"
FRAMEWORK_PATCH_STRATEGY_KEY = "agent.python.framework_patch_strategy"


def set_framework_patch_strategy(config: Mapping):
    global FRAMEWORK_PATCH_STRATEGY
    new_strategy = config[FRAMEWORK_PATCH_STRATEGY_KEY]
    if new_strategy in get_args(PatchStrategy):
        FRAMEWORK_PATCH_STRATEGY = new_strategy
    else:
        logger.warning(
            f"Invalid framework patch strategy: {new_strategy}."
            f" Valid strategies are {get_args(PatchStrategy)}."
            f" Continuing with {FRAMEWORK_PATCH_STRATEGY} strategy."
        )


@dataclass
class SupportedPatch: ...


@dataclass
class CompatiblePatch:
    dist_meta: LightDistribution
    supported_range: str

    def log_warning(self) -> None:
        """
        Log a warning if we detect an unsupported version of a framework
        that's SemVer compatible with a supported version. We expect most agent
        functionality to work, but there may be false positives or negatives.
        """
        if not _is_important_framework(self.dist_meta):
            return
        logger.warning(
            f"Applying instrumentation patches for {self.dist_meta.name} without full support guarantees."
            f" The application is using {self.dist_meta.name}=={self.dist_meta.version} which has not"
            f" been tested with this version of the Contrast Python agent (supported"
            f" range: {self.supported_range}) but is SemVer compatible."
            f" Consider upgrading to the latest version of the Contrast Python agent."
            f" If the latest version still does not support this version of {self.dist_meta.name},"
            f" please contact Contrast Support."
        )


@dataclass
class ForcedPatch:
    dist_meta: LightDistribution
    supported_range: str
    strategy: PatchStrategy

    def log_warning(self) -> None:
        """
        Log a detailed warning if we detect an unsupported version of a framework
        that may have breaking changes from the latest supported version. We can't
        make any guarantees that the agent will work in this scenario, but we allow
        customers to opt-in to this risk.
        """
        if not _is_important_framework(self.dist_meta):
            return
        logger.warning(
            f"Force applying instrumentation patches for {self.dist_meta.name} without compatibility guarantees."
            f" The application is using {self.dist_meta.name}=={self.dist_meta.version} which is not"
            f" supported by this version of the Contrast Python agent (supported"
            f" range: {self.supported_range}). Consider upgrading to the latest version of"
            f" the Contrast Python agent. If the latest version still does not support"
            f" this version of {self.dist_meta.name}, please contact Contrast Support."
        )


@dataclass
class UnsupportedPatch:
    dist_meta: LightDistribution
    supported_range: str

    def log_warning(self) -> None:
        """
        Log a detailed warning if we detect an unsupported version of a framework.
        """
        if not _is_important_framework(self.dist_meta):
            return
        logger.warning(
            f"This application is using {self.dist_meta.name}=={self.dist_meta.version} which"
            f" is not supported by this version of the Contrast Python agent (supported"
            f" range: {self.supported_range}). Instrumentation patches will not be applied to"
            f" {self.dist_meta.name}. Consider upgrading to the latest version of"
            f" the Contrast Python agent. If the latest version still does not support"
            f" this version of {self.dist_meta.name}, please contact Contrast Support."
            f" Set '{FRAMEWORK_PATCH_STRATEGY_KEY}=all' to force apply instrumentation,"
            f" without compatibility guarantees."
        )


PatchDecision = SupportedPatch | CompatiblePatch | ForcedPatch | UnsupportedPatch


def should_patch(
    dist_meta: LightDistribution,
    min: tuple[int],
    max: tuple[int],
    strategy: PatchStrategy,
) -> PatchDecision:
    """
    Returns a PatchDecision on whether or not to apply a patch for a module in the given
    distribution, based on the distribution's patch strategy and minimum and maximum supported
    versions.
    """
    version_info = tuple(int(v) for v in dist_meta.version.split(".")[:3])
    supported_range = (
        f"{'.'.join(str(v) for v in min)} to {'.'.join(str(v) for v in max)}, inclusive"
    )
    if version_info[: len(min)] < min:
        # UNSUPPORTED, and patches can't be configured to apply
        # to backward versions.
        return UnsupportedPatch(dist_meta, supported_range)
    elif version_info[: len(max)] > max:
        # UNSUPPORTED, but patches can be configured to apply to
        # newer versions for frameworks.
        if (
            strategy in ("compatible", "all")
            # major version compatible
            and version_info[0] <= max[0]
            # unless the major version is 0.X
            # which has no guarantees across minor versions.
            and version_info[0] != 0
        ):
            return CompatiblePatch(dist_meta, supported_range)
        if strategy == "all":
            return ForcedPatch(dist_meta, supported_range, strategy)
        else:
            return UnsupportedPatch(dist_meta, supported_range)
    else:
        return SupportedPatch()


def versioned_patch(min: tuple, max: tuple) -> Callable[[ModulePatcher], ModulePatcher]:
    """
    Decorator to restrict patch application to a specific version range.
    """
    assert len(min) > 0
    assert len(max) > 0

    def _versioned_patch_builder(patcher: ModulePatcher):
        @fail_quietly("Failed to apply versioned patch")
        def _versioned_patch(module: ModuleType):
            if (dist_meta := distribution_from_module(module)) is None:
                raise ValueError(f"Failed to get distribution metadata for {module}")

            strategy = (
                FRAMEWORK_PATCH_STRATEGY
                if _is_important_framework(dist_meta)
                else "supported"
            )
            patch_decision = should_patch(dist_meta, min, max, strategy)
            match patch_decision:
                case SupportedPatch():
                    patcher(module)
                case CompatiblePatch() | ForcedPatch():
                    patch_decision.log_warning()
                    patcher(module)
                case UnsupportedPatch():
                    if os.environ.get("CONTRAST_TESTING"):
                        raise UnsupportedVersion(
                            f"{dist_meta.name} - {patch_decision.supported_range}"
                        )
                    patch_decision.log_warning()

        _versioned_patch.__version_constraint__ = (min, max)
        return _versioned_patch

    return _versioned_patch_builder


def get_loaded_modules() -> OrderedDict[str, ModuleType]:
    """
    Retrieves, filters, and sorts all loaded modules. Sorting keeps patching in a
    deterministic order.

    NOTE: This method gets called multiple times during the course of agent
    initialization. Ideally it would be called only once for PERF optimization,
    but because sys.modules is global to all threads, we can't guarantee its contents
    will be the same and that a race condition won't happen which would add modules
    across different threads.
    """
    filtered = OrderedDict()
    filtered.update(
        {
            name: module
            for name, module in sorted(sys.modules.items())
            if inspect.ismodule(module)
        }
    )

    return filtered


def is_patchable(obj):
    if inspect.ismodule(obj):
        return False
    if inspect.isclass(obj):
        return True
    if type(obj) is functools.partial:
        return True

    # cython methods look like unpatchable builtins, but they can be patched normally
    # an example of this is lxml.etree.fromstring
    # for additional info, see https://groups.google.com/forum/#!topic/cython-users/v5dXFOu-DNc
    is_unpatchable_builtin_method = inspect.ismethoddescriptor(
        obj
    ) and not obj.__class__.__name__.startswith("cython")

    return inspect.isroutine(obj) and not is_unpatchable_builtin_method


# Exact types of module attributes that can refer to a patched function indirectly,
# i.e. where the attribute's own id is not the one recorded in the patch map.
_INDIRECT_REPATCH_TYPES = frozenset({MethodType, functools.partial})


def _repatch_candidates(module) -> list[tuple[str, object]]:
    """
    Returns the attributes of `module` that might need to be repatched.

    Repatching only ever applies to attributes that are (or directly wrap) an object
    recorded in the patch map, which is a tiny fraction of everything loaded in the
    process. This finds them by identity, without inspecting any other attribute.

    PERF: this runs for every attribute of every loaded module, so the common case of
    "nothing to repatch in this module" is handled entirely by builtins. It's also
    important that we never call `isinstance`, `getattr` or `hasattr` on arbitrary
    attributes here. Lazy proxies (such as the module-level clients in `openai`)
    resolve themselves when they're inspected like this, which can import thousands of
    modules as a side effect.
    """
    module_dict = vars(module)
    values = list(module_dict.values())

    if patch_manager.module.patch_map.keys().isdisjoint(
        map(id, values)
    ) and _INDIRECT_REPATCH_TYPES.isdisjoint(map(type, values)):
        return []

    patch_map = patch_manager.module.patch_map
    candidates = []
    for attr_name, attr in list(module_dict.items()):
        attr_type = type(attr)
        if attr_type is MethodType:
            target = attr.__func__
        elif attr_type is functools.partial:
            target = attr.func
        else:
            target = attr
        if id(target) in patch_map:
            candidates.append((attr_name, attr))
    return candidates


@fail_quietly("Unable to repatch single module")
def repatch_module(module):
    """Repatch a single module. See docstring for repatch_imported_modules"""
    if not patch_manager.module.patch_map:
        return

    for attr_name, attr in _repatch_candidates(module):
        try:
            if not is_patchable(attr):
                continue
        except Exception as e:
            if (
                module.__name__.startswith("django")
                and type(e).__name__ == "ImproperlyConfigured"
            ):
                # Django gives ImproperlyConfigured if present in the env but unused.
                # This is not an issue, but can lead to noisy logging.
                continue
            logger.debug(
                "exception occurred while checking whether to patch %s in %s",
                attr_name,
                module.__name__,
                exc_info=e,
            )
            continue
        if type(attr) is functools.partial and (
            orig_patch := patch_manager.get_patch(attr.func)
        ):
            patch = functools.partial(orig_patch, *attr.args, **attr.keywords)
        else:
            patch = patch_manager.get_outer_patch(patch_manager.as_func(attr))

        if patch:
            logger.debug("applying repatch to %s in %s", attr_name, module.__name__)
            patch_manager.patch(module, attr_name, patch)


@fail_quietly("Unable to patch previously imported modules")
def repatch_imported_modules():
    """
    Applies patches to modules that were already imported prior to agent startup

    Here's the problem: our patches don't get applied until after our
    middleware class is initialized. At this point it's likely that most (or
    all) application modules will have already been imported.

    If we patch the function `foo.bar.baz`, and an application module that was
    loaded prior to our patches imports it as `from foo.bar import baz`, then
    our patch will have no effect within that application module. This is
    because the application module has a reference to the *original* function,
    and that reference remains unchanged even after we apply a patch to the
    `foo.bar` module.

    On the other hand, if the application imports it as `from foo import bar`
    and uses it as `bar.baz()`, then our patches will work just fine. In this
    case, the application module has a reference to the *module itself*, which
    is where we apply our patch. This means that when the application calls
    `bar.baz()`, it will be calling the updated (patched) function.

    Incidentally, if the application imports as `from foo.bar import baz`, but
    this module is not loaded until *after* our patches have been applied, our
    patch will be effective. However, we have no control over the order of
    imports in an application.

    This function is designed to remedy the former case in order to make sure
    that our patches are effective regardless of how they are imported or the
    order in which they are imported by the application.

    Prior to calling this function, we make a record of every function that
    gets patched. After all patches are applied, this function iterates
    through all imported modules, which includes all modules that may have been
    imported before our patches were applied. We look for any instances of the
    original functions that need to be patched, and we replace them with the
    patches in those modules.
    """
    for module in get_loaded_modules().values():
        if is_contrast_module(module.__name__):
            continue
        repatch_module(module)
