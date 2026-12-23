import inspect

_WRAPPED = "_error_boundary_wrapped"


class ErrorBoundary:
    @staticmethod
    def wrap(instance):
        try:
            for name in get_all_instance_method_names(instance):
                if name in {
                    "get_typed_config",
                    "get_typed_config_async",
                    "evaluate_layer_for_deferred_experiment_exposure",
                    "log_deferred_experiment_exposure_DO_NOT_USE",
                    "register_typed_config_callback",
                    "subscribe",
                    "subscribe_signal",
                    "export_specs_snapshot",
                    "_INTERNAL_subscribe",
                    "_INTERNAL_subscribe_internal",
                    "_INTERNAL_get_typed_config",
                    "_INTERNAL_get_typed_config_async",
                    "_INTERNAL_typed_config_context",
                    "_INTERNAL_typed_config_updates",
                }:
                    continue
                original = getattr(instance, name)

                if hasattr(original, _WRAPPED):
                    continue

                def create_wrapped(method_name, orig_method):
                    if inspect.iscoroutinefunction(orig_method):
                        async def async_wrapped(*args, **kwargs):
                            try:
                                return await orig_method(*args, **kwargs)
                            except Exception as error:
                                ErrorBoundary._on_error(method_name, error)
                                return None
                        setattr(async_wrapped, _WRAPPED, True)
                        return async_wrapped

                    def wrapped(*args, **kwargs):
                        try:
                            return orig_method(*args, **kwargs)
                        except Exception as error:
                            ErrorBoundary._on_error(method_name, error)
                            return None

                    setattr(wrapped, _WRAPPED, True)
                    return wrapped

                setattr(instance, name, create_wrapped(name, original))

        except Exception as err:
            ErrorBoundary._on_error('eb:wrap', err)

    @staticmethod
    def _capture(tag, task):
        try:
            return task()
        except Exception as error:
            ErrorBoundary._on_error(tag, error)
            return None

    @staticmethod
    def _on_error(tag, error):
        print(f"Statsig SDK Error (Python Bindings): {tag}", error)


def get_all_instance_method_names(instance):
    names = set()

    cls = instance.__class__
    classes = [cls]

    parent = cls.__base__
    while parent is not object:
        classes.append(parent)
        parent = parent.__base__

    for cls in classes:
        for name, value in cls.__dict__.items():
            if callable(value) and not name.startswith('__'):
                names.add(name)

    return list(names)
