# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import urlsplit
from urllib.request import url2pathname

import contrast_fireball

from contrast.agent.protect.rule.base_rule import BaseRule

if TYPE_CHECKING:
    from contrast.agent.agent_lib.input_tracing import InputAnalysisResult
    from contrast.agent.policy.patch_location_policy import PatchLocationPolicy


def _file_url_path(value: str) -> str | None:
    """
    The local path named by a file: URL, or None if the value is not one.
    """
    if value[:5].lower() != "file:":
        return None
    return url2pathname(urlsplit(value).path) or None


class PathTraversal(BaseRule):
    RULE_NAME = "path-traversal"
    FIREBALL_RULE = contrast_fireball.PathTraversal

    def find_sink_attack(
        self,
        candidate_string: str,
        **kwargs,
    ) -> list[contrast_fireball.ProtectEventSample]:
        if not candidate_string:
            return []

        attack_samples = []
        for result in self.worth_watching_results():
            value = result.input.value
            if value in candidate_string or (
                (path := _file_url_path(value)) and path in candidate_string
            ):
                attack_samples.append(
                    self.build_sample(
                        result, candidate_string, self.outcome_from_mode, **kwargs
                    )
                )
        return attack_samples

    def build_sample(
        self,
        evaluation: InputAnalysisResult | None,
        candidate_string: str | None,
        outcome: contrast_fireball.ProtectEventOutcome,
        **kwargs,
    ) -> contrast_fireball.ProtectEventSample:
        assert evaluation is not None

        sample = self.build_base_sample(
            evaluation,
            outcome=outcome,
            rule=self.FIREBALL_RULE(
                details=contrast_fireball.PathTraversalDetails(
                    path=path,
                )
                if (path := candidate_string)
                else None
            ),
        )
        return sample

    def infilter_kwargs(self, user_input: str, patch_policy: PatchLocationPolicy):
        return dict(method=patch_policy.method_name)
