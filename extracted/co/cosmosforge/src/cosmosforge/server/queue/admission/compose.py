"""Include task-defined Compose services in local resource reservations."""

import math
import re

import yaml


NAMES = ('docker-compose.yaml', 'docker-compose.yml', 'compose.yaml', 'compose.yml')


def _number(value):
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError('Compose resource limits must be finite positive numbers')
    return result


def _memory(value):
    match = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*([bkmgte]?)(?:i?b)?\s*', str(value), re.I)
    if not match:
        raise ValueError(f'Unsupported Compose memory limit: {value!r}')
    unit = match[2].lower()
    return _number(match[1]) * 1024 ** ('bkmgte'.index(unit or 'b') - 2)


def _limit(value, default, parser, variables):
    if value is None:
        return default
    expression = re.fullmatch(r'\$\{(CPUS|MEMORY)(?::?-([^}]+))?\}', str(value))
    if expression:
        # Harbor owns these infrastructure variables. Reserve the larger of
        # its value and a Compose default, including unspecified role resources.
        options = [parser(variables[expression[1]])]
        if expression[2]:
            options.append(parser(expression[2]))
        return max(options)
    return parser(value)


def footprint(directory, base):
    """Return main plus auxiliaries; unspecified auxiliary limits use role defaults.

    This reads declarations only: no Docker calls, host environment expansion,
    image pulls or task commands run during submission.
    """
    path = next((directory / name for name in NAMES if (directory / name).is_file()), None)
    if path is None:
        return list(base)
    try:
        document = yaml.safe_load(path.read_text()) or {}
        if document.get('include'):
            raise ValueError('Compose include requires explicit local resource accounting')
        services = document.get('services', {})
        total = list(base)  # Harbor supplies main even when the overlay omits it.
        variables = {'CPUS': str(base[0]), 'MEMORY': f'{base[1]}m'}
        for name, service in services.items():
            if service.get('extends'):
                raise ValueError('Compose extends requires explicit local resource accounting')
            deploy = service.get('deploy', {})
            limits = deploy.get('resources', {}).get('limits', {})
            cpu = max((_limit(value, base[0], _number, variables) for value in
                       (service.get('cpus'), limits.get('cpus')) if value is not None),
                      default=base[0])
            memory = max((_limit(value, base[1], _memory, variables) for value in
                          (service.get('mem_limit'), limits.get('memory')) if value is not None),
                         default=base[1])
            replicas = _number(service.get('scale', deploy.get('replicas', 1)))
            if not replicas.is_integer():
                raise ValueError('Compose replicas must be an integer')
            resources = [cpu * replicas, memory * replicas, base[2] * replicas]
            total = [a + max(0, b - c) if name == 'main' else a + b
                     for a, b, c in zip(total, resources, base)]
        return total
    except (AttributeError, TypeError, yaml.YAMLError) as exc:
        raise ValueError(f'Cannot account for Compose resources in {path.name}') from exc
