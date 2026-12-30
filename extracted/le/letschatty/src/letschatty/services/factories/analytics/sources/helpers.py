from typing import Type
from .....models.utils.types.source_types import SourceType
from .....models.analytics.sources import OtherSource, PureAd, WhatsAppDefaultSource, TopicDefaultSource, UTMSource, Source, PureAdUtmSource, GoogleAdUtmSource, TemplateSource, ContactImportSource, CoexistenceEchoSource, MetaPostSource, MetaAdInferredSource, InstagramOrganicSource, InstagramBusinessEchoSource, InstagramCommentSource, InstagramStorySource

_SOURCE_CLASSES = {
    SourceType.OTHER_SOURCE: OtherSource,
    SourceType.PURE_AD: PureAd,
    SourceType.WHATSAPP_DEFAULT_SOURCE: WhatsAppDefaultSource,
    SourceType.TOPIC_DEFAULT_SOURCE: TopicDefaultSource,
    SourceType.UTM_SOURCE: UTMSource,
    SourceType.PURE_AD_UTM_SOURCE: PureAdUtmSource,
    SourceType.GOOGLE_AD_UTM_SOURCE: GoogleAdUtmSource,
    SourceType.TEMPLATE_SOURCE: TemplateSource,
    SourceType.CONTACT_IMPORT: ContactImportSource,
    SourceType.COEXISTENCE_ECHO: CoexistenceEchoSource,
    SourceType.META_POST: MetaPostSource,
    SourceType.META_AD_INFERRED: MetaAdInferredSource,
    SourceType.INSTAGRAM_ORGANIC: InstagramOrganicSource,
    SourceType.INSTAGRAM_BUSINESS_ECHO: InstagramBusinessEchoSource,
    SourceType.INSTAGRAM_COMMENT_SOURCE: InstagramCommentSource,
    SourceType.INSTAGRAM_STORY_SOURCE: InstagramStorySource,
}


class SourceFactoryHelpers:
    @staticmethod
    def source_type_to_class(source_type: SourceType) -> Type[Source]:
        return _SOURCE_CLASSES[source_type]

    @staticmethod
    def is_unknown_type(source_type: object) -> bool:
        """A type this version has no class for: what a newer one stored. A missing type is not one."""
        return isinstance(source_type, str) and source_type not in _SOURCE_CLASSES
