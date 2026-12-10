from datetime import datetime

from typing import List, Tuple, Union, Dict, Type, Optional, Any, Literal, Union, Set, Mapping

from motor.motor_asyncio import AsyncIOMotorClientSession
from typing_extensions import Self, TypeAlias, Unpack

import logging

import arrow
import pymongo
from beanie import Document
from fastapi import FastAPI
from pydantic import Field, BaseModel

from .operate import Operate
from ..const import DEF_PAGE_SIZE, DEF_PAGE_NO, DEF_LIST_SIZE
from ..exception.internal_exception import NoChangeException, PageSizeTooLargeException, TooManyResultsException, \
    ParamValidationException
from ..common_enum.order_type import OrderTypeEnum
from ..utils import get_current_utc, config_limit

IncEx: TypeAlias = Union[Set[int], Set[str], Mapping[int, Union['IncEx', bool]], Mapping[str, Union['IncEx', bool]]]

_logger = logging.getLogger(__name__)


class InternalBaseDocument(Document):
    create_time: datetime = Field(default_factory=get_current_utc)
    update_time: Optional[datetime] = None

    @classmethod
    def _build_sort(cls, sort: List[Tuple] = None) -> list:
        """排序條件轉成 pymongo 的格式，最後一律加 _id 讓順序固定；方向寫錯的欄位略過並記 warning。"""
        final_sort = []
        for field, order in sort or []:
            if order == OrderTypeEnum.ASC:
                final_sort.append((field, pymongo.ASCENDING))
            elif order == OrderTypeEnum.DESC:
                final_sort.append((field, pymongo.DESCENDING))
            else:
                _logger.warning(f"order_type_invalid model={cls.__name__} field={field} order={order}")
        final_sort.append((cls.id, pymongo.ASCENDING))
        return final_sort

    @classmethod
    async def get_pagination_list(cls, app: FastAPI, query: list = None, sort: List[Tuple] = None,
                                  page_size: int = DEF_PAGE_SIZE, page_no: int = DEF_PAGE_NO,
                                  ignore_cache: bool = False, fetch_links: bool = False,
                                  session: Optional[AsyncIOMotorClientSession] = None):
        max_page_size = config_limit(app, "MAX_PAGE_SIZE", 1000)
        if page_size > max_page_size:
            raise PageSizeTooLargeException(max_page_size)

        if not query:
            final_query = []
        else:
            final_query = query

        final_sort = cls._build_sort(sort)

        if session:
            total_num = await cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links,
                                       session=session).sort(*final_sort).count()
        else:
            total_num = await cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links).sort(
                *final_sort).count()

        total_pages = (total_num + page_size - 1) // page_size

        if total_pages == 0:
            page_no = 1
            page_data = []
        else:
            page_no = max(1, min(page_no, total_pages))

            if session:
                page_data = await cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links,
                                           session=session).sort(*final_sort).limit(page_size).skip(
                    (page_no - 1) * page_size).to_list()
            else:
                page_data = await cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links).sort(
                    *final_sort).limit(page_size).skip((page_no - 1) * page_size).to_list()

        return page_no, page_size, total_num, page_data

    async def update_wrap(self, schema: Union[Dict, BaseModel], session: Optional[AsyncIOMotorClientSession] = None) -> \
            Tuple[Operate, 'InternalBaseDocument', 'InternalBaseDocument']:

        if not issubclass(type(schema), dict) and not issubclass(type(schema), BaseModel):
            raise TypeError("Schema must be a subclass of BaseModel or dict")

        original_model = self.model_copy(deep=True)
        delta_dict = schema
        if issubclass(type(schema), BaseModel):
            delta_dict = schema.model_dump(exclude_unset=True, mode="json")

        for key, value in delta_dict.items():
            if hasattr(self, key):
                setattr(self, key, value)

        operate = await Operate.generate_operate(original_model.model_dump(mode="json"), self.model_dump(mode="json"))
        if not operate.add and not operate.remove and not operate.change:
            raise NoChangeException()

        self.update_time = arrow.utcnow().datetime

        if session:
            await self.save(session=session)
        else:
            await self.save()

        return operate, original_model, self

    @classmethod
    async def get_list(cls, app: FastAPI, query: list = None, sort: List[Tuple] = None, ignore_cache: bool = False,
                       fetch_links: bool = False, session: Optional[AsyncIOMotorClientSession] = None,
                       unlimited: bool = False, page_size: Optional[int] = None):
        final_query = query or []
        final_sort = cls._build_sort(sort)

        if session:
            cursor = cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links,
                              session=session).sort(*final_sort)
        else:
            cursor = cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links).sort(*final_sort)

        if unlimited:  # 批次、匯出真的要全部時才用；資料量大時改用 get_cursor
            return await cursor.to_list()

        max_list_size = config_limit(app, "MAX_LIST_SIZE", 500)
        if page_size is None:  # 沒帶就用預設值，但不超過系統上限（SSM 可能調低）
            page_size = min(DEF_LIST_SIZE, max_list_size)
        elif page_size < 1:
            raise ParamValidationException(message="page_size must be greater than 0")
        elif page_size > max_list_size:
            raise PageSizeTooLargeException(max_list_size)

        return await cursor.limit(page_size).to_list()

    def model_dump(
            self,
            *,
            mode: Literal['json', 'python'] | str = 'json',
            include: IncEx | None = None,
            exclude: IncEx | None = None,
            context: Any | None = None,
            by_alias: bool = False,
            exclude_unset: bool = False,
            exclude_defaults: bool = False,
            exclude_none: bool = False,
            round_trip: bool = False,
            warnings: bool | Literal['none', 'warn', 'error'] = True,
            serialize_as_any: bool = False,
    ) -> dict[str, Any]:
        return super().model_dump(mode=mode, include=include, exclude=exclude, context=context, by_alias=by_alias,
                                  exclude_unset=exclude_unset, exclude_defaults=exclude_defaults,
                                  exclude_none=exclude_none, round_trip=round_trip, warnings=warnings,
                                  serialize_as_any=serialize_as_any)

    @classmethod
    def get_cursor(cls, query: list = None, sort: List[Tuple] = None, ignore_cache: bool = False,
                   fetch_links: bool = False, batch_size: int = 500,
                   session: Optional[AsyncIOMotorClientSession] = None):
        final_query = query if query else []

        final_sort = cls._build_sort(sort)

        if session:
            return cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links,
                            batch_size=batch_size, session=session).sort(*final_sort)
        else:
            return cls.find(*final_query, ignore_cache=ignore_cache, fetch_links=fetch_links,
                            batch_size=batch_size).sort(*final_sort)
