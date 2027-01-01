"""Cekura API client — sync and async variants."""

from __future__ import annotations

from typing import Any, Optional

from cekura._http import AsyncHTTPClient, SyncHTTPClient


class Cekura:
    """Synchronous Cekura API client.

    Usage:
        client = Cekura(api_key="sk_...")
        agents = client.agents.list()
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
        bearer_token: Optional[str] = None,
        client_source: str = "sdk",
    ) -> None:
        self._http = SyncHTTPClient(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            bearer_token=bearer_token,
            client_source=client_source,
        )

        from cekura.resources import (
            Agents,
            Alerts,
            ApiKeys,
            Billing,
            Calls,
            CriticalMetricScenarios,
            CronJobs,
            Dashboards,
            DeepResearchInsights,
            InsightReproductionSessions,
            MetricFailureModeInsights,
            MetricReviews,
            Metrics,
            Organizations,
            Personalities,
            PhoneNumbers,
            PredefinedMetrics,
            Projects,
            Results,
            Runs,
            ScenarioImprovementSessions,
            Scenarios,
            Slack,
            TestProfiles,
            TestSets,
        )

        self.agents = Agents(self._http)
        self.alerts = Alerts(self._http)
        self.metric_failure_mode_insights = MetricFailureModeInsights(self._http)
        self.deep_research_insights = DeepResearchInsights(self._http)
        self.insight_reproduction_sessions = InsightReproductionSessions(self._http)
        self.slack = Slack(self._http)
        self.scenarios = Scenarios(self._http)
        self.scenario_improvement_sessions = ScenarioImprovementSessions(self._http)
        self.metrics = Metrics(self._http)
        self.results = Results(self._http)
        self.runs = Runs(self._http)
        self.calls = Calls(self._http)
        self.projects = Projects(self._http)
        self.personalities = Personalities(self._http)
        self.cron_jobs = CronJobs(self._http)
        self.test_profiles = TestProfiles(self._http)
        self.dashboards = Dashboards(self._http)
        self.metric_reviews = MetricReviews(self._http)
        self.critical_metric_scenarios = CriticalMetricScenarios(self._http)
        self.test_sets = TestSets(self._http)
        self.predefined_metrics = PredefinedMetrics(self._http)
        self.phone_numbers = PhoneNumbers(self._http)
        self.billing = Billing(self._http)
        self.organizations = Organizations(self._http)
        self.api_keys = ApiKeys(self._http)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "Cekura":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


class AsyncCekura:
    """Asynchronous Cekura API client.

    Usage:
        async with AsyncCekura(api_key="sk_...") as client:
            agents = await client.agents.list()
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
        bearer_token: Optional[str] = None,
        client_source: str = "sdk",
    ) -> None:
        self._http = AsyncHTTPClient(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            bearer_token=bearer_token,
            client_source=client_source,
        )

        from cekura.resources import (
            AsyncAgents,
            AsyncAlerts,
            AsyncApiKeys,
            AsyncBilling,
            AsyncCalls,
            AsyncCriticalMetricScenarios,
            AsyncCronJobs,
            AsyncDashboards,
            AsyncDeepResearchInsights,
            AsyncInsightReproductionSessions,
            AsyncMetricFailureModeInsights,
            AsyncMetricReviews,
            AsyncMetrics,
            AsyncOrganizations,
            AsyncPersonalities,
            AsyncPhoneNumbers,
            AsyncPredefinedMetrics,
            AsyncProjects,
            AsyncResults,
            AsyncRuns,
            AsyncScenarioImprovementSessions,
            AsyncScenarios,
            AsyncSlack,
            AsyncTestProfiles,
            AsyncTestSets,
        )

        self.agents = AsyncAgents(self._http)
        self.alerts = AsyncAlerts(self._http)
        self.metric_failure_mode_insights = AsyncMetricFailureModeInsights(self._http)
        self.deep_research_insights = AsyncDeepResearchInsights(self._http)
        self.insight_reproduction_sessions = AsyncInsightReproductionSessions(self._http)
        self.slack = AsyncSlack(self._http)
        self.scenarios = AsyncScenarios(self._http)
        self.scenario_improvement_sessions = AsyncScenarioImprovementSessions(self._http)
        self.metrics = AsyncMetrics(self._http)
        self.results = AsyncResults(self._http)
        self.runs = AsyncRuns(self._http)
        self.calls = AsyncCalls(self._http)
        self.projects = AsyncProjects(self._http)
        self.personalities = AsyncPersonalities(self._http)
        self.cron_jobs = AsyncCronJobs(self._http)
        self.test_profiles = AsyncTestProfiles(self._http)
        self.dashboards = AsyncDashboards(self._http)
        self.metric_reviews = AsyncMetricReviews(self._http)
        self.critical_metric_scenarios = AsyncCriticalMetricScenarios(self._http)
        self.test_sets = AsyncTestSets(self._http)
        self.predefined_metrics = AsyncPredefinedMetrics(self._http)
        self.phone_numbers = AsyncPhoneNumbers(self._http)
        self.billing = AsyncBilling(self._http)
        self.organizations = AsyncOrganizations(self._http)
        self.api_keys = AsyncApiKeys(self._http)

    async def close(self) -> None:
        await self._http.close()

    async def __aenter__(self) -> "AsyncCekura":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
