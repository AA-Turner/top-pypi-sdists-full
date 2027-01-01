"""
Bulk-safe relational field classes.

These fields defer database validation to the operations layer,
enabling efficient bulk operations without N+1 queries.

Contract (DRF-aligned): queryset MUST be a real Django QuerySet or Manager.
For schema/introspection without a natural queryset at definition time, pass model=...
and we set queryset = model._default_manager.none().

Lazy model refs (string 'app_label.ModelName' or LazyModel-style proxies) are supported
only when the app registry is ready; otherwise AppRegistryNotReady is raised with
guidance to define the field in get_fields() (runtime) or pass a concrete model class.
"""

from django.apps import apps
from django.core.exceptions import AppRegistryNotReady
from django.db.models.base import ModelBase
from django.db.models.manager import Manager
from django.db.models.query import QuerySet

from rest_framework.relations import PrimaryKeyRelatedField, SlugRelatedField


def _is_concrete_model(model):
    """
    Return True if model is a real Django model class (ModelBase metaclass).

    Used to avoid accessing _default_manager on LazyModel-style proxies.
    """
    return isinstance(model, type) and type(model) is ModelBase


def _resolve_model(ref):
    """
    Resolve a lazy model reference to the concrete model class.

    Call only when apps.ready is True. ref may be:
    - str: 'app_label.ModelName' → apps.get_model(app_label, model_name)
    - proxy with _meta: use ref._meta.app_label, ref._meta.model_name → apps.get_model(...)
    Does not access ref._default_manager.
    """
    if isinstance(ref, str):
        parts = ref.split(".", 1)
        if len(parts) != 2:
            raise ValueError("Lazy model ref must be 'app_label.ModelName', got %r" % ref)
        app_label, model_name = parts[0], parts[1]
        return apps.get_model(app_label, model_name)
    # LazyModel-style proxy: resolve via _meta (do not touch _default_manager)
    meta = getattr(ref, "_meta", None)
    if meta is None:
        raise TypeError(
            "Lazy model ref must be a string 'app_label.ModelName' or an object with _meta (app_label, model_name)."
        )
    return apps.get_model(meta.app_label, meta.model_name)


def _normalize_queryset(queryset, model=None, read_only=False):
    """
    Normalize to a real Django QuerySet for field.queryset.

    - QuerySet: returned as-is (if .model is set).
    - Manager: normalized to .all().
    - None: if read_only=True, return (None, model); otherwise require model=
      and return model._default_manager.none().
    - Anything else: raises TypeError (no list/registry support).

    Returns:
        (QuerySet, resolved_model) for use by the field. resolved_model is the
        model class from the queryset (for consistency checks).
    """
    if queryset is None:
        # DRF contract: read-only relational fields may omit queryset.
        if read_only:
            return None, model

        if model is None:
            raise TypeError(
                "BulkPrimaryKeyRelatedField/BulkSlugRelatedField: when queryset is not provided, "
                "you must pass model=RelatedModel (we set queryset=model._default_manager.none() for introspection)."
            )
        return model._default_manager.none(), model

    if isinstance(queryset, Manager):
        queryset = queryset.all()

    if isinstance(queryset, QuerySet) and getattr(queryset, "model", None) is not None:
        resolved_model = queryset.model
        if model is not None and resolved_model is not model:
            raise TypeError(
                f"Bulk relation field: model={model.__name__} does not match queryset.model={resolved_model.__name__}. "
                "Omit model= or pass a queryset for the same model."
            )
        return queryset, resolved_model

    raise TypeError(
        "Bulk relation field queryset must be a Django QuerySet or Manager, not %s. "
        "Use model=RelatedModel for introspection-only, or pass a real QuerySet (e.g. RelatedModel.objects.all())."
        % type(queryset).__name__
    )


class BulkPrimaryKeyRelatedField(PrimaryKeyRelatedField):
    """
    A PrimaryKeyRelatedField that defers database validation to the operations layer.

    Accepts raw primary key values without performing database lookups during
    validation. FK existence is validated in bulk in the list serializer pipeline.

    Contract:
    - queryset: must be a Django QuerySet or Manager (required unless read_only with model=).
    - If you have no natural queryset at field definition time, pass model=RelatedModel
      and omit queryset; we set queryset = model._default_manager.none() for DRF/schema introspection.
    """

    def __init__(self, *args, model=None, **kwargs):
        # Preserve model from both keyword arg and kwargs (fix overwrite bug)
        model = kwargs.pop("model", model)

        if model is not None and kwargs.get("queryset", None) is None:
            if _is_concrete_model(model):
                kwargs["queryset"] = model._default_manager.none()
            else:
                # Lazy ref (string or proxy): resolve only when apps ready
                if not apps.ready:
                    raise AppRegistryNotReady(
                        "Lazy model reference cannot be resolved before the app registry is ready. "
                        "Define this field in get_fields() (at runtime) or pass a concrete model class."
                    )
                resolved = _resolve_model(model)
                kwargs["queryset"] = resolved._default_manager.none()
                model = resolved

        super().__init__(*args, **kwargs)
        self.queryset, _ = _normalize_queryset(
            self.queryset,
            model=model,
            read_only=self.read_only,
        )

    def to_internal_value(self, data):
        """
        Accept and validate the raw PK value without database lookup.
        Database existence checking is done in the bulk serializer pipeline.
        """
        if data is None:
            if not self.allow_null:
                self.fail("required")
            return None

        try:
            model = self.queryset.model
            pk_type = model._meta.pk.get_internal_type()
            if pk_type in (
                "AutoField",
                "BigAutoField",
                "SmallAutoField",
                "IntegerField",
                "BigIntegerField",
            ):
                return int(data)
            return data
        except (ValueError, TypeError):
            self.fail("incorrect_type", data_type=type(data).__name__)


class BulkSlugRelatedField(SlugRelatedField):
    """
    A SlugRelatedField that defers database validation to the operations layer.

    Accepts raw slug values without performing database lookups during validation.
    Slug existence is validated in bulk in the list serializer pipeline.

    Contract:
    - queryset: must be a Django QuerySet or Manager (required unless read_only with model=).
    - If you have no natural queryset at field definition time, pass model=RelatedModel
      and omit queryset; we set queryset = model._default_manager.none() for DRF/schema introspection.
    """

    def __init__(self, *args, model=None, **kwargs):
        model = kwargs.pop("model", model)

        if model is not None and kwargs.get("queryset", None) is None:
            if _is_concrete_model(model):
                kwargs["queryset"] = model._default_manager.none()
            else:
                if not apps.ready:
                    raise AppRegistryNotReady(
                        "Lazy model reference cannot be resolved before the app registry is ready. "
                        "Define this field in get_fields() (at runtime) or pass a concrete model class."
                    )
                resolved = _resolve_model(model)
                kwargs["queryset"] = resolved._default_manager.none()
                model = resolved

        super().__init__(*args, **kwargs)
        self.queryset, _ = _normalize_queryset(
            self.queryset,
            model=model,
            read_only=self.read_only,
        )

    def to_internal_value(self, data):
        """
        Accept and validate the raw slug value without database lookup.
        Database existence checking is done in the bulk serializer pipeline.
        """
        if data is None:
            if not self.allow_null:
                self.fail("required")
            return None

        data = str(data)
        if data == "":
            if not self.allow_blank:
                self.fail("blank")
            return ""
        return data


# Note: BulkHyperlinkedRelatedField is not provided; use BulkPrimaryKeyRelatedField for bulk.
