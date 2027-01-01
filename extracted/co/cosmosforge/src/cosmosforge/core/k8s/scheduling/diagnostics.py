"""Preserve a failed container's cause without replaying its command."""

import json


async def container_exit(kubectl, pod, args, directory):
    options = args[:args.index('--')] if '--' in args else args
    name = options[options.index('-c') + 1] if '-c' in options else 'task'
    try:
        code, output, _ = await kubectl(['get', 'pod', pod, '-o', 'json'],
                                       data=None, timeout=10, stdout=None, stdin=None)
        if code:
            return None
        data = json.loads(output)
        status = data.get('status', {})
        container = next((item for item in status.get('containerStatuses', [])
                          if item.get('name') == name), {})
        terminated = container.get('state', {}).get('terminated', {})
        if not terminated and status.get('phase') != 'Failed':
            return None
        limits = next((item.get('resources', {}).get('limits', {})
                       for item in data.get('spec', {}).get('containers', [])
                       if item.get('name') == name), {})
        # Do not persist the Pod spec, command, environment, or credentials.
        evidence = {'pod': pod, 'container': name, 'phase': status.get('phase'),
                    'reason': status.get('reason'), 'termination': terminated,
                    'limits': limits}
        reason = terminated.get('reason') or status.get('reason') or 'Unknown'
        detail = f"Kubernetes container {name} terminated: {reason}"
        if terminated:
            detail += f" (exit {terminated.get('exitCode')}, memory limit {limits.get('memory', 'unknown')})"
        if directory is not None:
            directory.mkdir(parents=True, exist_ok=True)
            (directory / 'k8s-container-exit.json').write_text(json.dumps(evidence, indent=2))
        return detail
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, TimeoutError):
        # Diagnostics must never hide the original transport failure or cancel cleanup.
        return None
