"""``rasa tools`` CLI command family.

Subcommands:
- ``rasa tools init`` — interactive setup wizard
- ``rasa tools init skills`` — deprecated alias of ``rasa tools skills install``
- ``rasa tools init docs`` — fetch offline documentation
- ``rasa tools skills install`` — install agent skills for a Rasa orchestrator
- ``rasa tools skills list`` — list available agent skills per orchestrator
- ``rasa tools run`` — start the MCP server
- ``rasa tools status`` — show current configuration and readiness
"""

from rasa.cli.tools.parsers import add_subparser

__all__ = ["add_subparser"]
