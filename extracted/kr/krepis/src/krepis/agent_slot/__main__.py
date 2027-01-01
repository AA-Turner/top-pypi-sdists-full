"""Validate an agent-slot deployment or render its systemd units."""

from __future__ import annotations

from pathlib import Path

from pydantic import ValidationError

from krepis import host_cli
from krepis.safe_errors import invalid_fields

from .context import config_document, read_manifest, with_defaults
from .deployment import Deployment, agent_config_refusals, agent_path, release_defaults
from .render import render
from .settings import AgensConfig, AgentManifest


def check_agents(config: Path, deployment: Deployment) -> str | None:
    """The first agent folder whose merged manifest or Agens config is malformed, or None."""
    try:
        config = config.resolve()
        defaults = release_defaults(config, deployment)
    except ValueError as error:
        return str(error)  # shared_defaults reports fixed text and exception types only.
    except (OSError, RuntimeError) as error:
        return f"could not resolve release config ({type(error).__name__})"
    for name in sorted(deployment.live):
        try:
            manifest = read_manifest(agent_path(config, deployment, deployment.layout.manifest(name)).read_bytes(),
                                     name, deployment.layout, defaults)
        except OSError as error:
            return f"{name}: its agent.yaml could not be read ({type(error).__name__})"
        except ValueError as error:
            return f"{name}: agent.yaml: {error}"
        try:
            checked = AgentManifest.model_validate(manifest)
        except ValidationError as error:
            return f"{name}: agent.yaml: {invalid_fields(error, AgentManifest)}"
        try:
            own_path = agent_path(config, deployment, checked.slot.config)
        except ValueError as error:
            return f"{name}: agent.yaml: slot.config: {error}"
        try:
            own = config_document(own_path.read_bytes())
            if defaults is not None:
                own = with_defaults(defaults.config, own, name)
        except OSError as error:
            return f"{name}: its agent config could not be read ({type(error).__name__})"
        except ValueError as error:
            return f"{name}: its agent config: {error}"
        try:
            AgensConfig.model_validate(own)
        except ValidationError as error:
            return f"{name}: its agent config: {invalid_fields(error, AgensConfig)}"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = host_cli.arguments("krepis.agent_slot", __doc__, commands=("check-agents",))
    args = parser.parse_args(argv)
    deployment = host_cli.deployment(parser, args, Deployment, render)
    if deployment is not None and args.command == "config" and (refusals := agent_config_refusals(args.config,
                                                                                                    deployment)):
        parser.refuse("; ".join(refusals))
    if deployment is not None and args.command == "check-agents" and (refusal := check_agents(args.config,
                                                                                              deployment)):
        parser.refuse(refusal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
