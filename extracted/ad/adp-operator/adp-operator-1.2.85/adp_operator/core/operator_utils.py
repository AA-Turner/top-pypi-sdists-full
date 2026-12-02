import importlib
import json
import logging
import os
import sys

from dataflow.utils.registry import PROMPT_REGISTRY

dataflow_system_prompt_cache_path = 'dataflow_system_prompt_cache.bin'
LAST_LOAD_MODULE = {}


def reload_or_import_module(module_name, module_file):
    # global LAST_LOAD_MODULE
    # if module_name in LAST_LOAD_MODULE:
    #     last_mtime = LAST_LOAD_MODULE[module_name]
    # else:
    #     last_mtime = -1
    # now_mtime = os.path.getmtime(module_file)
    # if now_mtime == last_mtime:
    #     return

    if module_name in sys.modules:
        importlib.reload(sys.modules[module_name])
    else:
        importlib.import_module(module_name)
    # LAST_LOAD_MODULE[module_name] = now_mtime


def lazyload_prompt_name(prompt_name):
    if prompt_name[-3:] == '.py':
        prompt_name = prompt_name[:-3]
    with open(dataflow_system_prompt_cache_path, "r") as f:
        operators_map = json.loads(f.read())
    for record in operators_map:
        if record['name'] == prompt_name:
            if os.path.dirname(record['module_name']) not in sys.path:
                sys.path.append(os.path.dirname(record['module_name']))
            reload_or_import_module(record['module_name'], record['module_file'])
            break
    return PROMPT_REGISTRY.get(prompt_name)
