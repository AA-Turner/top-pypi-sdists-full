"""Cluster pool values shared by ``remote.ClusterPool`` and the ``flyte create cluster-pool`` command.

Nothing here imports ``flyteplugins.union.remote``.
"""

from __future__ import annotations

from flyteplugins.union.internal.common.cluster_pb2 import SecretStore

SECRET_STORE_PREFIX = "SECRET_STORE_TYPE_"

# Valid secret store type short names (UNSPECIFIED excluded — it is not a valid choice).
SECRET_STORE_TYPES = [
    SecretStore.SecretStoreType.Name(v).removeprefix(SECRET_STORE_PREFIX)
    for v in sorted(SecretStore.SecretStoreType.values())
    if v != SecretStore.SecretStoreType.SECRET_STORE_TYPE_UNSPECIFIED
]
