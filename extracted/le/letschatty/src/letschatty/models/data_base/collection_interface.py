from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Collection, Dict, List, Generic, TypeVar, Type, Optional, Any
from bson.objectid import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection, AsyncIOMotorDatabase

from letschatty.models.chat.chat import Chat
from ...models.base_models.chatty_asset_model import ChattyAssetModel, CompanyAssetModel, ChattyAssetPreview
from ...models.utils.types import StrObjectId
from ...models.utils.types.serializer_type import SerializerType
from ...models.utils.types.deletion_type import DeletionType
from datetime import datetime
from zoneinfo import ZoneInfo
from ...models.utils.custom_exceptions.custom_exceptions import NotFoundError
import logging

logger = logging.getLogger("CollectionInterface")

if TYPE_CHECKING:
    from .mongo_connection import MongoConnection

T = TypeVar('T', bound=ChattyAssetModel | CompanyAssetModel)
P = TypeVar('P', bound=ChattyAssetPreview)

class ChattyAssetCollectionInterface(Generic[T, P], ABC):
    def __init__(self, database: str, collection: str, connection: MongoConnection, type: Type[T], preview_type: Optional[Type[P]] = None):
        logger.info(f"Initializing collection {collection} in database {database}")
        self.db: AsyncIOMotorDatabase = connection.client[database]
        self.collection: AsyncIOMotorCollection = connection.client[database][collection]
        self.type = type
        self.preview_type = preview_type

    @abstractmethod
    def create_instance(self, data: dict) -> T:
        pass

    def create_instances(self, docs: List[Dict[str, Any]]) -> List[T]:
        """The instances of a list read. A polymorphic collection overrides it to tolerate what it cannot build."""
        return [self.create_instance(doc) for doc in docs]

    async def insert(self, asset: T) -> StrObjectId:
        if not isinstance(asset, self.type):
            raise ValueError(f"Asset must be of type {self.type.__name__}")
        document = asset.model_dump_json(serializer=SerializerType.DATABASE)
        logger.debug(f"Inserting document: {document}")
        result = await self.collection.insert_one(document)
        if not result.inserted_id:
            raise Exception("Failed to insert document")
        logger.debug(f"Inserted document with id {result.inserted_id}")
        return result.inserted_id

    async def update(self, asset: T) -> StrObjectId:
        logger.debug(f"Updating document with id {asset.id}")
        if not isinstance(asset, self.type):
            raise ValueError(f"Asset must be of type {self.type.__name__}")
        asset.update_now()
        document = asset.model_dump_json(serializer=SerializerType.DATABASE)
        document.pop('_id', None)
        result = await self.collection.update_one({"_id": ObjectId(asset.id)}, {"$set": document})
        if result.matched_count == 0:
            raise NotFoundError(f"No document found with id {asset.id}")
        if result.modified_count == 0:
            logger.debug(f"No changes were made to the document with id {asset.id} probably because the values were the same")
        return asset.id

    async def update_fields(self, asset: T, fields: Collection[str]) -> StrObjectId:
        """$set ONLY `fields` (model field names) of `asset` + `updated_at`. Every other stored field,
        including a field that a stale in-memory copy has wrong, is left as it is.

        The field names are looked up on the ASSET's class, not on `self.type`: a polymorphic collection
        (ai_components, sources) declares the base class, and a field that only the subclass has
        (`content` of a context, `instructions_and_goals` of a follow-up strategy, `trigger` of a source)
        would otherwise be dropped from the `$set` while the response still shows it changed."""
        logger.debug(f"Updating fields {sorted(fields)} of document with id {asset.id}")
        if not isinstance(asset, self.type):
            raise ValueError(f"Asset must be of type {self.type.__name__}")
        asset.update_now()
        model_fields = type(asset).model_fields
        keys = {model_fields[name].alias or name for name in fields if name in model_fields}
        keys.add("updated_at")
        document = asset.model_dump_json(serializer=SerializerType.DATABASE)
        document = {key: value for key, value in document.items() if key in keys and key != "_id"}
        result = await self.collection.update_one({"_id": ObjectId(asset.id)}, {"$set": document})
        if result.matched_count == 0:
            raise NotFoundError(f"No document found with id {asset.id}")
        return asset.id

    async def get_by_id(self, doc_id: str) -> T:
        logger.debug(f"Getting document with id {doc_id} from collection {self.collection.name} and db {self.db.name}")
        doc = await self.collection.find_one({"_id": ObjectId(doc_id)})
        if doc:
            return self.create_instance(doc)
        else:
            raise NotFoundError(f"No document found with id {doc_id} in db collection {self.collection.name} and db {self.db.name}")

    async def get_docs(self, company_id: Optional[StrObjectId], query={}, limit=0) -> List[T]:
        logger.debug(f"Getting documents from collection {self.collection.name} with company_id {company_id} and query {query}")
        if company_id:
            query = query.copy()
            query["company_id"] = company_id
        cursor = self.collection.find(filter=query)
        if limit:
            cursor = cursor.limit(limit)
        docs = await cursor.to_list(None)
        logger.debug(f"Found {len(docs)} documents in collection {self.collection.name}")
        return self.create_instances(docs)

    async def get_preview_docs(self, projection={}, all=True, company_id: Optional[StrObjectId] = None) -> List[P]:
        if not self.preview_type:
            raise ValueError(f"{self.__class__.__name__} has no preview class")
        logger.debug(f"Getting preview documents from collection {self.collection.name}")
        query: Dict[str, Any] = {}
        if not all:
            query["deleted_at"] = None
        if company_id:
            query["company_id"] = company_id
        docs = await self.collection.find(filter=query, projection=projection).sort("created_at", -1).to_list(None)
        logger.debug(f"Found {len(docs)} preview documents in collection {self.collection.name}")
        previews: List[P] = []
        skipped = 0
        for doc in docs:
            try:
                previews.append(self.preview_type.from_dict(doc))
            except Exception as e:
                skipped += 1
                logger.warning(
                    f"Skipping malformed {self.preview_type.__name__} "
                    f"_id={doc.get('_id')} in {self.collection.name}: {e}"
                )
        if skipped:
            logger.error(
                f"{self.collection.name}: skipped {skipped}/{len(docs)} malformed preview docs"
            )
        return previews

    async def get_projection_by_query(self, query={}, projection={}) -> List[Dict[str, Any]]:
        docs = await self.collection.find(query, projection=projection).to_list(None)
        return docs

    async def get_by_query(self, query={}) -> List[T]:
        docs = await self.collection.find(query).to_list(None)
        return self.create_instances(docs)

    async def partial_update(self, doc_id: str, fields: dict) -> str:
        """$set only the given fields + updated_at. All other fields are untouched."""
        fields = {**fields, "updated_at": datetime.now(ZoneInfo("UTC"))}
        result = await self.collection.update_one(
            {"_id": ObjectId(doc_id)},
            {"$set": fields}
        )
        if result.matched_count == 0:
            raise NotFoundError(f"No document found with id {doc_id}")
        return doc_id

    async def delete(self, doc_id: str, deletion_type: DeletionType = DeletionType.LOGICAL) -> StrObjectId:
        logger.debug(f"Deleting document with id {doc_id} - deletion type: {deletion_type}")
        if deletion_type == DeletionType.LOGICAL:
            result = await self.collection.update_one(
                {"_id": ObjectId(doc_id)},
                {"$set": {"deleted_at": datetime.now(ZoneInfo("UTC")), "updated_at": datetime.now(ZoneInfo("UTC"))}}
            )
            if result.modified_count == 0:
                raise NotFoundError(f"No document found with id {doc_id}")
            return doc_id
        elif deletion_type == DeletionType.PHYSICAL:
            result = await self.collection.delete_one({"_id": ObjectId(doc_id)})
            if result.deleted_count == 0:
                raise NotFoundError(f"No document found with id {doc_id}")
            return doc_id
        else:
            raise ValueError(f"Invalid deletion type: {deletion_type}")
