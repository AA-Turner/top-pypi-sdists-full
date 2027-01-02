"""What probe-node called things before 0.1.35, when a machine was a "node" (#8421 renamed it). Installed reporters keep
saying these, so the server reads and answers in them at `FORMER_REPORTER_ADDRESS`. The one record is today's, and these are
its names then. The two prefixes live longer than that address: an updated machine keeps the credential and token it holds."""

from __future__ import annotations

#: Where those reporters enroll and report. Today's is `/v1/machines`.
FORMER_REPORTER_ADDRESS = "/v1/nodes"

#: Today's field -> what it was called. Every other field of an enrollment, a report and their answers kept its name.
FORMER_FIELD_NAMES = {
    "machine_credential": "node_credential",
    "machine_id": "node_id",
    "machine_key": "node_key",
    "machine_key_source": "node_key_source",
    "machine_state": "node_state",
}

#: A reporter of then refuses a renewed enrollment token that starts any other way, so the address renews with this one.
FORMER_ENROLLMENT_TOKEN_PREFIX = "probe_nodeenroll_"
FORMER_MACHINE_CREDENTIAL_PREFIX = "probe_node_"

#: The header that shows the credential a machine already holds.
FORMER_MACHINE_CREDENTIAL_HEADER = "X-Probe-Node-Credential"
