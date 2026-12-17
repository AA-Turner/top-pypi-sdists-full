# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
from contrast.agent.assess.rules.response.base_response_rule import BaseResponseRule


class BaseBodyOnlyRule(BaseResponseRule):
    inspects_body = True

    @property
    def name(self):
        raise NotImplementedError

    def is_body_violated(self, form_tags):
        raise NotImplementedError

    def is_violated(self, _, form_tags, meta_tags):
        body_violated, body_properties = self.is_body_violated(form_tags)
        return body_violated, body_properties

    def build_properties(self, tag):
        """
        Report the tag with up to 50 chars of html before and after it, as captured
        while the response body was parsed.
        """
        snippet = tag.snippet
        return dict(
            html=snippet.html,
            start=str(snippet.start),
            end=str(snippet.end),
        )
