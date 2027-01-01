"""Standalone Model Proxy v0.1 CLI."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from model_proxy.instances import list_instances, start_instance, stop_instance
from model_proxy.standalone_config import PROTOCOLS, build_config, infer_protocol, parse_headers
from model_proxy.types.config import GenerationConfig, ModelProxyConfig, ModelProxyProviderConfig


def _version():
    for package in ("stable-model-proxy", "accio-model-proxy", "stable", "accio-stable"):
        try:
            return f"model-proxy {version(package)} ({package})"
        except PackageNotFoundError:
            pass
    return "model-proxy unknown (not installed)"


def _parser():
    parser = argparse.ArgumentParser(prog="model-proxy")
    parser.add_argument("--version", action="version", version=_version())
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser(
        "start", help="Start a local model gateway.",
        description="Start a local model gateway and print its root URL for client base URLs.",
        epilog="Matching protocols use transparent forwarding; different protocols use supported conversion. "
               "The returned root URL works directly as OPENAI_BASE_URL or ANTHROPIC_BASE_URL; "
               "existing OpenAI client base URLs ending in /v1 also remain supported.")
    start.add_argument("upstream_url",
                       help="Full upstream model endpoint URL, or - to read a private launch packet from stdin.")
    start.add_argument("--name")
    start.add_argument("--port", type=int, default=ModelProxyConfig.port)
    start.add_argument("--host", default=ModelProxyConfig.host,
                       help="IPv4 listen address (default: 127.0.0.1).")
    start.add_argument("-H", "--header", action="append", default=[])
    start.add_argument("--drop-param", action="append", default=[],
                       help="Remove a Harness-derived field in the upstream protocol; dotted object path, repeatable.")
    start.add_argument("--message-policy", metavar="JSON",
                       help="JSON object with late_system and/or adjacent_user; defaults preserve message order.")
    start.add_argument("--body", default="{}",
                       help="Request JSON object: temperature, top_p and reasoning_effort override requests; "
                            "max_completion_tokens supplies a missing output budget. "
                            "Other fields are upstream extensions. "
                            "Core protocol fields are protected.")
    start.add_argument("--retry", type=int, default=ModelProxyProviderConfig.attempts)
    start.add_argument("--timeout", type=lambda value: None if value.lower() == "none" else float(value),
                       default=(float(ModelProxyProviderConfig.total_timeout_seconds)
                                if ModelProxyProviderConfig.total_timeout_seconds is not None else None))
    start.add_argument("--read-timeout", type=float, default=float(ModelProxyProviderConfig.request_timeout_seconds))
    start.add_argument("--preparation-timeout", type=float,
                       default=float(ModelProxyProviderConfig.response_preparation_timeout_seconds))
    start.add_argument("--artifacts-root", type=Path)
    start.add_argument("--model-calls-retain", choices=("errors", "all"), default="errors")
    start.add_argument("--langfuse", action="store_true",
                       help="Enable Langfuse using connection flags or LANGFUSE_* environment variables.")
    start.add_argument("--langfuse-base-url", help="Enable Langfuse; overrides LANGFUSE_BASE_URL.")
    start.add_argument("--langfuse-public-key", help="Enable Langfuse; overrides LANGFUSE_PUBLIC_KEY.")
    start.add_argument("--langfuse-secret-key", help="Enable Langfuse; overrides LANGFUSE_SECRET_KEY.")
    start.add_argument("--langfuse-environment", help="Enable Langfuse; overrides LANGFUSE_TRACING_ENVIRONMENT.")
    start.add_argument("--client-protocol", choices=PROTOCOLS, help=argparse.SUPPRESS)
    start.add_argument("--upstream-protocol", choices=PROTOCOLS,
                       help="Upstream protocol; omitted: infer from URL. Required for unrecognized custom paths; "
                            "does not rewrite the URL.")
    commands.add_parser("list").add_argument('--json', action='store_true')
    commands.add_parser("stop").add_argument("target")
    return parser


def _langfuse_config(args):
    fields = {"base_url": ("LANGFUSE_BASE_URL", ""), "public_key": ("LANGFUSE_PUBLIC_KEY", ""),
              "secret_key": ("LANGFUSE_SECRET_KEY", ""), "environment": ("LANGFUSE_TRACING_ENVIRONMENT", "default")}
    explicit = {key: getattr(args, "langfuse_" + key) for key in fields}
    if not args.langfuse and all(value is None for value in explicit.values()):
        return None
    # An explicit empty value must fail validation, not silently use another credential.
    return {key: value if value is not None else os.environ.get(*fields[key])
            for key, value in explicit.items()}


def _message_options(args, packet):
    if args.drop_param:
        packet["drop_params"] = args.drop_param
    if args.message_policy is not None:
        try:
            packet["message_policy"] = json.loads(args.message_policy)
        except json.JSONDecodeError as exc:
            raise ValueError("--message-policy must be a valid JSON object.") from exc


def _config(args):
    if args.upstream_url == '-':
        defaults = _parser().parse_args(['start', '-'])
        if any(value != getattr(args, key) for key, value in vars(defaults).items() if key != 'name'):
            raise ValueError('stdin supplies the complete launch configuration; only --name may be added.')
        packet = json.load(sys.stdin)
        build_config(packet)
        return packet
    names = {protocol: name for name, protocol in PROTOCOLS.items()}
    upstream = args.upstream_protocol or names[infer_protocol(args.upstream_url)]
    body = json.loads(args.body)
    if not isinstance(body, dict):
        raise ValueError("--body must be a JSON object.")
    generation = asdict(GenerationConfig(**{key: body.pop(key) for key in asdict(GenerationConfig()) if key in body}))
    # Keep existing instance fingerprints when no output policy is configured.
    if generation["max_completion_tokens"] is None:
        generation.pop("max_completion_tokens")
    headers = parse_headers(args.header)
    authentication = "x-api-key" if upstream == "anthropic" else "authorization"
    api_key = headers.get(authentication)
    if api_key and (authentication == "x-api-key" or api_key.startswith("Bearer ")):
        headers.pop(authentication)
        if authentication == "authorization":
            api_key = api_key.removeprefix("Bearer ")
    else:
        api_key = None
    # This packet is hashed for instance reuse; preserve keys, nulls and numeric representation.
    packet = {"url": args.upstream_url, "to": upstream, "from": args.client_protocol, "headers": headers,
              "body": body, "retry": args.retry, "timeout": args.timeout, "port": args.port,
              "api_key": api_key, "read_timeout": args.read_timeout, "generation": generation,
              "preparation_timeout": args.preparation_timeout}
    _message_options(args, packet)
    if args.artifacts_root is not None:
        if not args.artifacts_root.is_absolute():
            raise ValueError("--artifacts-root must be absolute")
        packet.update(artifacts_root=str(args.artifacts_root), model_calls_retain=args.model_calls_retain)
    elif args.model_calls_retain != "errors":
        raise ValueError("--model-calls-retain requires --artifacts-root")
    langfuse = _langfuse_config(args)
    # Omit the default to preserve fingerprints of existing loopback instances.
    if args.host != ModelProxyConfig.host:
        packet["host"] = args.host
    if langfuse is not None:
        packet["langfuse"] = langfuse
    build_config(packet)
    return packet


def main() -> None:
    args = _parser().parse_args()
    try:
        if args.command == "start":
            print(start_instance(_config(args), args.name))
        elif args.command == "stop":
            stop_instance(args.target)
        else:
            if args.json:
                print(json.dumps(list_instances(), ensure_ascii=False))
                return
            print("NAME\tPORT\tUPSTREAM\tSTATUS\tINSTANCE_ID\tLANGFUSE\tEXPORT_ERROR")
            for instance in list_instances():
                print(f"{instance['name']}\t{instance['url'].rsplit(':', 1)[1]}\t"
                      f"{instance['upstream']}\t{instance['status']}\t{instance['instance_id']}\t"
                      f"{instance.get('langfuse_url') or '-'}\t{instance.get('langfuse_error') or '-'}")
    except (ValueError, OSError) as exc:
        # Validation messages are generated locally, never format user configuration into them.
        message = (str(exc) if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError)
                   else "Local operation failed.")
        print(f"model-proxy: {message}", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
