from __future__ import annotations
from typing import Dict, Iterable, List, Optional, Type, TYPE_CHECKING
import logging

from letschatty.models.company.empresa import EmpresaModel

from .....models.analytics.sources import GoogleAdUtmSource, PureAdUtmSource, SourceBase, WhatsAppDefaultSource, TopicDefaultSource, PureAd, Source, TemplateSource, OtherSource, ContactImportSource, CoexistenceEchoSource, MetaPostSource, MetaAdInferredSource, InstagramOrganicSource, InstagramBusinessEchoSource
from .....models.analytics.sources.topic_default_source import TOPIC_DEFAULT_SOURCE_DESCRIPTION
from .....models.company.assets.ai_agents_v2.chatty_ai_agent_config_for_automation import ChattyAIConfigForAutomation
from .....models.company.assets.ai_agents_v2.chatty_ai_agent_config_for_automation import ChattyAIMode
from .....models.utils.types.identifier import StrObjectId
from .....models.utils.types.source_types import SourceType, SourceCheckerType
from .helpers import SourceFactoryHelpers
from datetime import datetime
from zoneinfo import ZoneInfo
import traceback

from bson import ObjectId

if TYPE_CHECKING:
    from .....models.messages import ChattyMessage
    from .....models.analytics.smart_messages.topic import Topic
    from .....models.analytics.sources.utm_source import UTMSource
    from .....models.analytics.sources.utms.utm_query_params import QueryUTMParams

    from .....models.execution.execution import ExecutionContext
logger = logging.getLogger(__name__)

