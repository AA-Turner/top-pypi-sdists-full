"""Stage normalized rollout evidence and publish or restore an immutable historical revision (twin: app/runs/samples/evidence)."""

from __future__ import annotations

from urllib.parse import quote

from probe.generated.api_paths import (
    RUN_SAMPLES_EVIDENCE_DOCUMENT,
    RUN_SAMPLES_EVIDENCE_HEAD,
    RUN_SAMPLES_EVIDENCE_OWNERS,
    RUN_SAMPLES_EVIDENCE_PUBLISH,
    RUN_SAMPLES_EVIDENCE_RESTORE,
)


def _quote(value):
    return quote(str(value), safe="")


class SampleEvidenceMixin:
    def sample_evidence_head(self, run_id):
        return self.transport.get(RUN_SAMPLES_EVIDENCE_HEAD.format(run_ref=_quote(run_id)))

    def sample_evidence_owners(self, run_id, sample_ids):
        return self.transport.post(
            RUN_SAMPLES_EVIDENCE_OWNERS.format(run_ref=_quote(run_id)),
            {"sample_ids": [str(key) for key in sample_ids]},
            idempotent=True,
        )

    def stage_sample_evidence(self, run_id, sample_id, *, write_epoch, sample_key, document):
        from probe.generated.samples.evidence import SampleEvidence
        from probe.sdk.keep_secrets import scrub_unless_kept

        value = (
            document.model_dump(mode="json", exclude_none=True)
            if hasattr(document, "model_dump")
            else document
        )
        clean = SampleEvidence.model_validate(scrub_unless_kept(value, "sample evidence", run=run_id))
        body = dict(
            write_epoch=write_epoch,
            sample_key=sample_key,
            document=clean.model_dump(mode="json", exclude_none=True),
        )
        return self.transport.post(
            RUN_SAMPLES_EVIDENCE_DOCUMENT.format(run_ref=_quote(run_id), sample_id=_quote(sample_id)),
            body,
            idempotent=True,
        )

    def publish_sample_evidence(self, run_id, *, expected_generation, members):
        items = [
            m.model_dump(mode="json", exclude_none=True) if hasattr(m, "model_dump") else m
            for m in members
        ]
        return self.transport.request(
            "POST",
            RUN_SAMPLES_EVIDENCE_PUBLISH.format(run_ref=_quote(run_id)),
            json_body=dict(expected_generation=expected_generation, members=items),
            idempotent=True,
            timeout=600,
        ).json()

    def restore_sample_evidence(self, run_id, *, expected_generation, revision):
        return self.transport.request(
            "POST",
            RUN_SAMPLES_EVIDENCE_RESTORE.format(run_ref=_quote(run_id)),
            json_body=dict(expected_generation=expected_generation, revision=revision),
            idempotent=True,
            timeout=600,
        ).json()

    def get_sample_evidence(self, run_id, sample_id, *, generation=None, watermark=None):
        query = {
            k: v for k, v in (("generation", generation), ("watermark", watermark)) if v is not None
        }
        return self.transport.get(
            RUN_SAMPLES_EVIDENCE_DOCUMENT.format(run_ref=_quote(run_id), sample_id=_quote(sample_id)),
            params=query or None,
        )
