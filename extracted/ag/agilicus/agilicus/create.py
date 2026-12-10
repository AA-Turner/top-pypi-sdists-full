import json

from dataclasses import dataclass
from typing import Callable, Optional, Any, Union
from agilicus_api import ApiException
from . import input_helpers
from .model_helpers.patch import NO_CHANGE, diff_model


def find_guid(obj: dict):
    guid = obj.get("id", None)
    if guid:
        return guid
    md = obj.get("metadata", {})
    guid = md.get("id", None)
    if guid:
        return guid
    raise Exception(f"GUID cannot be found in obj {obj}")


def create_or_update(
    obj,
    create_method: Callable,
    update_method: Optional[Callable] = None,
    to_dict=True,
    guid_finder=find_guid,
) -> tuple[Union[dict, object], int]:
    """A helper method that handles duplicate (409)
    creation of objects. On 409, if the update_method is provided,
    it will apply a PUT on the resource to update it with
    the new requested data. The guid is searched for in the object
    returned from the 409, and this is then provided
    to the update method as an argument, along with the original
    object that should be applied.
        param: obj: the object to be created or updated
        param: create_method(obj, ...)
        param: update_method(guid, obj, ...)
        returns: tuple, the object, with the status code.

        Note the status code could be:
           409: a duplicate, no update was performed
           201: a create was succesfully made
           200: a duplicate occured, and the object was updated accordingly
    """
    result = None
    try:
        result = create_method(obj)
        if to_dict:
            return result.to_dict(), 201
        else:
            return result, 201
    except ApiException as exc:
        if exc.status == 409:
            body = exc.body
            if not body:
                raise
            result = json.loads(body)
            if update_method:
                guid = guid_finder(result)
                if to_dict:
                    return update_method(guid, obj).to_dict(), 200
                else:
                    return update_method(guid, obj), 200
            else:
                return result, 409
        else:
            raise
    return result


def create_or_patch(
    obj,
    create_method: Callable,
    patch_method: Callable,
    org_id: str,
    to_dict=True,
    guid_finder=find_guid,
) -> tuple[Union[dict, object], int]:
    """Create a resource or, on 409 conflict, apply a Merge Patch diff of spec."""
    try:
        result = create_method(obj)
        return (result.to_dict(), 201) if to_dict else (result, 201)
    except ApiException as exc:
        if exc.status != 409:
            raise
        body = exc.body
        if not body:
            raise
        existing = json.loads(body)
        guid = guid_finder(existing)
        after_dict = obj.to_dict() if hasattr(obj, "to_dict") else obj
        spec_patch = diff_model(existing.get("spec", {}), after_dict.get("spec", {}))
        if spec_patch is NO_CHANGE:
            if to_dict:
                return existing, 200
            return input_helpers.model_from_dict(type(obj), existing), 200
        patched = patch_method(guid, org_id, {"spec": spec_patch})
        return (patched.to_dict(), 200) if to_dict else (patched, 200)


def handle_api_409(exc: ApiException, klass=None):
    body = exc.body
    if not body:
        raise
    result = json.loads(body)
    if klass is not None:
        return input_helpers.model_from_dict(klass, result)
    return result


def add_list_resources(objs, add_info):
    results: list[AddResult] = []
    patch_fn = getattr(add_info, "patch_fn", None)
    for obj in objs:
        if patch_fn is not None:
            org_id = getattr(getattr(obj, "spec", None), "org_id", None)
            result, status = create_or_patch(
                obj,
                add_info.create_fn,
                patch_fn,
                org_id=org_id,
                to_dict=False,
                guid_finder=add_info.guid_finder,
            )
        else:
            result, status = create_or_update(
                obj,
                add_info.create_fn,
                add_info.replace_fn,
                to_dict=False,
                guid_finder=add_info.guid_finder,
            )
        results.append(
            AddResult(
                obj=result,
                result_name=add_info.name_getter(result),
                result_id=add_info.guid_finder(result),
                created=status != 409,
            )
        )

    return results


class AddInfo:
    def __init__(self):
        super().__init__()
        self.name_getter = name_in_spec
        self.guid_finder = find_guid


@dataclass
class AddResult:
    obj: Any
    result_name: str
    created: bool
    result_id: Optional[str] = None
    exc: Optional[str] = None


def name_in_spec(obj):
    return obj.spec.name
