"""The top-level ``flyte undelete`` group.

``undelete`` is not one of the verb groups the flyte CLI ships, and the plugin
loader will not auto-create a missing verb group (it warns + skips), so the group
itself is registered as a top-level command — same as ``explore``. Each noun's
command lives next to the rest of that noun's commands and is attached here.
"""

import rich_click as click

from flyteplugins.union.cli.cluster import undelete_cluster
from flyteplugins.union.cli.cluster_pool import undelete_cluster_pool
from flyteplugins.union.cli.queue import undelete_queue


@click.group("undelete")
def undelete() -> None:
    """Restore soft-deleted objects."""


undelete.add_command(undelete_queue)
undelete.add_command(undelete_cluster)
undelete.add_command(undelete_cluster_pool)
