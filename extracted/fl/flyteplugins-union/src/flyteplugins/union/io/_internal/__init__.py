"""Internal implementation details for the Volume type.

Nothing in this package is part of the public API. The mount stack
(JuiceFS client, metadata stores, subprocess plumbing, the FUSE mount
lifecycle) lives here so the public ``flyteplugins.union.io`` surface and the
``Volume`` class modules never expose it. Import paths under ``_internal`` may
change without notice — depend only on ``flyteplugins.union.io``.
"""
