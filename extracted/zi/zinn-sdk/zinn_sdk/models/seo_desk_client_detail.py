from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_detail_contact_method import SeoClientDetailContactMethod
from ..models.seo_client_detail_search_console import SeoClientDetailSearchConsole
from ..models.seo_client_summary_payment_method import SeoClientSummaryPaymentMethod
from ..models.seo_client_summary_state import SeoClientSummaryState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_client_detail_baseline import SeoClientDetailBaseline
    from ..models.seo_client_detail_keyword_types import SeoClientDetailKeywordTypes
    from ..models.seo_client_detail_messages_item import SeoClientDetailMessagesItem
    from ..models.seo_client_detail_tasks_item import SeoClientDetailTasksItem
    from ..models.seo_client_keyword import SeoClientKeyword
    from ..models.seo_client_period import SeoClientPeriod
    from ..models.seo_client_report_row import SeoClientReportRow
    from ..models.seo_client_work_row import SeoClientWorkRow
    from ..models.seo_desk_client_detail_latest_ranks_type_0 import SeoDeskClientDetailLatestRanksType0
    from ..models.seo_desk_price import SeoDeskPrice


T = TypeVar("T", bound="SeoDeskClientDetail")


@_attrs_define
class SeoDeskClientDetail:
    """
    Attributes:
        id (UUID):
        name (str):
        website (str):
        state (SeoClientSummaryState):
        fee_minor (int): Monthly fee in minor units.
        currency (str):
        start_date (datetime.date):
        keyword_count (int):
        keywords (list[SeoClientKeyword]):
        keyword_types (SeoClientDetailKeywordTypes):
        baseline (SeoClientDetailBaseline):
        periods (list[SeoClientPeriod]):
        reports (list[SeoClientReportRow]):
        tasks (list[SeoClientDetailTasksItem]):
        rank_check_price (SeoDeskPrice): What rank checks cost you, in micros of USD Zinn® credit, from the `rank_check`
            price row. `null` when no price is set (no report is started then). `included_with_plan` is true when your
            active hosting plan (hosting, agency or reseller/white-label, in good standing) includes the desk: a report's
            rank checks then cost 0 (`report_rank_checks_micros` is 0) and `rank_check_micros` shows the list price.
        latest_ranks (None | SeoDeskClientDetailLatestRanksType0): The positions frozen into the newest ready report,
            one row per keyword per search engine (Google, plus Bing or Naver when the client is tracked there). `null`
            until a report is ready. Read from the report, never a new (billed) check.
        country (str | Unset):
        payment_method (SeoClientSummaryPaymentMethod | Unset):
        client_org_id (None | Unset | UUID): The customer org linked to this client (client portal), or null.
        baseline_taken_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
        email (str | Unset):
        telegram_username (str | Unset):
        vat_number (str | Unset):
        vat_status (str | Unset):
        locale (str | Unset):
        keyword_allowance (int | None | Unset):
        wallet_network (str | Unset):
        paused_at (datetime.datetime | None | Unset):
        saved_as (str | Unset):
        main_language (str | Unset):
        site_age (str | Unset):
        earlier_seo (str | Unset):
        onsite_work (str | Unset):
        competitors (list[str] | Unset):
        main_goal (str | Unset):
        avoid (str | Unset):
        search_engines (list[str] | Unset):
        contact_method (SeoClientDetailContactMethod | Unset):
        search_console (SeoClientDetailSearchConsole | Unset):
        onboarding_completed_at (datetime.datetime | None | Unset):
        work (list[SeoClientWorkRow] | Unset): The work log, newest month first.
        messages (list[SeoClientDetailMessagesItem] | Unset): The engagement's chat thread with the client, oldest
            first.
    """

    id: UUID
    name: str
    website: str
    state: SeoClientSummaryState
    fee_minor: int
    currency: str
    start_date: datetime.date
    keyword_count: int
    keywords: list[SeoClientKeyword]
    keyword_types: SeoClientDetailKeywordTypes
    baseline: SeoClientDetailBaseline
    periods: list[SeoClientPeriod]
    reports: list[SeoClientReportRow]
    tasks: list[SeoClientDetailTasksItem]
    rank_check_price: SeoDeskPrice
    latest_ranks: None | SeoDeskClientDetailLatestRanksType0
    country: str | Unset = UNSET
    payment_method: SeoClientSummaryPaymentMethod | Unset = UNSET
    client_org_id: None | Unset | UUID = UNSET
    baseline_taken_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    email: str | Unset = UNSET
    telegram_username: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    vat_status: str | Unset = UNSET
    locale: str | Unset = UNSET
    keyword_allowance: int | None | Unset = UNSET
    wallet_network: str | Unset = UNSET
    paused_at: datetime.datetime | None | Unset = UNSET
    saved_as: str | Unset = UNSET
    main_language: str | Unset = UNSET
    site_age: str | Unset = UNSET
    earlier_seo: str | Unset = UNSET
    onsite_work: str | Unset = UNSET
    competitors: list[str] | Unset = UNSET
    main_goal: str | Unset = UNSET
    avoid: str | Unset = UNSET
    search_engines: list[str] | Unset = UNSET
    contact_method: SeoClientDetailContactMethod | Unset = UNSET
    search_console: SeoClientDetailSearchConsole | Unset = UNSET
    onboarding_completed_at: datetime.datetime | None | Unset = UNSET
    work: list[SeoClientWorkRow] | Unset = UNSET
    messages: list[SeoClientDetailMessagesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_desk_client_detail_latest_ranks_type_0 import SeoDeskClientDetailLatestRanksType0  # noqa: PLC0415

        id = str(self.id)

        name = self.name

        website = self.website

        state = self.state.value

        fee_minor = self.fee_minor

        currency = self.currency

        start_date = self.start_date.isoformat()

        keyword_count = self.keyword_count

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        keyword_types = self.keyword_types.to_dict()

        baseline = self.baseline.to_dict()

        periods = []
        for periods_item_data in self.periods:
            periods_item = periods_item_data.to_dict()
            periods.append(periods_item)

        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        tasks = []
        for tasks_item_data in self.tasks:
            tasks_item = tasks_item_data.to_dict()
            tasks.append(tasks_item)

        rank_check_price = self.rank_check_price.to_dict()

        latest_ranks: dict[str, Any] | None
        if isinstance(self.latest_ranks, SeoDeskClientDetailLatestRanksType0):
            latest_ranks = self.latest_ranks.to_dict()
        else:
            latest_ranks = self.latest_ranks

        country = self.country

        payment_method: str | Unset = UNSET
        if not isinstance(self.payment_method, Unset):
            payment_method = self.payment_method.value

        client_org_id: None | str | Unset
        if isinstance(self.client_org_id, Unset):
            client_org_id = UNSET
        elif isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        baseline_taken_at: None | str | Unset
        if isinstance(self.baseline_taken_at, Unset):
            baseline_taken_at = UNSET
        elif isinstance(self.baseline_taken_at, datetime.datetime):
            baseline_taken_at = self.baseline_taken_at.isoformat()
        else:
            baseline_taken_at = self.baseline_taken_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        email = self.email

        telegram_username = self.telegram_username

        vat_number = self.vat_number

        vat_status = self.vat_status

        locale = self.locale

        keyword_allowance: int | None | Unset
        if isinstance(self.keyword_allowance, Unset):
            keyword_allowance = UNSET
        else:
            keyword_allowance = self.keyword_allowance

        wallet_network = self.wallet_network

        paused_at: None | str | Unset
        if isinstance(self.paused_at, Unset):
            paused_at = UNSET
        elif isinstance(self.paused_at, datetime.datetime):
            paused_at = self.paused_at.isoformat()
        else:
            paused_at = self.paused_at

        saved_as = self.saved_as

        main_language = self.main_language

        site_age = self.site_age

        earlier_seo = self.earlier_seo

        onsite_work = self.onsite_work

        competitors: list[str] | Unset = UNSET
        if not isinstance(self.competitors, Unset):
            competitors = self.competitors

        main_goal = self.main_goal

        avoid = self.avoid

        search_engines: list[str] | Unset = UNSET
        if not isinstance(self.search_engines, Unset):
            search_engines = self.search_engines

        contact_method: str | Unset = UNSET
        if not isinstance(self.contact_method, Unset):
            contact_method = self.contact_method.value

        search_console: str | Unset = UNSET
        if not isinstance(self.search_console, Unset):
            search_console = self.search_console.value

        onboarding_completed_at: None | str | Unset
        if isinstance(self.onboarding_completed_at, Unset):
            onboarding_completed_at = UNSET
        elif isinstance(self.onboarding_completed_at, datetime.datetime):
            onboarding_completed_at = self.onboarding_completed_at.isoformat()
        else:
            onboarding_completed_at = self.onboarding_completed_at

        work: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.work, Unset):
            work = []
            for work_item_data in self.work:
                work_item = work_item_data.to_dict()
                work.append(work_item)

        messages: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.messages, Unset):
            messages = []
            for messages_item_data in self.messages:
                messages_item = messages_item_data.to_dict()
                messages.append(messages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "website": website,
                "state": state,
                "fee_minor": fee_minor,
                "currency": currency,
                "start_date": start_date,
                "keyword_count": keyword_count,
                "keywords": keywords,
                "keyword_types": keyword_types,
                "baseline": baseline,
                "periods": periods,
                "reports": reports,
                "tasks": tasks,
                "rank_check_price": rank_check_price,
                "latest_ranks": latest_ranks,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if payment_method is not UNSET:
            field_dict["payment_method"] = payment_method
        if client_org_id is not UNSET:
            field_dict["client_org_id"] = client_org_id
        if baseline_taken_at is not UNSET:
            field_dict["baseline_taken_at"] = baseline_taken_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if email is not UNSET:
            field_dict["email"] = email
        if telegram_username is not UNSET:
            field_dict["telegram_username"] = telegram_username
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if vat_status is not UNSET:
            field_dict["vat_status"] = vat_status
        if locale is not UNSET:
            field_dict["locale"] = locale
        if keyword_allowance is not UNSET:
            field_dict["keyword_allowance"] = keyword_allowance
        if wallet_network is not UNSET:
            field_dict["wallet_network"] = wallet_network
        if paused_at is not UNSET:
            field_dict["paused_at"] = paused_at
        if saved_as is not UNSET:
            field_dict["saved_as"] = saved_as
        if main_language is not UNSET:
            field_dict["main_language"] = main_language
        if site_age is not UNSET:
            field_dict["site_age"] = site_age
        if earlier_seo is not UNSET:
            field_dict["earlier_seo"] = earlier_seo
        if onsite_work is not UNSET:
            field_dict["onsite_work"] = onsite_work
        if competitors is not UNSET:
            field_dict["competitors"] = competitors
        if main_goal is not UNSET:
            field_dict["main_goal"] = main_goal
        if avoid is not UNSET:
            field_dict["avoid"] = avoid
        if search_engines is not UNSET:
            field_dict["search_engines"] = search_engines
        if contact_method is not UNSET:
            field_dict["contact_method"] = contact_method
        if search_console is not UNSET:
            field_dict["search_console"] = search_console
        if onboarding_completed_at is not UNSET:
            field_dict["onboarding_completed_at"] = onboarding_completed_at
        if work is not UNSET:
            field_dict["work"] = work
        if messages is not UNSET:
            field_dict["messages"] = messages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_client_detail_baseline import SeoClientDetailBaseline  # noqa: PLC0415
        from ..models.seo_client_detail_keyword_types import SeoClientDetailKeywordTypes  # noqa: PLC0415
        from ..models.seo_client_detail_messages_item import SeoClientDetailMessagesItem  # noqa: PLC0415
        from ..models.seo_client_detail_tasks_item import SeoClientDetailTasksItem  # noqa: PLC0415
        from ..models.seo_client_keyword import SeoClientKeyword  # noqa: PLC0415
        from ..models.seo_client_period import SeoClientPeriod  # noqa: PLC0415
        from ..models.seo_client_report_row import SeoClientReportRow  # noqa: PLC0415
        from ..models.seo_client_work_row import SeoClientWorkRow  # noqa: PLC0415
        from ..models.seo_desk_client_detail_latest_ranks_type_0 import SeoDeskClientDetailLatestRanksType0  # noqa: PLC0415
        from ..models.seo_desk_price import SeoDeskPrice  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        website = d.pop("website")

        state = SeoClientSummaryState(d.pop("state"))

        fee_minor = d.pop("fee_minor")

        currency = d.pop("currency")

        start_date = datetime.date.fromisoformat(d.pop("start_date"))

        keyword_count = d.pop("keyword_count")

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = SeoClientKeyword.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        keyword_types = SeoClientDetailKeywordTypes.from_dict(d.pop("keyword_types"))

        baseline = SeoClientDetailBaseline.from_dict(d.pop("baseline"))

        periods = []
        _periods = d.pop("periods")
        for periods_item_data in _periods:
            periods_item = SeoClientPeriod.from_dict(periods_item_data)

            periods.append(periods_item)

        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = SeoClientReportRow.from_dict(reports_item_data)

            reports.append(reports_item)

        tasks = []
        _tasks = d.pop("tasks")
        for tasks_item_data in _tasks:
            tasks_item = SeoClientDetailTasksItem.from_dict(tasks_item_data)

            tasks.append(tasks_item)

        rank_check_price = SeoDeskPrice.from_dict(d.pop("rank_check_price"))

        def _parse_latest_ranks(data: object) -> None | SeoDeskClientDetailLatestRanksType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_ranks_type_0 = SeoDeskClientDetailLatestRanksType0.from_dict(data)

                return latest_ranks_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoDeskClientDetailLatestRanksType0, data)

        latest_ranks = _parse_latest_ranks(d.pop("latest_ranks"))

        country = d.pop("country", UNSET)

        _payment_method = d.pop("payment_method", UNSET)
        payment_method: SeoClientSummaryPaymentMethod | Unset
        if isinstance(_payment_method, Unset):
            payment_method = UNSET
        else:
            payment_method = SeoClientSummaryPaymentMethod(_payment_method)

        def _parse_client_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_0 = UUID(data)

                return client_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id", UNSET))

        def _parse_baseline_taken_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                baseline_taken_at_type_0 = datetime.datetime.fromisoformat(data)

                return baseline_taken_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        baseline_taken_at = _parse_baseline_taken_at(d.pop("baseline_taken_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        email = d.pop("email", UNSET)

        telegram_username = d.pop("telegram_username", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        vat_status = d.pop("vat_status", UNSET)

        locale = d.pop("locale", UNSET)

        def _parse_keyword_allowance(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        keyword_allowance = _parse_keyword_allowance(d.pop("keyword_allowance", UNSET))

        wallet_network = d.pop("wallet_network", UNSET)

        def _parse_paused_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_at_type_0 = datetime.datetime.fromisoformat(data)

                return paused_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paused_at = _parse_paused_at(d.pop("paused_at", UNSET))

        saved_as = d.pop("saved_as", UNSET)

        main_language = d.pop("main_language", UNSET)

        site_age = d.pop("site_age", UNSET)

        earlier_seo = d.pop("earlier_seo", UNSET)

        onsite_work = d.pop("onsite_work", UNSET)

        competitors = cast(list[str], d.pop("competitors", UNSET))

        main_goal = d.pop("main_goal", UNSET)

        avoid = d.pop("avoid", UNSET)

        search_engines = cast(list[str], d.pop("search_engines", UNSET))

        _contact_method = d.pop("contact_method", UNSET)
        contact_method: SeoClientDetailContactMethod | Unset
        if isinstance(_contact_method, Unset):
            contact_method = UNSET
        else:
            contact_method = SeoClientDetailContactMethod(_contact_method)

        _search_console = d.pop("search_console", UNSET)
        search_console: SeoClientDetailSearchConsole | Unset
        if isinstance(_search_console, Unset):
            search_console = UNSET
        else:
            search_console = SeoClientDetailSearchConsole(_search_console)

        def _parse_onboarding_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                onboarding_completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return onboarding_completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        onboarding_completed_at = _parse_onboarding_completed_at(d.pop("onboarding_completed_at", UNSET))

        _work = d.pop("work", UNSET)
        work: list[SeoClientWorkRow] | Unset = UNSET
        if _work is not UNSET:
            work = []
            for work_item_data in _work:
                work_item = SeoClientWorkRow.from_dict(work_item_data)

                work.append(work_item)

        _messages = d.pop("messages", UNSET)
        messages: list[SeoClientDetailMessagesItem] | Unset = UNSET
        if _messages is not UNSET:
            messages = []
            for messages_item_data in _messages:
                messages_item = SeoClientDetailMessagesItem.from_dict(messages_item_data)

                messages.append(messages_item)

        seo_desk_client_detail = cls(
            id=id,
            name=name,
            website=website,
            state=state,
            fee_minor=fee_minor,
            currency=currency,
            start_date=start_date,
            keyword_count=keyword_count,
            keywords=keywords,
            keyword_types=keyword_types,
            baseline=baseline,
            periods=periods,
            reports=reports,
            tasks=tasks,
            rank_check_price=rank_check_price,
            latest_ranks=latest_ranks,
            country=country,
            payment_method=payment_method,
            client_org_id=client_org_id,
            baseline_taken_at=baseline_taken_at,
            created_at=created_at,
            email=email,
            telegram_username=telegram_username,
            vat_number=vat_number,
            vat_status=vat_status,
            locale=locale,
            keyword_allowance=keyword_allowance,
            wallet_network=wallet_network,
            paused_at=paused_at,
            saved_as=saved_as,
            main_language=main_language,
            site_age=site_age,
            earlier_seo=earlier_seo,
            onsite_work=onsite_work,
            competitors=competitors,
            main_goal=main_goal,
            avoid=avoid,
            search_engines=search_engines,
            contact_method=contact_method,
            search_console=search_console,
            onboarding_completed_at=onboarding_completed_at,
            work=work,
            messages=messages,
        )

        seo_desk_client_detail.additional_properties = d
        return seo_desk_client_detail

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
