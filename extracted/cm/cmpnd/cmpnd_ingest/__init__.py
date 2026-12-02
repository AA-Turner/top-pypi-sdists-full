"""The cmpnd ingest transport.

`exporter_http` is the transport, `retry` is the client half of the platform's
retryable-error contract, `trace_records` holds a trace's immutable records,
`bodies` turns each record into its wire body, and `protocols` states what a sink
takes and what the transport reads of a run. Deliberately empty of imports: `cmpnd.exporter` reaches
`exporter_http` only when it builds a real exporter, and a front door that
imported httpx here would undo that.
"""
