"""Load rigs for trace ingestion: what the exporter drains, what serve absorbs.

Two rigs over one synthetic workload, because the client-side and server-side
ceilings are the same problem seen from opposite ends — server append latency is
the round-trip time the exporter's sender thread pays serially, and that drain
rate is what a producer overflows. See
`docs/plans/2026-08-20-trace-ingest-load-testing.md`.

Not tests, despite living here. The rigs are `drain` (the exporter behind a
latency-injecting transport, no server) and `ingest` (real streaming ingest
against a running serve, no exporter), driven through `python -m tests.load` or
the repo-root `just loadtest-drain` / `loadtest-ingest` recipes. What pytest
collects from this package is only the `test_*` modules, which check the rigs'
own instrument — a payload knob that does not deliver the bytes it claims makes
every number the rigs report wrong, so those properties are asserted rather than
eyeballed.

`rlm_shape` is shared by both rigs on purpose: two rigs measuring different
workloads could not be composed into one conclusion.

`rlm_size_report` answers a different question: what a real `dspy.RLM` trace
puts on the wire, by span type, and how many copies of each turn it carries.
It runs through the real callback rather than synthetic spans, because the
copies come from how the callback records DSPy's dispatch
(`just loadtest-size-report`).
"""
