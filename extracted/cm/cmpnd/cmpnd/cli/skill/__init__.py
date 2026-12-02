"""Install the Cmpnd skill that ships in this package for the coding agents on a machine.

The skill text lives in ``cmpnd/skill_bundle/`` and has this package's version.
``cmpnd skill install`` copies it into ``.agents/skills/cmpnd`` and links it from
each agent that does not read that folder. Every module here uses the standard
library only, so ``cmpnd --version`` can read an install record without slow
imports.
"""