class SourceFactory:

    @staticmethod
    def instantiate_source(source_data: dict) -> Source:
        """Instantiate a source from a dictionary.
        1) from mongo
        2) from a request (if its new, it creates the id for posterior mongo insertion)
        """
        source_type = source_data.get("type")
        try:
            source_class : Source = SourceFactoryHelpers.source_type_to_class(source_type) #type: ignore
            return source_class(**source_data) #type: ignore
        except Exception as e:
            logger.error(f"Error creating source of type {source_type}: {str(e)} {source_data}")
            logger.error(traceback.format_exc())
            raise e

    @staticmethod
    def instantiate_sources(documents: Iterable[dict]) -> List[Source]:
        """The sources of a list read from the database. One of a type this version does not know (stored by a
        newer one) is skipped with a WARNING instead of breaking the list; any other unreadable source raises.
        Never for a create or update request: that is `instantiate_source`, which rejects an unknown type."""
        sources: List[Source] = []
        for document in documents:
            if SourceFactoryHelpers.is_unknown_type(document.get("type")):
                logger.warning("[UNKNOWN_SOURCE_TYPE] source skipped id=%s type=%r",
                               document.get("_id"), document.get("type"))
                continue
            sources.append(SourceFactory.instantiate_source(document))
        return sources

    @staticmethod
    def create_whatsapp_default_source(company_id: str, account_id: Optional[str]) -> WhatsAppDefaultSource:
        return WhatsAppDefaultSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            )

    @staticmethod
    def create_contact_import_source(company_id: str, account_id: Optional[str]) -> ContactImportSource:
        return ContactImportSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            )

    @staticmethod
    def create_meta_ad_inferred_source(company_id: str, account_id: Optional[str]) -> MetaAdInferredSource:
        return MetaAdInferredSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            )

    @staticmethod
    def create_instagram_organic_source(company_id: str, account_id: str) -> InstagramOrganicSource:
        """The organic source of an Instagram account: always that account's (one per account)."""
        return InstagramOrganicSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            )

    @staticmethod
    def create_instagram_business_echo_source(company_id: str, account_id: str) -> InstagramBusinessEchoSource:
        """The source of a chat the business started from the Instagram app (one per account)."""
        return InstagramBusinessEchoSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            )

    @staticmethod
    def create_coexistence_echo_source(company_id: str, account_id: Optional[str]) -> CoexistenceEchoSource:
        return CoexistenceEchoSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            )

    @staticmethod
    def create_topic_default_source(topic: Topic, company_id: str, account_id: Optional[str], whatsapp_default_source: WhatsAppDefaultSource) -> TopicDefaultSource:
        return TopicDefaultSource(
            topic_id=topic.id,
            name = f"Orgánico {{smart_message_topic_name}}",
            _id = topic.default_source_id,
            description= TOPIC_DEFAULT_SOURCE_DESCRIPTION,
            created_at=topic.created_at,
            updated_at=topic.updated_at,
            company_id=company_id,
            account_id=account_id,
            flow=whatsapp_default_source.flow,
            tags=whatsapp_default_source.tags,
            products=whatsapp_default_source.products,
            chatty_ai_agent_config=whatsapp_default_source.chatty_ai_agent_config,
            target_funnel_id=whatsapp_default_source.target_funnel_id,
            target_stage_id=whatsapp_default_source.target_stage_id
            )

    @staticmethod
    def create_new_pure_ad_not_loaded(message: ChattyMessage, company_id: str, account_id: Optional[str], whatsapp_default_source: WhatsAppDefaultSource) -> PureAd:
        body = message.referral.body
        headline = message.referral.headline
        source_url = message.referral.source_url
        ad_id = message.referral.source_id
        name_for_ad = f"Nuevo Anuncio de Meta {ad_id} {headline}"
        description = f"Se creó el anuncio ya que no estaba cargado como fuente de origen. \n Info: {source_url} - {body}"

        source_data = {
            "name": name_for_ad,
            "type": SourceType.PURE_AD,
            "ad_id": ad_id,
            "flow": whatsapp_default_source.flow,
            "tags": whatsapp_default_source.tags,
            "products": whatsapp_default_source.products,
            "chatty_ai_agent_config": whatsapp_default_source.chatty_ai_agent_config,
            "target_funnel_id": whatsapp_default_source.target_funnel_id,
            "target_stage_id": whatsapp_default_source.target_stage_id,
            "description": description,
            "trackeable": True,
            "meta_ad_url": message.referral.source_url,
            "meta_source_type": message.referral.source_type,
            "meta_body": message.referral.body,
            "meta_headline": message.referral.headline,
            "meta_media_type": message.referral.media_type,
            "meta_thumbnail_url": message.referral.thumbnail_url,
            "meta_image_url": message.referral.image_url,
            "meta_video_url": message.referral.video_url,
            "company_id": company_id,
            "account_id": account_id,
            }

        return SourceFactory.instantiate_source(source_data) #type: ignore

    @staticmethod
    def create_new_impure_ad(message: ChattyMessage, company_id: str, account_id: Optional[str], whatsapp_default_source: WhatsAppDefaultSource) -> PureAd:
        source_data = {
            "name": f"Anuncio Meta Impuro - {message.referral.source_url}",
            "type": SourceType.PURE_AD,
            "ad_id": "provisional_ad_id" + str(ObjectId()),
            "description": f"El anuncio es impuro porque sólo contiene la url del anuncio (falta el ad_id): {message.referral.source_url}",
            "trackeable": True,
            "meta_ad_url":message.referral.source_url.strip(),
            "flow": whatsapp_default_source.flow,
            "tags": whatsapp_default_source.tags,
            "products": whatsapp_default_source.products,
            "chatty_ai_agent_config": whatsapp_default_source.chatty_ai_agent_config,
            "target_funnel_id": whatsapp_default_source.target_funnel_id,
            "target_stage_id": whatsapp_default_source.target_stage_id,
            "company_id": company_id,
            "account_id": account_id,
        }
        return SourceFactory.instantiate_source(source_data) #type: ignore

    @staticmethod
    def create_new_meta_post(message: ChattyMessage, company_id: str, account_id: Optional[str], whatsapp_default_source: WhatsAppDefaultSource) -> MetaPostSource:
        """Organic Facebook/Instagram POST (referral.source_type == "post"), not a paid ad.

        Mirrors create_new_pure_ad_not_loaded but keys on post_id and uses the correct
        meta_referral_type field name (PureAd's factory wrote a non-existent
        meta_source_type that got dropped — see MetaPostSource docstring). Inherits the
        company's WhatsApp-default automation, exactly like the ad path.
        """
        headline = message.referral.headline
        source_url = message.referral.source_url
        body = message.referral.body
        post_id = message.referral.source_id
        name_for_post = f"Posteo de Meta {post_id} {headline}"
        description = f"Se creó el posteo de Click to WhatsApp ya que no estaba cargado como fuente de origen. \n Info: {source_url} - {body}"

        source_data = {
            "name": name_for_post,
            "type": SourceType.META_POST,
            "post_id": post_id,
            "flow": whatsapp_default_source.flow,
            "tags": whatsapp_default_source.tags,
            "products": whatsapp_default_source.products,
            "chatty_ai_agent_config": whatsapp_default_source.chatty_ai_agent_config,
            "target_funnel_id": whatsapp_default_source.target_funnel_id,
            "target_stage_id": whatsapp_default_source.target_stage_id,
            "description": description,
            "trackeable": True,
            "post_permalink": message.referral.source_url,
            "meta_referral_type": message.referral.source_type,
            "body": message.referral.body,
            "headline": message.referral.headline,
            "media_type": message.referral.media_type,
            "thumbnail_url": message.referral.thumbnail_url,
            "image_url": message.referral.image_url,
            "video_url": message.referral.video_url,
            "company_id": company_id,
            "account_id": account_id,
            }

        return SourceFactory.instantiate_source(source_data) #type: ignore

    @staticmethod
    def create_source_from_template(template_name: str, company_id: str, account_id: Optional[str]) -> TemplateSource:
        return TemplateSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            name=f"Template '{template_name}'",
            description=f"Template '{template_name}'",
            trackeable=True,
            template_name=template_name
            )

    @staticmethod
    def create_literal_source_for_ai_agent_test(company_id: StrObjectId, account_id: Optional[str], ai_agent_name: str, chatty_ai_agent_id: StrObjectId, trigger: str) -> OtherSource:
        return OtherSource(
            company_id=company_id,
            account_id=account_id,
            created_at=datetime.now(ZoneInfo("UTC")),
            updated_at=datetime.now(ZoneInfo("UTC")),
            name=f"Chatty AI Test {ai_agent_name}",
            description=f"This is a default source for the Chatty AI Agent {ai_agent_name}",
            trackeable=False,
            trigger=trigger,
            source_checker=SourceCheckerType.LITERAL,
            chatty_ai_agent_config=ChattyAIConfigForAutomation(
                agent_id=chatty_ai_agent_id,
                mode=ChattyAIMode.AUTONOMOUS,
                only_for_new_chats=False
            ),
        )

    @staticmethod
    def create_utm_source(query_params: QueryUTMParams, empresa_model: EmpresaModel, account_id: Optional[str], whatsapp_default_source: WhatsAppDefaultSource) -> SourceBase:
        """Create a UTM source from a query params object."""
        if query_params.utm_campaign:
            category = query_params.utm_source if query_params.utm_source else None
            name = f"Web | {query_params.utm_campaign} (UTM campaign)"
        elif query_params.utm_source:
            category = query_params.utm_source
            name = f"Web | {query_params.base_url} (url)"
        else:
            category = "Web orgánico"
            name = f"Web | {query_params.base_url} (url)"
        new_source = {
            "name": name,
            "description": f"Usuario vino desde {query_params.base_url}",
            "type": SourceType.UTM_SOURCE,
            "category": category,
            "flow": whatsapp_default_source.flow,
            "products": whatsapp_default_source.products,
            "tags": whatsapp_default_source.tags,
            "company_id": empresa_model.id,
            "account_id": account_id,
            "chatty_ai_agent_config": whatsapp_default_source.chatty_ai_agent_config,
            "target_funnel_id": whatsapp_default_source.target_funnel_id,
            "target_stage_id": whatsapp_default_source.target_stage_id,
            "utm_campaign": query_params.utm_campaign,
            "url": query_params.base_url
        }

        source_to_insert = SourceFactory.instantiate_source(source_data=new_source)
        return source_to_insert
